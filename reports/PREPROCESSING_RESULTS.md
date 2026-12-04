# Preprocessing results — Downtown Berkeley

**Handoff status: ready for exit forecasting; operational interpretation remains conditional.**

Scope: `DBRK`, 2023-01-01 through 2025-12-31. Sources are the official BART hourly
origin–destination archive. SHA256 hashes are in [source_manifest.json](source_manifest.json).
The target is recorded exits at Downtown Berkeley, not station entries, latent demand,
onboard occupancy, or directional train loads.

## Audit results

| Year | Raw system OD rows | DBRK OD rows | Observed DBRK hours | Recorded DBRK exits |
|---|---:|---:|---:|---:|
| 2023 | 8,690,367 | 238,674 | 7,620 | 1,653,937 |
| 2024 | 8,939,603 | 243,962 | 7,775 | 1,753,523 |
| 2025 | 9,143,257 | 250,912 | 7,811 | 1,916,692 |

- **26,773,227 raw records** audited across the three files.
- No null raw fields, negative/fractional counts, invalid dates/hours, conflicting OD
  keys or exact duplicates were found. Inputs were chronological.
- All source counts were positive; no explicit zero-count records were present.
- The selected source subset contains **733,548 OD rows** and reconciles exactly to
  the aggregated station total.
- Same-station trips are retained and separately flagged in the hourly table:
  18,819 exits in 2023, 17,580 in 2024 and 23,136 in 2025. Their operational meaning
  is not established; do not automatically treat them as train passengers.
- The full calendar has **26,304 hourly bins**: 23,206 with DBRK records, 2,482 with
  system records but none at DBRK, and 616 with no system records. No entire calendar
  date is absent systemwide, but that does not establish complete hourly reporting.

### Missing-hour policy

Unknown hours remain NaN. They are not filled with zero, interpolated, forward-filled
or deleted from the audit table. Model-ready files omit rows lacking a target or any
required lag. Consequently, metrics describe this complete-case sample, not all hours
of operation. Overnight and quiet periods may be underrepresented. Confirm the source
reporting convention before producing an alternative zero-filled version.

### Unresolved source reconciliation

**December 4 follow-up:** [Monthly reconciliation investigation](RECONCILIATION.md)
confirms unchanged source downloads and identifies a late-2025 coverage shift at
DBRK. Tap and Ride coverage is a plausible, unconfirmed explanation for much of the
systemwide change through November. December and the earlier residual remain open.
Use that investigation for the latest evidence and meeting discussion.

The downloaded hourly counts sum to **51,841,276 system exits in 2024** and
**54,507,357 in 2025**. BART's [ridership reports page](https://www.bart.gov/about/reports/ridership)
lists **50,656,380** and **55,610,841** annual passenger trips respectively.
These totals are different. We have not established whether revisions, extraction
scope, accounting conventions or missing reporting explain the discrepancy. We did
**not** rescale records to force agreement. The pipeline verifies internal consistency;
it does not certify external completeness. Teammates should flag this limitation in
the final report and seek reconciliation before making systemwide volume claims.

## Splits and features

| Split | Window | Calendar bins | Observed targets | Model-ready rows |
|---|---|---:|---:|---:|
| Train | 2023-01-01 to 2024-09-30 | 15,336 | 13,431 | 12,106 |
| Validation | 2024-10-01 to 2024-12-31 | 2,208 | 1,964 | 1,846 |
| Reserved test | 2025-01-01 to 2025-12-31 | 8,760 | 7,811 | 7,360 |

Features are calendar variables and counts at 48-, 168- and 336-hour lags, plus the
mean of the exact corresponding hour over four previous weeks. All four weekly
values must be available. The full calendar is built **before** lagging, so missing
rows cannot accidentally turn an observation lag into a different time interval.

Forecasts are issued at 00:00 for the next 24 hourly bins, with an assumed 24-hour
delay after an observation hour ends. The 48-hour minimum lag satisfies that contract
for every hour. Live publication timing is unverified. No contemporaneous system
counts or coverage flags are predictors. See the [field dictionary](../docs/DATA_DICTIONARY.md).

## Development findings and simple benchmarks

![Observed exit patterns and coverage](figures/development_profile.png)

In the **2023–2024 development period**, the largest weekday mean among observed
hours is at 08:00 (about **672 exits/hour**), followed by 09:00 (about **594**).
These are destination exit-hour patterns, not departure peaks or inferred crowding.
The training-only 99.5th-percentile threshold is **874 exits/hour**; higher training
observations are listed for review and retained, because real events can create spikes.

The following benchmarks use the **same 1,846 eligible validation rows**:

| Predictor | MAE (exits/hour) | RMSE (exits/hour) | OSR² |
|---|---:|---:|---:|
| Constant training mean | 152.03 | 203.31 | 0.000 |
| Same hour one week before | 67.66 | 128.17 | 0.603 |
| Training mean by weekday and hour | **62.68** | **117.46** | **0.666** |

This gives the modeling team a useful benchmark: a complex model must be compared
with the weekday/hour pattern, not just a constant. These are **validation results**;
no final test scores have been computed. The 2025 annual counts above are source-audit
totals, not model selection evidence.

## Verification performed

Six behavioral tests cover cross-chunk deduplication, conflicting keys, invalid/sorted
inputs, preservation of unknown hours, calendar-aligned lags, forecast information
availability and future-data isolation. The saved-data validator independently
reconstructs station-hour totals from the OD subset, checks split memberships,
feature completeness, hourly continuity and lag values. All checks passed.

## What this handoff does not establish

It does not establish actual train capacity, service frequencies, directional load,
waiting time, or causal effects of changing service. The proposal's train-frequency
analysis needs additional assumptions or corridor data. All test outcomes remain
reserved for final evaluation. Source checks, derived data, scripts and documentation
are provided so teammates can inspect and reproduce the work.
