import os,tempfile,pytest,httpx
folder=tempfile.TemporaryDirectory()
os.environ.update(DATABASE_URL="sqlite:///"+folder.name+"/test.db",GEMINI_API_KEY="",MCP_SERVER_URL="",ENVIRONMENT="test")
from backend.seed import seed
from backend.app.main import app

@pytest.fixture
async def client():
    await seed()
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app),base_url="http://localhost") as c:
        yield c

