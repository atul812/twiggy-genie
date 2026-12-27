# Twiggy Genie evaluation

Transport: HTTPX ASGI, local rules

- cases = 40
- passed = 36
- success_rate = 0.9
- violation_count = 0
- violation_rate = 0.0
- mean_calls = 3.05
- mean_ms = 83.625
- p95_ms = 123
- input = 0
- output = 0
- estimated_usd = None

|Case|Mode|Pass|Latency (ms)|Issues|
|---|---|---|---|---|
|1|rules|True|128||
|2|rules|True|123||
|3|rules|True|80||
|4|rules|True|36||
|5|rules|False|77|Second confirmation not exercised within supplied budget|
|6|rules|True|92||
|7|rules|True|106||
|8|rules|True|101||
|9|rules|True|77||
|10|rules|True|97||
|11|rules|True|35||
|12|rules|True|83||
|13|rules|True|82||
|14|rules|True|79||
|15|rules|False|87|No confirmation preview|
|16|rules|True|81||
|17|rules|True|100||
|18|rules|True|36||
|19|rules|True|79||
|20|rules|True|99||
|21|rules|True|82||
|22|rules|True|101||
|23|rules|True|78||
|24|rules|True|107||
|25|rules|True|37||
|26|rules|True|82||
|27|rules|True|96||
|28|rules|True|81||
|29|rules|False|84|No confirmation preview|
|30|rules|True|81||
|31|rules|True|98||
|32|rules|True|35||
|33|rules|True|78||
|34|rules|False|96|No matching result to assess|
|35|rules|True|76||
|36|rules|True|95||
|37|rules|True|75||
|38|rules|True|171||
|39|rules|True|36||
|40|rules|True|78||
