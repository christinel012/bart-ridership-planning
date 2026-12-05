# BART exits and passenger-assistance staffing — Team 6

Forecast hourly recorded exits at Downtown Berkeley (`DBRK`) and compare hypothetical passenger-assistance staffing policies under a common budget. Assistance demand/capacity are assumptions, not observed data. This is not an operational train-scheduling tool.

## Start here

- [Modeling handoff](notes/HANDOFF.md): folds, timing, and teammate deliverables.
- [Initial EDA](notes/EDA.md): development-period patterns and coverage.
- [Data dictionary](notes/DATA_DICTIONARY.md) and [source limitations](notes/SOURCE_QUALITY.md).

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

Python 3.11+; locally checked with Python 3.12.

```sh
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python download_data.py
python prepare_data.py
python -m unittest test_data -v
```

Windows activation: `.venv\Scripts\activate`. Prepared CSVs work without raw downloads. Approximately 95 MiB of raw files are cached locally and checksum-verified. These commands do not train models.

## Key rules

- Exclude zero targets; preserve blanks as unknown. Never silently replace blanks with zero.
- Keep the hourly calendar intact before lags. Retain positive spikes.
- Use three rolling validation folds, then two non-overlapping six-month tests. See [dates](data/folds.csv) and [usable counts](notes/fold_summary.csv).
- Fit at each block start with the preceding 12 months and available labels only. Update lag features daily; freeze model settings before testing.
- EDA ends September 2024. Prior work scored a baseline on Oct–Dec 2024 and inspected aggregate 2025 source quality; disclose this history rather than claiming a pristine holdout.

## Attribution and AI disclosure

Source: Bay Area Rapid Transit, [ridership reports](https://www.bart.gov/about/reports/ridership), [hourly OD archive](https://afcweb.bart.gov/ridership/origin-destination/), and [station abbreviations](https://api.bart.gov/docs/overview/abbrev.aspx). Exact URLs/checksums: [source manifest](notes/source_manifest.json). Retain BART attribution when sharing derived data.

AI assistance was used for preprocessing code, automated checks, EDA, and documentation. Automated checks were executed; team members remain responsible for reviewing assumptions and conclusions and disclosing AI use in course deliverables.
