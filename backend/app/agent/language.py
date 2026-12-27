import re
from ..schemas.profile import normalize

YES=r"(?:yes(?: please)?|confirm(?: order)?|place (?:the )?order|go ahead|haan|han|haan kar do|ok confirm)[.! ]*"
NO=r"(?:no(?: thanks)?|stop|nah[iy]?|reject|don't order|cancel checkout)[.! ]*"

def limits(text):
    data={}
    if re.search(r"\bjain\b",text): data["diet"]="jain"
    elif re.search(r"\beggetarian\b",text): data["diet"]="eggetarian"
    elif re.search(r"\bveg(?:etarian)?\b",re.sub(r"non[- ]veg","",text)): data["diet"]="veg"
    match=re.search(r"(?:under|below|cheaper than|budget(?: of| is)?|up to|within|max(?:imum)?|less than|₹)\s*₹?\s*(\d+)\b(?!\s*(?:min|minute))|(\d+)\s*ke andar",text)
    if match: data["budget"]=int(match[1] or match[2])
    match=re.search(r"(\d+)\s*min",text)
    if match: data["max_eta_minutes"]=int(match[1])
    allergies=[]
    for m in re.finditer(r"\b(tree[ _-]?nuts?|peanuts?|groundnuts?|milk|dairy|soy[a]?|gluten|eggs?|shellfish|nuts?|wheat|cashews?|almonds?|prawns?|crab)\b",text):
        if re.search(r"(?:allerg\w*|avoid|without|exclude|no|free of|mat|nahi|bina)\b.{0,36}$",text[:m.start()]) or re.match(r"[- ]?(?:free|allergy|nahi)",text[m.end():]):
            allergies.append(m[0].replace("treenut","tree_nut"))
    if allergies: data["exclude_allergens"]=normalize(allergies)
    return data

def action(t):
    if re.search(r"\b(?:do not|don't|never|dont|no need to)\s+(?:order|add|buy|place|remove|clear|cancel)",t):
        return "browse"
    if re.search(r"\b(?:show|find|suggest|browse|list|recommend|dikhao|options|looking|search)\b",t) and not re.match(r"(?:please )?(order|add|get me)\b",t):
        return "browse"
    if re.search(r"\b(?:remove|swap|replace|clear|make it|change quantity|delete|reduce|hata)\b",t): return "edit"
    if re.search(r"\b(?:order|add|buy|get me|send me|i want|mangwa|mangao|lao|bhejo|for two)\b",t): return "order"
    return "browse"

def filters(t):
    args={"limit":5}
    for name in ("chicken biryani","paneer biryani","prawn curry","egg fried rice","paneer","biryani","chicken","dosa","salad","noodles","rice","idli","thali","brownie","paratha","vada","chole","pav bhaji","dessert","chinese","south indian","north indian","healthy"):
        if name in t.replace("biryanis","biryani"):
            args["query"]=name
            break
    if "light" in t and "query" not in args: args["query"]="healthy"
    if re.search(r"\b(?:spicy|teekha|teekhi|tikha)\b",t): args["min_spice"]=4
    if "less spicy" in t or "mild" in t: args.update(min_spice=1,max_spice=2)
    if "cheap" in t: args["sort"]="price"
    if "fast" in t or "quick" in t: args["sort"]="eta_minutes"
    restaurant=re.search(r"\bfrom (.+?)(?:,|$)",t)
    if restaurant: args["restaurant_name"]=restaurant[1]
    return args

