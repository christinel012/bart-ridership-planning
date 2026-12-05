# Source quality and provenance

Source: [BART hourly OD archive](https://afcweb.bart.gov/ridership/origin-destination/), annual 2023–2025 files. Exact URLs, bytes and SHA256 values are in [source_manifest.json](source_manifest.json). Raw downloads remain local in `data/raw/`. Prepared data end September 2025; [source_audit.json](source_audit.json) retains full raw-year audits.

All source rows undergo schema, duplicate, chronology and count validation. Absent records create unknown hourly targets; raw null fields fail schema validation. Positive counts are never scaled to match another source.

## Previously investigated hourly/monthly mismatch

Official monthly `Total Trips` matrices reconcile internally. Fresh hourly downloads matched saved hashes. The mismatch persists between sources, rather than being fixed by redownloading or correcting aggregation.

| Year | Hourly DBRK | Monthly DBRK | Difference |
|---|---:|---:|---:|
| 2024 | 1,753,523 | 1,739,900 | +0.78% |
| 2025 | 1,916,692 | 1,977,620 | −3.08% |

These annual figures are historical source QA, not the shortened modeling window. August/September 2025 station gaps are approximately −1.97%/−7.29%, so ending in September does not eliminate the limitation in test_2.

Different payment coverage after the August 20, 2025 Tap and Ride launch is a hypothesis. Published payment volumes explain much of the systemwide change through November but not December. **BART has not confirmed exclusion of these trips from the hourly archive.** Do not distribute monthly differences over hours or rescale targets.

[Monthly comparisons](monthly_reconciliation.csv) and [source URLs/checksums](reconciliation_sources.json) are retained historical evidence, including months outside the current study. They are not modeling inputs or new test-period EDA. The old investigation code remains in the backup/Git history; current preprocessing does not require it.

## Interpretation

- Target: recorded exits, with uncertain total-passenger coverage.
- Missingness varies by hour; complete-day policy evaluation excludes incomplete days.
- Same-station trips remain included. Exits do not establish assistance requests or staff effectiveness.
- Actual data publication lag is unverified; the 24-hour assumption supports a retrospective prototype only.
- Prior Oct–Dec 2024 baseline scoring and aggregate 2025 QA must be disclosed. Changing folds does not erase earlier exposure.
- This refresh adds no model scores or ridership-pattern EDA for test periods.

Earlier code/data/notes were backed up outside the repository before cleanup. New data and EDA can be rebuilt from hourly sources; monthly QA snapshots remain separately attributed historical evidence.
