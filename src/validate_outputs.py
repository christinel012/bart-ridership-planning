"""Check saved artifacts independently before committing or passing them to modeling."""
import json
from pathlib import Path
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]


def main():
    audit = json.loads((ROOT / 'reports/audit.json').read_text())
    f = pd.read_csv(ROOT / 'data/processed/station_hourly.csv', parse_dates=['timestamp']).set_index('timestamp')
    od = pd.read_csv(ROOT / 'data/processed/station_destination_od.csv.gz')
    assert f.index.is_unique and f.index.is_monotonic_increasing
    assert (f.index.to_series().diff().dropna() == pd.Timedelta(hours=1)).all()
    assert not od.duplicated(['date', 'hour', 'origin', 'destination']).any()
    assert od.destination.eq(audit['config']['station']).all()
    rebuilt = od.groupby(['date', 'hour']).exits.sum()
    rebuilt.index = pd.to_datetime(rebuilt.index.get_level_values(0)) + pd.to_timedelta(rebuilt.index.get_level_values(1), unit='h')
    np.testing.assert_allclose(f.exits.dropna().values, rebuilt.reindex(f.exits.dropna().index).values)
    assert int(f.exits.sum()) == int(od.exits.sum()) == sum(x['station_exit_total'] for x in audit['years'])
    assert f.loc[f.coverage_status.ne('observed_station_records'), 'exits'].isna().all()
    assert (f.exits.dropna() >= 0).all()
    for lag in [48, 168, 336]:
        np.testing.assert_allclose(f[f'lag_{lag}h'], f.exits.shift(lag), equal_nan=True)
    for split in ['train', 'validation', 'test']:
        saved = pd.read_csv(ROOT / f'data/processed/{split}.csv', parse_dates=['timestamp']).set_index('timestamp')
        expected = f.loc[f.split.eq(split) & f.eligible_for_model]
        assert saved.index.equals(expected.index)
        assert not saved[audit['features'] + ['exits']].isna().any().any()
        assert len(saved) == audit['split_summary'][split]['model_ready_hours']
    train = f.loc[f.split.eq('train')]
    assert train.index.max() < f.loc[f.split.eq('validation')].index.min()
    assert f.loc[f.split.eq('validation')].index.max() < f.loc[f.split.eq('test')].index.min()
    print(f'PASS: {len(od):,} station OD records reconcile to {len(f):,} calendar hours; splits, missingness, lags, and totals agree.')


if __name__ == '__main__':
    main()
