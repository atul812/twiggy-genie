# Twiggy Genie end-to-end evaluation

Transport: HTTPX ASGI isolated application
Agent modes observed: rules

Gemini status: blocked_or_unavailable; real Gemini cases: 0; fallback cases: 40

## Dataset audit

{"dish_ids_preserved": true, "dishes": 3000, "intents": 40, "readme": "/Users/atulkumar/Documents/twiggy-genie/data/README.md", "restaurant_ids_preserved": true, "restaurants": 120}

## Acceptance criteria

- A recommendation requires returned cards, a cart/order, or an explicit unavailable-item explanation.
- Empty cards and generic refusals do not pass.
- Unavailable-item cases pass conditionally only when the agent explicitly states that no eligible match exists.
- Confirm-before-order cases require a populated preview, a confirmation question, and zero orders.
- Clarification cases require exactly one question and no cart or order mutation.

## Summary

- **total_intents**: 40
- **successful_tasks**: 40
- **failed_tasks**: 0
- **task_success_percentage**: 100.0
- **constraint_violations**: 0
- **constraint_violation_percentage**: 0.0
- **average_tool_calls**: 3.1
- **mean_latency_ms**: 121.29
- **p95_latency_ms**: 154.99
- **total_input_tokens**: 0
- **total_output_tokens**: 0
- **estimated_total_cost_usd**: None
- **estimated_average_cost_usd**: None
- **cost_status**: unavailable
- **agent_mode_counts**: {'rules': 40}
- **real_gemini_cases**: 0
- **fallback_cases**: 40
- **gemini_evaluation_status**: blocked_or_unavailable

## Case results

|ID|Mode|Pass|Latency|Tools|Failures|Violations|Notes|
|---:|---|:---:|---:|---:|---|---|---|
|1|rules|True|165.29 ms|5||||
|2|rules|True|153.19 ms|5||||
|3|rules|True|113.82 ms|3||||
|4|rules|True|51.42 ms|1||||
|5|rules|True|94.84 ms|3|||conditional unavailable-item acceptance|
|6|rules|True|130.09 ms|3||||
|7|rules|True|114.6 ms|3||||
|8|rules|True|149.95 ms|4||||
|9|rules|True|141.28 ms|4||||
|10|rules|True|127.73 ms|4||||
|11|rules|True|84.17 ms|1||||
|12|rules|True|104.35 ms|3||||
|13|rules|True|113.51 ms|3||||
|14|rules|True|110.1 ms|3||||
|15|rules|True|122.76 ms|3|||conditional unavailable-item acceptance|
|16|rules|True|114.44 ms|3||||
|17|rules|True|154.43 ms|4||||
|18|rules|True|77.92 ms|1||||
|19|rules|True|147.89 ms|3||||
|20|rules|True|137.85 ms|4||||
|21|rules|True|114.46 ms|3||||
|22|rules|True|137.31 ms|4||||
|23|rules|True|120.09 ms|4||||
|24|rules|True|154.99 ms|4||||
|25|rules|True|98.34 ms|1||||
|26|rules|True|115.62 ms|3||||
|27|rules|True|115.7 ms|3||||
|28|rules|True|116.09 ms|3||||
|29|rules|True|127.59 ms|3|||conditional unavailable-item acceptance|
|30|rules|True|155.59 ms|3||||
|31|rules|True|152.42 ms|4||||
|32|rules|True|87.78 ms|1||||
|33|rules|True|116.33 ms|3||||
|34|rules|True|140.13 ms|4||||
|35|rules|True|133.41 ms|3||||
|36|rules|True|118.19 ms|4||||
|37|rules|True|117.91 ms|3||||
|38|rules|True|138.42 ms|4||||
|39|rules|True|67.0 ms|1||||
|40|rules|True|114.6 ms|3||||
