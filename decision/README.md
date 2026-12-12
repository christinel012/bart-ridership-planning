# Decision analysis for Downtown Berkeley

See [Report_section.md](Report_section.md) for assumptions, methods and findings. The analysis allocates extra passenger-assistance shifts using the six team forecasts. Assistance demand is simulated from recorded exits. The prototype can reuse engine.js and the generated data.json.

## Reproduce

Use Python 3.12, the repository's Python requirements and Node.js 24. For a complete data-to-model-to-decision workflow, see the [root README](../README.md). From the repository root, with the Python environment activated, run the following commands.

    python -m pip install -r requirements.txt
    cd decision
    python prepare_decision.py
    node engine.js
    node checks.js
    node audit_behavior.js
    python verify.py

Inputs come from ../data/hourly.csv, ../data/folds.csv and both test prediction files under ../modeling_outputs. Checks refer to the supplied October 2024 through September 2025 test windows. The preparation script builds plans.json and data.json locally. The engine saves locked_plans.json for 360 planning days before loading the replay data. The 359 complete days enter policy comparisons.

## Outputs

- results.csv compares policies at 12 staff-hours. Filter group to All for pooled estimates.
- daily.csv contains individual decisions and modeled shortfalls.
- sensitivity.csv varies one assumption at a time. Filter scenario to Agent shifts = 4 for the 16-hour results.
- weekly_intervals.csv reports paired calendar-week bootstrap intervals. Positive gains favor forecasts over the weekday/weekend policy.

ChatGPT assisted with implementation, verification, analysis and drafting.

The presentation follow-up audit saves `behavior_audit.json`: repeatability, outcome isolation, feasible allocations, unchanged stored forecasts, and a worked example at two budgets.
