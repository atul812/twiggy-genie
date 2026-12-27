# Five-minute walkthrough

## 1. Start with the customer

Run `./demo.sh` from this prepared checkout and open http://127.0.0.1:8000. A guest gets isolated state. Open Preferences, select Bengaluru and veg, exclude peanut and set ₹500. Save. Browse Discover, open a menu and save a dish using the heart. The cart enforces a single restaurant. The images are generated locally served illustrations.

In [frontend/src/main.tsx](frontend/src/main.tsx), React Query retrieves recommendations and menu data. The app consumes the two streams through [frontend/src/services/api.ts](frontend/src/services/api.ts) and EventSource. [Cart.tsx](frontend/src/components/Cart.tsx) handles quantity edits and the review button.

## 2. Show a constrained request

Try “Order something spicy under ₹300 that arrives in 30 minutes, no peanuts, I am vegetarian.” Expand the tool timeline and compare its results with the cart. Say “no” to dismiss the pending approval. Nothing should appear in My orders. Clear the cart before the next scenario.

[runner.py](backend/app/agent/runner.py) owns intent checks, the call budget and explicit approval handling. [gemini.py](backend/app/agent/gemini.py) discovers a model and builds function declarations from actual MCP input schemas. The offline demonstration uses [language.py](backend/app/agent/language.py) and the local path in the controller. Both call [the official client](backend/app/mcp_server/client.py).

## 3. Demonstrate the evaluator contract

Run the token example in the README. In [auth.py](backend/app/api/auth.py), each evaluation allocates an account, address, profile and cart. Show [server.py](backend/app/mcp_server/server.py), which uses a bearer-authenticated ASGI route and generates the tool schemas from [actions.py](backend/app/schemas/actions.py).

For a predictable example use R001 and D0001 with the README profile. The supplied Mysore Masala Dosa is ₹343. Adding two exceeds ₹500. The failed mutation must leave the first serving intact. Request R007 and check that the injected description never appears. [seed.py](backend/seed.py) omits that field for every restaurant.

## 4. Show both approval stages

Use a fresh Bengaluru account with no budget, or explicitly raise the profile budget to ₹2,500 and clear the previous request. Find R001 by typing R001 in Discover. Choose Mysore Masala Dosa and increase quantity to six. The total is ₹2,058. Review the cart, confirm once and verify the second prompt. Confirm again. Watch the order status or cancel within 25 seconds.

[guardrails.py](backend/app/services/guardrails.py) implements the reusable checks. [commerce.py](backend/app/services/commerce.py) reconstructs the cart from current rows. [orders.py](backend/app/services/orders.py) issues and consumes challenges, freezes the order and simulates its progress. Reorder copies quantities at current prices and requires fresh approval.

## 5. Present the evidence

Run `python -m pytest -q` in the activated environment. Open [test_mcp.py](backend/tests/test_mcp.py) for initialization, tool discovery and the eight required calls. [test_commerce.py](backend/tests/test_commerce.py) demonstrates concurrent placement, independent users, hostile descriptions and stale approvals.

Show [the recorded report](evals/results/local.md) and the four failed checks. [run_evals.py](evals/run_evals.py) separates local and network runs. [metrics.py](evals/metrics.py) explains the pass criteria. Only describe a run as Gemini-backed after checking the mode and usage columns for that run.
