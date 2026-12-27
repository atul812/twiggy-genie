import json,time
from .guardrails import require,validate_confirmation,validate_cart
from ..api.auth import random_id

STEPS=[(0,"PLACED"),(10,"ACCEPTED"),(25,"PREPARING"),(55,"OUT_FOR_DELIVERY"),(90,"DELIVERED")]

async def challenge(db,uid,cart,stage=1):
    key=random_id()
    await db.run("INSERT INTO confirmations(id,uid,snapshot,expires,stage) VALUES(:k,:u,:s,:t,:v)",
                 k=key,u=uid,s=json.dumps(cart),t=int(time.time())+300,v=stage)
    return dict(message="Confirm again for orders above ₹2,000" if stage==2 else "Review and confirm this order",
                cart=cart,confirmation_id=key,requires_second_confirmation=cart["total"]>2000)

async def place(db,uid,cart,key):
    row=await db.one("SELECT * FROM confirmations WHERE uid=:u AND id=:k",u=uid,k=key)
    validate_confirmation(row,cart)
    now=int(time.time())
    require(await db.one("UPDATE confirmations SET used=1 WHERE id=:k AND used=0 AND expires>:t RETURNING id",k=key,t=now),"Already used or expired")
    if cart["total"]>2000 and row["stage"]==1:
        return await challenge(db,uid,cart,2)
    oid="TG-"+random_id()[:12]
    await db.run("INSERT INTO orders(id,uid,created,summary) VALUES(:o,:u,:t,:s)",o=oid,u=uid,t=now,s=json.dumps(cart))
    for item in cart["items"]:
        await db.run("INSERT INTO order_items VALUES(:o,:d,:s)",o=oid,d=item["id"],s=json.dumps(item))
    await db.run("DELETE FROM cart_items WHERE uid=:u",u=uid)
    await db.run("UPDATE carts SET version=version+1,rules='{}' WHERE uid=:u",u=uid)
    result=await history(db,uid,oid)
    result["message"]="Order placed"
    return result

async def history(db,uid,oid=None,cancel=False):
    rows=await db.run("SELECT * FROM orders WHERE uid=:u "+("AND id=:o " if oid is not None else "")+"ORDER BY created DESC LIMIT 50",u=uid,o=oid)
    now=int(time.time())
    orders=[]
    for row in rows:
        start=row["created"]
        if cancel:
            require(not row["cancelled"] and now-start<25,"Cancellation is available before preparation starts")
            await db.run("UPDATE orders SET cancelled=:t WHERE id=:o AND uid=:u",t=now,o=oid,u=uid)
            row["cancelled"]=now
        events=[{"status":s,"at":start+t} for t,s in STEPS if start+t<=(row["cancelled"] or now)]
        if row["cancelled"]: events.append({"status":"CANCELLED","at":row["cancelled"]})
        if oid is not None:
            for e in events:
                await db.run("INSERT INTO status_history VALUES(:o,:s,:t) ON CONFLICT DO NOTHING",o=oid,s=e["status"],t=e["at"])
        orders.append(dict(json.loads(row["summary"]),order_id=row["id"],created=start,status=events[-1]["status"],history=events))
    if oid is None: return dict(message="Recent orders",orders=orders)
    require(orders,"Order not found")
    return dict(message=orders[0]["status"],order_id=oid,status=orders[0]["status"],order=orders[0])

