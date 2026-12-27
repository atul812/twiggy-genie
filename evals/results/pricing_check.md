# Twiggy Genie end-to-end evaluation

Transport: HTTPX ASGI isolated application
Agent modes observed: rules

Gemini status: blocked_or_unavailable; real Gemini cases: 0; fallback cases: 1

## Dataset audit

{"dish_ids_preserved": true, "dishes": 3000, "intents": 40, "readme": "/Users/atulkumar/Documents/twiggy-genie/data/README.md", "restaurant_ids_preserved": true, "restaurants": 120}

## Acceptance criteria

- A recommendation requires returned cards, a cart/order, or an explicit unavailable-item explanation.
- Empty cards and generic refusals do not pass.
- Unavailable-item cases pass conditionally only when the agent explicitly states that no eligible match exists.
- Confirm-before-order cases require a populated preview, a confirmation question, and zero orders.
- Clarification cases require exactly one question and no cart or order mutation.

The prior evaluator artifact is retained as `results_before.json`; the current run is `results.json`. These are compared as evidence, with transport and acceptance rules recorded in each file.

## Summary

- **total_intents**: 1
- **successful_tasks**: 1
- **failed_tasks**: 0
- **task_success_percentage**: 100.0
- **constraint_violations**: 0
- **constraint_violation_percentage**: 0.0
- **average_tool_calls**: 5
- **mean_latency_ms**: 127.39
- **p95_latency_ms**: 127.39
- **total_input_tokens**: 0
- **total_output_tokens**: 0
- **estimated_total_cost_usd**: 0.0
- **estimated_average_cost_usd**: 0.0
- **cost_status**: estimated from configured prices
- **agent_mode_counts**: {'rules': 1}
- **real_gemini_cases**: 0
- **fallback_cases**: 1
- **gemini_evaluation_status**: blocked_or_unavailable

## Case results

|ID|Mode|Pass|Latency|Tools|Failures|Violations|Notes|
|---:|---|:---:|---:|---:|---|---|---|
|1|rules|True|127.39 ms|5||||
