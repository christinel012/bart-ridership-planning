# Modeling handoff

## Scope and ownership

Christine owns preprocessing, initial EDA, and shared folds. Modeling teammates own fitting/predictions; decision analysis owns staffing assumptions and allocation; the prototype integrates their outputs. No trained models or staffing optimization are included here.

The proposed decision is additional passenger-assistance staffing in shifts 08–12, 12–16 and 16–20. Agree this revised scope with the team/GSI. The observed target is **recorded hourly exits**, not assistance requests, boarding demand, or train occupancy.

## Clarification following Ricky's feedback

The raw data identify origin, destination, hour and trip count. Summing records whose destination is DBRK over all origins gives the observed hourly exit target. Models learn to predict that target from calendar and historical exit features; there is no separate assistance-demand measurement.

Not every exiting passenger needs assistance. The decision teammate should separately specify an assumed assistance-request rate `q`, existing assistance capacity `b_h` (requests/hour), extra-agent capacity `c` (requests/agent-hour), and daily additional staff-hour budget `B`. None of these are observed in the BART data. Keep them as clearly labeled scenario inputs, not new measured columns in the cleaned data.

One proposed formulation is `estimated_requests_h = q * predicted_exits_h`, with shift allocation `n_s` in {0,1,2}, `4 * sum(n_s) <= B`, and an objective minimizing `sum(max(0, estimated_requests_h - b_h - c*n_shift(h)))`. This assumes each hour's unmet demand is lost/unserved, without queue carryover. The decision teammate owns adopting or revising that assumption and testing sensitivity. A dollar cost or penalty is not required when using a fixed staff-hour budget. If used, dollar costs also require a source or explicit assumption.

After revealing actual exits, use `q * actual_exits` only as a **simulated** realized assistance-demand proxy. It remains unobserved assistance demand, even though exits are observed. Restrict interpretation to assistance associated with exiting passengers, rather than all station assistance needs.

## Inputs and masks

Use `data/hourly.csv`, `data/feature_columns.json`, and `data/folds.csv`. See the executable example in the README. The main CSV preserves blank targets/features: use `select_fold`, rather than assuming every row is model-ready.

- Primary scope `staffing_hours`: all eligible hours 08–19. Training can use an eligible hour even if another hour on the same day is missing.
- Scope `complete_staffing_days`: only the 12 planning hours on days when every one has positive targets and complete features. Use for daily policy comparisons; report excluded days.
- Scope `all_hours`: supplementary 24-hour prediction analysis.

Compare every model on the same selected timestamps. Eligibility is retrospective, not a predictive feature. Missingness and complete-case selection can bias the evaluated population.

Zero targets are excluded per GSI feedback. Current raw files contain no explicit zero OD counts, so none are newly removed. Blanks remain unknown. Historical zeros are masked before lag construction; the calendar is never compressed. No imputation, clipping of spikes, or target rescaling is applied.

## Rolling evaluation

Dates implement the GSI's structure as a practical team convention, not exact mandated dates. All ends in `folds.csv` are exclusive.

| Fold | Nominal training | Evaluation |
|---|---|---|
| validation_1 | Jan–Dec 2023 | Jan–Mar 2024 |
| validation_2 | Apr 2023–Mar 2024 | Apr–Jun 2024 |
| validation_3 | Jul 2023–Jun 2024 | Jul–Sep 2024 |
| test_1 | Oct 2023–Sep 2024 | Oct 2024–Mar 2025 |
| test_2 | Apr 2024–Mar 2025 | Apr–Sep 2025 |

1. Compare at least three substantively different model types and predictive baselines on all validation folds. Select settings with a declared criterion such as pooled MAE; report each fold too.
2. Fit encoders/scalers, feature selection and all learned transformations within each training fold only.
3. Freeze model choices, hyperparameters, features and decision assumptions before tests. Refit from scratch at each block start on its trailing 12-month training window.
4. Keep fitted weights fixed within each block; update historical lag inputs for each daily forecast. This is daily forecasting evaluated over six months, not a forecast issued six months ahead.
5. First-test outcomes can enter the second test's training history once available. Do not use first-test scores to retune. Score each test hour once; report both blocks separately and pooled.

Tests do not overlap; training windows intentionally overlap. Counts by scope are in [fold_summary.csv](fold_summary.csv). Monthly coverage is in [coverage_by_month.csv](coverage_by_month.csv).

## Forecast availability contract

All daily forecasts are issued at 00:00 in the source's local calendar labels. Assume an outcome becomes available 24 hours after its hour ends. Actual BART publication latency is unverified; this is a retrospective simulation.

Lags are 48, 168 and 336 hours. The four-week same-hour mean requires all values at lags 168/336/504/672. No future observations or incomplete weekly averages are used.

At fitting, only include training labels satisfying `timestamp + 25 hours <= fit_time`. The helper removes the last 25 calendar bins from each nominal training window accordingly. Earlier history outside a training window may supply lag features; it is not future information.

## Modeling deliverables

Start with linear regression, a regression tree, and a random forest; include last-week counts and training-only weekday/hour means as baselines. All models use the common masks. Old MAE 62.68 and the former split counts are superseded.

Deliver a prediction table with `timestamp`, `forecast_issue_time`, `fold`, `model`, `predicted_exits`, `actual_exits`, and `eligible_staffing_day`. Require finite, nonnegative predictions; declare any common prediction-clipping rule. Include MAE/RMSE by fold and pooled, selected settings, and reproducible fitting code. Actual exits are for retrospective evaluation only.

Decision analysis consumes predictions to choose staff; only afterward should actual exits be used to calculate hypothetical policy outcomes. Compare fixed and forecast-based policies under identical budgets and assistance-rate/capacity assumptions. Test sensitivity. Policy baselines are separate from prediction baselines.

## Prototype data: plan first, reveal afterward

Use `data/test_planning_inputs.csv` before planning and `data/test_outcomes.csv` only after the allocation is fixed. Both cover the test windows only, at hours 08–19. They do not contain predictions; the modeling teammate supplies those.

1. Populate the day selector from planning inputs where `planning_day_ready=True`. This flag requires 12 complete feature rows and uses no current-day target or outcome-based eligibility.
2. Call `select_planning_day` (example in README). Select the model fitted for that day's `fold`; predict using only the feature-list columns. `shift`, `fold`, and readiness fields are routing metadata, not predictors.
3. Set the assistance/capacity/budget assumptions and produce the staffing plan. Keep actual exits hidden and out of the decision function. Lock/save the chosen allocation and scenario parameters before revealing outcomes.
4. Load the outcome table, join on `fold` and `timestamp`, and show observed exits and simulated policy outcomes. Never turn a missing actual into zero. Report hourly scores only where actual targets exist; compare full-day staffing policies only when all 12 actuals exist. Report exclusions separately.
5. If outcomes are incomplete, the planning step is still valid, but a full-day policy score is unavailable. Do not filter the initial day selector using outcome completeness.

This is a held-out historical-day planning simulation: the information available before the selected day determines the recommendation. It is not an optimization using already-known actual demand. A genuinely future-date option would require updated historical data to supply lag features; this archive alone cannot support current live forecasts. The helper rejects dates outside its test windows.

Label assumptions prominently. Test-day sliders are exploratory; the report's main evaluation must use pre-specified assumptions. Avoid selecting only visually favorable days for reported performance.

## Limits and prior exposure

- September 2025's DBRK hourly/monthly gap is about −7.29%; no correction is fabricated. See [SOURCE_QUALITY.md](SOURCE_QUALITY.md).
- Same-station trips remain included; counts do not measure unique customers or assistance requests.
- Source date/hour labels are timezone-naive. Repeated/missing DST civil hours cannot be independently resolved; lags follow source calendar bins.
- Prior work evaluated a baseline on Oct–Dec 2024, now in test_1. It is not fully unseen. Disclose this and avoid further choices based on its scores; test_2 is the later prediction-performance block. Aggregate 2025 source quality was also previously inspected.
- The EDA uses pre-test development outcomes, including validation periods; it is exploratory development work, not a claim that validation is untouched.
- This refresh does not train models, commit, or push changes.
