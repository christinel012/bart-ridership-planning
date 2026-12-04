"""Compare saved hourly totals with BART monthly OD matrices, without altering targets.

Download the two ZIPs listed in reports/RECONCILIATION.md into data/raw/reconciliation/.
Requires pandas and openpyxl (the monthly XLSX reader).
"""
import hashlib
import io
import json
import zipfile
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
MONTHLY_URLS = {
    2024: 'https://www.bart.gov/sites/default/files/2025-02/ridership_2024.zip',
    2025: 'https://www.bart.gov/sites/default/files/2026-02/ridership_OD_2025.zip',
}
# Transcribed from the named monthly snapshots. These are diagnostic published
# payment totals, NOT imputed hourly observations or corrected modeling targets.
TAP = {'2025-08': 123360, '2025-09': 430084, '2025-10': 528642,
       '2025-11': 479455, '2025-12': 555356}
SNAPSHOTS = {
    '2025-08': 'https://www.bart.gov/sites/default/files/2025-09/202508%20Monthly%20Ridership%20Snapshot.pdf',
    '2025-09': 'https://www.bart.gov/sites/default/files/2025-10/September-2025-Ridership-Snapshot.pdf',
    '2025-10': 'https://www.bart.gov/sites/default/files/2025-11/202510%20Monthly%20Ridership%20Snapshot.pdf',
    '2025-11': 'https://www.bart.gov/sites/default/files/2025-12/202511%20Monthly%20Ridership%20Snapshot.pdf',
    '2025-12': 'https://www.bart.gov/sites/default/files/2026-01/202512%20Monthly%20Ridership%20Snapshot.pdf',
}


def main():
    h = pd.read_csv(ROOT / 'data/processed/station_hourly.csv')
    assert h.station.eq('DBRK').all(), 'This diagnostic uses BK, the monthly code for DBRK.'
    h['year_month'] = h.date.str[:7]
    records, sources = [], []
    for year, url in MONTHLY_URLS.items():
        path = ROOT / f'data/raw/reconciliation/monthly-{year}.zip'
        with path.open('rb') as file:
            sha = hashlib.file_digest(file, 'sha256').hexdigest()
        sources.append({'year': year, 'url': url, 'sha256': sha})
        with zipfile.ZipFile(path) as archive:
            for month in range(1, 13):
                name = f'Ridership_{year}{month:02d}.xlsx'
                d = pd.read_excel(io.BytesIO(archive.read(name)), sheet_name='Total Trips', header=None)
                # Header rows vary across months. Select labels, never fixed offsets.
                header_idx = d.index[d[0].astype(str).str.startswith('Exit Station')].item()
                codes = d.loc[header_idx].iloc[1:51].astype(str).tolist()
                station_rows = d.loc[d[0].astype(str).isin(codes)]
                total_row = d.loc[d[0].eq('Grand Total')].iloc[-1]
                assert len(set(codes)) == len(station_rows) == 50
                matrix = station_rows.iloc[:, 1:51].apply(pd.to_numeric)
                # Blank XLSX cells contribute nothing to the published totals.
                assert matrix.sum().sum() == total_row.iloc[-1]
                assert (matrix.sum(axis=1).to_numpy() == station_rows.iloc[:, -1].to_numpy()).all()
                assert (matrix.sum(axis=0).to_numpy() == total_row.iloc[1:51].to_numpy()).all()
                bk = d.loc[d[0].eq('BK')]
                assert len(bk) == 1
                key = f'{year}-{month:02d}'
                subset = h.loc[h.year_month.eq(key)]
                records.append({'month': key,
                    'hourly_system': int(subset.system_exits.sum()),
                    'monthly_system': int(total_row.iloc[-1]),
                    'hourly_dbrk': int(subset.exits.sum()),
                    'monthly_dbrk': int(bk.iloc[0, -1]),
                    'published_tap_and_ride': TAP.get(key, 0),
                    'hourly_same_station_dbrk': int(subset.same_station_exits.sum()),
                    'monthly_same_station_dbrk': int(bk.iloc[0, codes.index('BK') + 1])})
    r = pd.DataFrame(records)
    for scope in ['system', 'dbrk']:
        r[f'{scope}_gap'] = r[f'hourly_{scope}'] - r[f'monthly_{scope}']
        r[f'{scope}_gap_pct'] = 100*r[f'{scope}_gap']/r[f'monthly_{scope}']
    r['system_gap_plus_published_tap'] = r.system_gap + r.published_tap_and_ride
    r['dbrk_gap_excluding_same_station_from_both'] = r.dbrk_gap - r.hourly_same_station_dbrk + r.monthly_same_station_dbrk
    r.to_csv(ROOT / 'reports/monthly_reconciliation.csv', index=False, float_format='%.4f')
    (ROOT / 'reports/reconciliation_sources.json').write_text(json.dumps(
        {'monthly_archives': sources, 'tap_snapshot_urls': SNAPSHOTS,
         'note': 'Tap totals are a diagnostic hypothesis check, not a data correction.'}, indent=2)+'\n')
    print(r[['month','system_gap_pct','dbrk_gap_pct','system_gap_plus_published_tap']].to_string(index=False))


if __name__ == '__main__':
    main()
