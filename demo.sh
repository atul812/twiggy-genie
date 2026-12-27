#!/bin/sh
set -eu
cd "$(dirname "$0")"
export DATABASE_URL=sqlite:///twiggy-demo.db ENVIRONMENT=development GEMINI_API_KEY="" MCP_SERVER_URL="" PORT=8000
.venv/bin/python -m backend.seed
exec .venv/bin/python -m uvicorn backend.app.main:app --host 127.0.0.1 --port "$PORT"
