# BART ridership planning — Team 6

Forecast hourly ridership and examine simplified train-frequency decisions for IEOR 242A.

## Preprocessing handoff: ready for modeling

**Start here:** [Results and caveats](reports/PREPROCESSING_RESULTS.md) ·
[Data dictionary and forecasting contract](docs/DATA_DICTIONARY.md) ·
[Next steps by teammate](docs/TEAM_HANDOFF.md)

The first release covers **Downtown Berkeley (`DBRK`), 2023–2025**.
The target is **hourly recorded passenger exits**, not boarding demand or train occupancy.
Missing source hours remain unknown; they are not silently converted to zero.
Three full official origin–destination files were audited. The small processed files
are committed so teammates can begin without downloading the approximately 95 MiB raw inputs.

| Split | Dates | Model-ready rows |
|---|---|---:|
| Training | Jan 1, 2023 – Sep 30, 2024 | 12,106 |
| Validation | Oct 1 – Dec 31, 2024 | 1,846 |
| Reserved test | Jan 1 – Dec 31, 2025 | 7,360 |

Dates describe split windows; initial lag warm-up and missing observations reduce usable rows.
**Do not tune on the test set.** Test outcomes have undergone data-quality checks only.

## Use the cleaned data

Requires Python 3.11+ (verified with Python 3.12).

```sh
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python src/validate_outputs.py
python -m unittest discover -s tests -v
```

On Windows activate with `.venv\Scripts\activate` instead.

```python
import json
import pandas as pd

features = json.load(open('data/processed/feature_columns.json'))
train = pd.read_csv('data/processed/train.csv', parse_dates=['timestamp'])
validation = pd.read_csv('data/processed/validation.csv', parse_dates=['timestamp'])
X_train, y_train = train[features], train['exits']
X_validation, y_validation = validation[features], validation['exits']
```

Use the **explicit feature list**, not every numeric column in the audit table.
Choose categorical/calendar encoding and any scaling using training data only.
Add your modeling library to a separate modeling requirements file or a reviewed update.

## Reproduce from official raw data

From the repository root, run:

```sh
python src/download_data.py
python src/preprocess.py
python src/report.py
python src/validate_outputs.py
python -m unittest discover -s tests -v
```

The downloader caches inputs in `data/raw/`. Network access is needed only for uncached inputs.
Source URLs, sizes and SHA256 checksums are recorded in [the source manifest](reports/source_manifest.json).
`config.json` records the scope and split boundaries. Do not change those boundaries after
examining test performance. Changing station/years regenerates outputs; review the handoff
and README numbers when doing so.

## Files

| Location | Purpose |
|---|---|
| `data/processed/train.csv`, `validation.csv`, `test.csv` | Complete-case modeling rows, with target and approved predictors |
| `data/processed/station_hourly.csv` | Full calendar, coverage flags, features and audit-only fields |
| `data/processed/station_destination_od.csv.gz` | Small source subset retaining origins for later corridor investigation |
| `reports/audit.json`, `coverage_gaps.csv` | Counts, validation checks and unknown hours |
| `reports/validation_baselines.csv` | Simple benchmarks on validation only |
| `src/` | Reproducible download, preprocessing, reporting and checks |
| `tests/` | Tests for chunk-boundary duplicates, missingness, chronology and leakage |

![Development-only hourly profile and coverage](reports/figures/development_profile.png)

## Source and attribution

Bay Area Rapid Transit: [Ridership reports](https://www.bart.gov/about/reports/ridership),
[hourly OD archive](https://afcweb.bart.gov/ridership/origin-destination/), and
[official station abbreviations](https://api.bart.gov/docs/overview/abbrev.aspx).
BART links a Creative Commons Attribution notice on its ridership page; retain this
attribution for derived data. This repository does not grant a separate license to BART data.

**Known limitation:** hourly-file system totals do not exactly reconcile to the published
2024/2025 annual summaries. See the results report; the cause is unresolved.

## AI assistance

OpenAI Codex assisted with source retrieval, preprocessing code, automated checks,
baseline calculations, charts and documentation. The scripts were executed on official
records; no synthetic records were substituted for real data. Team members should review
and understand the assumptions and results before incorporating them into submitted work.
