# Competition checklist

## Implemented and exercised locally

- [x] Preserve catalogue files, validate 120 restaurants, 3,000 dishes, 40 intents and IDs, and repeat seed safely.
- [x] Signup, login, logout, demo, profile preferences, session expiry logic, bearer provisioning and revocation.
- [x] REST search, menus, single-restaurant cart, changes, previews, order history, cancellation and tracking.
- [x] Streamable HTTP at /mcp with eight required tools and five helpers. Official Python SDK exercised through ASGI.
- [x] Diet, allergen, city, availability, price, budget and ETA validation. R007 description excluded.
- [x] Expiring single-use challenges, concurrent placement protection and additional approval above ₹2,000.
- [x] Chat history and tool trace persistence. Local English and Hinglish examples and explicit approval paths tested.
- [x] React production build, local food assets, FastAPI health, docs and root response.
- [x] Persistent simulation and SSE producer. Reordering with renewed validation.
- [x] 40 local evaluations exported to JSON, CSV and Markdown. Four failed checks documented.

## Implemented, awaiting external or browser verification

- [ ] Install the full dependency set on a connected machine. Verify Alembic and asyncpg on Neon.
- [ ] Verify Gemini model selection, streaming function calls and token usage with the configured key.
- [ ] Inspect desktop and mobile rendering, voice input/output, onboarding, favourites, tracking reconnection and cart controls.
- [ ] Build and deploy the Docker image on Railway. Check the public HTTPS origin and remote bearer authentication.
- [ ] Run the network-only SDK test and at least 25 live end-to-end agent cases. Retain the separate remote reports.

## Deferred

- [ ] Group ordering, public traffic controls and automated browser regression coverage.

