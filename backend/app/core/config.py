from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict

ROOT = Path(__file__).resolve().parents[3]

class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=ROOT / ".env", extra="ignore")
    database_url: str = "sqlite:///twiggy.db"
    gemini_api_key: str = ""
    gemini_model: str = ""
    environment: str = "development"
    mcp_server_url: str = ""
    public_base_url: str = ""
    port: int = 8000
    input_usd_per_million: float | None = None
    output_usd_per_million: float | None = None

settings = Settings()

