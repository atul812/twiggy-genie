from functools import lru_cache
from mcp.types import Tool, CallToolResult, TextContent
from pydantic import ValidationError
from fastapi import HTTPException
from starlette.requests import Request
from starlette.responses import JSONResponse
from mcp.server.fastmcp import FastMCP
from mcp.server.transport_security import TransportSecuritySettings
from ..api.auth import identify
from ..services.commerce import TOOLS, execute
from ..schemas import actions

OUTPUTS = {
    "search_restaurants": actions.Restaurants, "search_dishes": actions.Dishes,
    "get_menu": actions.MenuResult, "add_to_cart": actions.Basket,
    "edit_cart": actions.Basket, "set_constraints": actions.Basket,
    "view_cart": actions.Basket, "preview_order": actions.Preview,
    "place_order": actions.Placement, "track_order": actions.Receipt,
    "cancel_order": actions.Receipt, "list_orders": actions.History,
    "reorder": actions.Basket,
}


@lru_cache(maxsize=1)
def tool_contracts():
    return [
        Tool(name=name, description=description,
             inputSchema=model.model_json_schema(),
             outputSchema=OUTPUTS[name].model_json_schema())
        for name, (model, description) in TOOLS.items()
    ]


class CommerceMCP(FastMCP):
    async def list_tools(self):
        return tool_contracts()

    async def call_tool(self, name, arguments):
        if name not in TOOLS:
            raise ValueError("Unknown tool")
        uid = self.get_context().request_context.request.state.uid
        try:
            # Validate raw JSON before any coercion or removal of extra fields.
            args = TOOLS[name][0].model_validate(arguments, strict=True)
        except ValidationError as exc:
            error = exc.errors(include_input=False)[0]
            field = ".".join(map(str, error["loc"]))
            data = {"ok": False, "message": f"{field}: {error['msg']}"}
        else:
            data = await execute(uid, name, args.model_dump())
        data.setdefault("ok", True)
        model = OUTPUTS[name] if data["ok"] else actions.Result
        if name == "place_order" and data["ok"]:
            model = actions.Preview if "confirmation_id" in data else actions.Receipt
        result = model.model_validate(data)
        return CallToolResult(isError=not result.ok,
                              content=[TextContent(type="text", text=result.model_dump_json())],
                              structuredContent=result.model_dump(mode="json"))


def create_transport():
    server = CommerceMCP(
        "Twiggy Genie", stateless_http=True, json_response=True,
        streamable_http_path="/mcp", log_level="WARNING",
        transport_security=TransportSecuritySettings(enable_dns_rebinding_protection=False),
    )
    return server, server.streamable_http_app()


class AuthenticatedMCP:
    async def __call__(self, scope, receive, send):
        request = Request(scope)
        # Native SDKs omit Origin. Browser requests must come from this origin.
        origin = request.headers.get("origin")
        if origin is not None and origin != f"{request.url.scheme}://{request.url.netloc}":
            return await JSONResponse({"error": "Invalid origin"}, 403)(scope, receive, send)
        auth=request.headers.get("authorization","")
        try:
            if not auth.lower().startswith("bearer "): raise HTTPException(401)
            request.state.uid=await identify(auth[7:],"mcp_tokens")
        except HTTPException:
            return await JSONResponse({"error":"Valid bearer token required"},401,headers={"WWW-Authenticate":"Bearer"})(scope,receive,send)
        if request.method == "POST":
            media_type = request.headers.get("content-type", "").split(";", 1)[0].strip().lower()
            if media_type != "application/json":
                return await JSONResponse({"error": "Expected application/json"}, 415)(scope, receive, send)
        await request.app.state.transport(scope,receive,send)

