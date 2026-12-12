# Team 6 final submission

Submit **report/final_report.pdf** as the team report, plus **submission/Team6_code_and_prototype.zip** as supplementary material (or give course staff access to this repository). The report has five main-text pages; references and the reproduction appendix follow. Deadline supplied by course staff: December 18, 2026, 11:59 p.m. Pacific.

## Open the prototype

Double-click `BART_Team6.html` in a browser. It works offline without installation. It is a historical planning replay, not a live forecasting service. The saved forecasts, assumed service parameters and deterministic allocation rule produce the recommendation. Actual passenger counts enter evaluation only; they are embedded in the file and are not securely hidden.

## Reproduce the analysis

Use Python 3.12 and Node.js 24. From the repository root:

```sh
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt -r requirements-modeling.txt
python reproduce.py
```

On Windows, activate with `.venv\Scripts\activate`. No API keys or npm packages are needed. For raw-data reconstruction, use `python reproduce.py --from-raw`. Raw downloads are about 95 MiB; URLs and SHA-256 hashes are in `notes/source_manifest.json`. Prepared data are included, so raw downloads are optional. Dependency installation requires network access.

For a faster check using supplied forecasts, run `python reproduce.py --saved-predictions`. That checks prepared data, regenerates decision results and the behavior audit, independently verifies allocations, rebuilds/checks both HTML files, runs prototype tests, and regenerates report tables/figure. It does **not** validate model retraining. See `notes/REPRODUCIBILITY.md` for previous full-retraining evidence.

Runs overwrite generated outputs. Use a separate copy to compare regenerated outputs against supplied files; small floating-point differences can occur across environments.

## Build report and ZIP

With LaTeX installed:

```sh
cd report
latexmk -pdf -interaction=nonstopmode -halt-on-error final_report.tex
cd ..
python package_submission.py
```

The ZIP includes code, prepared data, forecasts, decision results, offline prototype, documentation, report source/PDF, and a SHA-256 file manifest. Raw caches, virtual environments, Git history and generated intermediate decision JSONs are excluded. The manifest records the base commit and hashes the working-tree snapshot, including uncommitted report changes. Packaging does not commit, push or deploy.

## GitHub handoff

Repository: https://github.com/christinel012/bart-ridership-planning

The repository is public and can be supplied directly to course staff. The supplementary ZIP is an alternative for local reproduction. The Pages demo alone is not a substitute for the analysis code. Prototype: https://christinel012.github.io/bart-ridership-planning/

Before submission, the team should review the assumptions, limitations, AI disclosure and author list. The report deliberately retains the negative finding: lower forecast error does not establish improved staffing under the tested scenarios. No operational BART savings are claimed.

## Changes following presentation feedback

- Defined the allocation choice set, exact budgets and all decision baselines in the report and prototype.
- Explained repeated-input determinism, scenario changes versus retraining, and why different forecasts can yield the same plan.
- Added `decision/audit_behavior.js` with saved evidence in `behavior_audit.json`.
- Added `reproduce.py`, report asset generation and `package_submission.py`.
- Corrected handoff wording: the `timestamp + 25 hours <= fit_time` rule excludes the last **24** hourly timestamps in a nominal half-open training window.
- Kept model settings, test windows and the decision objective unchanged.

BART data attribution and AI disclosure appear in the root README and report.
