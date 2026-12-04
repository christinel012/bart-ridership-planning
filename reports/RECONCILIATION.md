# Investigation of the hourly–monthly mismatch

Investigation date: December 4, 2026. No modeling targets, splits or features were changed.

## Conclusion

The mismatch is reproducible between official BART sources. It is not explained by
our station aggregation, a recently changed download, or simply comparing calendar
and fiscal years. The strongest current hypothesis is differing payment coverage
after Tap and Ride began on August 20, 2025. **BART has not confirmed that the hourly
archive excludes these trips.** A smaller pre-existing discrepancy and additional
March/December 2025 discrepancies remain unexplained.

## Checks completed

1. Re-downloaded 2024 and 2025 hourly files. Both SHA256 hashes match the saved
   November 25 source manifest exactly. The original downloads are not stale
   relative to the server copies retrieved for this investigation.
2. Downloaded all 24 official monthly OD matrices for calendar years 2024–2025.
   Compared the `Total Trips` sheet, not average weekdays or fiscal-year figures.
   Matrix row sums and column sums reconcile exactly to each monthly grand total.
3. Matched Downtown Berkeley using `DBRK` in hourly data and `BK` in monthly data.
   Compared destination totals on both sides.
4. The 2024 monthly totals sum exactly to the webpage's 50,656,380. The 2025
   monthly files sum to 55,610,787, versus 55,610,841 on the webpage: only 54 trips
   apart. That tiny publication difference cannot explain our 1.10M annual gap.
5. Checked same-station trips and overnight counts. Removing a positive trip
   category cannot resolve the months in which hourly counts are already lower.
   Same-station trips do not account for the entire DBRK gap even when excluded
   from both sources. No data were removed to force a match.

## Annual comparison

Gap = hourly minus monthly, with the monthly total as percentage denominator.

| Year / scope | Hourly files | Monthly matrices | Gap | Gap % |
|---|---:|---:|---:|---:|
| 2024 system | 51,841,276 | 50,656,380 | +1,184,896 | +2.34% |
| 2024 DBRK | 1,753,523 | 1,739,900 | +13,623 | +0.78% |
| 2025 system | 54,507,357 | 55,610,787 | −1,103,430 | −1.98% |
| 2025 DBRK | 1,916,692 | 1,977,620 | −60,928 | −3.08% |

The annual percentages conceal a larger late-2025 divergence at the selected station.

## Payment-coverage hypothesis

BART's [August snapshot](https://www.bart.gov/sites/default/files/2025-09/202508%20Monthly%20Ridership%20Snapshot.pdf)
dates the launch of Tap and Ride to August 20 and reports 123,360 trips for that partial
month. Subsequent snapshots report payment-specific totals.

| Month | Hourly minus monthly, system | Published Tap and Ride | Sum of those two quantities |
|---|---:|---:|---:|
| Aug 2025 | −14,327 | 123,360 | +109,033 |
| Sep 2025 | −322,808 | 430,084 | +107,276 |
| Oct 2025 | −416,157 | 528,642 | +112,485 |
| Nov 2025 | −378,063 | 479,455 | +101,392 |
| Dec 2025 | −626,871 | 555,356 | −71,515 |

From August through November, adding published Tap and Ride trips leaves a residual
similar to the roughly +90,000 to +110,000 monthly system gap seen in 2024 and most
early-2025 months. This is **consistent with** missing payment coverage in the hourly
source. It is not an exact reconciliation or proof of the source's inclusion rules.
December does not fit that simple explanation. BART also reports a Next Generation
Clipper rollout on December 10, but that timing alone does not establish the cause.
March 2025 also has an unusually small pre-launch residual (+16,779).

The November snapshot reports 4,409,060 total trips while the monthly matrix has
4,409,065. We retain each source's stated value rather than silently harmonize them.
Similarly, Tap totals can differ by a few trips across later snapshots. These small
revisions are distinct from the much larger discrepancy under investigation.

## Implications for this project

- Continue to describe the target as **recorded exits in the hourly source**, with
  uncertain coverage of total passenger demand.
- DBRK's monthly gap changes from roughly +1% in early 2025 to **−7.29% in September,
  −8.50% in October, −8.66% in November and −13.02% in December**. This is material
  for interpreting the 2025 test period and any service-capacity analysis.
- Do not distribute monthly differences across hours or multiply hourly test targets
  to force agreement. The missing trips' hourly/station composition is unknown.
- Freeze the existing split. Ask the GSI whether to retain 2025 with an explicit
  coverage-change limitation and pre-specified before/after-launch diagnostics,
  or revise the study window for data-quality reasons before final evaluation.
  Do not select a window based on which model scores best.
- These are source-quality comparisons involving aggregated test-period outcomes,
  not a final model evaluation. Disclose this inspection when discussing the holdout.

## Suggested explanation for the GSI

“We traced the discrepancy to differences between the official hourly and monthly
sources. The current hourly files match our saved downloads exactly, and the monthly
matrices agree closely with BART's annual totals. The late-2025 divergence coincides
with Tap and Ride, and its published volume explains much of the change through
November, although the source's coverage rules and December discrepancy remain
unconfirmed. We have preserved the original observations. Would you recommend
keeping 2025 with explicit coverage limitations and period diagnostics, or changing
the evaluation window before testing?”

## Reproduce and inspect

Download these archives into `data/raw/reconciliation/` as `monthly-2024.zip` and
`monthly-2025.zip`, respectively:

- https://www.bart.gov/sites/default/files/2025-02/ridership_2024.zip
- https://www.bart.gov/sites/default/files/2026-02/ridership_OD_2025.zip

With pandas and openpyxl installed, run `python src/reconcile_monthly.py`.
The script checks matrix arithmetic and creates `reports/monthly_reconciliation.csv`
and `reports/reconciliation_sources.json`. The latter lists exact snapshot URLs
for the transcribed payment figures and SHA256 hashes for the monthly archives.
The comparison uses the saved hourly audit table, whose original aggregation is
independently checked by `src/validate_outputs.py`. All original model-ready files
remain unchanged. Nothing has been committed or pushed for this investigation.
