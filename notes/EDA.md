# Initial data exploration

Only January 2023–September 2024 outcomes are explored here. No model fitting or test-period prediction scoring is performed. This period includes validation outcomes; it is not an untouched validation sample after exploratory review.

![Development-period EDA](EDA.png)

- Calendar hours: 15,336; positive observed targets: 13,431; unknown/excluded targets: 1,905.
- Mean 220.3, median 203.0, 95th percentile 592.0, maximum 1393 exits per observed hour.
- The weekday mean peaks at 08:00 (672.9 recorded exits). Calendar patterns motivate hour and weekday features; they do not establish staffing need.
- Missingness varies by hour. Unrecorded hours are unknown, not zero; complete-case results describe observed, usable hours. Monthly means use observed hours, so changing coverage can affect comparisons.
- Large counts are retained. No clipping, scaling, imputation, or learned outlier threshold is applied globally.

Underlying values: [hourly profile](eda_hourly.csv), [monthly summary](eda_monthly.csv), [distribution](eda_distribution.csv). Fold-specific eligibility is in [fold_summary.csv](fold_summary.csv). Historical monthly source discrepancies are documented separately in [SOURCE_QUALITY.md](SOURCE_QUALITY.md).
