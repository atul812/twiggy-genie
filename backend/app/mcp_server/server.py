import inspect
from fastapi import HTTPException
from starlette.requests import Request
from starlette.responses import JSONResponse
from mcp.server.fastmcp import FastMCP
from mcp.server.transport_security import TransportSecuritySettings
from ..api.auth import identify
from ..services.commerce import TOOLS,execute
from ..schemas.actions import Result

def create_transport():
    server=FastMCP("Twiggy Genie",stateless_http=True,json_response=True,
                   streamable_http_path="/mcp",log_level="WARNING",
                   transport_security=TransportSecuritySettings(enable_dns_rebinding_protection=False))
    
    def register(name,model,description):
        async def tool(**kwargs)->Result:
            request=server.get_context().request_context.request
            return Result(**await execute(request.state.uid,name,kwargs))
        # Publish flat keyword arguments while sharing the Pydantic contract with REST.
        tool.__signature__=inspect.signature(model).replace(return_annotation=Result)
        server.add_tool(tool,name=name,description=description,structured_output=True)
    
    for name,(model,description) in TOOLS.items():
        register(name,model,description)
    transport=server.streamable_http_app()
    
    return server,transport

class AuthenticatedMCP:
    async def __call__(self,scope,receive,send):
        request=Request(scope)
        auth=request.headers.get("authorization","")
        try:
            if not auth.lower().startswith("bearer "): raise HTTPException(401)
            request.state.uid=await identify(auth[7:],"mcp_tokens")
        except HTTPException:
            return await JSONResponse({"error":"Valid bearer token required"},401,headers={"WWW-Authenticate":"Bearer"})(scope,receive,send)
        await request.app.state.transport(scope,receive,send)

