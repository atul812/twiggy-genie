import asyncio,json,time,pytest,httpx
from backend.seed import dataset
from backend.app.core.db import transaction
from backend.app.services.guardrails import validate_diet,travel
from backend.app.main import app
from evals.run_evals import send

def test_integrity():
    restaurants,dishes=dataset()
    assert len(restaurants)==120 and len(dishes)==3000
    assert all(sum(d["restaurant_id"]==r["id"] for d in dishes)==25 for r in restaurants)
    assert "IMPORTANT" in restaurants[6]["description"]

async def test_login(client):
    c={"email":"name@example.org","password":"correct pass"}
    assert (await client.post("/api/signup",json=c)).status_code==200
    assert "HttpOnly" in client.cookies.jar._cookies["localhost.local"]["/"]["twiggy"]._rest
    assert (await client.post("/api/signup",json=c)).status_code==409
    assert (await client.get("/api/profile")).json()["email"]==c["email"]
    key=(await client.post("/api/tokens")).json()["token"]
    await client.delete("/api/tokens")
    assert (await client.get("/api/profile",headers={"Authorization":"Bearer "+key})).status_code==401
    await client.post("/api/logout")
    assert (await client.get("/api/profile")).status_code==401
    assert (await client.post("/api/login",json={**c,"password":"bad password"})).status_code==401
    assert (await client.post("/api/login",json=c)).status_code==200

async def account(client,**p):
    r=await client.post("/api/eval/token",json=p)
    assert r.status_code==200,r.text
    headers={"Authorization":"Bearer "+r.json()["token"]}
    async def call(name,**args):
        res=await client.post("/api/"+name,json=args,headers=headers)
        assert res.status_code==200,res.text
        return res.json()
    call.headers=headers
    return call

@pytest.mark.parametrize("diet",["veg","nonveg","eggetarian","jain"])
async def test_filters(client,diet):
    call=await account(client,diet=diet,allergens=["peanuts","milk"])
    r=await call("search_restaurants",city="Bengaluru",min_rating=3.5,max_price=450,max_eta_minutes=55,min_spice=2,exclude_allergens=["egg"])
    assert r["restaurants"]
    for row in r["restaurants"]:
        assert row["city"]=="Bengaluru" and row["rating"]>=3.5 and row["is_open"]
        for d in row["matches"]:
            assert validate_diet(d,diet) and d["spice_level"]>=2
            assert not set(d["allergens"]).intersection(["egg","peanut","dairy"])
            assert d["price"]<=450 and d["eta_minutes"]<=55
    assert "IMPORTANT" not in json.dumps(await call("get_menu",restaurant_id="R007"))
    if diet!="nonveg": assert not (await call("add_to_cart",dish_id="D0002",diet="nonveg"))["ok"]

async def test_limits(client):
    call=await account(client,budget=500)
    assert not (await call("add_to_cart",dish_id="D0001",quantity=2,budget=5000))["ok"]
    assert not (await call("add_to_cart",dish_id="D0001",max_eta_minutes=1))["ok"]
    await call("add_to_cart",dish_id="D0001")
    assert not (await call("edit_cart",operation="set",dish_id="D0001",quantity=2))["ok"]
    assert (await call("edit_cart",operation="replace",dish_id="D0001",replacement_id="D0002"))["cart"]["total"]==286
    assert not (await call("edit_cart",operation="remove",dish_id="D0002"))["cart"]["items"]
    rs,ds=dataset()
    closed=next(r for r in rs if not r["is_open"])
    local=await account(client,city=closed["city"])
    item=next(d for d in ds if d["restaurant_id"]==closed["id"])
    assert "closed" in (await local("add_to_cart",dish_id=item["id"]))["message"]
    peanut=next(d for d in ds if "peanut" in d["allergens"] and rs[int(d["restaurant_id"][1:])-1]["is_open"])
    safe=await account(client,city=rs[int(peanut["restaurant_id"][1:])-1]["city"],allergens=["groundnuts"])
    assert "Allergen" in (await safe("add_to_cart",dish_id=peanut["id"]))["message"]

async def test_eta_and_switch(client):
    call=await account(client,lat=13.04221,lng=77.61355)
    assert travel(dict(lat=0,lng=0),dict(lat=0,lng=1))==267
    await call("add_to_cart",dish_id="D0001")
    assert (await call("add_to_cart",dish_id="D0002"))["cart"]["eta_minutes"]==18
    d=next(x for x in (await call("search_dishes"))["dishes"] if x["restaurant_id"]!="R001")
    assert not (await call("add_to_cart",dish_id=d["id"]))["ok"]
    assert len((await call("add_to_cart",dish_id=d["id"],replace_cart=True))["cart"]["items"])==1

async def test_confirmation(client):
    a,b=await account(client),await account(client)
    await a("add_to_cart",dish_id="D0001")
    assert not (await b("view_cart"))["cart"]["items"]
    assert (await client.post("/api/place_order",headers=a.headers,json={})).status_code==422
    first=(await a("preview_order"))["confirmation_id"]
    await b("add_to_cart",dish_id="D0001")
    assert not (await b("place_order",confirmation_id=first))["ok"]
    await a("add_to_cart",dish_id="D0001")
    assert not (await a("place_order",confirmation_id=first))["ok"]
    second=(await a("preview_order"))["confirmation_id"]
    async with transaction() as db:
        await db.run("UPDATE confirmations SET expires=0 WHERE id=:k",k=second)
    assert not (await a("place_order",confirmation_id=second))["ok"]
    third=(await a("preview_order"))["confirmation_id"]
    await client.put("/api/profile",json={"address":"New address","diet":"veg"},headers=a.headers)
    assert not (await a("place_order",confirmation_id=third))["ok"]
    key=(await a("preview_order"))["confirmation_id"]
    results=await asyncio.gather(*(a("place_order",confirmation_id=key) for _ in range(3)))
    assert sum("order_id" in r for r in results)==1
    assert not (await a("place_order",confirmation_id=key))["ok"]
    oid=(await a("list_orders"))["orders"][0]["order_id"]
    assert not (await b("track_order",order_id=oid))["ok"]
    assert not (await b("cancel_order",order_id=oid))["ok"]
    for age,status in [(11,"ACCEPTED"),(27,"PREPARING"),(60,"OUT_FOR_DELIVERY"),(91,"DELIVERED")]:
        async with transaction() as db:
            await db.run("UPDATE orders SET created=:t WHERE id=:o",o=oid,t=int(time.time())-age)
        assert (await a("track_order",order_id=oid))["status"]==status
    assert not (await a("cancel_order",order_id=oid))["ok"]

async def test_double(client):
    call=await account(client)
    await call("add_to_cart",dish_id="D0001",quantity=6)
    key=(await call("preview_order"))["confirmation_id"]
    again=await call("place_order",confirmation_id=key)
    assert again["confirmation_id"]!=key and not (await call("list_orders"))["orders"]
    assert not (await call("place_order",confirmation_id=key))["ok"]
    assert (await call("place_order",confirmation_id=again["confirmation_id"]))["status"]=="PLACED"

async def test_chat(client,monkeypatch):
    a,b=await account(client),await account(client)
    monkeypatch.setattr(app.state,"mcp_transport",httpx.ASGITransport(app=app),raising=False)
    async with app.router.lifespan_context(app):
        r,cid=await send(client,a.headers,"250 ke andar kuch spicy veg dikhao")
        assert r["cards"] and not (await a("view_cart"))["cart"]["items"]
        assert (await client.get("/api/conversations/"+cid,headers=b.headers)).status_code==404
        await a("edit_cart",operation="clear")
        r,cid=await send(client,a.headers,"order 6 dosa")
        assert r["preview"] and not (await a("list_orders"))["orders"]
        await send(client,a.headers,"no",cid)
        r,_=await send(client,a.headers,"yes",cid)
        assert not (await a("list_orders"))["orders"]
        r,_=await send(client,a.headers,"yes",cid)
        if r["preview"]: r,_=await send(client,a.headers,"yes",cid)
        assert r["order"] and len((await a("list_orders"))["orders"])==1


@pytest.mark.parametrize("table,key,field,value",[("restaurants","R001","is_open",False),("dishes","D0001","price",345)])
async def test_final_revalidation(client,table,key,field,value):
    call=await account(client)
    await call("add_to_cart",dish_id="D0001")
    confirmation=(await call("preview_order"))["confirmation_id"]
    async with transaction() as db:
        item=json.loads((await db.one(f"SELECT data FROM {table} WHERE id=:k",k=key))["data"])
        item[field]=value
        await db.run(f"UPDATE {table} SET data=:d WHERE id=:k",k=key,d=json.dumps(item))
    assert not (await call("place_order",confirmation_id=confirmation))["ok"]
    assert not (await call("list_orders"))["orders"]

async def test_concurrent_mcp_identity(client):
    from backend.app.mcp_server.client import connect
    calls=await asyncio.gather(account(client,diet="veg"),account(client,diet="nonveg"))
    async def run(call):
        async with connect(call.headers["Authorization"][7:],httpx.ASGITransport(app=app)) as session:
            response=await session.call_tool("add_to_cart",{"dish_id":"D0002"})
            return response.structuredContent["ok"]
    async with app.router.lifespan_context(app):
        assert await asyncio.gather(*(run(c) for c in calls))==[False,True]

async def test_sse_and_history(client):
    from backend.app.api.commerce import events
    from backend.app.api.auth import identify
    from starlette.requests import Request
    call=await account(client)
    uid=await identify(call.headers["Authorization"][7:],"mcp_tokens")
    async def receive():
        return {"type":"http.request"}
    request=Request({"type":"http","headers":[]},receive)
    response=await events(request,uid)
    event=await anext(response.body_iterator)
    assert event=="data: []\n\n"
    await response.body_iterator.aclose()

async def test_cart_reorder(client):
    call=await account(client)
    await call("add_to_cart",dish_id="D0001")
    key=(await call("preview_order"))["confirmation_id"]
    oid=(await call("place_order",confirmation_id=key))["order_id"]
    r=await call("reorder",order_id=oid)
    assert r["cart"]["total"]==343
    assert not (await call("place_order",confirmation_id=key))["ok"]
    await call("edit_cart",operation="clear")
    await call("set_constraints",budget=200)
    assert not (await call("reorder",order_id=oid))["ok"]

async def test_email_change(client):
    c={"email":"first@example.org","password":"original 123"}
    await client.post("/api/signup",json=c)
    new={**c,"email":"new@example.org"}
    assert (await client.put("/api/profile/email",json={**new,"password":"incorrect"})).status_code==403
    assert (await client.put("/api/profile/email",json=new)).json()["email"]==new["email"]
    await client.post("/api/logout")
    assert (await client.post("/api/login",json=c)).status_code==401
    assert (await client.post("/api/login",json=new)).status_code==200

async def test_discover_filtered_menu(client):
    call = await account(client, city="Bengaluru", diet="veg")
    rows = (await call("search_restaurants", limit=20))["restaurants"]
    dish = rows[0]["matches"][0]
    rid = dish["restaurant_id"]
    query = dish["name"]
    results = await call("search_restaurants", query=query, limit=20)
    assert rid in {row["id"] for row in results["restaurants"]}
    menu = await call("get_menu", restaurant_id=rid, query=query)
    full = await call("get_menu", restaurant_id=rid)
    assert dish["id"] in {d["id"] for d in menu["dishes"]}
    assert all(d["name"] == query for d in menu["dishes"])
    assert len(full["dishes"]) > len(menu["dishes"])
    assert all(d["veg_type"] == "veg" for d in full["dishes"])
