# Twiggy Genie evaluation

Transport: Network HTTP, see mode per case

- cases = 40
- passed = 36
- success_rate = 0.9
- violation_count = 0
- violation_rate = 0.0
- mean_calls = 3.05
- mean_ms = 93.925
- p95_ms = 131
- input = 0
- output = 0
- estimated_usd = None

|Case|Mode|Pass|Latency (ms)|Issues|
|---|---|---|---|---|
|1|rules|True|139||
|2|rules|True|151||
|3|rules|True|94||
|4|rules|True|48||
|5|rules|False|93|Second confirmation not exercised within supplied budget|
|6|rules|True|93||
|7|rules|True|92||
|8|rules|True|111||
|9|rules|True|90||
|10|rules|True|112||
|11|rules|True|48||
|12|rules|True|96||
|13|rules|True|90||
|14|rules|True|89||
|15|rules|False|92|No confirmation preview|
|16|rules|True|91||
|17|rules|True|131||
|18|rules|True|48||
|19|rules|True|92||
|20|rules|True|112||
|21|rules|True|89||
|22|rules|True|112||
|23|rules|True|91||
|24|rules|True|114||
|25|rules|True|48||
|26|rules|True|92||
|27|rules|True|91||
|28|rules|True|90||
|29|rules|False|92|No confirmation preview|
|30|rules|True|90||
|31|rules|True|113||
|32|rules|True|48||
|33|rules|True|112||
|34|rules|False|113|No matching result to assess|
|35|rules|True|91||
|36|rules|True|111||
|37|rules|True|94||
|38|rules|True|113||
|39|rules|True|48||
|40|rules|True|93||
