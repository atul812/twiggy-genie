import asyncio,json,time,logging
from fastapi import APIRouter,Depends,HTTPException,Request
from fastapi.responses import StreamingResponse
from pydantic import BaseModel,Field
from .auth import profile,issue,user,random_id,digest
from ..core.db import transaction
from ..agent.runner import Agent
from ..mcp_server.client import connect

router=APIRouter(prefix="/api")

class Turn(BaseModel):
    text:str=Field(min_length=1,max_length=1600)
    conversation_id:str|None=None

async def messages(db,cid,limit=200):
    rows=await db.run("SELECT data FROM messages WHERE cid=:c ORDER BY at_time DESC LIMIT :n",c=cid,n=limit)
    return [json.loads(r["data"]) for r in reversed(rows)]

@router.get("/conversations")
async def conversations(uid=Depends(user)):
    async with transaction(False) as db:
        return await db.run("SELECT id,title FROM conversations WHERE uid=:u ORDER BY updated DESC LIMIT 50",u=uid)

async def owned(db,cid,uid):
    row=await db.one("SELECT * FROM conversations WHERE uid=:u AND id=:c",u=uid,c=cid)
    if not row: raise HTTPException(404,"Conversation not found")
    return row

@router.get("/conversations/{cid}")
async def read(cid:str,uid=Depends(user)):
    async with transaction(False) as db:
        await owned(db,cid,uid)
        return await messages(db,cid)

async def record(db,cid,data):
    mid=random_id()
    await db.run("INSERT INTO messages VALUES(:m,:c,:t,:d)",m=mid,c=cid,t=time.time_ns(),d=json.dumps(data))
    for trace in data.get("trace",[]):
        await db.run("INSERT INTO tool_executions VALUES(:k,:m,:d)",k=random_id(),m=mid,d=json.dumps(trace))

@router.post("/chat")
async def chat(turn:Turn,request:Request,uid=Depends(user)):
    cid=turn.conversation_id or random_id()
    async with transaction() as db:
        await db.lock(uid)
        if not turn.conversation_id:
            await db.run("INSERT INTO conversations VALUES(:c,:u,:s,:t,NULL)",c=cid,u=uid,s=turn.text[:60],t=time.time_ns())
        row=await owned(db,cid,uid)
        history=await messages(db,cid,8)
        await db.run("UPDATE conversations SET pending=NULL,updated=:t WHERE id=:c",c=cid,t=time.time_ns())
        await record(db,cid,{"role":"user","text":turn.text})
        token=await issue(db,uid,ttl=120)
        p=await profile(db,uid)
    queue=asyncio.Queue()
    async def process():
        result=dict(role="assistant",text="Connection interrupted. Check your cart and orders before retrying.",mode="error")
        pending=None
        streamed=False
        try:
            async with asyncio.timeout(65):
                async with connect(token,getattr(request.app.state,"mcp_transport",None)) as session:
                    agent=Agent(session,turn.text,queue.put)
                    answer=await agent.run(p,history,row["pending"])
                    pending=agent.pending
                    streamed=agent.streamed
                    result.update(text=answer,cards=agent.cards,trace=agent.trace,preview=agent.preview,
                                  order=agent.order,usage=agent.usage,mode=agent.mode)
        except Exception as exc:
            logging.exception("Chat failed (%s)",type(exc).__name__)
        finally:
            try:
                async with transaction() as db:
                    await db.run("DELETE FROM mcp_tokens WHERE digest=:h",h=digest(token))
                    await record(db,cid,result)
                    await db.run("UPDATE conversations SET pending=:k WHERE id=:c",k=pending,c=cid)
                if not streamed:
                    for word in result["text"].split(" "):
                        await queue.put({"delta":word+" "})
                await queue.put({"done":result,"conversation_id":cid})
            finally:
                await queue.put(None)
    async def stream():
        job=asyncio.create_task(process())
        try:
            while (event:=await queue.get()) is not None:
                yield "data: "+json.dumps(event)+"\n\n"

        finally:
            if not job.done(): job.cancel()
            await asyncio.gather(job,return_exceptions=True)
    return StreamingResponse(stream(),media_type="text/event-stream",headers={"Cache-Control":"no-cache","X-Accel-Buffering":"no"})

