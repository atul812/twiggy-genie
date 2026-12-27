import httpx,os,pytest
from backend.app.main import app
from backend.app.mcp_server.client import connect

async def exercise(client,url=None):
    token=(await client.post("/api/eval/token",json={"diet":"veg","allergens":["peanut"],"budget":500,"city":"Bengaluru"})).json()["token"]
    async with connect(token,None if url else httpx.ASGITransport(app=app),url) as s:
        names={t.name for t in (await s.list_tools()).tools}
        async def call(name,**kwargs):
            assert name in names
            r=await s.call_tool(name,kwargs)
            assert not r.isError,r.content
            assert r.structuredContent["ok"],r.structuredContent
            return r.structuredContent
        assert (await call("search_restaurants",query="dosa"))["restaurants"]
        assert (await call("get_menu",restaurant_id="R001"))["dishes"]
        await call("add_to_cart",dish_id="D0001",quantity=1)
        assert (await call("view_cart"))["cart"]["total"]==343
        key=(await call("preview_order"))["confirmation_id"]
        oid=(await call("place_order",confirmation_id=key))["order_id"]
        await call("track_order",order_id=oid)
        assert (await call("cancel_order",order_id=oid))["status"]=="CANCELLED"

async def test_http(client):
    assert (await client.post("/mcp")).status_code==401
    async with app.router.lifespan_context(app):
        await exercise(client)

@pytest.mark.skipif(not os.getenv("LIVE_URL"),reason="Set LIVE_URL for network test")
async def test_network():
    async with httpx.AsyncClient(base_url=os.environ["LIVE_URL"]) as c:
        await exercise(c,os.environ["LIVE_URL"]+"/mcp")

