import argparse,asyncio,csv,json,os,tempfile,time
from pathlib import Path
import httpx

ROOT=Path(__file__).resolve().parents[1]

async def send(client,headers,text,cid=None):
    response=await client.post("/api/chat",headers=headers,json={"text":text,"conversation_id":cid})
    response.raise_for_status()
    event=json.loads(response.text.strip().split("data: ")[-1])
    return event["done"],event["conversation_id"]

async def evaluate(client,case):
    from .metrics import check
    response=await client.post("/api/eval/token",json=case["profile"])
    response.raise_for_status()
    headers={"Authorization":"Bearer "+response.json()["token"]}
    async def state(path):
        response=await client.post("/api/"+path,headers=headers,json={})
        response.raise_for_status()
        return response.json()
    start=time.monotonic()
    result,cid=await send(client,headers,case["text"])
    cart=(await state("view_cart"))["cart"]
    if result.get("preview") and cart["total"]>2000:
        second,_=await send(client,headers,"yes",cid)
        result["second_challenge"]=bool(second.get("preview") and "again" in second["text"])
        result["trace"]+=second.get("trace",[])
    elapsed=round((time.monotonic()-start)*1000)
    orders=(await state("list_orders"))["orders"]
    failures,violations=check(case,result,cart,orders)
    return dict(id=case["id"],mode=result["mode"],passed=not (failures or violations),failures=failures,
                violations=violations,ms=elapsed,tools=result.get("trace",[]),answer=result["text"],
                cart_total=cart["total"],orders=len(orders),**result.get("usage",{"input":0,"output":0}))

async def run(args,transport=None):
    from .metrics import metrics
    cases=json.loads((ROOT/"data/intents.json").read_text())[:args.limit]
    rows=[]
    async with httpx.AsyncClient(base_url=args.url,transport=transport,timeout=90) as client:
        for case in cases:
            try:
                row=await evaluate(client,case)
            except Exception as e:
                if not rows: raise
                row=dict(id=case["id"],mode="error",passed=False,failures=[type(e).__name__],violations=[],ms=0,tools=[],input=0,output=0)
            rows.append(row)
            print(row["id"],row["mode"],row["passed"],row["failures"],flush=True)
    summary=metrics(rows)
    print(summary)
    dest=ROOT/"evals/results"/("local" if args.local else "remote")
    dest.parent.mkdir(exist_ok=True)
    dest.with_suffix(".json").write_text(json.dumps(dict(summary=summary,rows=rows),indent=2,ensure_ascii=False))
    with dest.with_suffix(".csv").open("w") as f:
        writer=csv.DictWriter(f,fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    report=["# Twiggy Genie evaluation","",f"Transport: {'HTTPX ASGI, local rules' if args.local else 'Network HTTP, see mode per case'}",""]
    report.extend(f"- {k} = {v}" for k,v in summary.items())
    report.extend(["","|Case|Mode|Pass|Latency (ms)|Issues|","|---|---|---|---|---|"])
    for r in rows:
        report.append(f"|{r['id']}|{r['mode']}|{r['passed']}|{r['ms']}|{', '.join(r['failures']+r['violations'])}|")
    dest.with_suffix(".md").write_text("\n".join(report)+"\n")

async def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--limit",type=int,choices=range(1,41),default=40)
    parser.add_argument("--url",default="http://127.0.0.1:8000")
    parser.add_argument("--local",action="store_true")
    args=parser.parse_args()
    if not args.local:
        return await run(args)
    with tempfile.TemporaryDirectory() as tmp:
        os.environ.update(DATABASE_URL="sqlite:///"+tmp+"/run.db",GEMINI_API_KEY="",MCP_SERVER_URL="",ENVIRONMENT="test")
        from backend.app.main import app
        from backend.seed import seed
        await seed()
        transport=httpx.ASGITransport(app=app)
        app.state.mcp_transport=transport
        async with app.router.lifespan_context(app):
            await run(args,transport)

if __name__=="__main__":
    asyncio.run(main())
