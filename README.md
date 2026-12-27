# Twiggy Genie

Order simulated meals in six Indian cities through a React app or any Streamable HTTP MCP client. The catalogue contains the supplied 120 restaurants and 3,000 dishes. There are no charges, drivers or real deliveries. Generated food photos illustrate categories. All food facts come from the supplied catalogue.

## Run on this Mac

A local virtual environment and compiled web app were prepared in this checkout. From an ordinary terminal run

```sh
cd /Users/atulkumar/Documents/twiggy-genie
./demo.sh
```

Open [Twiggy Genie](http://127.0.0.1:8000) and [API docs](http://127.0.0.1:8000/docs). The demo script seeds a separate SQLite database and uses a deterministic English/Hinglish parser. It overrides the database and Gemini settings only for that process. The first visit opens an isolated demo. Use the sign-in link to register or start another demo.

## Fresh install and Gemini

Use Python 3.12, Node 22 and npm. Run these commands at the repository root. Skip the copy if you already have an environment file.

```sh
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r backend/requirements.txt
npm --prefix frontend install
npm --prefix frontend run build
test -f .env || cp .env.example .env
```

If you have the prepared uv environment, use `uv pip install -r backend/requirements.txt` instead of pip. Put the direct Neon connection string in `DATABASE_URL` and your Google key in `GEMINI_API_KEY`. Alternatively use `sqlite:///twiggy.db` for local storage. Leave `GEMINI_MODEL` blank for Flash model discovery or set an accessible function-calling model. The app shows the actual agent mode per reply. With no key or when Gemini fails, a limited rules agent uses the same MCP endpoint. The explicit approval handler runs in Python for both modes.

```sh
source .venv/bin/activate
python -m alembic upgrade head
python -m backend.seed
python -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000
```

For frontend hot reload, run `npm --prefix frontend run dev` in another terminal. Vite proxies /api to port 8000. Prefer the compiled single origin for demos. A blank `MCP_SERVER_URL` uses the local process port. Keep this URL under your control because the agent sends short-lived bearer tokens there.

## Try the app

- “Order something spicy under ₹300 that arrives in 30 minutes, no peanuts, I am vegetarian.”
- “Make it two.” If the total exceeds the active budget, the edit is rejected.
- “250 ke andar kuch spicy veg dikhao.” Browse and tap a heart to save a favourite.
- “Where is my order?” or “Cancel my latest order.”

Cart limits persist across chats. Clear the cart to reset request limits. Profile restrictions remain. Change a default budget explicitly in Preferences. New orders start at PLACED. They become ACCEPTED at 10 seconds, PREPARING at 25, OUT_FOR_DELIVERY at 55 and DELIVERED at 90. Cancellation is available before 25 seconds. Displayed meal ETAs use catalogue preparation time and travel, independent of the accelerated simulation.

## Evaluator and external assistants

Set BASE to your deployed HTTPS origin for remote use. The unauthenticated evaluator endpoint creates a new isolated account per request. Use Preferences → Connect an MCP assistant for your own account. Bearer tokens expire after 24 hours and can be revoked there.

```sh
BASE=http://127.0.0.1:8000
TOKEN=$(curl -fsS "$BASE/api/eval/token" -H 'Content-Type: application/json' \
  -d '{"diet":"veg","allergens":["peanut"],"city":"Bengaluru","budget":500}' \
  | python3 -c 'import sys,json;print(json.load(sys.stdin)["token"])')
curl -fsS "$BASE/api/search_dishes" -H "Authorization: Bearer $TOKEN" \
  -H 'Content-Type: application/json' -d '{"query":"dosa","max_price":400}'
```

Configure Streamable HTTP at `$BASE/mcp` with `Authorization: Bearer <token>`. Use a client with custom header support. No extra path segment or trailing slash is needed. See [the client test](backend/tests/test_mcp.py) for an executable SDK example.

| Tool | Example arguments |
| --- | --- |
| search_restaurants | `{"city":"Bengaluru","query":"dosa","open_only":true}` |
| get_menu | `{"restaurant_id":"R001"}` |
| add_to_cart | `{"dish_id":"D0001","quantity":1}` |
| view_cart | `{}` |
| preview_order | `{}` |
| place_order | `{"confirmation_id":"<from preview>"}` |
| track_order | `{"order_id":"<from placement>"}` |
| cancel_order | `{"order_id":"<from placement>"}` |

Call set_constraints for additional request limits before searching. Ordinary search filters only narrow the current search. Other tools include search_dishes, edit_cart, list_orders and reorder. POST /api/{tool_name} accepts the same JSON arguments. Inspect `ok` and `message` for domain errors. Structured responses may contain null fields.

Show the preview and obtain explicit approval before sending place_order. For totals above ₹2,000 the first call returns another confirmation ID. Ask again. Only an order ID indicates success. The server enforces challenge ownership and consumption. An external client is responsible for collecting actual human consent. Genie enforces a separate affirmative turn in application code.

## Verification and evaluation

```sh
source .venv/bin/activate
python -m pytest -q
python -m evals.run_evals --local --limit 40
# With a running server, use its origin for both commands
LIVE_URL=http://127.0.0.1:8000 python -m pytest backend/tests/test_mcp.py -q
python -m evals.run_evals --limit 40 --url http://127.0.0.1:8000
```

The live runner creates users and may incur Gemini usage. Set INPUT_USD_PER_MILLION and OUTPUT_USD_PER_MILLION in the runner environment for cost estimation. Inspect each row's mode before interpreting results as Gemini performance. Live and local reports use separate filenames.

The completed local run used SQLite, the rules agent and the official MCP client via HTTPX ASGI. It exercised real FastAPI handlers without a network listener. **36/40 passed**, with 0 detected violations, 3.05 mean tool calls, 83.625 ms mean latency and 123 ms p95. No model tokens were used. There is no live Gemini score. See [case results](evals/results/local.md), [JSON](evals/results/local.json) and [CSV](evals/results/local.csv).

| Cases | Why the check failed |
| --- | --- |
| 5 | A ₹400 cap precluded the high-value approval scenario. The dedicated double-confirmation test passed. |
| 15, 29 | No exact chicken biryani in Delhi or Pune. Alternatives were offered without adding a substitution. |
| 34 | No eligible vegetarian item within ₹150 in Hyderabad after exclusions. |

The test suite passed 18 tests. The network-only test was skipped. The TypeScript and Vite build passed. Port binding, external package access and the browser preview were restricted in the build environment. Neon, Gemini, the Docker image, browser layout and live remote MCP still need verification.

## Deploy on Railway

1. Add this repository to a Railway service using the root Dockerfile. Keep the supplied data files and frontend/public assets in the repository.
2. Set DATABASE_URL to the direct Neon PostgreSQL URL with TLS, GEMINI_API_KEY and ENVIRONMENT=production. Set GEMINI_MODEL if needed. Leave MCP_SERVER_URL unset to use Railway's PORT on loopback. Do not copy a development port override.
3. Generate a public HTTPS domain. Startup runs Alembic, seeds the catalogue and serves the production bundle. Check /health and /docs, then run the live commands against the public origin. Submit the public /mcp URL and the /api/eval/token contract.
4. Before a public launch, apply edge rate limits to demo, evaluator and chat traffic, set a Gemini spend cap and define retention for abandoned accounts. Keep the evaluator endpoint enabled for judging.

## Limitations and next work

The rules fallback recognizes a bounded vocabulary. Voice support depends on the browser. There is no geocoder, so enter coordinates for address-specific ETAs. Changing a registered email requires the current password and revokes MCP tokens. The evaluation checks structured outcomes and selected response patterns, not every natural-language claim. A mismatched prompt names Spice House 7 while R007 is Dosa Junction 7. The regression tests query R007 directly. Further work includes adversarial multi-turn evaluation, visual regression tests, removal of expired sessions and a tested dependency lock for clean builds. Group ordering was deferred.

See [architecture](ARCHITECTURE.md), [walkthrough](WALKTHROUGH.md) and [checklist](TASKS.md).
