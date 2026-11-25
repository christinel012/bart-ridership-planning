"""Development-only profiles and validation baselines; no test performance analysis."""
import json
import os
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
os.environ.setdefault('MPLCONFIGDIR', str(ROOT / '.mplconfig'))
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd


def main():
    out = ROOT / 'reports'
    (out / 'figures').mkdir(exist_ok=True)
    frame = pd.read_csv(ROOT / 'data/processed/station_hourly.csv', parse_dates=['timestamp']).set_index('timestamp')
    train = pd.read_csv(ROOT / 'data/processed/train.csv')
    valid = pd.read_csv(ROOT / 'data/processed/validation.csv')
    mean = train.exits.mean()
    group = train.groupby(['day_of_week', 'hour']).exits.mean()
    by_group = pd.Series([group.get((d, h), mean) for d, h in zip(valid.day_of_week, valid.hour)])
    baseline_rows = []
    for name, predictions in [('training_mean', np.full(len(valid), mean)),
                              ('same_hour_last_week', valid.lag_168h),
                              ('training_weekday_hour_mean', by_group)]:
        errors = valid.exits.to_numpy() - np.asarray(predictions)
        baseline_rows.append(dict(model=name, split='validation', n=len(valid),
                                  mae=np.abs(errors).mean(), rmse=np.sqrt(np.square(errors).mean()),
                                  osr2=1 - np.square(errors).sum() / np.square(valid.exits - mean).sum()))
    pd.DataFrame(baseline_rows).to_csv(out / 'validation_baselines.csv', index=False, float_format='%.4f')
    dev = frame.loc[frame.split.ne('test')]
    fig, axes = plt.subplots(1, 2, figsize=(11, 4), layout='constrained')
    for weekend, label in [(0, 'Weekdays'), (1, 'Weekends')]:
        values = dev.loc[dev.is_weekend.eq(weekend)].groupby('hour').exits.mean()
        axes[0].plot(values.index, values.values, marker='o', markersize=3, label=label)
    axes[0].set(title='Downtown Berkeley: observed exit profiles', xlabel='Source clock hour', ylabel='Mean exits per observed hour', xticks=range(0,24,3))
    axes[0].legend(frameon=False)
    coverage = pd.crosstab(dev.hour, dev.coverage_status, normalize='index')
    coverage.reindex(columns=['observed_station_records','no_station_records','no_system_records'], fill_value=0).plot.bar(
        stacked=True, ax=axes[1], color=['#247b85','#e4ad42','#b9bec8'], width=0.9)
    axes[1].set(title='Coverage by hour (no zero imputation)', xlabel='Source clock hour', ylabel='Fraction of calendar hours')
    axes[1].legend(['Station records', 'No station records', 'No system records'], fontsize=8, frameon=False,
                   loc='upper center', bbox_to_anchor=(0.5, -0.18), ncol=3)
    fig.suptitle('Development data only: 2023–2024 · Missing hours excluded from exit means', fontsize=11)
    fig.savefig(out / 'figures/development_profile.png', dpi=160)
    plt.close(fig)
    print(pd.DataFrame(baseline_rows).to_string(index=False))


if __name__ == '__main__':
    main()
