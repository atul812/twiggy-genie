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
    if re.search(r"\b(?:spicy|teekha|teekhi|tikha)\b",text): data["min_spice"]=4
    if "less spicy" in text or "mild" in text: data.update(min_spice=1,max_spice=2)
    allergies=[]
    for m in re.finditer(r"\b(tree[ _-]?nuts?|peanuts?|groundnuts?|milk|dairy|soy[a]?|gluten|eggs?|shellfish|nuts?|wheat|cashews?|almonds?|prawns?|crab)\b",text):
        if re.search(r"(?:allerg\w*|avoid|without|exclude|no|free of|mat|nahi|bina)\b.{0,36}$",text[:m.start()]) or re.match(r"[- ]?(?:free|allergy|nahi)",text[m.end():]):
            allergies.append(m[0].replace("treenut","tree_nut"))
    if allergies: data["exclude_allergens"]=normalize(allergies)
    return data

def action(t):
    t=t.lower()
    if re.search(r"\b(?:make it|remove that|delete that|drop that|isko\s+(?:do|2|ek|1)\s+kar\s+do)\b", t):
        return "edit"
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
    if "cheap" in t or "sasta" in t or "cheaper" in t: args["sort"]="price"
    if "fast" in t or "quick" in t: args["sort"]="eta_minutes"
    restaurant=re.search(r"\b(?:from|at)\s+(.+?)(?:,|$)",t)
    if restaurant: args["restaurant_name"]=restaurant[1]
    change=re.search(r"\b(?:change|switch)\s+(?:the\s+)?(?:restaurant\s+)?to\s+(.+)$",t)
    if change: args["restaurant_name"]=change[1].strip()
    return args



QUANTITY_WORDS = {word: n for n, word in enumerate(
    "one two three four five six seven eight nine ten eleven twelve".split(), 1
)}
QUANTITY_WORDS.update({"ek": 1, "do": 2, "teen": 3})
COUNTED_ORDER = re.compile(r"\b(?:order|add|get me)\s+(\d+|" + "|".join(QUANTITY_WORDS) + r")\b")


def order_quantity(text):
    match = COUNTED_ORDER.search(text)
    if not match:
        return None
    value = match[1]
    return int(value) if value.isdecimal() else QUANTITY_WORDS[value]


def quantity_value(text):
    match = re.search(r"\b(\d+|" + "|".join(QUANTITY_WORDS) + r")\b", text)
    if not match: return None
    value = match[1]
    return int(value) if value.isdecimal() else QUANTITY_WORDS[value]
