# Twiggy Genie production deployment

This repository is prepared for one Railway service backed by Neon PostgreSQL. The service serves the compiled React application, FastAPI routes, the MCP endpoint, and SSE from one origin.

The intended public origin is `https://twiggy-genie-production-de5a311.up.railway.app`. During the latest verification it returned Railway's own `404 Not Found` routing page, so confirm that this domain is attached to the service and that the deployment is healthy before treating it as live.

## 1. Create the Neon database

1. In Neon, create a project and a production branch.
2. Copy the **pooled or direct connection string** from the Connect dialog.
3. Keep `sslmode=require` in the URL. The backend converts the URL to the asyncpg dialect and requires TLS for PostgreSQL connections.
4. Do not run the seed script locally against this production URL before deploying.

The migration and seed sequence is safe to run on every boot. Alembic creates missing tables. The seed upserts only the supplied restaurant and dish catalogue. It does not delete users, carts, confirmations, orders, or order history.

## 2. Create the Railway service

1. Push this repository to GitHub.
2. In Railway, choose **New Project → Deploy from GitHub repo** and select this repository.
3. Railway detects the root `Dockerfile` and uses `railway.toml`.
4. Generate a Railway public domain under **Settings → Networking → Public Networking**.
5. Add the variables below under **Variables**. Use the exact names.

| Variable | Value |
|---|---|
| `DATABASE_URL` | Neon connection string with `sslmode=require` |
| `GEMINI_API_KEY` | Gemini API key, stored only in Railway |
| `GEMINI_MODEL` | Optional model name, such as `gemini-2.0-flash` |
| `ENVIRONMENT` | `production` |
| `MCP_SERVER_URL` | Leave blank for the same Railway process, or use the private/internal service URL if split later |
| `PUBLIC_BASE_URL` | The generated Railway HTTPS origin |
| `INPUT_USD_PER_MILLION` | Optional evaluator accounting value |
| `OUTPUT_USD_PER_MILLION` | Optional evaluator accounting value |

Do not set a fixed `PORT`. Railway supplies it at runtime. The container binds Uvicorn to `0.0.0.0:$PORT`.

## 3. What the image does

The multi-stage build compiles the frontend with Node 22, installs Python dependencies in a slim Python 3.12 image, copies backend code, migrations, data JSON files and `frontend/dist`, then runs `scripts/start.sh` as the non-root `twiggy` user.

Startup performs:

```text
python -m alembic upgrade head
python -m backend.seed
python -m uvicorn backend.app.main:app --host 0.0.0.0 --port $PORT
```

The API and MCP routes are registered before the SPA static mount. StaticFiles provides SPA fallback for browser routes. `/health` checks the database and returns HTTP 503 when the database is unavailable. SSE and MCP responses are streamed through Uvicorn without an application proxy buffer. The chat agent uses an in-process `httpx.ASGITransport`, so it does not depend on a hardcoded localhost port in Railway.

## 4. Local image checks

From the repository root:

```sh
docker build -t twiggy-genie:production .
docker run --rm -p 8000:8000 \
  -e DATABASE_URL='postgresql://USER:PASSWORD@HOST/DB?sslmode=require' \
  -e GEMINI_API_KEY='your-key' \
  -e ENVIRONMENT=production \
  -e PORT=8000 \
  twiggy-genie:production
```

Do not place a production key in a Dockerfile, frontend source, or committed `.env` file.

## 5. Verify the public deployment

After Railway reports the deployment healthy, run:

```sh
python scripts/verify_production.py https://YOUR-RAILWAY-DOMAIN.up.railway.app
```

The script checks `/`, `/health`, `/docs`, signup, demo creation, `/api/eval/token`, catalogue search, menus, cart updates, preview, confirmation, tracking, cancellation, a chat response, the vegetarian guardrail, MCP initialization, and discovery of all eight mandatory MCP tools.

Required production URLs are:

```text
https://YOUR-RAILWAY-DOMAIN.up.railway.app/
https://YOUR-RAILWAY-DOMAIN.up.railway.app/health
https://YOUR-RAILWAY-DOMAIN.up.railway.app/docs
https://YOUR-RAILWAY-DOMAIN.up.railway.app/api/eval/token
https://YOUR-RAILWAY-DOMAIN.up.railway.app/api/chat
https://YOUR-RAILWAY-DOMAIN.up.railway.app/mcp
```

## 6. Troubleshooting

- `healthcheck failed`: inspect the Railway deploy logs for migration errors and confirm `DATABASE_URL` is the Neon URL, not a browser URL.
- `asyncpg` TLS errors: restore `sslmode=require` and do not use a local SQLite URL in Railway.
- `mcp` authentication errors: create a token with `/api/eval/token` and send `Authorization: Bearer <token>` to `/mcp`.
- Gemini failures: verify `GEMINI_API_KEY`, model access, and project quota. The application may report its rules fallback when Gemini is unavailable.
- Frontend loads but API fails: inspect the same-origin URL in the browser. No production frontend code should point at localhost.

The public URL is only considered verified after `scripts/verify_production.py` completes successfully against it. A Railway 404 at the hostname means the domain/networking configuration must be repaired before running that verifier.
