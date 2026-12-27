import math,time,json
from ..schemas.profile import normalize

def require(condition,message):
    if not condition:
        raise ValueError(message)

def validate_diet(d,diet):
    return (diet=="nonveg" or (diet=="eggetarian" and d["veg_type"] in ("egg","veg"))
            or (diet=="veg" and d["veg_type"]=="veg")
            or (diet=="jain" and d["veg_type"]=="veg" and d["jain_friendly"]))

def validate_allergens(d,allergens):
    return set(d["allergens"]).isdisjoint(normalize(allergens))

def validate_budget(total,budget):
    return budget is None or total<=budget

def validate_availability(r,p):
    return r["is_open"] and r["city"]==p["city"]

def travel(r,p):
    a,b,c,d=map(math.radians,[r["lat"],r["lng"],p["lat"],p["lng"]])
    h=math.sin((c-a)/2)**2+math.cos(a)*math.cos(c)*math.sin((d-b)/2)**2
    return math.ceil(2*6371*math.asin(min(1,math.sqrt(h)))*60/25)

def validate_delivery_eta(minutes,maximum):
    return maximum is None or minutes<=maximum

def tighten(current,extra):
    result=current.copy()
    for key in ("budget","max_eta_minutes"):
        if extra.get(key) is not None:
            result[key]=min(current.get(key) or extra[key],extra[key])
    result["allergens"]=normalize(current.get("allergens",[])+extra.get("exclude_allergens",[]))
    diets=[current.get("diet","nonveg"),extra.get("diet") or "nonveg"]
    if extra.get("veg_only"): diets.append("veg")
    if extra.get("jain_friendly"): diets.append("jain")
    result["diet"]=min(diets,key=["jain","veg","eggetarian","nonveg"].index)
    return result

def effective(p,rules):
    return tighten(p,{**rules,"exclude_allergens":rules.get("allergens",[])})

def validate_cart(items,p):
    require(items,"Cart is empty")
    require(len({d["restaurant_id"] for d in items})==1,"Choose one restaurant")
    require(validate_budget(sum(d["quantity"]*d["price"] for d in items),p["budget"]),"Over budget. Change your limit in Preferences first.")
    for d in items:
        require(1<=d["quantity"]<=99 and d["price"]>0,"Invalid quantity or price")
        require(validate_availability(d,p),"Restaurant closed or outside your delivery city")
        require(validate_allergens(d,p["allergens"]),"Allergen conflict")
        require(validate_diet(d,p["diet"]),"Diet conflict")
        require(validate_delivery_eta(d["eta_minutes"],p.get("max_eta_minutes")),"Exceeds delivery time")

def validate_confirmation(row,summary):
    require(row and not row["used"] and row["expires"]>int(time.time()),"Invalid, used or expired confirmation")
    require(json.loads(row["snapshot"])==summary,"Order changed. Review again.")

