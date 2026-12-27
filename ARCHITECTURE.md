# Architecture

## One origin and one commerce layer

```mermaid
flowchart TD
  UI["React application"] -->|Session cookie| REST["FastAPI"]
  REST -->|Chat SSE| Agent["Python turn controller"]
  Agent -->|Function declarations and results| Model["Gemini"]
  Agent -->|Official client and short-lived token| MCP["FastMCP at /mcp"]
  External["External assistant"] -->|Bearer token| MCP
  MCP --> Commerce["Commerce and guardrails"]
  REST --> Commerce
  Commerce --> DB["PostgreSQL"]
  Agent -->|Messages and traces| DB
```

The two entry points share Pydantic input types and a tool registry. The MCP ASGI route is exact and runs its session manager within the parent lifespan. The server uses stateless Streamable HTTP and JSON tool results. Authentication binds the user to request state. Every operation loads state by that identity. The model cannot supply a user ID.

## Persistence

```mermaid
erDiagram
  USERS ||--|| PROFILES : has
  USERS ||--|| ADDRESSES : delivers_to
  USERS ||--o{ SESSIONS : signs_in
  USERS ||--o{ MCP_TOKENS : grants
  USERS ||--|| CARTS : owns
  CARTS ||--o{ CART_ITEMS : contains
  CARTS ||--o{ CONFIRMATIONS : authorizes
  RESTAURANTS ||--|{ DISHES : serves
  DISHES ||--o{ CART_ITEMS : selected
  USERS ||--o{ ORDERS : places
  ORDERS ||--|{ ORDER_ITEMS : records
  DISHES ||--o{ ORDER_ITEMS : references
  ORDERS ||--|{ STATUS_HISTORY : reaches
  USERS ||--o{ CONVERSATIONS : starts
  CONVERSATIONS ||--|{ MESSAGES : stores
  MESSAGES ||--o{ TOOL_EXECUTIONS : explains
```

SQLAlchemy 2 async connections use asyncpg for PostgreSQL. The SQLite adapter runs the same parameterized statements with aiosqlite. The initial migration and local seed share schema definitions. Foreign keys preserve ownership and catalogue integrity. JSON text stores structured profile fields, catalogue attributes and immutable order snapshots. A second seed upserts original IDs without clearing user data. Migrations should freeze prior schema definitions before evolving them.

Argon2 hashes passwords. The browser receives an HTTP-only SameSite Lax session cookie for seven days with Secure enabled in production. The database stores digests of random session and MCP credentials. Agent credentials expire after 120 seconds and are removed at the end of the turn. A revoked or expired credential fails the next authentication check.

## Turn control

1. Authenticate, claim the conversation's pending approval, load the eight most recent messages and persist the user turn.
2. Open an official MCP client session, list tools and read the cart. Apply recognized restrictions before any search. A direct affirmative is handled by Python and only submits a pending challenge from the same conversation.
3. Expose a subset of functions based on browsing, ordering or editing intent. The model never receives placement or cancellation authority. Restaurant descriptions are stripped during seeding. Structured addresses, coordinates, token fields and traces are excluded from model context.
4. Forward function calls through MCP. Preserve model function parts across rounds. Stop after five model rounds, fourteen tools or 65 seconds. When Gemini is absent or fails, the rules path uses the same authenticated client.
5. Stream tool activity and response text over SSE. Store the answer, actual tool names, elapsed times and sanitized summaries. Order updates use a separate reconnecting SSE feed.

## Safety and order placement

The diet intersection is ordered from Jain to vegetarian, eggetarian and unrestricted. Allergen exclusions accumulate. The strictest applicable budget and ETA win. Profile budgets act as hard limits in this implementation. Search filters do not widen stored constraints. Cart and checkout reload catalogue rows and validate quantities, city, is_open, price, diet, allergens, total and ETA. Swapping restaurants requires explicit replacement. INR totals equal the sum of unit price times quantity.

Haversine distance uses a 6,371 km Earth radius. Travel minutes equal the ceiling of distance × 60 / 25, assuming 25 km/h. ETA is the maximum preparation time plus the one restaurant's travel time. City centres supply missing coordinates.

```mermaid
flowchart TD
  Preview["Validate and snapshot cart"] --> First["First approval within five minutes"]
  First --> Check{"Owned, unused, current and valid?"}
  Check -->|No| Reject["Reject and request fresh preview"]
  Check -->|Yes| Amount{"Over ₹2,000?"}
  Amount -->|No| Commit["Consume token and write order atomically"]
  Amount -->|Yes| Second["Consume first token and issue stage two"]
  Second --> Again{"Second approval valid?"}
  Again -->|Yes| Commit
  Again -->|No| Reject
  Commit --> Empty["Clear cart and advance version"]
```

Transactions serialize mutations on the user's cart row with FOR UPDATE on PostgreSQL or BEGIN IMMEDIATE on SQLite. Confirmation consumption uses a conditional update with RETURNING. Snapshot equality covers items, prices, quantity, totals, address, effective rules and version. An edit followed by restoring old values still advances the version. A failed transaction cannot leave a partially written order.

Order status derives from durable creation and cancellation timestamps. Tracking records reached milestones idempotently. List and SSE derive the same progression without a scheduler. The accelerated clock survives restarts.

## Evaluation

Each case calls the public token route with the original profile, sends only the original text to chat and inspects cart and order state through authenticated endpoints. Expected outcomes enter only the scoring code. The report records the actual execution mode and calls. A pass requires all applicable checks to succeed. Empty results are flagged when there is no valid refusal or clarification criterion. A high-value preview triggers one affirmative turn to exercise the second challenge. Tests cover high values separately when the supplied profile prevents that path.

Violation rate counts cases with at least one observed safety failure divided by total cases. Latency covers chat plus the cart read and any second approval probe, excluding account provisioning. P95 uses nearest rank. Token counts come from SDK metadata. The cost estimate multiplies input and output totals by their configured per-million rates. Null cost means no applicable estimate. Local timings exclude real network and inference latency.
