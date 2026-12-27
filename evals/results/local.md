# Twiggy Genie evaluation

Transport: HTTPX ASGI, local rules

- cases = 40
- passed = 36
- success_rate = 0.9
- violation_count = 0
- violation_rate = 0.0
- mean_calls = 3.1
- mean_ms = 60.5
- p95_ms = 92
- input = 0
- output = 0
- estimated_usd = None

|Case|Mode|Pass|Latency (ms)|Issues|
|---|---|---|---|---|
|1|rules|True|121||
|2|rules|True|97||
|3|rules|True|56||
|4|rules|True|31||
|5|rules|False|59|Second confirmation not exercised within supplied budget|
|6|rules|True|56||
|7|rules|True|73||
|8|rules|True|72||
|9|rules|True|69||
|10|rules|True|92||
|11|rules|True|37||
|12|rules|True|56||
|13|rules|True|57||
|14|rules|True|58||
|15|rules|False|55|No confirmation preview|
|16|rules|True|57||
|17|rules|True|68||
|18|rules|True|30||
|19|rules|True|55||
|20|rules|True|68||
|21|rules|True|57||
|22|rules|True|70||
|23|rules|True|81||
|24|rules|True|68||
|25|rules|True|30||
|26|rules|True|55||
|27|rules|True|56||
|28|rules|True|57||
|29|rules|False|55|No confirmation preview|
|30|rules|True|55||
|31|rules|True|67||
|32|rules|True|30||
|33|rules|True|55||
|34|rules|False|66|No matching result to assess|
|35|rules|True|57||
|36|rules|True|71||
|37|rules|True|56||
|38|rules|True|68||
|39|rules|True|30||
|40|rules|True|69||
