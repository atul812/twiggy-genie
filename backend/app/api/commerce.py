import asyncio,json
from fastapi import APIRouter,Depends,Request
from fastapi.responses import StreamingResponse
from .auth import user
from ..services.commerce import TOOLS,execute

router=APIRouter(prefix="/api")

def register(name,model,description):
    async def endpoint(body:model,uid=Depends(user)):
        return await execute(uid,name,body.model_dump())
    router.add_api_route("/"+name,endpoint,methods=["POST"],name=name,description=description)

for name,(model,description) in TOOLS.items():
    register(name,model,description)

@router.get("/restaurants/{restaurant_id}")
async def restaurant(restaurant_id:str,uid=Depends(user)):
    return await execute(uid,"get_menu",dict(restaurant_id=restaurant_id))

@router.get("/events")
async def events(request:Request,uid=Depends(user)):
    async def stream():
        last=None
        for _ in range(60):
            if await request.is_disconnected(): break
            data=(await execute(uid,"list_orders",{}))["orders"]
            state=[(o["order_id"],o["status"]) for o in data]
            if state!=last:
                yield "data: "+json.dumps(data)+"\n\n"
                last=state
            else:
                yield ": heartbeat\n\n"
            await asyncio.sleep(3)
    return StreamingResponse(stream(),media_type="text/event-stream",headers={"Cache-Control":"no-cache","X-Accel-Buffering":"no"})


@router.get("/favourites")
async def favourites(uid=Depends(user)):
    from .auth import profile
    from ..core.db import transaction
    from ..services.catalog import catalog, search
    from ..services.guardrails import effective
    from ..schemas.actions import Search
    async with transaction(False) as db:
        rules=await db.one("SELECT rules FROM carts WHERE uid=:u",u=uid)
        p=effective(await profile(db,uid),json.loads(rules["rules"]))
        restaurants,dishes=await catalog(db,p)
        choices={k:v for k,v in dishes.items() if k in set(p["favourites"])}
        return search(restaurants,choices,p,Search(limit=120).model_dump(),"search_dishes")
