"""Audit full OD files and prepare an exit-count forecasting dataset, without imputation."""
import json
import os
from pathlib import Path
import numpy as np
import pandas as pd
from pandas.tseries.holiday import USFederalHolidayCalendar

ROOT = Path(__file__).resolve().parent
COLUMNS = ['date', 'hour', 'origin', 'destination', 'exits']
KEY = ['date', 'hour', 'origin', 'destination']
FEATURES = ['hour', 'day_of_week', 'month', 'is_weekend', 'is_us_federal_holiday',
            'time_index_days', 'hour_sin', 'hour_cos', 'dow_sin', 'dow_cos',
            'lag_48h', 'lag_168h', 'lag_336h', 'mean_same_hour_previous_4_weeks']


def clean_block(block):
    """Fail on conflicting OD counts; remove only identical repeated observations."""
    unique = block.drop_duplicates(COLUMNS)
    if unique.duplicated(KEY).any():
        raise ValueError('Conflicting counts for the same date/hour/OD key; manual review required.')
    return unique, len(block) - len(unique)


def read_year(path, year, station, chunksize=500_000):
    parts, selected, codes = [], [], set()
    stats = dict(year=year, input_rows=0, exact_duplicates_removed=0,
                 explicit_zero_rows=0, same_station_rows=0, raw_exit_total=0)
    pending = None
    previous_stamp = None

    def consume(block):
        if block.empty:
            return
        block, duplicates = clean_block(block)
        stats['exact_duplicates_removed'] += duplicates
        stats['explicit_zero_rows'] += int(block.exits.eq(0).sum())
        stats['same_station_rows'] += int(block.origin.eq(block.destination).sum())
        parts.append(block.groupby(['date', 'hour']).agg(
            system_exits=('exits', 'sum'), system_od_rows=('exits', 'size'),
            system_destination_count=('destination', 'nunique')))
        rows = block.loc[block.destination.eq(station)].copy()
        if not rows.empty:
            selected.append(rows)

    with pd.read_csv(path, header=None, names=COLUMNS, chunksize=chunksize,
                     dtype={'date': 'str', 'origin': 'str', 'destination': 'str'}) as reader:
        for block in reader:
            stats['input_rows'] += len(block)
            if block.isna().any().any():
                raise ValueError(f'{year}: null raw value')
            dates = pd.to_datetime(block.date, format='%Y-%m-%d', errors='raise')
            for col in ['hour', 'exits']:
                values = pd.to_numeric(block[col], errors='raise')
                if not np.isfinite(values).all() or not values.eq(values.astype('int64')).all():
                    raise ValueError(f'{year}: noninteger {col}')
                block[col] = values.astype('int64')
            if not dates.dt.year.eq(year).all() or not block.hour.between(0, 23).all() or block.exits.lt(0).any():
                raise ValueError(f'{year}: out-of-range date/hour/count')
            for col in ['origin', 'destination']:
                if not block[col].str.fullmatch(r'[A-Z0-9]{4}').all():
                    raise ValueError(f'{year}: unexpected station code format')
                codes.update(block[col].unique())
            stats['raw_exit_total'] += int(block.exits.sum())
            stamp = dates + pd.to_timedelta(block.hour, unit='h')
            if not stamp.is_monotonic_increasing or (previous_stamp is not None and stamp.iloc[0] < previous_stamp):
                raise ValueError('Inputs must be chronologically sorted; refusing unsafe chunk deduplication.')
            previous_stamp = stamp.iloc[-1]
            block = pd.concat([pending, block], ignore_index=True) if pending is not None else block
            is_last_hour = block.date.eq(block.date.iloc[-1]) & block.hour.eq(block.hour.iloc[-1])
            consume(block.loc[~is_last_hour])
            pending = block.loc[is_last_hour].copy()
    if pending is not None:
        consume(pending)
    if station not in codes or not selected:
        raise ValueError(f'Station {station} not observed in {year}')
    hourly = pd.concat(parts)
    assert hourly.index.is_unique
    station_od = pd.concat(selected, ignore_index=True)
    station_hourly = station_od.groupby(['date', 'hour']).agg(
        exits=('exits', 'sum'), contributing_origin_count=('origin', 'nunique'))
    same = station_od.loc[station_od.origin.eq(station)].groupby(['date', 'hour']).exits.sum()
    station_hourly['same_station_exits'] = same.reindex(station_hourly.index, fill_value=0)
    hourly = hourly.join(station_hourly)
    hourly.index = pd.to_datetime(hourly.index.get_level_values('date')) + pd.to_timedelta(hourly.index.get_level_values('hour'), unit='h')
    grid = pd.date_range(f'{year}-01-01', f'{year + 1}-01-01', freq='h', inclusive='left')
    hourly = hourly.reindex(grid).rename_axis('timestamp')
    hourly['coverage_status'] = np.select(
        [hourly.system_exits.isna(), hourly.exits.isna()],
        ['no_system_records', 'no_station_records'], default='observed_station_records')
    stats.update(station_codes=sorted(codes), station_od_rows=len(station_od),
                 station_exit_total=int(station_od.exits.sum()),
                 deduplicated_system_exit_total=int(hourly.system_exits.sum()),
                 calendar_hours=len(grid), coverage=hourly.coverage_status.value_counts().to_dict())
    stats['dates_with_no_system_records'] = hourly.system_exits.resample('D').count().loc[lambda s: s.eq(0)].index.strftime('%Y-%m-%d').tolist()
    return hourly, station_od, stats


def make_features(hourly):
    """Preserve the clock; mask zero counts before constructing historical features."""
    f = hourly.copy()
    idx = f.index
    assert idx.equals(pd.date_range(idx.min(), idx.max(), freq='h'))
    f['zero_target_excluded'] = f.exits.eq(0)
    f['exits'] = f.exits.where(f.exits.gt(0))
    f['date'] = idx.strftime('%Y-%m-%d')
    f['hour'], f['day_of_week'], f['month'] = idx.hour, idx.dayofweek, idx.month
    f['is_weekend'] = (idx.dayofweek >= 5).astype(int)
    holidays = USFederalHolidayCalendar().holidays(idx.min().normalize(), idx.max().normalize())
    f['is_us_federal_holiday'] = idx.normalize().isin(holidays).astype(int)
    f['time_index_days'] = (idx.normalize() - pd.Timestamp('2023-01-01')).days
    for name, values, period in [('hour', idx.hour, 24), ('dow', idx.dayofweek, 7)]:
        f[name + '_sin'] = np.sin(2*np.pi*values/period)
        f[name + '_cos'] = np.cos(2*np.pi*values/period)
    for lag in [48, 168, 336]:
        f[f'lag_{lag}h'] = f.exits.shift(lag)
    weekly = pd.concat([f.exits.shift(168*n) for n in range(1, 5)], axis=1)
    f['mean_same_hour_previous_4_weeks'] = weekly.mean(axis=1).where(weekly.notna().all(axis=1))
    f['forecast_issue_time'] = idx.normalize()
    f['target_observed'] = f.exits.notna()
    f['features_complete'] = f[FEATURES].notna().all(axis=1)
    f['eligible_hour'] = f.target_observed & f.features_complete
    f['staffing_hour'] = f.hour.between(8, 19)
    eligible_days = f.loc[f.staffing_hour].groupby('date').eligible_hour.sum().eq(12)
    f['eligible_staffing_day'] = f.date.map(eligible_days).fillna(False)
    return f


def fold_definitions():
    # All right boundaries are exclusive. Twelve-month refits at each block start.
    records = []
    for name, kind, train, start, end in [
        ('validation_1', 'validation', '2023-01-01', '2024-01-01', '2024-04-01'),
        ('validation_2', 'validation', '2023-04-01', '2024-04-01', '2024-07-01'),
        ('validation_3', 'validation', '2023-07-01', '2024-07-01', '2024-10-01'),
        ('test_1', 'test', '2023-10-01', '2024-10-01', '2025-04-01'),
        ('test_2', 'test', '2024-04-01', '2025-04-01', '2025-10-01'),
    ]:
        records.append(dict(fold=name, evaluation_role=kind, train_start=train,
                            train_end_exclusive=start, evaluation_start=start,
                            evaluation_end_exclusive=end, fit_time=start))
    return pd.DataFrame(records)


def select_fold(data, fold, scope='all_hours'):
    """Return train/evaluation rows with one shared complete-case comparison mask.

    Training labels must be published by fit_time under the 24h-after-hour-end
    assumption. Evaluation features update daily; fitted weights stay fixed per block.
    """
    idx = data.index
    train = (idx >= pd.Timestamp(fold['train_start'])) & (idx < pd.Timestamp(fold['train_end_exclusive']))
    train &= idx + pd.Timedelta(hours=25) <= pd.Timestamp(fold['fit_time'])
    evaluation = (idx >= pd.Timestamp(fold['evaluation_start'])) & (idx < pd.Timestamp(fold['evaluation_end_exclusive']))
    mask = data.eligible_hour.copy()
    if scope in ['staffing_hours', 'complete_staffing_days']:
        mask &= data.staffing_hour
    if scope == 'complete_staffing_days':
        mask &= data.eligible_staffing_day
    if scope not in ['all_hours', 'staffing_hours', 'complete_staffing_days']:
        raise ValueError('Unknown scope')
    return data.loc[train & mask].copy(), data.loc[evaluation & mask].copy()


def planning_tables(data, folds):
    """Separate test-time predictors from outcomes; never select on target coverage."""
    inputs, outcomes = [], []
    for fold in folds.to_dict('records'):
        if fold['evaluation_role'] != 'test':
            continue
        mask = ((data.index >= pd.Timestamp(fold['evaluation_start'])) &
                (data.index < pd.Timestamp(fold['evaluation_end_exclusive'])) &
                data.hour.between(8, 19))
        block = data.loc[mask]
        x = block[['station', 'date', 'forecast_issue_time'] + FEATURES].copy()
        x.insert(0, 'fold', fold['fold'])
        x['shift'] = np.select([x.hour < 12, x.hour < 16], ['08-12', '12-16'], default='16-20')
        # Readiness depends on predictors available at issue time, never actual exits.
        x['features_complete'] = x[FEATURES].notna().all(axis=1)
        ready = x.groupby('date').features_complete.agg(['size', 'sum'])
        ready = ready['size'].eq(12) & ready['sum'].eq(12)
        x['planning_day_ready'] = x.date.map(ready)
        y = block[['date', 'exits']].rename(columns={'exits': 'actual_exits'}).copy()
        y.insert(0, 'fold', fold['fold'])
        y['target_observed'] = y.actual_exits.notna() & y.actual_exits.gt(0)
        complete = y.groupby('date').target_observed.agg(['size', 'sum'])
        complete = complete['size'].eq(12) & complete['sum'].eq(12)
        y['outcome_day_complete'] = y.date.map(complete)
        inputs.append(x)
        outcomes.append(y)
    return pd.concat(inputs), pd.concat(outcomes)


def select_planning_day(inputs, date):
    """Return 12 test-day feature rows without accessing the outcome file."""
    day = pd.Timestamp(date)
    if day != day.normalize():
        raise ValueError('Choose a calendar date, not an hour.')
    result = inputs.loc[inputs.date.eq(day.strftime('%Y-%m-%d'))].copy()
    if (len(result) != 12 or result.fold.nunique() != 1 or
            set(result.hour) != set(range(8, 20)) or
            not result[FEATURES].notna().all().all()):
        raise ValueError('Choose a test day with all 12 planning-hour feature rows available.')
    forbidden = {'exits', 'actual_exits', 'target_observed', 'eligible_hour',
                 'eligible_staffing_day', 'outcome_day_complete'}
    if forbidden.intersection(result.columns):
        raise ValueError('Planning inputs must not contain outcomes or outcome-based eligibility.')
    return result.sort_index()


def write_eda(f, notes):
    """Pattern exploration is development-only; later outcomes get coverage QA only."""
    os.environ.setdefault('MPLCONFIGDIR', str(ROOT / '.mplconfig'))
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    dev = f.loc[f.index < '2024-10-01']
    observed = dev.loc[dev.target_observed]
    profile = observed.groupby(['is_weekend', 'hour']).exits.agg(['count', 'mean', 'median'])
    profile.to_csv(notes/'eda_hourly.csv', float_format='%.3f')
    monthly = dev.groupby(dev.index.strftime('%Y-%m')).agg(
        calendar_hours=('exits', 'size'), observed_hours=('exits', 'count'),
        recorded_exits=('exits', 'sum'), mean_observed_hour=('exits', 'mean'))
    monthly.to_csv(notes/'eda_monthly.csv', index_label='month', float_format='%.3f')
    summary = observed.exits.describe(percentiles=[.25, .5, .75, .95, .99])
    summary.to_csv(notes/'eda_distribution.csv', header=['exits'])
    fig, ax = plt.subplots(2, 2, figsize=(12, 8), layout='constrained')
    for weekend, label in [(0, 'Weekday'), (1, 'Weekend')]:
        p = profile.loc[weekend]
        ax[0,0].plot(p.index, p['mean'], label=label)
    ax[0,0].set(title='Mean recorded exits by hour', xlabel='Hour', ylabel='Exits / observed hour')
    ax[0,0].legend()
    ax[0,1].hist(observed.exits, bins=60, color='#337c9b')
    ax[0,1].set(title='Hourly count distribution', xlabel='Recorded exits', ylabel='Observed hours', yscale='log')
    ax[1,0].plot(monthly.index, monthly.mean_observed_hour, marker='o', color='#337c9b')
    ax[1,0].set(title='Monthly mean (observed hours only)', ylabel='Exits / observed hour')
    ax[1,0].tick_params(axis='x', rotation=65, labelsize=8)
    coverage = dev.groupby('hour').target_observed.mean()*100
    ax[1,1].bar(coverage.index, coverage, color='#337c9b')
    ax[1,1].set(title='Observed-target coverage by hour', xlabel='Hour', ylabel='% calendar hours', ylim=(0,105))
    fig.suptitle('Downtown Berkeley | Jan 2023–Sep 2024 only', fontsize=16)
    fig.savefig(notes/'EDA.png', dpi=150)
    plt.close(fig)
    peak = profile.loc[0]['mean'].idxmax()
    (notes/'EDA.md').write_text(f'''# Initial data exploration

Only January 2023–September 2024 outcomes are explored here. No model fitting or test-period prediction scoring is performed. This period includes validation outcomes; it is not an untouched validation sample after exploratory review.

![Development-period EDA](EDA.png)

- Calendar hours: {len(dev):,}; positive observed targets: {len(observed):,}; unknown/excluded targets: {len(dev)-len(observed):,}.
- Mean {summary['mean']:.1f}, median {summary['50%']:.1f}, 95th percentile {summary['95%']:.1f}, maximum {summary['max']:.0f} exits per observed hour.
- The weekday mean peaks at {peak:02d}:00 ({profile.loc[(0,peak), 'mean']:.1f} recorded exits). Calendar patterns motivate hour and weekday features; they do not establish staffing need.
- Missingness varies by hour. Unrecorded hours are unknown, not zero; complete-case results describe observed, usable hours. Monthly means use observed hours, so changing coverage can affect comparisons.
- Large counts are retained. No clipping, scaling, imputation, or learned outlier threshold is applied globally.

Underlying values: [hourly profile](eda_hourly.csv), [monthly summary](eda_monthly.csv), [distribution](eda_distribution.csv). Fold-specific eligibility is in [fold_summary.csv](fold_summary.csv). Historical monthly source discrepancies are documented separately in [SOURCE_QUALITY.md](SOURCE_QUALITY.md).
''')


def main():
    config = json.loads((ROOT/'config.json').read_text())
    frames, audits = [], []
    for year in config['years']:
        print(f'Auditing {year}...', flush=True)
        frame, _, audit = read_year(ROOT/f'data/raw/date-hour-soo-dest-{year}.csv.gz', year, config['station'])
        frames.append(frame)
        audits.append(audit)
    if config['publication_lag_assumption_hours'] != 24:
        raise ValueError('This feature and fitting contract requires a 24-hour delay.')
    hourly = pd.concat(frames).sort_index()
    f = make_features(hourly.loc[hourly.index < config['output_end_exclusive']])
    f.insert(0, 'station', config['station'])
    data, notes = ROOT/'data', ROOT/'notes'
    data.mkdir(exist_ok=True); notes.mkdir(exist_ok=True)
    # Audit fields never enter the ready-to-model table.
    audit_columns = ['station', 'exits', 'coverage_status', 'zero_target_excluded',
                     'target_observed', 'features_complete', 'eligible_hour',
                     'staffing_hour', 'eligible_staffing_day']
    f[audit_columns].to_csv(data/'hourly_coverage.csv', float_format='%.0f')
    columns = ['station', 'date', 'forecast_issue_time', 'exits'] + FEATURES + ['eligible_hour', 'staffing_hour', 'eligible_staffing_day']
    f[columns].to_csv(data/'hourly.csv', float_format='%.8f')
    (data/'feature_columns.json').write_text(json.dumps(FEATURES, indent=2)+'\n')
    folds = fold_definitions()
    folds.to_csv(data/'folds.csv', index=False)
    planning, outcomes = planning_tables(f, folds)
    planning.to_csv(data/'test_planning_inputs.csv', float_format='%.8f')
    outcomes.to_csv(data/'test_outcomes.csv', float_format='%.0f')
    summaries = []
    for fold in folds.to_dict('records'):
        for scope in ['all_hours', 'staffing_hours', 'complete_staffing_days']:
            train, evaluation = select_fold(f, fold, scope)
            summaries.append(dict(fold=fold['fold'], scope=scope, train_rows=len(train),
                evaluation_rows=len(evaluation), evaluation_days=evaluation.date.nunique()))
    pd.DataFrame(summaries).to_csv(notes/'fold_summary.csv', index=False)
    f.groupby(f.index.strftime('%Y-%m')).agg(calendar_hours=('exits','size'),
        observed_hours=('target_observed','sum'), zero_targets_excluded=('zero_target_excluded','sum'),
        eligible_hours=('eligible_hour','sum')).to_csv(notes/'coverage_by_month.csv', index_label='month')
    (notes/'source_audit.json').write_text(json.dumps({'config': config, 'full_source_year_audits': audits,
        'output_calendar_hours':len(f), 'output_end_exclusive':config['output_end_exclusive']}, indent=2)+'\n')
    write_eda(f, notes)
    print(pd.DataFrame(summaries).to_string(index=False))


if __name__ == '__main__':
    main()


