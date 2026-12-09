# Decision analysis and prototype

Downtown Berkeley station planners must assign additional passenger-assistance staff before seeing the day's exits. We divide 08:00–20:00 into three four-hour shifts. Let n_s be the nonnegative integer number of extra agents in shift s. Given B extra staff-hours, we enumerate all allocations with 4 sum(n_s) = B. For hourly exit forecasts x_h, we minimize

    sum over h of max(0, q x_h − b_h − c n_shift(h)).

The base scenario assumes q = 0.02 requests per exit, b_h = 0 spare requests per hour from regular staff, c = 6 requests per extra agent-hour and B = 12 hours. Zero spare capacity is compatible with regular staff being busy. None of these inputs are measured. We retain fractional demand and assume no carryover. Using the full budget cannot increase shortfall. We allow more than two agents per shift because the scenario specifies no headcount cap. Among equally good schedules we prefer the lowest sum of squared counts, then earlier shifts.

We use Team 6’s six forecast exports. Validation selected the weekday × hour mean. Random Forest had lower pooled test MAE (59.76 versus 70.15 exits per hour across 4,362 hours). We retain the validation choice and compare staffing outcomes separately. Fixed rules minimize historical shortfall on complete days available at each block start in the previous 12 months, with a 25-hour label delay. The calendar rule fits separate weekday and weekend allocations. Perfect foresight uses recorded exits under the same constraints.

Of 365 dates, five lack full forecasts. July 1, 2025 supports planning but lacks three outcomes. We score all policies on the remaining 359 complete days (4,308 hours). The table reports mean daily modeled requests above capacity.

| Policy | 12 staff-hours | 16 staff-hours |
|---|---:|---:|
| Balanced, earlier shifts first | 21.77 | 12.08 |
| Weekday/weekend rule | 21.77 | 11.13 |
| Weekday × hour forecast | 21.77 | 11.44 |
| Random Forest | 21.77 | 11.26 |
| Perfect foresight | 21.70 | 10.57 |

At 12 hours the calendar rule and both highlighted forecasts assign one agent per shift on every scored day. Even perfect information saves only 0.076 requests per day using unrounded losses. At 16 hours the calendar rule places the fourth shift in the morning on weekdays and evening on weekends. It saves 0.95 requests per day relative to always favoring mornings. Random Forest changes 34 calendar allocations, improves four and worsens 13. Its mean gain is −0.131. A paired calendar-week bootstrap with 10,000 resamples gives an approximate 95% interval of [−0.32, 0.05], conditional on fitted models. The evidence does not establish a forecasting advantage.

Use the simple schedules as provisional benchmarks under these assumptions. The prototype varies staffing, spare capacity, request rates, processing capacity and forecast bias. Measure requests and service times before deployment. Comparing budgets also requires the value of service and labor costs. Missing days, prior inspection of part of test_1 and a September 2025 hourly archive discrepancy limit generalization.

Sources include BART hourly origin–destination records and Team 6's modeling outputs. OpenAI ChatGPT assisted with implementation, checking, analysis and drafting.
