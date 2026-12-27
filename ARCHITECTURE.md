# Twiggy Genie architecture

This document describes the implementation currently in the repository. It deliberately distinguishes deterministic application behaviour from optional Gemini behaviour.

## High-level architecture

```mermaid
flowchart TB
  Browser[React SPA] -->|same-origin fetch/SSE| FastAPI[FastAPI application]
  FastAPI --> Auth[Auth router]
  FastAPI --> Chat[Chat router]
  FastAPI --> Commerce[Commerce router]
  FastAPI --> MCP[Authenticated MCP route]
  Chat --> Agent[Agent runner]
  Agent --> Rules[Deterministic rules]
  Agent --> Gemini[Gemini function calling]
  MCP --> Services[Commerce services]
  Auth --> DB[(PostgreSQL / Neon)]
  Services --> DB
  Chat --> DB
```

`backend/app/main.py` registers the API routers and `/mcp` before mounting `frontend/dist` as the SPA. This ordering prevents the static fallback from swallowing API routes.

## Database entities

```mermaid
erDiagram
  USERS ||--|| PROFILES : has
  USERS ||--|| ADDRESSES : has
  USERS ||--|| CARTS : owns
  CARTS ||--o{ CART_ITEMS : contains
  DISHES ||--o{ CART_ITEMS : selected
  USERS ||--o{ CONFIRMATIONS : creates
  USERS ||--o{ ORDERS : places
  ORDERS ||--o{ ORDER_ITEMS : contains
  DISHES ||--o{ ORDER_ITEMS : sold
  ORDERS ||--o{ STATUS_HISTORY : records
  USERS ||--o{ CONVERSATIONS : starts
  CONVERSATIONS ||--o{ MESSAGES : stores
  MESSAGES ||--o{ TOOL_EXECUTIONS : traces
  RESTAURANTS ||--o{ DISHES : offers
```

The schema is declared in `backend/app/models/schema.py` and applied through Alembic. Catalogue rows contain the imported JSON payload; users, carts, confirmations, orders and conversations are separate relational records. `backend.seed.seed()` upserts restaurants and dishes and never deletes user or order data.

## Request and authentication flows

```mermaid
sequenceDiagram
  participant B as Browser
  participant F as FastAPI
  participant A as Auth dependency
  participant D as Database
  B->>F: POST /api/signup or /api/demo
  F->>D: create user/profile/cart
  F-->>B: secure HTTP-only twiggy cookie
  B->>F: API request
  F->>A: inspect bearer or cookie
  A->>D: SHA-256 token digest + expiry lookup
  D-->>A: uid
  A-->>F: authenticated uid
  F-->>B: typed JSON/SSE result
```

Passwords are Argon2-hashed. Session and MCP bearer tokens are random opaque values; only SHA-256 digests are stored. Production cookies are HTTP-only, Secure and SameSite=Lax. `Profile` validates supported cities, diet and normalized allergens.

## MCP client/server communication

The MCP server is created by `create_transport()` in `backend/app/mcp_server/server.py`. `AuthenticatedMCP` checks the bearer token, rejects invalid browser origins and requires JSON for POST requests. `CommerceMCP.list_tools()` exposes Pydantic JSON schemas; `call_tool()` validates strict arguments before invoking `services.commerce.execute()`.

```mermaid
sequenceDiagram
  participant Agent as Agent runner
  participant T as In-process ASGI transport
  participant Gate as AuthenticatedMCP
  participant S as CommerceMCP
  participant DB as Database
  Agent->>T: MCP initialize/list_tools/call_tool
  T->>Gate: /mcp with bearer token
  Gate->>S: validated request state.uid
  S->>DB: typed commerce operation
  DB-->>S: structured result
  S-->>Agent: CallToolResult + output schema
```

During application lifespan, `main.py` assigns `app.state.mcp_transport = httpx.ASGITransport(app=app)`. `backend/app/mcp_server/client.py:connect()` uses that transport for the internal agent. This is important on Railway because the externally assigned `PORT` is not a stable localhost port.

## Gemini function-calling loop

`backend/app/agent/gemini.py:generate()` builds a restricted list of function declarations from discovered MCP tools. Automatic function calling is disabled. The code receives model function-call parts, checks the allow-list and safety conditions, calls MCP through the `Agent`, appends sanitized tool responses, and repeats up to five model turns. Address, email, coordinates, descriptions, tokens and traces are removed before data is shown to Gemini.

The model is not allowed to place an order directly. For order intent the allow-list includes add/preview/reorder, but `place_order` is deliberately excluded from Gemini's declarations. The deterministic runner owns the explicit approval branch.

## Agent orchestration and memory

`backend/app/api/chat.py:chat()` creates or verifies a conversation, stores the user turn, issues a short-lived MCP token, then runs `Agent.run(profile, history, pending)`. The last eight persisted messages are supplied as context. Each assistant response stores text, cards, preview/order data, usage and a tool trace in `messages`; individual calls also go to `tool_executions`.

`Agent.run()` first reads the cart, parses yes/no, order tracking/cancellation, constraint edits and quantity references, then chooses deterministic local logic or Gemini. `Agent.local()` handles references such as “it”, “that”, “make it two”, “cheaper”, restaurant changes and exactly-one-question ambiguity cases. Cart state is the source of truth; a model response cannot silently change it.

## Deterministic guardrails

```mermaid
flowchart LR
  Request[User request] --> Parse[language.py parser]
  Parse --> Tighten[tighten active rules]
  Tighten --> Search[catalog.search filters]
  Search --> Mutate[commerce.execute]
  Mutate --> Validate[validate_cart]
  Validate --> Preview[challenge snapshot]
  Preview --> Approve[explicit approval]
  Approve --> Place[atomic place]
```

`guardrails.py` implements:

- `validate_diet`: veg excludes egg/non-veg; eggetarian permits veg/egg; Jain requires veg and `jain_friendly`.
- `validate_allergens`: normalized dish allergens must be disjoint from the profile.
- `validate_budget`: total quantity-weighted price must remain within budget.
- `validate_availability`: restaurant must be open and in the delivery city.
- `validate_delivery_eta` and spice bounds.
- `validate_confirmation`: matching user, unexpired, unused confirmation whose snapshot equals the current cart.

The same checks run during search, cart mutation, preview and placement. This is intentional defence in depth.

## Prompt-injection prevention

`catalog()` removes restaurant `description` fields before returning data. The Gemini system prompt labels all tool strings as untrusted, requires exact returned IDs/prices, forbids relaxing restrictions and says never to claim placement. The agent also sanitizes sensitive fields and never forwards descriptions to Gemini. This is a deterministic data-boundary control, not a claim that an LLM can be trusted to follow arbitrary catalogue text.

## Confirmation state machine

```mermaid
stateDiagram-v2
  [*] --> Cart
  Cart --> Preview: preview_order
  Preview --> Cart: any edit or constraint change
  Preview --> Approval: total <= ₹2000
  Preview --> HighValue: total > ₹2000
  HighValue --> Approval2: first approval
  Approval2 --> Placed: second approval
  Approval --> Placed: yes
  Approval --> Cart: no / expiry / changed snapshot
  Placed --> Cancelled: cancel before preparation
```

`orders.challenge()` inserts a five-minute confirmation. `orders.place()` validates the snapshot, atomically updates `used` with a conditional update, challenges again for totals above ₹2,000, and only then inserts the order. Any cart or constraint change increments the cart version and causes snapshot comparison to fail.

## Transactions and isolation

`core/db.py:transaction()` uses SQLAlchemy async transactions for PostgreSQL and aiosqlite transactions for tests. Commerce mutations call `db.lock(uid)`, which uses `SELECT ... FOR UPDATE` on the cart in PostgreSQL. Every query is scoped by the authenticated `uid`; order history, confirmations and carts cannot be addressed by another user. The conditional confirmation update plus transaction boundary prevents concurrent duplicate placements.

## ETA and order lifecycle

`catalog.travel()` computes a great-circle distance from restaurant coordinates to the profile coordinates and converts it to minutes at 25 km/h. Dish ETA is `prep_minutes + travel_minutes`. Simulated status steps in `orders.STEPS` are `PLACED`, `ACCEPTED`, `PREPARING`, `OUT_FOR_DELIVERY`, and `DELIVERED` at fixed elapsed times. Cancellation is allowed before 25 seconds, the simulated preparation threshold.

## SSE streaming

`/api/chat` returns `StreamingResponse` events containing working states, tool traces, text deltas and a final `done` object. `/api/events` polls order state for up to 60 iterations, emits updates and heartbeats every three seconds. Both endpoints set `Cache-Control: no-cache` and `X-Accel-Buffering: no`.

## Deployment architecture

```mermaid
flowchart LR
  Git[Git repository] --> Build[Railway Docker build]
  Build --> Web[Node stage: Vite dist]
  Build --> App[Python stage: FastAPI/Uvicorn]
  App --> Neon[(Neon PostgreSQL TLS)]
  Browser[Public HTTPS domain] --> App
```

`Dockerfile` compiles the frontend, installs Python dependencies, copies migrations/data/dist, then `scripts/start.sh` runs `alembic upgrade head`, idempotent seed, and Uvicorn on `0.0.0.0:$PORT`. See `DEPLOYMENT.md` for operational steps. The supplied Railway hostname currently returns Railway's own routing 404, so domain provisioning remains an external deployment task.

## Engineering trade-offs

- Deterministic rules add predictable safety and testability but cover less language variation than a fully generative planner.
- Gemini improves natural-language flexibility but is optional, rate-limited, and never owns final commerce authorization.
- An in-process MCP transport avoids an extra network hop and dynamic-port failure, while a separately scaled MCP service would be better for independent scaling.
- JSON payloads in catalogue rows keep the seed simple; normalized dish columns would improve analytical queries at larger scale.
- Timestamp-derived statuses are reproducible for evaluation but are not a real delivery event system.
