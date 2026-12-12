# Reproducibility verification

Checked December 10, 2026 against committed project revision `f465529`. Analysis was run in a separate copy of committed files; submitted outputs and the deployed prototype were not overwritten.

## Environment

- Python 3.12.16, macOS ARM64.
- A fresh virtual environment without inherited system packages.
- Installed both `requirements.txt` and `requirements-modeling.txt` from PyPI.
- NumPy 2.3.5, pandas 2.2.3, matplotlib 3.11.2, scikit-learn 1.8.0.
- Node.js 24.22.3 for decision analysis; no npm dependencies.
- Exact installed Python packages, including transitive dependencies: [verified-environment.txt](verified-environment.txt).

To use that dependency snapshot in a Python 3.12 virtual environment, run `python -m pip install -r notes/verified-environment.txt`. Availability on other operating systems depends on the packages' supported wheels; other platforms were not tested.

## Checks performed

1. All 11 preprocessing and saved-output tests passed in the fresh environment.
2. Ran `run_modeling.py` in full: all validation candidates, selection, both test refits, prediction exports and test scoring.
3. All six methods' selected settings and the validation-selected default matched the submitted settings.
4. Regenerated `metrics.csv` matched with maximum numerical difference approximately 5.7e-12. Both prediction exports matched with maximum numerical difference approximately 3.0e-11. Comparison tolerance was 1e-9 absolute/relative. Differences are floating-point noise, not meaningful changes in predictions or scores.
5. Regenerated decision inputs from the freshly retrained predictions, ran the JavaScript engine and checks, and ran the independent Python allocation verification and seeded weekly bootstrap. `results.csv`, `daily.csv`, `sensitivity.csv`, and `weekly_intervals.csv` matched within the same tolerance.

The fresh-environment check started from committed prepared data. It did not redownload the full raw archive or rerun raw preprocessing in this pass; those steps are documented in the root README and were audited during preprocessing. Generated artifacts were kept in temporary storage for comparison, not substituted for submitted files.

## Prototype source and build boundary

`BART_Team6.html` is source code: HTML/CSS for the interface, JavaScript for interaction and allocation, and embedded JSON for historical inputs. `docs/index.html` is the same file served by GitHub Pages. No backend, credentials, external libraries or separate data fetch are needed to open it locally.

The deployment check confirmed its decision engine matches `decision/engine.js`, its forecast values match modeling outputs, and its embedded data match regenerated `decision/data.json` within floating-point precision. The deployed planning, reveal, comparison and sensitivity controls were exercised in the browser.

The automated assembly step is now `python build_prototype.py`. It regenerates data from model exports using `decision/prepare_decision.py` in temporary storage and combines it with `decision/engine.js` and `decision/prototype.template.html`. Both HTML copies are generated from the same text. `python build_prototype.py --check` detects stale output without modifying files. Three prototype assembly/output tests accompany the builder. No commit, push or deployment occurs during a build.

The template was extracted from the supplied prototype without altering the interface or decision behavior. Rebuilt data match the original submitted HTML within floating-point precision; the engine and interface remain the same. Changes to the number of models or study dates require corresponding changes to the preparation contract and interface text.

## Final submission check — December 11, 2026

Extracted the supplementary ZIP to a separate temporary directory and ran the new `reproduce.py` entry point with full model fitting, using the existing isolated Python 3.12 environment described above and Node 24. All 14 Python tests, JavaScript decision checks, new behavior audit, independent Python allocation/bootstrap verification, prototype rebuild/staleness check and report-asset generation passed. All selected model configurations matched. Model predictions and seven result CSVs matched the supplied outputs within 1e-9 absolute/relative tolerance; exact row counts and maximum differences are in [final_submission_verification.json](final_submission_verification.json).

This pass began with the prepared data included in the ZIP; it did not redownload/reprocess raw sources or create another dependency environment. The updated explanatory interface text passed assembly and JavaScript syntax checks. A fresh browser preview was blocked by the available browser tool's local-file URL policy; the previously tested interactive logic was unchanged. The report PDF was compiled and all six pages visually inspected (five main pages plus references/appendix).
