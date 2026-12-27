import json

import httpx

from backend.app.main import app
from backend.app.core.config import settings
from backend.seed import dataset
from evals.run_evals import send
from backend.app.agent.language import action, limits, quantity_value


async def account(client, **profile):
    response = await client.post("/api/eval/token", json=profile)
    token = response.json()["token"]
    return {"Authorization": "Bearer " + token}


async def test_production_lifespan_wires_in_process_mcp_transport(client):
    headers = await account(client, city="Bengaluru", diet="veg", budget=500)
    previous_url = settings.mcp_server_url
    settings.mcp_server_url = "https://incorrect.example/not-mcp"
    async with app.router.lifespan_context(app):
        try:
            assert getattr(app.state, "mcp_transport", None) is not None
            reply, _ = await send(client, headers, "Find vegetarian dosa under 500")
            assert reply["mode"] != "error"
            assert reply["cards"]
        finally:
            settings.mcp_server_url = previous_url


async def test_multi_turn_references_and_fresh_previews(client, monkeypatch):
    restaurants, dishes = dataset()
    open_veg = next(d for d in dishes if d["veg_type"] == "veg" and d["price"] <= 200 and
                    next(r for r in restaurants if r["id"] == d["restaurant_id"])["city"] == "Bengaluru" and
                    next(r for r in restaurants if r["id"] == d["restaurant_id"])["is_open"])
    headers = await account(client, city="Bengaluru", diet="veg", budget=500)
    monkeypatch.setattr(app.state, "mcp_transport", httpx.ASGITransport(app=app), raising=False)
    async with app.router.lifespan_context(app):
        text = f"Find {open_veg['name']} under 500"
        first, conversation = await send(client, headers, text)
        assert first["cards"] and not (await client.post("/api/view_cart", headers=headers, json={})).json()["cart"]["items"]

        second, conversation = await send(client, headers, "Order it", conversation)
        assert second["preview"] and second["preview"]["items"][0]["quantity"] == 1

        third, conversation = await send(client, headers, "Make it two", conversation)
        assert third["preview"]["items"][0]["quantity"] == 2

        fourth, conversation = await send(client, headers, "Actually make it one", conversation)
        assert fourth["preview"]["items"][0]["quantity"] == 1

        rejected, conversation = await send(client, headers, "maybe", conversation)
        assert not rejected.get("order") and "confirm" in rejected["text"].lower()
        cancelled, conversation = await send(client, headers, "no", conversation)
        assert not cancelled.get("order")


async def test_ambiguous_reference_asks_one_question(client, monkeypatch):
    _, dishes = dataset()
    headers = await account(client, city="Bengaluru", diet="veg")
    monkeypatch.setattr(app.state, "mcp_transport", httpx.ASGITransport(app=app), raising=False)
    async with app.router.lifespan_context(app):
        conversation = None
        first, conversation = await send(client, headers, "Find dosa", conversation)
        cards = first["cards"]
        assert cards
        # Add two real items directly so an unqualified reference is genuinely
        # ambiguous when it arrives through the conversational endpoint.
        first_dish = cards[0]
        second_dish = next(d for d in dishes if d["restaurant_id"] == first_dish["restaurant_id"] and
                           d["id"] != first_dish["id"] and d["veg_type"] == "veg")
        await client.post("/api/add_to_cart", headers=headers, json={"dish_id": first_dish["id"]})
        await client.post("/api/add_to_cart", headers=headers, json={"dish_id": second_dish["id"]})
        reply, _ = await send(client, headers, "Remove that", conversation)
        assert reply["text"].count("?") == 1
        assert not reply.get("order")


async def test_request_constraints_survive_follow_up(client, monkeypatch):
    headers = await account(client, city="Bengaluru", diet="nonveg")
    monkeypatch.setattr(app.state, "mcp_transport", httpx.ASGITransport(app=app), raising=False)
    async with app.router.lifespan_context(app):
        first, conversation = await send(client, headers, "300 ke andar kuch spicy veg dikhao")
        assert first["cards"]
        assert all(d["veg_type"] == "veg" and d["price"] <= 300 for d in first["cards"])
        second, _ = await send(client, headers, "Find something less spicy", conversation)
        assert second["cards"]
        assert all(d["veg_type"] == "veg" and d["price"] <= 300 and d["spice_level"] <= 2
                   for d in second["cards"])


def test_hinglish_parser_references():
    assert action("Isko do kar do") == "edit"
    assert quantity_value("Isko do kar do") == 2
    assert limits("300 ke andar kuch spicy veg dikhao")["budget"] == 300
    assert limits("300 ke andar kuch spicy veg dikhao")["diet"] == "veg"
    assert "peanut" in limits("Mujhe paneer chahiye without peanuts")["exclude_allergens"]
