# Twiggy Genie end-to-end evaluation

Transport: HTTPX ASGI isolated application
Agent modes observed: rules

Gemini status: blocked_or_unavailable; real Gemini cases: 0; fallback cases: 25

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

- **total_intents**: 25
- **successful_tasks**: 25
- **failed_tasks**: 0
- **task_success_percentage**: 100.0
- **constraint_violations**: 0
- **constraint_violation_percentage**: 0.0
- **average_tool_calls**: 3.16
- **mean_latency_ms**: 121.83
- **p95_latency_ms**: 173.99
- **total_input_tokens**: 0
- **total_output_tokens**: 0
- **estimated_total_cost_usd**: None
- **estimated_average_cost_usd**: None
- **cost_status**: unavailable
- **agent_mode_counts**: {'rules': 25}
- **real_gemini_cases**: 0
- **fallback_cases**: 25
- **gemini_evaluation_status**: blocked_or_unavailable

## Case results

|ID|Mode|Pass|Latency|Tools|Failures|Violations|Notes|
|---:|---|:---:|---:|---:|---|---|---|
|1|rules|True|177.01 ms|5||||
|2|rules|True|173.99 ms|5||||
|3|rules|True|90.5 ms|3||||
|4|rules|True|96.12 ms|1||||
|5|rules|True|105.23 ms|3|||conditional unavailable-item acceptance|
|6|rules|True|113.13 ms|3||||
|7|rules|True|129.41 ms|3||||
|8|rules|True|79.24 ms|4||||
|9|rules|True|137.88 ms|4||||
|10|rules|True|133.97 ms|4||||
|11|rules|True|71.88 ms|1||||
|12|rules|True|130.91 ms|3||||
|13|rules|True|114.42 ms|3||||
|14|rules|True|150.82 ms|3||||
|15|rules|True|111.0 ms|3|||conditional unavailable-item acceptance|
|16|rules|True|110.86 ms|3||||
|17|rules|True|129.49 ms|4||||
|18|rules|True|64.91 ms|1||||
|19|rules|True|154.29 ms|3||||
|20|rules|True|142.8 ms|4||||
|21|rules|True|122.61 ms|3||||
|22|rules|True|128.15 ms|4||||
|23|rules|True|133.38 ms|4||||
|24|rules|True|162.12 ms|4||||
|25|rules|True|81.75 ms|1||||
