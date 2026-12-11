# IEOR 242A modeling results

The target is recorded hourly exits at BART's Downtown Berkeley station (DBRK) for the 12 hours from 08:00 through 19:59. The forecasts support the passenger-assistance staffing simulation.

## Results and recommendation

Use the **weekday × hour mean** as the validation-selected default for the staffing simulation. It had the lowest pooled validation MAE and RMSE. **Random Forest** was the strongest fitted model in validation and had the lowest MAE in both test blocks. On the pooled test it reduced MAE by **10.39 exits per hour (14.8%)** relative to the weekday × hour mean, the strongest simple baseline. The later `test_2` block showed a similar gap (55.80 vs. 66.04 MAE). Include Random Forest as a comparison in the downstream simulation and keep the validation-selected default when presenting the pre-test recommendation.

| Method | Validation MAE | Validation RMSE | Test MAE | Test RMSE |
| --- | ---: | ---: | ---: | ---: |
| Weekday × hour mean | **57.81** | **89.81** | 70.15 | 113.32 |
| Same hour last week | 67.82 | 109.73 | 73.45 | 127.18 |
| Linear Regression | 122.67 | 168.43 | 64.27 | 102.18 |
| CART | 71.44 | 102.74 | 67.21 | 106.42 |
| Random Forest | 65.35 | 97.46 | **59.76** | **98.79** |
| Gradient Boosting | 80.93 | 115.81 | 61.29 | 99.74 |

Each method was scored on the same hours. The validation folds had 1,092, 1,074 and 1,092 hours (3,258 pooled). The test folds had 2,184 and 2,178 hours (4,362 pooled). Errors are in exits per hour. Pooled metrics use individual hourly errors across the corresponding folds. The CSV contains every fold's MAE, RMSE and sample size. [Metrics](../modeling_outputs/metrics.csv)

## Methods

The baselines use the training mean for the same weekday and hour, or the observed value at lag 168 hours. The fitted models are ordinary least squares, a squared-error regression tree, a random forest and gradient-boosted regression trees. Only approved features were eligible. For linear regression, the search compared the numeric representation with a fold-fitted categorical calendar encoding. Tree models searched tree complexity and, where applicable, feature sampling or boosting settings. The search selected each method's setting by pooled validation MAE, with pooled RMSE breaking exact ties. Settings, feature lists and candidate scores were saved before the test refits. [Feature allowlist](../data/feature_columns.json) · [Selected settings](../modeling_outputs/selected_settings.json)

`select_fold` applies the staffing-hour mask, rolling 12-month training windows and label availability at each block start. Under the assumed 24-hour publication lag after an hour ends, a training label is usable at `timestamp + 25 hours`. The models were refit from scratch at each test start using the frozen settings. Available `test_1` outcomes can enter the `test_2` training window. Model weights stay fixed within a block and historical feature values update at each day's midnight issue time. [Folds](../data/folds.csv) · [Handoff](../notes/HANDOFF.md)

Training and scoring use the common complete-feature mask and positive observed targets. Planning uses feature availability only. The run keeps positive spikes, uses no imputation and clips negative predictions to zero before scoring or export. Actual exits stay blank when unavailable.

## Staffing and dashboard handoff

| Test block | Calendar hours | Forecast hours per method | Planning-ready days | Full backtest days |
| --- | ---: | ---: | ---: | ---: |
| `test_1` | 2,184 | 2,184 | 182 | 182 |
| `test_2` | 2,196 | 2,181 | 178 | 177 |
| Total | 4,380 | 4,365 | 360 | 359 |

- Use `test_predictions_for_planning.csv` to populate the dashboard and choose a staffing allocation. Select one fold, date and model with `planning_day_ready=True`. Each such selection gives all 12 predictions. The five other dates have partial forecasts. Across those dates, 15 hours lack approved features and have no predictions. The planning file contains forecasts and routing metadata. [Planning forecasts](../modeling_outputs/test_predictions_for_planning.csv)
- Save the allocation and scenario inputs before opening `test_predictions.csv`. The evaluation file adds `actual_exits` and `eligible_staffing_day` after joining by fold and timestamp. Use `eligible_staffing_day=True` for full-day backtesting. One planning-ready day has three blank actuals, so it contributes nine hours to the forecast scores and is excluded from full-day backtesting. [Retrospective predictions](../modeling_outputs/test_predictions.csv)

## Data limits

Prior work scored a baseline on October–December 2024, now part of `test_1`, and inspected aggregate 2025 source quality. The earlier baseline exposure limits how independently `test_1` can confirm performance. In September 2025 the hourly archive recorded about 7.29% fewer DBRK exits than the monthly source. The modeled target follows the hourly archive as supplied. Feature and target gaps can make complete-case scores and full-day backtests unrepresentative of all hours or days. Source timestamps are timezone-naive, and actual publication latency remains unverified. [Source quality](../notes/SOURCE_QUALITY.md) · [BART ridership reports](https://www.bart.gov/about/reports/ridership)

The staffing team should review the assistance-request rate, existing capacity, extra staff capacity and staff-hour budget as scenario inputs. Performance on recorded exits alone cannot measure staffing effectiveness. [Handoff](../notes/HANDOFF.md)

## Reproduce

From the repository root with Python 3.12 and the prepared CSVs supplied in the repository:

```sh
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements-modeling.txt
python -m unittest test_data -v
python run_modeling.py
```

The run writes four files to `modeling_outputs/`. The existing 11 data checks passed. Output checks confirmed unique fold/timestamp/model keys, common scoring hours, finite nonnegative predictions, and an outcome-free planning schema. Test scores were independently recomputed from the saved CSVs. AI assistance was used to implement, run and document this modeling workflow.
