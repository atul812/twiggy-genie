import asyncio, json
from .app.core.config import ROOT
from .app.core.db import transaction,sqlite
from .app.models.schema import DDL

def dataset():
    restaurants,dishes,intents = [json.loads((ROOT/"data"/(n+".json")).read_text()) for n in ("restaurants","dishes","intents")]
    ids = {r["id"] for r in restaurants}
    if (len(restaurants)!=120 or ids!={f"R{i:03}" for i in range(1,121)}
        or len(dishes)!=3000 or {d["id"] for d in dishes}!={f"D{i:04}" for i in range(1,3001)}
        or any(d["restaurant_id"] not in ids for d in dishes) or len(intents)!=40):
        raise ValueError("Invalid dataset")
    return restaurants,dishes

async def seed():
    restaurants,dishes = dataset()
    async with transaction() as db:
        if sqlite:
            for sql in DDL:
                await db.run(sql)
        for table,items in [("restaurants",restaurants),("dishes",dishes)]:
            cols = "id,data" if table=="restaurants" else "id,data,restaurant_id"
            sql = f"INSERT INTO {table} ({cols}) VALUES (:{cols.replace(',',',:')}) ON CONFLICT(id) DO UPDATE SET data=excluded.data"
            rows = [dict(id=i["id"],data=json.dumps({k:v for k,v in i.items() if k!="description"}),restaurant_id=i.get("restaurant_id")) for i in items]
            if sqlite:
                await db.conn.executemany(sql,rows)
            else:
                from sqlalchemy import text
                await db.conn.execute(text(sql),rows)
            if (await db.one(f"SELECT COUNT(*) AS n FROM {table}"))["n"]!=len(items):
                raise ValueError("Unexpected catalog size")

if __name__=="__main__":
    asyncio.run(seed())

