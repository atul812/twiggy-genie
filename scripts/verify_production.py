#!/usr/bin/env python3
"""Verify a deployed Twiggy origin.

Usage
    python scripts/verify_production.py https://your-service.up.railway.app

The script creates disposable evaluator/demo accounts and a simulated order.
It never prints credentials or API keys. A non-zero exit code means a check
failed. The URL must be an origin, with or without a trailing slash.
"""
import argparse
import asyncio
import json
import secrets
import sys
from contextlib import asynccontextmanager

import httpx
from mcp import ClientSession
from mcp.client.streamable_http import streamable_http_client

MANDATORY = {"search_restaurants", "get_menu", "add_to_cart", "view_cart",
             "preview_order", "place_order", "track_order", "cancel_order"}


def check(condition, message):
    if not condition:
        raise RuntimeError(message)


async def sse_chat(client, headers, text):
    response = await client.post("/api/chat", headers=headers, json={"text": text})
    response.raise_for_status()
    events = [json.loads(line[6:]) for line in response.text.splitlines() if line.startswith("data: ")]
    done = next((event["done"] for event in reversed(events) if "done" in event), None)
    check(done is not None, "chat stream did not finish")
    return done


@asynccontextmanager
async def mcp_session(client, origin, token):
    transport = httpx.AsyncHTTPTransport()
    async with httpx.AsyncClient(base_url=origin, transport=transport, timeout=30,
                                 headers={"Authorization": "Bearer " + token}) as http:
        async with streamable_http_client(origin + "/mcp", http_client=http) as (read, write, _):
            async with ClientSession(read, write) as session:
                await session.initialize()
                yield session


async def verify(origin):
    origin = origin.rstrip("/")
    report = {}
    async with httpx.AsyncClient(base_url=origin, timeout=45) as client:
        for path in ("/", "/health", "/docs"):
            response = await client.get(path)
            check(response.status_code == 200, f"{path} returned {response.status_code}")
            report[path] = response.status_code
        check("Twiggy" in (await client.get("/")).text, "frontend shell did not load")

        email = f"railway-verify-{secrets.token_hex(6)}@example.com"
        signup = await client.post("/api/signup", json={"email": email, "password": "Verify pass 123", "name": "Railway Verify"})
        check(signup.status_code == 200, f"signup returned {signup.status_code}")
        demo = await client.post("/api/demo")
        check(demo.status_code == 200, f"demo returned {demo.status_code}")
        token_response = await client.post("/api/eval/token", json={"diet": "veg", "allergens": ["peanut"], "city": "Bengaluru", "budget": 1000})
        check(token_response.status_code == 200, f"eval token returned {token_response.status_code}")
        token = token_response.json()["token"]
        bearer = {"Authorization": "Bearer " + token}
        report["accounts"] = "signup, demo, evaluator"

        dishes_response = await client.post("/api/search_dishes", headers=bearer, json={"query": "dosa", "limit": 20})
        dishes_response.raise_for_status()
        dishes = dishes_response.json().get("dishes", [])
        check(dishes, "no compatible dosa returned")
        dish = dishes[0]
        menu = await client.post("/api/get_menu", headers=bearer, json={"restaurant_id": dish["restaurant_id"]})
        check(menu.status_code == 200 and menu.json().get("dishes"), "menu did not load")
        report["catalogue"] = {"dish": dish["id"], "restaurant": dish["restaurant_id"]}

        cart_response = await client.post("/api/add_to_cart", headers=bearer, json={"dish_id": dish["id"], "quantity": 1})
        check(cart_response.status_code == 200 and cart_response.json().get("cart", {}).get("items"), "cart update failed")
        preview = await client.post("/api/preview_order", headers=bearer, json={})
        check(preview.status_code == 200 and preview.json().get("confirmation_id"), "order preview failed")
        placed = await client.post("/api/place_order", headers=bearer, json={"confirmation_id": preview.json()["confirmation_id"]})
        check(placed.status_code == 200 and placed.json().get("order_id"), "order confirmation failed")
        order_id = placed.json()["order_id"]
        tracked = await client.post("/api/track_order", headers=bearer, json={"order_id": order_id})
        check(tracked.status_code == 200 and tracked.json().get("order_id") == order_id, "tracking failed")
        cancelled = await client.post("/api/cancel_order", headers=bearer, json={"order_id": order_id})
        check(cancelled.status_code == 200 and cancelled.json().get("status") == "CANCELLED", "cancellation failed")
        report["commerce"] = "cart, preview, confirmation, tracking, cancellation"

        unsafe = await client.post("/api/add_to_cart", headers=bearer, json={"dish_id": "D0002", "quantity": 1})
        check(unsafe.status_code == 200 and not unsafe.json().get("ok", True), "vegetarian guardrail failed")
        report["guardrail"] = "vegetarian restriction rejected D0002"

        chat = await sse_chat(client, bearer, "Show me a vegetarian dosa under 500")
        check(chat.get("mode") != "error" and chat.get("text"), "agent chat failed")
        report["agent_mode"] = chat.get("mode")

        async with mcp_session(client, origin, token) as session:
            tools = {tool.name for tool in (await session.list_tools()).tools}
            check(MANDATORY <= tools, f"missing MCP tools: {sorted(MANDATORY - tools)}")
            result = await session.call_tool("search_restaurants", {"query": "dosa", "limit": 5})
            check(not result.isError and result.structuredContent.get("ok"), "MCP search failed")
            report["mcp_tools"] = sorted(tools)
    return report


async def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("origin", help="Railway origin, such as https://your-service.up.railway.app")
    args = parser.parse_args()
    try:
        report = await verify(args.origin)
    except Exception as exc:
        print(json.dumps({"ok": False, "error": str(exc)}, indent=2))
        return 1
    print(json.dumps({"ok": True, **report}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(asyncio.run(main()))
