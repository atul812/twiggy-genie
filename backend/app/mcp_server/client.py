from contextlib import asynccontextmanager
import httpx
from mcp import ClientSession
from mcp.client.streamable_http import streamable_http_client
from ..core.config import settings

@asynccontextmanager
async def connect(token,transport=None,url=None):
    # A single Railway service exposes MCP inside this same ASGI application.
    # Prefer that transport whenever it is available; otherwise an accidental
    # MCP_SERVER_URL value can redirect internal agent calls to an unreachable
    # or incorrectly suffixed public URL. External MCP remains supported when
    # no in-process transport was supplied.
    if url is None:
        url = f"http://127.0.0.1:{settings.port}/mcp" if transport is not None else (
            settings.mcp_server_url or f"http://127.0.0.1:{settings.port}/mcp"
        )
    async with httpx.AsyncClient(headers={"Authorization":"Bearer "+token},transport=transport,timeout=20) as client:
        async with streamable_http_client(url,http_client=client) as (read,write,_):
            async with ClientSession(read,write) as session:
                await session.initialize()
                yield session

