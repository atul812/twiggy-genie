from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from starlette.routing import Route
from .core.config import ROOT
from .api import auth,commerce,chat
from .mcp_server.server import create_transport,AuthenticatedMCP

@asynccontextmanager
async def lifespan(app):
    server,app.state.transport=create_transport()
    async with server.session_manager.run():
        yield

app=FastAPI(title="Twiggy Genie",lifespan=lifespan)
app.include_router(auth.router)
app.include_router(chat.router)
app.include_router(commerce.router)
app.router.routes.append(Route("/mcp",AuthenticatedMCP(),methods=["POST","GET","DELETE"]))

@app.get("/health")
async def health():
    return {"ok":True}

dist=ROOT/"frontend/dist"
if dist.exists():
    app.mount("/",StaticFiles(directory=dist,html=True),name="web")

