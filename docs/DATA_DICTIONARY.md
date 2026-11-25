# Data dictionary and forecasting contract

## Unit and scope

One row in `station_hourly.csv` is a **source date + source clock hour at DBRK**.
The source has no header: columns are date, hour, origin, destination, exit count.
We sum counts where **destination = DBRK**, including same-origin/destination trips.
Same-station exits are separately tracked; they are not established train passengers.
Counts for origin = DBRK would still be indexed by **destination exit hour**, not Berkeley
entry hour. Do not rename either quantity as observed boarding demand.

Source dates/hours are preserved as naive labels with intended local context
America/Los_Angeles. We do not fabricate UTC instants, split repeated daylight-saving
hours, or infer that missing spring-forward hours represent zero ridership. A 24-bin
calendar is used for label-aligned lags. DST and midnight/service-day conventions are
limitations to review before physical simulation.

## Missingness

| `coverage_status` | Interpretation | `exits` |
|---|---|---|
| `observed_station_records` | At least one OD record ends at DBRK in this hour; not proof that every OD pair is complete | Sum of available counts |
| `no_station_records` | Records exist elsewhere, but none end at DBRK | Blank/NaN, **not zero** |
| `no_system_records` | No OD record anywhere in the system for this hour | Blank/NaN, **not zero** |

All downloaded source counts are positive. Absence may mean zero activity, a closed
station/system, a clock convention, or missing reporting; the public field description
does not distinguish these. No hours are imputed and no calendar hours are dropped
from the audit table. Model-ready CSVs use complete cases, so evaluation is conditional
on observed targets and available predictors and may underrepresent very quiet hours.
Do not turn gaps in a dashboard into zero-valued forecasts or allocate a full-day train
budget as if missing hours did not exist. A future zero-fill sensitivity version must
be explicitly labeled and evaluated separately.

## Forecast timing

Forecast issue time: **00:00 on the target calendar date**, predicting all 24 bins of that
day. For reproducible retrospective evaluation, assume a completed hourly count becomes
usable 24 hours after that hour ends. This is a conservative modeling assumption,
**not a verified BART data publication guarantee**. Same-day and previous-day late-hour
counts cannot be assumed available. Lag 48 hours is the newest count feature, ensuring
every feature source is available at the issue time under this assumption.

An eligible test row may use earlier observed test-period counts as lag inputs, exactly
as a rolling daily forecasting system would. This does not permit training or tuning on
test labels. This is not a single forecast of all 2025 issued at the end of 2024.

## Approved predictors

The authoritative list is `data/processed/feature_columns.json`.

| Field | Meaning |
|---|---|
| `hour` | Source clock hour, 0–23 |
| `day_of_week` | Monday = 0 through Sunday = 6 |
| `month` | Calendar month, 1–12 |
| `is_weekend` | Saturday/Sunday indicator |
| `is_us_federal_holiday` | Observed US federal holiday from pandas calendar; **not** a BART or UC Berkeley service calendar |
| `time_index_days` | Calendar days since Jan 1, 2023 (or first configured year) |
| `hour_sin`, `hour_cos` | Cyclical hour representation, period 24 |
| `dow_sin`, `dow_cos` | Cyclical weekday representation, period 7 |
| `lag_48h` | Exit count at same clock hour two calendar days before |
| `lag_168h`, `lag_336h` | Exit count at same clock hour 7 or 14 days before |
| `mean_same_hour_previous_4_weeks` | Mean at exact lags 168, 336, 504, 672 hours; blank unless all four are observed |

For linear regression, decide whether to one-hot encode hour/weekday/month or use cyclical
terms; using every representation is not mandatory. Fit encoders/scalers/imputers only
within the training fold. Feature engineering here applies no fitted scaling or imputation.

## Target, identifiers and audit-only columns

`exits` is the target; `timestamp`, `date`, `station`, and `forecast_issue_time` are IDs.
`split` labels train/validation/test. `eligible_for_model` requires an observed target and
every approved feature. `target_observed` and `features_complete` explain exclusions.

**Never use these contemporaneous diagnostics as predictors:** `system_exits`,
`system_od_rows`, `system_destination_count`, `contributing_origin_count`,
`same_station_exits`, `coverage_status`, `high_count_review_flag`, `target_observed`,
`features_complete`, or `eligible_for_model`. They depend on source records at/after
the target hour. `high_count_review_flag` uses the training-only 99.5th percentile;
flagged spikes remain in data. No outliers are clipped.

## Shared evaluation and prediction output

Use time-based CV boundaries that keep each calendar day together. Never shuffle rows.
Compare all models on identical validation rows, and reserve 2025 for one final evaluation.
The baseline OSR² denominator is the squared error around the **training target mean**,
not the validation/test mean. MAE and RMSE are in exits/hour.

Recommended teammate prediction export:

```text
timestamp,station,split,model,actual_exits,predicted_exits
```

Keys must be unique within model/split. Document any clipping of negative predictions.
The decision/dashboard teams can join predictions to audit records using timestamp and
station. A source-subset OD count is not a directional train load; a corridor analysis
must explicitly define OD inclusion, path allocation and timing assumptions.
