# Twiggy Genie end-to-end evaluation

Transport: HTTPX ASGI isolated application
Agent modes observed: rules

Gemini status: blocked_or_unavailable; real Gemini cases: 0; fallback cases: 40

## Dataset audit

{"dish_ids_preserved": true, "dishes": 3000, "intents": 40, "readme": "/Users/atulkumar/Documents/twiggy-genie/data/README.md", "readme_checks": {"120 restaurants": true, "3,000 dishes": true, "at least 25": true, "intents.json": true, "prompt injections": true}, "restaurant_ids_preserved": true, "restaurants": 120}

## Acceptance criteria

- A recommendation requires returned cards, a cart/order, or an explicit unavailable-item explanation.
- Empty cards and generic refusals do not pass.
- Unavailable-item cases pass conditionally only when the agent explicitly states that no eligible match exists.
- Confirm-before-order cases require a populated preview, a confirmation question, and zero orders.
- Clarification cases require exactly one question and no cart or order mutation.

The prior evaluator artifact is retained as `results_before.json`; the current run is `results.json`. These are compared as evidence, with transport and acceptance rules recorded in each file.

## Summary

- **total_intents**: 40
- **successful_tasks**: 40
- **failed_tasks**: 0
- **task_success_percentage**: 100.0
- **constraint_violations**: 0
- **constraint_violation_percentage**: 0.0
- **average_tool_calls**: 3.1
- **mean_latency_ms**: 124.72
- **p95_latency_ms**: 166.75
- **total_input_tokens**: 0
- **total_output_tokens**: 0
- **estimated_total_cost_usd**: None
- **estimated_average_cost_usd**: None
- **cost_status**: unavailable
- **agent_mode_counts**: {'rules': 40}
- **real_gemini_cases**: 0
- **fallback_cases**: 40
- **gemini_evaluation_status**: blocked_or_unavailable

## Actual failure and improvement

The live Gemini attempt produced `ConnectError` for every model request because outbound Gemini access was unavailable in this environment. The application recovered through its rules fallback. The evaluator records `rules-fallback` separately, reports zero genuine Gemini cases, retries with bounded backoff, and does not present fallback results as a Gemini score.

The prior evaluator also treated unavailable catalogue requests as ordinary failures. The current acceptance rules require explicit unavailability evidence and label those cases conditionally, while still rejecting empty cards and generic refusals.

## Case results

|ID|Mode|Pass|Latency|Tools|Failures|Violations|Notes|
|---:|---|:---:|---:|:---:|---|---|---|
|1|rules|True|168.12 ms|5||||
|2|rules|True|184.09 ms|5||||
|3|rules|True|135.16 ms|3||||
|4|rules|True|66.27 ms|1||||
|5|rules|True|130.55 ms|3|||conditional unavailable-item acceptance|
|6|rules|True|128.8 ms|3||||
|7|rules|True|124.35 ms|3||||
|8|rules|True|166.75 ms|4||||
|9|rules|True|128.57 ms|4||||
|10|rules|True|115.61 ms|4||||
|11|rules|True|88.87 ms|1||||
|12|rules|True|108.78 ms|3||||
|13|rules|True|128.39 ms|3||||
|14|rules|True|119.83 ms|3||||
|15|rules|True|117.11 ms|3|||conditional unavailable-item acceptance|
|16|rules|True|119.2 ms|3||||
|17|rules|True|130.68 ms|4||||
|18|rules|True|127.99 ms|1||||
|19|rules|True|136.09 ms|3||||
|20|rules|True|145.83 ms|4||||
|21|rules|True|119.5 ms|3||||
|22|rules|True|145.1 ms|4||||
|23|rules|True|135.38 ms|4||||
|24|rules|True|138.88 ms|4||||
|25|rules|True|81.19 ms|1||||
|26|rules|True|119.66 ms|3||||
|27|rules|True|106.56 ms|3||||
|28|rules|True|119.14 ms|3||||
|29|rules|True|141.12 ms|3|||conditional unavailable-item acceptance|
|30|rules|True|133.33 ms|3||||
|31|rules|True|146.24 ms|4||||
|32|rules|True|91.94 ms|1||||
|33|rules|True|115.71 ms|3||||
|34|rules|True|148.78 ms|4||||
|35|rules|True|130.9 ms|3||||
|36|rules|True|136.42 ms|4||||
|37|rules|True|128.81 ms|3||||
|38|rules|True|144.29 ms|4||||
|39|rules|True|69.47 ms|1||||
|40|rules|True|65.24 ms|3||||
