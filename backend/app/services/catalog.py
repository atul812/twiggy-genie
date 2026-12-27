import json
from .guardrails import travel,validate_diet,validate_allergens,validate_delivery_eta,validate_budget,tighten,require
from ..schemas.profile import CITIES

async def catalog(db,p,*,city=None,restaurant_id=None,dish_ids=None):
    restaurants={r["id"]:json.loads(r["data"]) for r in await db.run("SELECT * FROM restaurants")}
    for restaurant in restaurants.values():
        restaurant.pop("description", None)  # Also protect previously imported catalogues.
    times={k:travel(r,p) for k,r in restaurants.items()}
    dishes={}
    # Parameterize all IDs. Only load relevant rows over the Neon connection.
    if dish_ids is not None:
        column,values="id",sorted(dish_ids)
    else:
        column="restaurant_id"
        values=[restaurant_id] if restaurant_id else [k for k,r in restaurants.items() if r["city"]==(city or p["city"])]
    if not values:
        return restaurants,dishes
    params={f"v{i}":v for i,v in enumerate(values)}
    keys=",".join(":"+k for k in params)
    for row in await db.run(f"SELECT data FROM dishes WHERE {column} IN ({keys})",**params):
        d=json.loads(row["data"])
        r=restaurants[d["restaurant_id"]]
        dishes[d["id"]]=dict(d,restaurant_name=r["name"],city=r["city"],cuisine=r["cuisine"],
                             is_open=r["is_open"],eta_minutes=d["prep_minutes"]+times[r["id"]])
    return restaurants,dishes

def search(restaurants,dishes,p,a,mode):
    p=tighten(p,a)
    city=(a.get("city") or p["city"]).strip().title()
    require(city in CITIES,"Unknown city")
    # A named menu is addressable by ID even outside the user's city.
    rid=a.get("restaurant_id")
    require(not rid or rid in restaurants,"Restaurant not found")
    query=a["query"].lower().strip()
    groups={}
    for d in dishes.values():
        r=restaurants[d["restaurant_id"]]
        if (rid and rid!=r["id"]) or (not rid and city!=r["city"]): continue
        if a["open_only"] and not r["is_open"]: continue
        if a["restaurant_name"].lower() not in r["name"].lower() or a["cuisine"].lower() not in r["cuisine"].lower(): continue
        if query not in " ".join([r["name"],r["cuisine"],d["name"],d["id"],r["id"]]).lower(): continue
        if a["dish_name"].lower() not in d["name"].lower(): continue
        if not validate_diet(d,p["diet"]) or not validate_allergens(d,p["allergens"]): continue
        if not validate_delivery_eta(d["eta_minutes"],p.get("max_eta_minutes")): continue
        if not all(validate_budget(d["price"],b) for b in (p["budget"],a["max_price"])): continue
        if a["spice_level"] and a["spice_level"]!=d["spice_level"]: continue
        if not (a.get("min_spice",0) or 0)<=d["spice_level"]<=(a.get("max_spice",5) if a.get("max_spice") is not None else 5): continue
        if (r if mode=="search_restaurants" else d)["rating"]<a["min_rating"]: continue
        groups.setdefault(r["id"],[]).append(d)
    key=a["sort"]
    def rank(d):
        return (-d[key] if key=="rating" else d[key],d["id"])
    rows=[dict(restaurants[k],eta_minutes=min(d["eta_minutes"] for d in v),
               price=min(d["price"] for d in v),matches=sorted(v,key=rank)[:3]) for k,v in groups.items()]
    items=sorted([d for v in groups.values() for d in v],key=rank)[:a["limit"]]
    result={"message":"Matching menu" if items else "No matches within your preferences"}
    if mode=="search_restaurants": result["restaurants"]=sorted(rows,key=rank)[:a["limit"]]
    else: result["dishes"]=items
    if rid: result["restaurants"]=[restaurants[rid]]
    return result

