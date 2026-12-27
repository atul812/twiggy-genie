import json
from ..core.db import transaction
from ..api.auth import profile
from ..schemas import actions as types
from .guardrails import require,validate_cart,tighten,effective
from .catalog import catalog,search
from .orders import history,challenge,place

TOOLS={
 "search_restaurants":(types.Search,"Search the delivery city by restaurant, dish or cuisine. Returns safe matches. Price in INR, ETA in minutes."),
 "search_dishes":(types.Search,"Find matching dishes by name or cuisine. Spice 1 to 5. Use min_spice for spicy. Browse only."),
 "get_menu":(types.Menu,"Show a restaurant and compatible dishes by restaurant_id. Check is_open before adding."),
 "add_to_cart":(types.Add,"Add a dish by dish_id. Only set replace_cart after user approval. Include any additional restrictions."),
 "edit_cart":(types.Edit,"Set absolute quantity, remove a dish, replace it or clear cart and request limits. Ask before clearing or switching restaurant."),
 "set_constraints":(types.Limits,"Tighten the active cart diet, excluded allergens, total INR budget or maximum ETA. Use before searching for constrained requests."),
 "view_cart":(types.Empty,"Read current items, limits, safety status, total and ETA."),
 "preview_order":(types.Limits,"Validate and issue a five minute confirmation. Show summary and wait for explicit user approval."),
 "place_order":(types.Place,"Use confirmation_id only after explicit approval. If another confirmation_id returns, ask again before calling."),
 "list_orders":(types.Empty,"List recent orders, latest first."),
 "track_order":(types.OrderRef,"Get current status by order_id."),
 "cancel_order":(types.OrderRef,"Cancel a specific order before preparation, only on user request."),
 "reorder":(types.OrderRef,"Copy a past order into an empty cart at current prices. Requires new preview."),
}

async def execute(uid:str,name:str,args:dict):
    try:
        data=TOOLS[name][0].model_validate(args).model_dump()
        async with transaction(name not in ("search_restaurants","get_menu","search_dishes","view_cart","list_orders")) as db:
            return await dispatch(db,uid,name,data)
    except ValueError as e:
        return {"ok":False,"message":str(e)}

async def dispatch(db,uid,name,a):
    if name=="list_orders": return await history(db,uid)
    if name in ("track_order","cancel_order"):
        await db.lock(uid)
        return await history(db,uid,a["order_id"],name=="cancel_order")
    browse=name in ("search_restaurants","get_menu","search_dishes")
    if not browse and name!="view_cart": await db.lock(uid)
    profile_data=await profile(db,uid)
    row=await db.one("SELECT * FROM carts WHERE uid=:u",u=uid)
    rules=json.loads(row["rules"])
    p=effective(profile_data,rules)
    if browse:
        city=(a.get("city") or p["city"]).strip().title()
        restaurants,dishes=await catalog(db,p,city=city,restaurant_id=a.get("restaurant_id"))
        return search(restaurants,dishes,p,a,name)
    counts={r["dish"]:r["quantity"] for r in await db.run("SELECT * FROM cart_items WHERE uid=:u ORDER BY dish",u=uid)}
    original=counts.copy()
    if name in ("set_constraints","add_to_cart","preview_order") and any(a.get(k) is not None and a.get(k) != [] for k in ("diet","exclude_allergens","budget","max_eta_minutes","min_spice","max_spice")):
        rules=tighten(rules,a)
    if name=="reorder":
        require(not counts,"Clear your cart before reordering")
        past=(await history(db,uid,a["order_id"]))["order"]
        counts={d["id"]:d["quantity"] for d in past["items"]}
    target_ids=set(counts)
    for field in ("dish_id","replacement_id"):
        if a.get(field): target_ids.add(a[field])
    _,dishes=await catalog(db,p,dish_ids=target_ids)
    if name=="edit_cart":
        op=a["operation"]
        key=a["dish_id"]
        if op=="clear":
            counts={}
            rules={}
        else:
            require(key in counts,"Dish not in cart")
            previous=counts.pop(key)
            if op=="set" and a["quantity"]: counts[key]=a["quantity"]
            if op=="replace":
                a["dish_id"]=a["replacement_id"]
                a["quantity"]=previous
    if name=="add_to_cart" or a.get("operation")=="replace":
        key=a["dish_id"]
        require(key in dishes,"Unknown dish")
        if original and dishes[next(iter(original))]["restaurant_id"]!=dishes[key]["restaurant_id"]:
            require(a["replace_cart"],"Switch restaurants and replace your cart?")
            counts={}
        counts[key]=counts.get(key,0)+a["quantity"]
    changed=counts!=original or rules!=json.loads(row["rules"])
    p=effective(profile_data,rules)
    items=[dict(dishes[k],quantity=v) for k,v in sorted(counts.items())]
    error=None
    if items or name in ("preview_order","place_order"):
        try:
            validate_cart(items,p)
        except ValueError as e:
            if name not in ("view_cart","set_constraints") and not (name=="edit_cart" and all(v<=original.get(k,0) for k,v in counts.items())): raise
            error=str(e)
    if changed:
        await db.run("UPDATE carts SET version=version+1,rules=:r WHERE uid=:u",r=json.dumps(rules),u=uid)
        await db.run("DELETE FROM cart_items WHERE uid=:u",u=uid)
        for k,v in counts.items():
            await db.run("INSERT INTO cart_items VALUES(:u,:d,:v)",u=uid,d=k,v=v)
    cart=dict(items=items,total=sum(d["price"]*d["quantity"] for d in items),
              eta_minutes=max((d["eta_minutes"] for d in items),default=0),version=row["version"]+int(changed),
              **{k:p.get(k) for k in ("city","address","lat","lng","diet","allergens","budget","max_eta_minutes")},error=error)
    if name=="preview_order": return await challenge(db,uid,cart)
    if name=="place_order": return await place(db,uid,cart,a["confirmation_id"])
    return dict(message=error or "Cart checked",cart=cart)

