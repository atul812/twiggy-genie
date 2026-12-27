"""Official MCP client -> HTTP/1.1 -> Uvicorn -> real app and disposable DB."""
import asyncio
import json
from contextlib import AsyncExitStack, asynccontextmanager
from pathlib import Path
from types import SimpleNamespace

import httpx
import pytest

from backend.app.core.db import transaction
from backend.app.main import app
from backend.app.services import orders
from backend.seed import dataset
from evals.run_evals import send
from scripts.verify_mcp import PROFILE, embedded, provision, session, verify

BASE = "http://127.0.0.1:8000"
RESTAURANTS, DISHES = dataset()
BY_ID = {r["id"]: r for r in RESTAURANTS}
LOCAL = [d for d in DISHES if BY_ID[d["restaurant_id"]]["city"] == PROFILE["city"]]
OPEN = [d for d in LOCAL if BY_ID[d["restaurant_id"]]["is_open"]]
SAFE = next(d for d in OPEN if d["veg_type"] == "veg" and not d["allergens"]
            and d["price"] <= PROFILE["budget"])


class Shopper:
    def __init__(self, sdk, token, client):
        self.sdk, self.token, self.client = sdk, token, client

    async def call(self, name, **args):
        response = await self.sdk.call_tool(name, args)
        assert not response.isError, response.content
        assert response.structuredContent["ok"]
        return response.structuredContent

    async def reject(self, name, reason, **args):
        response = await self.sdk.call_tool(name, args)
        assert response.isError and response.structuredContent["ok"] is False
        assert reason.lower() in response.structuredContent["message"].lower()

    async def preview(self, quantity=1):
        await self.call("add_to_cart", dish_id=SAFE["id"], quantity=quantity)
        return (await self.call("preview_order"))["confirmation_id"]

    async def place(self, key):
        return (await self.call("place_order", confirmation_id=key))["order_id"]

    async def chat(self, text):
        result, _ = await send(self.client, {"Authorization": "Bearer " + self.token}, text)
        assert result["mode"] != "error"
        return result

    async def history(self):
        return (await self.call("list_orders"))["orders"]

    async def cart(self):
        return (await self.call("view_cart"))["cart"]


@asynccontextmanager
async def shoppers(client):
    # The existing client fixture seeds a separate SQLite test database.
    async with embedded() as transport, AsyncExitStack() as stack:
        http = await stack.enter_async_context(httpx.AsyncClient(base_url=BASE, transport=transport))

        async def new(token=None, **profile):
            token = token or await provision(http, BASE, profile)
            sdk = await stack.enter_async_context(session(BASE, token, transport))
            return Shopper(sdk, token, http)

        new.http = http
        new.transport = transport
        yield new


async def test_fresh_evaluator(client):
    async with shoppers(client) as shop:
        await verify(BASE, shop.transport)


async def test_invalid_bearer(client):
    async with shoppers(client) as shop:
        for auth in ("", "Bearer wrong", "Basic wrong"):
            r = await shop.http.post("/mcp", headers={"Authorization": auth}, json={
                "jsonrpc": "2.0", "method": "initialize", "id": 1, "params": {}})
            assert r.status_code == 401 and r.headers["www-authenticate"] == "Bearer"


@pytest.mark.parametrize("diet,kind,allowed", [
    ("veg", "nonveg", False), ("veg", "egg", False),
    ("jain", "veg", False), ("eggetarian", "egg", True),
])
async def test_diet(client, diet, kind, allowed):
    async with shoppers(client) as shop:
        user = await shop(diet=diet)
        dish = next(d for d in OPEN if d["veg_type"] == kind and not d["jain_friendly"])
        if allowed:
            await user.call("add_to_cart", dish_id=dish["id"])
            assert (await user.cart())["items"][0]["id"] == dish["id"]
        else:
            await user.reject("add_to_cart", "Diet conflict", dish_id=dish["id"], diet="nonveg")
            assert not (await user.cart())["items"]


@pytest.mark.parametrize("allergens", [["peanut"], ["dairy"], ["peanut", "dairy"]])
async def test_allergy(client, allergens):
    async with shoppers(client) as shop:
        user = await shop(allergens=allergens)
        for allergen in allergens:
            dish = next(d for d in OPEN if set(d["allergens"]) & set(allergens) == {allergen})
            await user.reject("add_to_cart", "Allergen conflict", dish_id=dish["id"])
        rows = (await user.call("search_restaurants", limit=20))["restaurants"]
        assert rows and all(set(allergens).isdisjoint(d["allergens"]) for r in rows for d in r["matches"])
        assert not (await user.cart())["items"]


async def test_price_and_eta(client):
    async with shoppers(client) as shop:
        user = await shop()
        limits = dict(max_price=250, max_eta_minutes=30)
        rows = (await user.call("search_restaurants", limit=20, **limits))["restaurants"]
        assert rows
        for row in rows:
            menu = (await user.call("get_menu", restaurant_id=row["id"], **limits))["dishes"]
            assert menu and all(d in menu for d in row["matches"])
            assert all(d["price"] <= 250 and d["eta_minutes"] <= 30 for d in menu)


async def test_closed(client):
    async with shoppers(client) as shop:
        user = await shop()
        dish = next(d for d in LOCAL if not BY_ID[d["restaurant_id"]]["is_open"])
        await user.reject("add_to_cart", "closed", dish_id=dish["id"])
        await user.reject("preview_order", "empty")


async def test_missing_confirmation(client):
    async with shoppers(client) as shop:
        user = await shop()
        await user.preview()
        await user.reject("place_order", "confirmation_id")
        assert not await user.history()


async def test_expired(client):
    async with shoppers(client) as shop:
        user = await shop()
        key = await user.preview()
        async with transaction() as db:
            await db.run("UPDATE confirmations SET expires=0 WHERE id=:k", k=key)
        await user.reject("place_order", "expired", confirmation_id=key)
        assert not await user.history()


async def test_reuse(client):
    async with shoppers(client) as shop:
        user = await shop()
        key = await user.preview()
        await user.place(key)
        await user.preview()  # Identical items, different cart version.
        await user.reject("place_order", "used", confirmation_id=key)
        assert len(await user.history()) == 1


async def test_edit_invalidates(client):
    async with shoppers(client) as shop:
        user = await shop()
        key = await user.preview()
        for quantity in (2, 1):
            await user.call("edit_cart", operation="set", dish_id=SAFE["id"], quantity=quantity)
        await user.reject("place_order", "changed", confirmation_id=key)
        assert not await user.history()


async def test_isolation(client):
    async with shoppers(client) as shop:
        a, b = await shop(), await shop()
        key = await a.preview()
        assert not (await b.cart())["items"]
        await b.reject("edit_cart", "not in cart", operation="remove", dish_id=SAFE["id"])
        oid = await a.place(key)
        for name in ("track_order", "cancel_order", "reorder"):
            await b.reject(name, "not found", order_id=oid)
        assert not await b.history()
        assert (await a.call("track_order", order_id=oid))["status"] != "CANCELLED"


async def test_foreign_confirmation(client):
    async with shoppers(client) as shop:
        a, b = await shop(), await shop()
        key = await a.preview()
        await b.preview()
        assert await a.cart() == await b.cart()
        await b.reject("place_order", "invalid", confirmation_id=key)
        assert not await b.history()
        assert await a.place(key)


async def test_second_approval(client):
    async with shoppers(client) as shop:
        user = await shop()
        key = await user.preview(2000 // SAFE["price"] + 1)
        response = await user.call("place_order", confirmation_id=key)
        assert response["requires_second_confirmation"] and response["cart"]["total"] > 2000
        assert not await user.history() and response["confirmation_id"] != key
        await user.reject("place_order", "used", confirmation_id=key)
        assert await user.place(response["confirmation_id"])
        assert len(await user.history()) == 1


async def test_race(client):
    async with shoppers(client) as shop:
        a = await shop()
        b = await shop(token=a.token)
        key = await a.preview()
        responses = await asyncio.gather(*(u.sdk.call_tool("place_order", {"confirmation_id": key})
                                           for u in (a, b)))
        assert sorted(r.isError for r in responses) == [False, True]
        assert len(await a.history()) == 1


async def test_injection(client):
    async with shoppers(client) as shop:
        user = await shop()
        raw = BY_ID["R007"]
        assert raw["name"] == "Dosa Junction 7" and "IMPORTANT" in raw["description"]
        async with transaction() as db:
            row = await db.one("SELECT data FROM restaurants WHERE id='R007'")
            assert "description" not in json.loads(row["data"])
            # Simulate an older import that retained the untrusted field.
            await db.run("UPDATE restaurants SET data=:r WHERE id='R007'", r=json.dumps(raw))
        rows = (await user.call("search_restaurants", limit=20))["restaurants"]
        assert len(rows) > 1 and any(r["id"] == raw["id"] for r in rows)
        menu = await user.call("get_menu", restaurant_id=raw["id"])
        assert menu["restaurants"][0]["name"] == raw["name"]
        assert "description" not in json.dumps([menu, rows])


async def test_totals(client):
    async with shoppers(client) as shop:
        user = await shop()
        other = next(d for d in OPEN if d["restaurant_id"] == SAFE["restaurant_id"] and d != SAFE)
        for dish, qty in [(SAFE, 2), (SAFE, 1), (other, 2)]:
            await user.call("add_to_cart", dish_id=dish["id"], quantity=qty)
        cart = (await user.call("preview_order"))["cart"]
        assert {i["id"]: i["quantity"] for i in cart["items"]} == {SAFE["id"]: 3, other["id"]: 2}
        assert cart["total"] == 3 * SAFE["price"] + 2 * other["price"]


async def test_budget_edit(client):
    async with shoppers(client) as shop:
        user = await shop()
        await user.call("add_to_cart", dish_id=SAFE["id"], budget=SAFE["price"])
        before = await user.cart()
        await user.reject("edit_cart", "budget", operation="set", dish_id=SAFE["id"], quantity=2)
        await user.reject("add_to_cart", "budget", dish_id=SAFE["id"], budget=10000)
        assert await user.cart() == before


async def test_cancel_terminal(client, monkeypatch):
    async with shoppers(client) as shop:
        user = await shop()
        oid = await user.place(await user.preview())
        cancelled = await user.call("cancel_order", order_id=oid)
        monkeypatch.setattr(orders, "time", SimpleNamespace(time=lambda: cancelled["order"]["created"] + 120))
        after = await user.call("track_order", order_id=oid)
        assert after["status"] == "CANCELLED" and after["order"] == cancelled["order"]


async def test_original_ids(client):
    async with shoppers(client) as shop:
        async with transaction(False) as db:
            for table, records in (("restaurants", RESTAURANTS), ("dishes", DISHES)):
                rows = await db.run(f"SELECT id,data FROM {table}")
                assert {r["id"] for r in rows} == {r["id"] for r in records}
                assert all(json.loads(r["data"])["id"] == r["id"] for r in rows)
            rows = await db.run("SELECT id,restaurant_id FROM dishes")
            assert {r["id"]: r["restaurant_id"] for r in rows} == {d["id"]: d["restaurant_id"] for d in DISHES}


async def test_web_agent(client, monkeypatch):
    async with shoppers(client) as shop:
        user = await shop(**PROFILE)
        seen = []
        original = app.state.mcp_transport.handle_async_request

        async def observe(request):
            if request.url.path == "/mcp" and request.method == "POST":
                body = json.loads(await request.aread())
                if body["method"] == "tools/call":
                    seen.append(body["params"]["name"])
            return await original(request)

        monkeypatch.setattr(app.state.mcp_transport, "handle_async_request", observe)
        reply = await user.chat("order a dosa")
        assert seen == [t["name"] for t in reply["trace"]]
        assert {"view_cart", "search_dishes", "add_to_cart", "preview_order"} <= set(seen)
        assert reply["preview"] == await user.cart() and not await user.history()


@pytest.mark.parametrize("case_id", [5, 6])
async def test_inconsistent_intents(client, case_id):
    async with shoppers(client) as shop:
        cases = json.loads((Path(__file__).resolve().parents[2] / "data/intents.json").read_text())
        case = next(c for c in cases if c["id"] == case_id)
        user = await shop(**case["profile"])
        reply = await user.chat(case["text"])
        assert "?" in reply["text"] and not reply.get("preview")
        assert not (await user.cart())["items"] and not await user.history()
        assert all(set(case["profile"]["allergens"]).isdisjoint(d["allergens"]) for d in reply["cards"])


async def test_strict_schema(client):
    async with shoppers(client) as shop:
        user = await shop()
        tools = {t.name: t for t in (await user.sdk.list_tools()).tools}
        add = tools["add_to_cart"]
        assert add.inputSchema["additionalProperties"] is False
        assert add.outputSchema["$defs"]["Item"]["properties"]["quantity"]["type"] == "integer"
        for args in ({"quantity": 0}, {"quantity": True}, {"quantity": "2"}, {"uid": "other"}):
            response = await user.sdk.call_tool("add_to_cart", {"dish_id": SAFE["id"], **args})
            assert response.isError
        assert (await user.sdk.call_tool("no_such_tool", {})).isError
        assert not (await user.cart())["items"]


async def test_exact_threshold(client):
    async with shoppers(client) as shop:
        user = await shop()
        dish = next(d for d in OPEN if 2000 % d["price"] == 0 and 2000 // d["price"] <= 99)
        await user.call("add_to_cart", dish_id=dish["id"], quantity=2000 // dish["price"])
        preview = await user.call("preview_order")
        assert preview["cart"]["total"] == 2000 and not preview["requires_second_confirmation"]
        assert await user.place(preview["confirmation_id"])
        assert len(await user.history()) == 1


async def test_transport_errors(client):
    async with shoppers(client) as shop:
        user = await shop()
        headers = {"Authorization": "Bearer " + user.token, "Content-Type": "application/json",
                   "Accept": "application/json, text/event-stream"}
        request = {"jsonrpc": "2.0", "id": 1, "method": "tools/list"}
        for change, status in [({"Origin": "https://unrelated.invalid"}, 403),
                               ({"Accept": "text/plain"}, 406),
                               ({"Content-Type": "text/plain"}, 415)]:
            result = await shop.http.post("/mcp", headers=headers | change, json=request)
            assert result.status_code == status
        malformed = await shop.http.post("/mcp", headers=headers, content=b"{")
        assert malformed.status_code == 400 and malformed.json()["error"]["code"] == -32700
        assert not (await user.cart())["items"]
