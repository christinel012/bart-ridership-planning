# Data dictionary

Raw rows: `date, hour, origin, destination, exits` (headerless). Filter destination DBRK and sum origins. Remove exact duplicate key/value records; fail on conflicting duplicates, invalid counts, malformed codes, or unsorted timestamps. Reindex to a complete hourly calendar before lags.

## data/hourly.csv

| Column | Meaning |
|---|---|
| timestamp | Unique hourly source date/hour label; no timezone offset |
| station, date | DBRK and calendar date; identifiers |
| forecast_issue_time | Midnight of target day |
| exits | Positive recorded hourly exits; target, blank if unknown/excluded zero |
| hour | 0–23 |
| day_of_week | Monday=0 through Sunday=6 |
| month | 1–12 |
| is_weekend | Saturday/Sunday indicator |
| is_us_federal_holiday | US federal/observed holiday indicator; not BART service calendar |
| time_index_days | Days since Jan 1, 2023 |
| hour_sin, hour_cos | Cyclic hour encoding, period 24 |
| dow_sin, dow_cos | Cyclic weekday encoding, period 7 |
| lag_48h, lag_168h, lag_336h | Recorded positive exits exactly that many calendar hours earlier |
| mean_same_hour_previous_4_weeks | Mean of lags 168/336/504/672; all four required |
| eligible_hour | Positive target and all predictors present; selection only |
| staffing_hour | Hour 08–19 inclusive; selection only |
| eligible_staffing_day | All 12 staffing hours have positive targets and complete features; selection only |

**Only `feature_columns.json` columns are predictors.** Targets, identifiers, timing and eligibility fields are not predictors. Complete-day eligibility depends on realized outcomes and is only a retrospective evaluation mask. CSV blanks load as NaN; flags load as booleans. Never replace all blanks with zero.

## data/hourly_coverage.csv

Audit table adds `coverage_status` (observed station records / no station records / no system records), `zero_target_excluded`, `target_observed` (positive target after exclusions), and `features_complete`. None are predictors. Record presence cannot establish that a station-hour includes every real trip.

## data/folds.csv

`fold`, `evaluation_role`, `train_start`, `train_end_exclusive`, `evaluation_start`, `evaluation_end_exclusive`, `fit_time`. Starts inclusive, ends exclusive. `select_fold` also enforces label availability at fit time. A timestamp may be evaluated in an earlier fold and become training history later.

## data/test_planning_inputs.csv — before the decision

All test-window hours 08–19, including rows with missing predictors. Contains `timestamp`, `fold`, `station`, `date`, `forecast_issue_time`, approved predictors, and:

- `shift`: 08-12, 12-16 or 16-20, derived from the target hour; allocation routing only.
- `features_complete`: approved predictors are present for this hour.
- `planning_day_ready`: all 12 planning-hour predictor rows are complete. Does not use current-day actual exits.

Use `select_planning_day` to select a ready day; predict with feature-list columns only. No current-day targets or outcome-based masks appear in this file. Lagged exits are historical predictors available under the issue-time assumption. A file containing multiple dates is not a live feed: route the selected day only to the prediction/decision function.

## data/test_outcomes.csv — reveal/evaluation only

Contains `timestamp`, `fold`, `date`, `actual_exits`, `target_observed`, and `outcome_day_complete` (all 12 actual exits available and positive). Join on `fold` and `timestamp` after locking the recommendation. Missing actuals are blank, never zero. Outcome completeness must not determine the planning-day selector.

These remain recorded exit outcomes. Assistance-request rates, staff capacity, existing capacity, staff-hour budgets, and any costs are separate hypothetical decision inputs, not measured fields or inferred labels supplied by preprocessing.
