from contextlib import asynccontextmanager
import httpx
from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles
from starlette.routing import Route
from .core.config import ROOT
from .api import auth,commerce,chat
from .mcp_server.server import create_transport,AuthenticatedMCP
from .core.db import transaction
from .core.config import settings

@asynccontextmanager
async def lifespan(app):
    server,app.state.transport=create_transport()
    # The agent runs in the same FastAPI process as the MCP endpoint.  Use an
    # in-process ASGI transport so Railway's dynamic PORT and network policy do
    # not turn an internal tool call into a localhost TCP dependency.
    app.state.mcp_transport=httpx.ASGITransport(app=app)
    async with server.session_manager.run():
        yield

app=FastAPI(title="Twiggy Genie",lifespan=lifespan)
app.include_router(auth.router)
app.include_router(chat.router)
app.include_router(commerce.router)
app.router.routes.append(Route("/mcp",AuthenticatedMCP(),methods=["POST","GET","DELETE"]))

@app.get("/health")
async def health():
    try:
        async with transaction(False) as db:
            await db.one("SELECT 1 AS ok")
    except Exception as exc:
        raise HTTPException(status_code=503, detail="database unavailable") from exc
    return {"ok":True,"database":"ok","environment":settings.environment}

dist=ROOT/"frontend/dist"
if dist.exists():
    app.mount("/",StaticFiles(directory=dist,html=True),name="web")

