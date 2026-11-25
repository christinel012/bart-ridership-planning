# Team 6: preprocessing handoff

## What is complete

- Official 2023–2025 hourly OD files downloaded and checksummed.
- All rows audited; DBRK destination records aggregated to an hourly calendar.
- Unknown hours preserved, full coverage report exported, no outlier clipping.
- Forecast-safe lag/calendar features, fixed chronological splits and three simple
  validation benchmarks prepared.
- Unit tests and independent output-reconciliation checks pass.

Read [the results](../reports/PREPROCESSING_RESULTS.md) before using the model-ready CSVs.
The team can proceed with **exit forecasting** now. Translating these forecasts into
directional train-frequency decisions still needs explicitly justified assumptions.

## Next steps

| Teammate | Starting files | Next deliverable |
|---|---|---|
| Zhiyang Jiang — data | `reports/audit.json`, `coverage_gaps.csv`, source manifest | Review missing/zero semantics, reconcile annual-total discrepancy, confirm station scope |
| Liriel Wang — models | `train.csv`, `validation.csv`, `feature_columns.json` | Chronological CV for regression/CART/forest; validation metrics and predictions in the shared format |
| Christine Li — decisions | Modeling predictions plus `station_hourly.csv` | Define a station-exit demand proxy or expand to corridor OD flows; compare policies without treating exits as train loads |
| Zixin Guo — robustness | Coverage flags, high-count review, tests | Sensitivity to missing-hour treatment, timing, same-station trips and cost/capacity assumptions |
| Yikai Gu — dashboard | Prediction exports, results report, profile chart | Display forecasts/policy outputs, include unknown-hour indicators and assumptions |

## Decisions to agree before final evaluation

1. Keep DBRK as the initial prediction target, or regenerate for a different selected station.
2. Resolve/document missing versus zero. Do not silently modify the common dataset.
3. Choose a directional/corridor mapping for decisions, or explicitly restrict the
   demonstration to a hypothetical station-demand proxy.
4. Confirm the next-day 00:00 issue time and assumed 24-hour data-availability lag.
5. Keep the 2025 test set untouched for model/feature selection. Data coverage checks
   have already included 2025; no test performance has been computed.

## Suggested message to paste into the team chat

> Preprocessing is ready on main. Please start with the README
> and reports/PREPROCESSING_RESULTS.md. We have 12,106 training, 1,846 validation and
> 7,360 reserved test rows for Downtown Berkeley exits, with calendar and lag features.
> Use feature_columns.json to select predictors; other audit fields can leak outcomes.
> Missing hours remain unknown. The simple weekday/hour benchmark has validation
> MAE 62.68 exits/hour. Please use the common splits and leave 2025 for final evaluation.
> We still need to review the annual-total discrepancy and agree how exits will map
> to the simplified train-frequency decision scenario.

## GitHub workflow

The preprocessing handoff is committed on main. Before sharing additional commits,
check for teammates' changes and coordinate edits to shared files. Commit code, small
derived datasets, results, and documentation; raw full-system inputs and virtual environments are ignored.
Update the results report when regenerating data. Do not commit credentials or cached
raw inputs. Keep the BART attribution in the README.
