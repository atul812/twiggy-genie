import re,time,asyncio,logging
from .language import action,limits,filters,YES,NO
from .gemini import generate
from ..core.config import settings

class Agent:
    def __init__(self,session,text,emit):
        self.session=session
        self.text=text.strip().lower()
        self.intent=action(self.text)
        self.emit=emit
        self.trace=[]
        self.usage={"input":0,"output":0}
        self.pending=self.preview=self.order=None
        self.cards=[]
        self.mode="rules"
        self.changed=False
        self.streamed=False

    async def call(self,name,**args):
        if len(self.trace)>=14: raise ValueError("Tool limit reached")
        start=time.monotonic()
        await self.emit({"working":name})
        response=await asyncio.wait_for(self.session.call_tool(name,args),12)
        data=response.structuredContent or {"ok":False,"message":"Invalid tool arguments"}
        result={k:v for k,v in data.items() if v is not None and k!="confirmation_id"}
        if data.get("confirmation_id"):
            self.pending=data["confirmation_id"]
            self.preview=data["cart"]
        if result.get("order"): self.order=result["order"]
        if result["ok"] and name in ("add_to_cart","edit_cart","reorder"): self.changed=True
        if result.get("dishes"):
            self.cards=[d for d in result["dishes"] if d["is_open"]][:5]
        if name=="search_restaurants":
            self.cards=[r["matches"][0] for r in result.get("restaurants",[]) if r["is_open"]][:5]
        summary={"name":name,"ms":round(1000*(time.monotonic()-start)),"ok":result["ok"],
                 "result":result["message"][:140],"ids":[d["id"] for d in self.cards] if name.startswith("search") else []}
        self.trace.append(summary)
        await self.emit({"tool":summary})
        return result

    def preview_text(self):
        c=self.preview
        label="This is above ₹2,000. Confirm again" if self.trace[-1]["name"]=="place_order" else "Confirm"
        return f"{label} ₹{c['total']} to {c['address']}, {c['city']}? Reply yes or no."

    async def review(self):
        r=await self.call("preview_order")
        return self.preview_text() if self.pending else r["message"]

    async def run(self,profile,history,pending):
        tools=(await self.session.list_tools()).tools
        t=self.text
        cart=(await self.call("view_cart"))["cart"]
        items=cart["items"]
        if re.fullmatch(YES,t):
            if not pending: return await self.review() if items else "Which dish would you like to order?"
            r=await self.call("place_order",confirmation_id=pending)
            return self.preview_text() if self.pending else r["message"]
        if re.fullmatch(NO,t): return "No order placed. Your cart is unchanged."
        if not re.search(r"\b(never|don't|dont|do not)\b",t) and re.search(r"\b(cancel|track|where|status|usual|reorder)\b",t) and ("order" in t or "usual" in t or "track" in t):
            orders=(await self.call("list_orders"))["orders"]
            if not orders: return "You have no previous orders."
            oid=next((o["order_id"] for o in orders if o["order_id"].lower() in t),None)
            if "tg-" in t and not oid: return "I couldn't find that order."
            key=oid or orders[0]["order_id"]
            if "usual" in t or "reorder" in t:
                r=await self.call("reorder",order_id=key)
                return await self.review() if r["ok"] else r["message"]
            cancel=bool(re.match(r"(?:please )?cancel (?:my |the )?(?:latest |last )?(?:order|tg-)",t))
            r=await self.call("cancel_order" if cancel else "track_order",order_id=key)
            return r["message"].replace("_"," ")
        if re.search(r"\b(?:increase|raise|reset|change|update) (?:my |the )?(?:spending )?(?:budget|limit)",t):
            return "Set your new budget in Preferences and clear the cart to reset the current request limit."
        extra=limits(t)
        if extra:
            result=await self.call("set_constraints",**extra)
            if not result["ok"]: return result["message"]
            cart=result["cart"]
        if re.search(r"\b(make it|remove one|double it)\b",t) and len(items)!=1:
            return "Which dish should I change?"
        if re.fullmatch(r"(?:something (?:nice|good)|hi|hello|food|hungry|kuch bhi)[.! ]*",t):
            return "Which cuisine are you in the mood for?"
        if t in ("preview","checkout","review order","place order","order now"): return await self.review()
        if settings.gemini_api_key:
            self.mode="gemini"
            try:
                answer=await generate(self,tools,dict(profile={k:profile[k] for k in ("city","diet","allergens","budget")},cart=cart,history=history[-8:],request=t))
                if self.pending: return self.preview_text()
                if self.changed: return await self.review() if self.intent=="order" else "Cart updated."
                if answer and self.intent!="order": return answer
            except Exception as exc:
                logging.warning("Gemini unavailable (%s)",type(exc).__name__)
                if self.changed: return "Check your updated cart before continuing."
            self.mode="rules-fallback"
        return await self.local(cart,history)

    async def local(self,cart,history):
        t=self.text
        items=cart["items"]
        args=filters(t)
        hinglish=bool(re.search(r"\b(kuch|dikhao|andar|chahiye|mangao)\b",t))
        if self.intent=="edit":
            if "clear" in t:
                return (await self.call("edit_cart",operation="clear"))["message"]
            targets=[d for d in items if len(items)==1 or d["name"].lower() in t or d["name"].split()[0].lower() in t]
            if len(targets)!=1: return "Which dish should I change?"
            d=targets[0]
            if "replace" in t or "swap" in t:
                args.pop("query",None)
                args["restaurant_name"]=d["restaurant_name"]
                await self.call("search_dishes",**args)
                choice=next((x for x in self.cards if x["id"]!=d["id"] and x["restaurant_id"]==d["restaurant_id"]),None)
                if not choice: return "No matching swap at this restaurant. Try another dish?"
                r=await self.call("edit_cart",operation="replace",dish_id=d["id"],replacement_id=choice["id"])
            else:
                number=re.search(r"\b(\d+)\b",t)
                qty=d["quantity"]-1 if "remove one" in t else 0 if "remove" in t else int(number[1]) if number else 2
                r=await self.call("edit_cart",operation="set",dish_id=d["id"],quantity=qty)
            if r["ok"] and r["cart"]["items"]: return await self.review()
            return r["message"]
        previous=next((h["cards"] for h in reversed(history) if h.get("cards")),[])
        if "cheaper" in t and (items or previous):
            args["max_price"]=(items or previous)[0]["price"]-1
        number=re.search(r"\b(?:order|add|get me)\s+(\d+)\b",t)
        qty=int(number[1]) if number else 2 if "for two" in t or "two " in t else 1
        if cart["budget"] and qty>1:
            args["max_price"]=max(1,cart["budget"]//qty)
        if previous and re.search(r"\b(first|second|third|that one|it)\b",t) and self.intent=="order":
            index=1 if "second" in t else 2 if "third" in t else 0
            self.cards=previous[index:index+1]
        else:
            await self.call("search_dishes",**args)
        if not self.cards:
            if "query" in args or "restaurant_name" in args:
                args.pop("query",None)
                args.pop("restaurant_name",None)
                await self.call("search_dishes",**args)
            if self.cards: return "No exact match within your preferences. Would one of these alternatives work?"
            if cart["budget"]:
                return f"No match within ₹{cart['budget']} for {qty} serving(s). Would you like to change your budget in Preferences?"
            return "No match within your current limits. Would you like to adjust the request?"
        if self.intent=="order":
            if not args.get("query") and not args.get("restaurant_name") and not re.search(r"spicy|jain|anything|something|first|second|third|that one|\bit\b",t):
                return "Which dish would you like to add?"
            r=await self.call("add_to_cart",dish_id=self.cards[0]["id"],quantity=qty)
            return await self.review() if r["ok"] else r["message"]
        return "Yeh options aapki preferences se match karte hain." if hinglish else "Here are some options that fit your preferences."

