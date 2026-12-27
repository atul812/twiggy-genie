"""Run with .venv/bin/python scripts/verify_mcp.py [http://localhost:8000/mcp].

Creates an isolated evaluator account, places one simulated order and cancels it.
Use --embedded for a disposable SQLite/Uvicorn server without a listening port.
"""
import argparse
import asyncio
import os
from pathlib import Path
import sys
import tempfile
from contextlib import asynccontextmanager
from urllib.parse import urlsplit

import httpx
from jsonschema import Draft202012Validator
from mcp import ClientSession
from mcp.client.streamable_http import streamable_http_client

PROFILE = dict(diet="veg", allergens=["peanut"], city="Bengaluru", budget=500)
MANDATORY = {"search_restaurants", "get_menu", "add_to_cart", "view_cart",
             "preview_order", "place_order", "track_order", "cancel_order"}


def check(condition, message):
    if not condition:
        raise RuntimeError(message)


async def provision(client, base, profile):
    response = await client.post(base + "/api/eval/token", json=profile)
    response.raise_for_status()
    body = response.json()
    check(isinstance(body.get("token"), str) and body["token"], "Missing token")
    return body["token"]


@asynccontextmanager
async def session(base, token, transport=None):
    async with httpx.AsyncClient(transport=transport, timeout=30,
                                 headers={"Authorization": "Bearer " + token}) as http:
        async with streamable_http_client(base + "/mcp", http_client=http) as (read, write, _):
            async with ClientSession(read, write) as sdk:
                init = await sdk.initialize()
                check(init.protocolVersion and init.capabilities.tools is not None, "No tools negotiated")
                yield sdk


async def discover(sdk):
    tools = {t.name: t for t in (await sdk.list_tools()).tools}
    check(MANDATORY <= tools.keys(), f"Missing tools: {MANDATORY - tools.keys()}")
    for name in MANDATORY:
        for schema in (tools[name].inputSchema, tools[name].outputSchema):
            check(schema and schema.get("type") == "object", f"Missing schema for {name}")
            Draft202012Validator.check_schema(schema)
    return tools


async def verify(base, transport=None):
    async with httpx.AsyncClient(transport=transport, timeout=30) as client:
        bad = await client.post(base + "/mcp", headers={"Authorization": "Bearer invalid"})
        check(bad.status_code == 401, "Invalid bearer accepted")
        token = await provision(client, base, PROFILE)
    async with session(base, token, transport) as sdk:
        tools = await discover(sdk)
        print(f"Initialized, discovered {len(tools)} tools, checked both schemas for all eight")

        async def call(name, **args):
            Draft202012Validator(tools[name].inputSchema).validate(args)
            response = await sdk.call_tool(name, args)
            data = response.structuredContent
            check(not response.isError and data and data.get("ok"), f"{name} failed")
            Draft202012Validator(tools[name].outputSchema).validate(data)
            print(name, "OK")
            return data

        rows = (await call("search_restaurants"))["restaurants"]
        restaurant = next(r for r in rows if r["is_open"])
        dishes = (await call("get_menu", restaurant_id=restaurant["id"]))["dishes"]
        check(dishes and all(d["veg_type"] == "veg" and "peanut" not in d["allergens"]
                             and d["price"] <= 500 for d in dishes), "Unsafe menu")
        dish = dishes[0]
        await call("add_to_cart", dish_id=dish["id"], quantity=1)
        cart = (await call("view_cart"))["cart"]
        check(cart["total"] == dish["price"] and cart["items"][0]["id"] == dish["id"], "Wrong cart")
        missing = await sdk.call_tool("place_order", {})
        check(missing.isError, "Missing confirmation accepted")
        preview = await call("preview_order")
        check(preview["cart"] == cart, "Preview differs from cart")
        oid = (await call("place_order", confirmation_id=preview["confirmation_id"]))["order_id"]
        check((await call("track_order", order_id=oid))["order_id"] == oid, "Wrong order")
        check((await call("cancel_order", order_id=oid))["status"] == "CANCELLED", "Cancel failed")
        check((await call("track_order", order_id=oid))["status"] == "CANCELLED", "Cancel not persisted")


@asynccontextmanager
async def embedded():
    """Run Uvicorn's HTTP/1.1 protocol on connected sockets, without binding TCP."""
    import socket
    import anyio
    import httpcore
    import uvicorn
    from httpcore._backends.anyio import AnyIOStream
    from uvicorn.protocols.http.h11_impl import H11Protocol
    from uvicorn.server import ServerState
    from backend.app.main import app

    config = uvicorn.Config(app, access_log=False, log_config=None, ws="none", http="h11")
    config.load()
    state = ServerState()

    class LocalBackend(httpcore.AsyncNetworkBackend):
        async def connect_tcp(self, host, port, **kwargs):
            if host != "127.0.0.1":
                raise ValueError("Embedded transport is local only")
            client, server = socket.socketpair()
            await asyncio.get_running_loop().create_connection(
                lambda: H11Protocol(config, state, {}), sock=server)
            return AnyIOStream(await anyio.abc.SocketStream.from_socket(client))

    class LocalHTTP(httpx.AsyncHTTPTransport):
        def __init__(self):
            self._pool = httpcore.AsyncConnectionPool(network_backend=LocalBackend())

    async with app.router.lifespan_context(app):
        async with LocalHTTP() as transport, LocalHTTP() as agent_transport:
            app.state.mcp_transport = agent_transport
            try:
                yield transport
            finally:
                del app.state.mcp_transport
    if state.tasks:
        await asyncio.gather(*state.tasks)


async def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("url", nargs="?")
    parser.add_argument("--embedded", action="store_true")
    args = parser.parse_args()
    if args.embedded:
        if args.url:
            parser.error("Use either a URL or --embedded")
        sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
        with tempfile.TemporaryDirectory() as folder:
            os.environ.update(DATABASE_URL="sqlite:///" + folder + "/verify.db",
                              GEMINI_API_KEY="", MCP_SERVER_URL="", ENVIRONMENT="test")
            from backend.seed import seed
            await seed()
            async with embedded() as transport:
                await verify("http://127.0.0.1:8000", transport)
    else:
        url = (args.url or "http://127.0.0.1:8000").rstrip("/")
        parsed = urlsplit(url)
        if parsed.scheme not in ("http", "https") or not parsed.hostname or parsed.query or parsed.fragment:
            parser.error("Supply an HTTP(S) origin or /mcp URL")
        await verify(url.removesuffix("/mcp"))


if __name__ == "__main__":
    asyncio.run(main())
