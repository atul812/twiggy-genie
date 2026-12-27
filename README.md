# Twiggy Genie

Twiggy Genie is a conversational food-ordering application. A user can describe a meal in English or Hinglish, receive catalogue-backed recommendations, maintain a cart across turns, preview an order, explicitly confirm it, track simulated status changes, and cancel eligible orders. FastAPI serves the React application, REST routes, SSE, and an authenticated MCP Streamable HTTP endpoint from one origin.

Live deployment: [Railway](https://twiggy-genie-production-de5a311.up.railway.app/). At the time of this documentation pass, that hostname returned Railway's `404 Not Found` routing page rather than the application; the service domain must be re-provisioned or attached to the Railway service before remote verification can pass.

The repository does not currently contain a committed product screenshot; the UI screenshot used during review is an external task attachment rather than a source asset.

## Features

- Same-origin React/Vite frontend and FastAPI backend.
- English and Hinglish request parsing with multi-turn conversation records.
- Deterministic catalogue filtering for city, diet, Jain status, allergens, budget, ETA, spice and availability.
- Optional Gemini function calling with a restricted tool allow-list and rules fallback.
- Per-user carts, conversations, confirmations, orders and bearer tokens.
- Five-minute previews, one-time confirmations, and a second approval challenge above ₹2,000.
- Simulated order lifecycle with SSE status updates and cancellation before preparation.
- MCP Streamable HTTP with typed Pydantic input/output schemas.
- Reproducible 40-intent evaluation runner and integration tests.

## Requirements checklist

| Requirement | Implementation |
|---|---|
| Frontend + backend on one domain | React is built into `frontend/dist`; FastAPI mounts it after API/MCP routes in `backend/app/main.py`. |
| Evaluator token | `POST /api/eval/token` returns a bearer token for a fresh isolated user. |
| MCP transport | `AuthenticatedMCP` protects `/mcp`; FastMCP uses Streamable HTTP JSON responses. |
| Eight mandatory tools | `search_restaurants`, `get_menu`, `add_to_cart`, `view_cart`, `preview_order`, `place_order`, `track_order`, `cancel_order`. |
| Authentication | Argon2 password hashes; hashed session/MCP tokens; bearer and secure HTTP-only cookie paths. |
| Safety | `backend/app/services/guardrails.py` validates diet, allergens, budget, availability, ETA and spice. |
| Confirmation | `backend/app/services/orders.py` stores expiring, single-use snapshots. |
| Deployment | Root `Dockerfile`, `railway.toml`, `scripts/start.sh`, and `DEPLOYMENT.md`. |

## Bonus capabilities

Hinglish quantity and constraint parsing, favourites, reorder/usual-order selection, live SSE order updates, voice controls in the browser, restaurant-description sanitisation, and bounded evaluation retries are implemented. Gemini is optional: when unavailable, the deterministic agent remains usable.

## Technology stack

- Frontend: React, TypeScript, Vite, TanStack Query, CSS.
- Backend: Python 3.12, FastAPI, Uvicorn, Pydantic, SQLAlchemy async engine, aiosqlite for tests.
- Database: PostgreSQL/Neon in production; SQLite is used for isolated tests and local rules evaluation.
- Agent: Gemini SDK when `GEMINI_API_KEY` is configured; deterministic `Agent.local()` fallback.
- Protocol: MCP Python SDK with FastMCP Streamable HTTP.
- Deployment: multi-stage Docker image on Railway.

## Architecture

```mermaid
flowchart LR
  U[Browser] --> F[React/Vite SPA]
  F --> A[FastAPI REST and SSE]
  F --> M[MCP /mcp]
  A --> R[Agent runner]
  R --> G[Gemini or deterministic rules]
  R --> M
  M --> C[Commerce services]
  C --> D[(PostgreSQL / Neon)]
```

The agent calls MCP tools through an in-process ASGI transport in the deployed process. This avoids a dynamic Railway `PORT` becoming a hidden localhost dependency. `backend/app/main.py` initializes `app.state.mcp_transport` during lifespan startup.

## Repository structure

```text
backend/app/main.py              FastAPI app, route order, health and lifespan
backend/app/api/auth.py          signup, demo, sessions, evaluator tokens
backend/app/api/chat.py          SSE chat endpoint and conversation persistence
backend/app/api/commerce.py      REST registration for commerce tools and events
backend/app/agent/runner.py      deterministic orchestration and conversation actions
backend/app/agent/gemini.py      restricted Gemini function-calling loop
backend/app/agent/language.py    English/Hinglish intent and constraint parsing
backend/app/mcp_server/server.py authenticated MCP transport and typed contracts
backend/app/services/catalog.py  catalogue loading, filtering and ranking inputs
backend/app/services/guardrails.py safety predicates and confirmation validation
backend/app/services/orders.py   preview, placement, lifecycle and cancellation
backend/migrations/              Alembic migrations
backend/tests/                   unit and integration tests
data/                            immutable restaurants, dishes and intents
evals/                           40-case runner, metrics and saved results
frontend/src/main.tsx            browser UI, SSE and same-origin API calls
Dockerfile                       frontend build + Python runtime stages
railway.toml                     Railway builder and health check
```

## Local setup

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r backend/requirements.txt
cd frontend && npm install && npm run build && cd ..
cp .env.example .env
```

For a local SQLite run, use `DATABASE_URL=sqlite:///twiggy.db`. For production use a Neon PostgreSQL URL with `sslmode=require`. Never put `GEMINI_API_KEY` in frontend code.

Apply the schema and seed the immutable catalogue:

```bash
python -m alembic upgrade head
python -m backend.seed
```

Start the backend from the repository root:

```bash
uvicorn backend.app.main:app --host 0.0.0.0 --port 8000
```

For frontend-only development, run `cd frontend && npm run dev`; Vite proxies `/api` to `127.0.0.1:8000`. The production build uses relative `/api` URLs and therefore stays on the public origin.

## Environment variables

| Variable | Required | Purpose |
|---|---:|---|
| `DATABASE_URL` | yes in production | PostgreSQL/Neon or SQLite URL |
| `GEMINI_API_KEY` | optional | Enables Gemini calls |
| `GEMINI_MODEL` | optional | Gemini model; blank performs Flash discovery |
| `ENVIRONMENT` | recommended | `production` enables secure cookies |
| `PORT` | Railway-provided | Uvicorn listen port |
| `MCP_SERVER_URL` | optional | External MCP URL; blank uses in-process transport |
| `PUBLIC_BASE_URL` | optional | Documented public origin |
| `INPUT_USD_PER_MILLION` / `OUTPUT_USD_PER_MILLION` | optional | Evaluation cost accounting |

## Evaluator token and MCP

Create an isolated evaluator user:

```bash
curl -X POST https://twiggy-genie-production-de5a311.up.railway.app/api/eval/token \
  -H 'Content-Type: application/json' \
  -d '{"diet":"veg","allergens":["peanut"],"city":"Bengaluru","budget":500}'
```

The response is `{"token":"..."}`. Send it as `Authorization: Bearer <token>` to `/mcp`. The official Python client can initialize Streamable HTTP as follows:

```python
import asyncio
from mcp import ClientSession
from mcp.client.streamable_http import streamable_http_client

async def main(token):
    headers = {"Authorization": f"Bearer {token}"}
    async with streamable_http_client(
        "https://twiggy-genie-production-de5a311.up.railway.app/mcp",
        headers=headers,
    ) as (read, write, _):
        async with ClientSession(read, write) as session:
            await session.initialize()
            print([tool.name for tool in (await session.list_tools()).tools])

asyncio.run(main("<token>"))
```

MCP Inspector can connect to `https://twiggy-genie-production-de5a311.up.railway.app/mcp` with `Authorization: Bearer <token>`. The eight required tools are:

For a local Inspector session, install/run the Inspector and enter the MCP URL and bearer header in its connection form:

```bash
npx @modelcontextprotocol/inspector
```

Use transport `Streamable HTTP`, URL `/mcp`, and header `Authorization: Bearer <token>`.

1. `search_restaurants`
2. `get_menu`
3. `add_to_cart`
4. `view_cart`
5. `preview_order`
6. `place_order`
7. `track_order`
8. `cancel_order`

Additional discoverable tools are `search_dishes`, `edit_cart`, `set_constraints`, `list_orders`, and `reorder`.

Example tool calls:

```json
{"name":"search_dishes","arguments":{"query":"dosa","city":"Bengaluru","veg_only":true,"max_price":300,"limit":5}}
```

```json
{"name":"add_to_cart","arguments":{"dish_id":"D0001","quantity":1,"replace_cart":false}}
```

```json
{"name":"preview_order","arguments":{}}
```

Successful preview output contains `ok`, a typed `cart`, `confirmation_id`, and `requires_second_confirmation`. Placement requires that confirmation ID and an explicit user approval; it is not inferred from a recommendation.

## Example conversations

```text
User: Find vegetarian biryani under 300.
Genie: [eligible catalogue cards]
User: Make it two.
Genie: [cart updated and fresh preview]
User: Actually make it one.
Genie: [previous preview invalidated and recalculated]
User: Order it.
Genie: Review and confirm this order ... Reply yes or no.
User: yes
Genie: Order placed ...
```

```text
User: 300 ke andar kuch spicy veg dikhao.
Genie: Yeh options fit karte hain. ...
User: Isko do kar do.
Genie: [quantity changed; preview required]
```

## Guardrails and confirmation

`catalog.search()` filters returned dishes before the agent sees them. `validate_cart()` rechecks every item at mutation, preview and placement time. `validate_diet()` distinguishes veg, egg and non-veg; Jain additionally requires `jain_friendly`. Allergen matching uses normalized aliases. Budget and ETA are checked against the complete cart, not only the latest item.

```mermaid
stateDiagram-v2
  [*] --> Cart
  Cart --> Preview: preview_order
  Preview --> Cart: edit or constraint change
  Preview --> Placed: explicit approval + valid snapshot
  Preview --> SecondApproval: total > ₹2000
  SecondApproval --> Placed: second explicit approval
  Placed --> Accepted: simulated time
  Accepted --> Preparing
  Preparing --> OutForDelivery
  OutForDelivery --> Delivered
  Placed --> Cancelled: cancel before preparation
```

Confirmation rows store the user ID, cart snapshot, five-minute expiry, stage and `used` flag. Placement locks the user cart and atomically marks a confirmation used before creating the order, preventing reuse and concurrent duplicate placement.

Restaurant descriptions are removed by `catalog()` before they reach the agent, and Gemini's system instruction treats tool strings as untrusted data. This prevents catalogue text from becoming executable instructions.

## Evaluation and tests

The runner sends the original 40 natural-language intents to fresh users, invokes the real application and MCP transport, inspects carts/orders, and applies acceptance criteria only after the response. It does not pass expected outcomes into the agent.

Run:

```bash
PYTHONPATH=. python -m evals.run_evals --local --rules-only --limit 25
PYTHONPATH=. python -m evals.run_evals --local --rules-only --limit 40
PYTHONPATH=. python -m pytest -q
```

Latest saved local run (`evals/results/results.json`) is an isolated SQLite/rules run:

| Metric | Result |
|---|---:|
| Intents | 40 |
| Successful tasks | 40 |
| Task success | 100% |
| Constraint violations | 0 |
| Average tool calls | 3.1 |
| Mean latency | 124.72 ms |
| P95 latency | 166.75 ms |
| Input/output tokens | 0 / 0 |
| Cost | unavailable |

This is not a Gemini score: Gemini was disabled for this reproducible guardrail run. Earlier live attempts recorded outbound Gemini `ConnectError` and used the rules fallback; those results remain in the JSON evidence. The latest backend test suite passes 54 tests with 1 skip after the in-process MCP regression test was added.

## Deployment

Railway uses the root `Dockerfile`. Stage one builds the frontend; stage two installs Python, copies backend/migrations/data/dist, runs `scripts/start.sh`, applies Alembic migrations, seeds only catalogue rows, and starts Uvicorn on `0.0.0.0:$PORT`. See [DEPLOYMENT.md](DEPLOYMENT.md) for Neon variables, Railway steps and the production verifier.

## Known limitations and next improvements

- The supplied Railway hostname currently returns Railway's routing 404, so live HTTP/MCP verification is pending domain repair.
- The latest documented evaluation intentionally uses rules-only mode; Gemini token/cost metrics remain unavailable when outbound Gemini access is blocked.
- Order progression is simulated from timestamps; there is no payment provider or real delivery integration.
- A next iteration should add a managed background event source, structured observability, and a verified remote deployment smoke test after Railway networking is corrected.
