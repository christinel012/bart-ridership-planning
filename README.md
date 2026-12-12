# BART exits and passenger-assistance staffing — Team 6

Forecast hourly recorded exits at Downtown Berkeley (`DBRK`) and compare hypothetical passenger-assistance staffing policies under a common budget. Assistance demand/capacity are assumptions, not observed data. This is not an operational train-scheduling tool.

## Final submission

- [Final report PDF](report/final_report.pdf) and [LaTeX source](report/final_report.tex).
- [Submission and reproduction instructions](SUBMISSION.md).
- Run `python reproduce.py` for the full pipeline, or add `--saved-predictions` for decision/prototype replay.
- Run `python package_submission.py` to build the supplementary ZIP locally. Nothing is pushed automatically.

## Start here

- [Modeling handoff](notes/HANDOFF.md): folds, timing, and teammate deliverables.
- [Initial EDA](notes/EDA.md): development-period patterns and coverage.
- [Data dictionary](notes/DATA_DICTIONARY.md) and [source limitations](notes/SOURCE_QUALITY.md).
- [Modeling results](reports/MODELING_RESULTS.md) and [decision results](decision/Report_section.md).
- [Live interactive prototype](https://christinel012.github.io/bart-ridership-planning/).

## Layout

```text
data/
  hourly.csv                  Calendar-indexed data, Jan 2023–Sep 2025
  feature_columns.json        Approved predictors
  folds.csv                   Rolling train/evaluation boundaries
  hourly_coverage.csv          Audit and eligibility flags
  test_planning_inputs.csv     Test-day features only, before outcomes are revealed
  test_outcomes.csv            Actual exits, for evaluation after planning
  raw/                        Local source cache, ignored by Git
notes/                        Explanations, EDA, provenance and handoff
prepare_data.py                Rebuild data/EDA; select_fold helper
download_data.py               Fetch and checksum sources
test_data.py                   Data-contract and output checks
requirements.txt
config.json
run_modeling.py                Validation search, test refits and prediction exports
requirements-modeling.txt     Additional modeling dependencies
modeling_outputs/             Saved settings, forecasts and accuracy metrics
decision/                     Allocation engine, checks, sensitivity and results
BART_Team6.html               Self-contained prototype source and embedded data
docs/index.html               Identical prototype copy served by GitHub Pages
build_prototype.py            Rebuild/check both HTML copies from current inputs
decision/prototype.template.html  Editable interface template
test_prototype.py             Assembly and output checks
```

## Load data for modeling

Run from this repository's root:

```python
import json
import pandas as pd
from prepare_data import select_fold

data = pd.read_csv('data/hourly.csv', index_col='timestamp', parse_dates=['timestamp'])
features = json.load(open('data/feature_columns.json'))
folds = pd.read_csv('data/folds.csv').set_index('fold')
train, validation = select_fold(data, folds.loc['validation_1'], scope='staffing_hours')
X_train, y_train = train[features], train['exits']
X_validation, y_validation = validation[features], validation['exits']
```

`staffing_hours` selects 08:00–19:00, the primary forecasting scope for the proposed staffing prototype. Use `complete_staffing_days` for comparing daily staffing plans and `all_hours` for supplementary forecasts. Compare models on identical timestamps. Flags and targets are not predictors.

## Prototype: select a test day before revealing outcomes

```python
from prepare_data import select_planning_day

planning = pd.read_csv('data/test_planning_inputs.csv',
                       index_col='timestamp', parse_dates=['timestamp'])
available_dates = sorted(planning.loc[planning.planning_day_ready, 'date'].unique())
day = select_planning_day(planning, available_dates[0])
X_day = day[features]  # Predict using the model fitted for day['fold'].iloc[0].
# Choose and save a staffing allocation before loading data/test_outcomes.csv.
```

The day selector depends only on available features. The separate outcome file is for the reveal/evaluation step, never a decision input. These files contain no trained predictions. See the [handoff](notes/HANDOFF.md) for the exact sequence and assistance-demand assumptions. Requests, staff capacity, staffing costs and budgets are not observed in the source; do not treat all exits as assistance requests.

## Reproduce and check

Use **Python 3.12** and **Node.js 24**. Node is needed for the decision engine only; a modern browser is sufficient to run the prototype. No API keys or paid services are required. Run the commands below from the repository root. They overwrite generated outputs, so use a separate checkout when comparing against the submitted results.

### 1. Install the analysis dependencies

```sh
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt -r requirements-modeling.txt
```

On Windows, use `py -3.12 -m venv .venv` and `.venv\Scripts\activate` instead. The two requirements files pin the main analysis packages. See [verification notes](notes/REPRODUCIBILITY.md) for the tested environment and comparison results.

### 2. Check prepared data, or rebuild from raw sources

The committed CSVs are sufficient to train the models. Check them with:

```sh
python -m unittest test_data -v
```

To additionally reproduce preprocessing and EDA from official raw inputs:

```sh
python download_data.py
python prepare_data.py
python -m unittest test_data -v
```

Approximately 95 MiB of raw files are downloaded, cached in ignored `data/raw/`, and checksum-verified against the source manifest. Network access is required only for dependency installation and uncached source downloads.

### 3. Reproduce model selection and test predictions

```sh
python run_modeling.py
```

This reruns the declared validation search, freezes selected settings, refits each method at both test block starts, and exports four files under `modeling_outputs/`: `selected_settings.json`, `metrics.csv`, `test_predictions_for_planning.csv`, and `test_predictions.csv`. Random seeds are fixed. Use the planning export for recommendations and the outcome-bearing export only for retrospective evaluation. This is reproduction of the declared search, not permission to change settings based on test scores.

### 4. Reproduce staffing decisions and sensitivity analysis

```sh
cd decision
python prepare_decision.py
node engine.js
node checks.js
node audit_behavior.js
python verify.py
cd ..
```

Preparation generates `plans.json` and `data.json` from model exports and historical training data. The engine writes `locked_plans.json` before replay, then regenerates `results.csv`, `daily.csv`, and `sensitivity.csv`. The independent Python verification checks allocations and regenerates `weekly_intervals.csv` using a seeded calendar-week bootstrap. These scripts must run from `decision/` because their file paths are relative to that folder.

### 5. Rebuild and run the prototype

From the repository root, after generating model predictions:

```sh
python build_prototype.py
python build_prototype.py --check
python -m unittest test_prototype -v
```

The builder regenerates decision data from current CSVs in temporary storage, inserts that data and `decision/engine.js` into `decision/prototype.template.html`, validates JavaScript syntax with Node, and updates both HTML copies. It does not retrain models or overwrite decision result tables. `--check` writes nothing and fails if either HTML is stale. If Node is not on PATH, pass `--node /absolute/path/to/node`.

Edit the interface template or `decision/engine.js`, then rebuild; do not manually edit generated HTML. The current preparation contract expects six models, 360 planning days, and 359 full replays. A changed study scope requires updating preparation checks and interface wording too.

Open [the hosted demo](https://christinel012.github.io/bart-ridership-planning/), or double-click `BART_Team6.html`. The local file works without a server or internet. It contains the HTML/CSS interface, JavaScript decision code and embedded historical data; there is no separate backend. `docs/index.html` is the deployed copy, served from `main/docs` by GitHub Pages.

Demo sequence: select October 5, 2024, choose four four-hour agent shifts (16 staff-hours), then click **Lock plan & reveal outcomes**. The weekday/weekend and weekday/hour forecast allocations show 54 modeled uncovered requests versus 78 for the morning-first allocation. Explore **Compare policies** and **Stress test** afterward.

The HTML contains precomputed forecasts; it does not train models in the browser. After regenerating forecasts, run the builder to refresh it. Building locally does not commit, push or deploy: GitHub Pages updates only after you publish the changed `docs/index.html` to `main`. Actual outcomes are present in the file for replay but excluded from the planning calculation, rather than securely inaccessible to a user inspecting the source.

## Key rules

- Exclude zero targets; preserve blanks as unknown. Never silently replace blanks with zero.
- Keep the hourly calendar intact before lags. Retain positive spikes.
- Use three rolling validation folds, then two non-overlapping six-month tests. See [dates](data/folds.csv) and [usable counts](notes/fold_summary.csv).
- Fit at each block start with the preceding 12 months and available labels only. Update lag features daily; freeze model settings before testing.
- EDA ends September 2024. Prior work scored a baseline on Oct–Dec 2024 and inspected aggregate 2025 source quality; disclose this history rather than claiming a pristine holdout.

## Attribution and AI disclosure

Source: Bay Area Rapid Transit, [ridership reports](https://www.bart.gov/about/reports/ridership), [hourly OD archive](https://afcweb.bart.gov/ridership/origin-destination/), and [station abbreviations](https://api.bart.gov/docs/overview/abbrev.aspx). Exact URLs/checksums: [source manifest](notes/source_manifest.json). Retain BART attribution when sharing derived data.

AI assistance was used for preprocessing code, automated checks, EDA, and documentation. Automated checks were executed; team members remain responsible for reviewing assumptions and conclusions and disclosing AI use in course deliverables.
