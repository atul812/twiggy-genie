# Twiggy Genie end-to-end evaluation

Transport: HTTPX ASGI isolated application
Agent modes observed: rules, rules-fallback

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
- **mean_latency_ms**: 174.15
- **p95_latency_ms**: 201.3
- **total_input_tokens**: 0
- **total_output_tokens**: 0
- **estimated_total_cost_usd**: None
- **estimated_average_cost_usd**: None
- **cost_status**: unavailable
- **agent_mode_counts**: {'rules-fallback': 32, 'rules': 8}
- **real_gemini_cases**: 0
- **fallback_cases**: 40
- **gemini_evaluation_status**: blocked_or_unavailable

## Actual failure and improvement

The live Gemini attempt produced `ConnectError` for every model request because outbound Gemini access was unavailable in this environment. The application recovered through its rules fallback. The evaluator records `rules-fallback` separately, reports zero genuine Gemini cases, retries with bounded backoff, and does not present fallback results as a Gemini score.

The prior evaluator also treated unavailable catalogue requests as ordinary failures. The current acceptance rules require explicit unavailability evidence and label those cases conditionally, while still rejecting empty cards and generic refusals.

## Case results

|ID|Mode|Pass|Latency|Tools|Failures|Violations|Notes|
|---:|---|:---:|---:|---:|---|---|---|
|1|rules-fallback|True|201.3 ms|5||||
|2|rules-fallback|True|177.11 ms|5||||
|3|rules-fallback|True|143.4 ms|3||||
|4|rules|True|62.12 ms|1||||
|5|rules|True|131.33 ms|3|||conditional unavailable-item acceptance|
|6|rules|True|139.73 ms|3||||
|7|rules-fallback|True|150.14 ms|3||||
|8|rules-fallback|True|166.42 ms|4||||
|9|rules-fallback|True|166.37 ms|4||||
|10|rules-fallback|True|167.1 ms|4||||
|11|rules|True|98.15 ms|1||||
|12|rules-fallback|True|153.91 ms|3||||
|13|rules-fallback|True|142.15 ms|3||||
|14|rules-fallback|True|129.47 ms|3||||
|15|rules-fallback|True|180.43 ms|3|||conditional unavailable-item acceptance|
|16|rules-fallback|True|144.76 ms|3||||
|17|rules-fallback|True|144.92 ms|4||||
|18|rules|True|66.06 ms|1||||
|19|rules-fallback|True|797.67 ms|3||||
|20|rules-fallback|True|180.8 ms|4||||
|21|rules-fallback|True|144.29 ms|3||||
|22|rules-fallback|True|165.84 ms|4||||
|23|rules-fallback|True|163.02 ms|4||||
|24|rules-fallback|True|161.05 ms|4||||
|25|rules|True|108.22 ms|1||||
|26|rules-fallback|True|140.2 ms|3||||
|27|rules-fallback|True|110.72 ms|3||||
|28|rules-fallback|True|106.48 ms|3||||
|29|rules-fallback|True|143.67 ms|3|||conditional unavailable-item acceptance|
|30|rules-fallback|True|791.79 ms|3||||
|31|rules-fallback|True|165.27 ms|4||||
|32|rules|True|86.2 ms|1||||
|33|rules-fallback|True|155.39 ms|3||||
|34|rules-fallback|True|192.15 ms|4||||
|35|rules-fallback|True|168.13 ms|3||||
|36|rules-fallback|True|138.48 ms|4||||
|37|rules-fallback|True|114.14 ms|3||||
|38|rules-fallback|True|142.71 ms|4||||
|39|rules|True|87.01 ms|1||||
|40|rules-fallback|True|137.91 ms|3||||
