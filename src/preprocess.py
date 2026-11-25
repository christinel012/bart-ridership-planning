"""Audit full OD files and prepare an exit-count forecasting dataset, without imputation."""
import json
from pathlib import Path
import numpy as np
import pandas as pd
from pandas.tseries.holiday import USFederalHolidayCalendar

ROOT = Path(__file__).resolve().parents[1]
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

    for block in pd.read_csv(path, header=None, names=COLUMNS, chunksize=chunksize,
                             dtype={'date': 'str', 'origin': 'str', 'destination': 'str'}):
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


def make_features(hourly, config):
    frame = hourly.copy()
    idx = frame.index
    frame['date'] = idx.strftime('%Y-%m-%d')
    frame['hour'] = idx.hour
    frame['day_of_week'] = idx.dayofweek
    frame['month'] = idx.month
    frame['is_weekend'] = (idx.dayofweek >= 5).astype(int)
    holidays = USFederalHolidayCalendar().holidays(idx.min().normalize(), idx.max().normalize())
    frame['is_us_federal_holiday'] = idx.normalize().isin(holidays).astype(int)
    frame['time_index_days'] = (idx.normalize() - idx.min().normalize()).days
    frame['hour_sin'] = np.sin(2 * np.pi * frame.hour / 24)
    frame['hour_cos'] = np.cos(2 * np.pi * frame.hour / 24)
    frame['dow_sin'] = np.sin(2 * np.pi * frame.day_of_week / 7)
    frame['dow_cos'] = np.cos(2 * np.pi * frame.day_of_week / 7)
    for lag in [48, 168, 336]:
        frame[f'lag_{lag}h'] = frame.exits.shift(lag)
    weekly = pd.concat([frame.exits.shift(168 * n) for n in range(1, 5)], axis=1)
    frame['mean_same_hour_previous_4_weeks'] = weekly.mean(axis=1).where(weekly.notna().all(axis=1))
    frame['forecast_issue_time'] = idx.normalize()
    frame['split'] = np.select([idx < pd.Timestamp(config['validation_start']), idx < pd.Timestamp(config['test_start'])], ['train', 'validation'], default='test')
    frame['target_observed'] = frame.exits.notna()
    frame['features_complete'] = frame[FEATURES].notna().all(axis=1)
    frame['eligible_for_model'] = frame.target_observed & frame.features_complete
    # All fitted diagnostic thresholds use training observations only, and never drop rows.
    threshold = frame.loc[frame.split.eq('train'), 'exits'].quantile(0.995)
    frame['high_count_review_flag'] = frame.exits.gt(threshold)
    return frame, float(threshold)


def main():
    config = json.loads((ROOT / 'config.json').read_text())
    if config['publication_lag_assumption_hours'] != 24:
        raise ValueError('Feature construction currently implements a 24-hour availability assumption.')
    if config['years'] != list(range(min(config['years']), max(config['years']) + 1)):
        raise ValueError('Years must be consecutive and sorted for calendar lags.')
    if not (pd.Timestamp(f"{min(config['years'])}-01-01") < pd.Timestamp(config['validation_start']) < pd.Timestamp(config['test_start']) < pd.Timestamp(f"{max(config['years'])+1}-01-01")):
        raise ValueError('Invalid chronological split boundaries.')
    processed, reports = ROOT / 'data/processed', ROOT / 'reports'
    processed.mkdir(parents=True, exist_ok=True)
    reports.mkdir(exist_ok=True)
    frames, rows, audits = [], [], []
    for year in config['years']:
        print(f'Auditing {year}...', flush=True)
        frame, od, audit = read_year(ROOT / f'data/raw/date-hour-soo-dest-{year}.csv.gz', year, config['station'])
        frames.append(frame)
        rows.append(od)
        audits.append(audit)
        print(json.dumps({k: v for k, v in audit.items() if k != 'station_codes'}), flush=True)
    hourly = pd.concat(frames).sort_index()
    frame, threshold = make_features(hourly, config)
    frame.insert(0, 'station', config['station'])
    frame.to_csv(processed / 'station_hourly.csv', float_format='%.8f')
    pd.concat(rows).to_csv(processed / 'station_destination_od.csv.gz', index=False,
                          compression={'method': 'gzip', 'mtime': 0})
    for split in ['train', 'validation', 'test']:
        model = frame.loc[frame.split.eq(split) & frame.eligible_for_model,
                          ['station', 'date', 'forecast_issue_time', 'exits'] + FEATURES]
        model.to_csv(processed / f'{split}.csv', float_format='%.8f')
    frame.loc[~frame.target_observed, ['station', 'coverage_status', 'system_exits', 'system_od_rows']].to_csv(reports / 'coverage_gaps.csv')
    frame.groupby(['split', 'coverage_status']).size().rename('hours').to_csv(reports / 'coverage_summary.csv')
    frame.groupby(['split']).agg(calendar_hours=('exits', 'size'), observed_target_hours=('exits', 'count'),
                                model_ready_hours=('eligible_for_model', 'sum')).to_csv(reports / 'split_summary.csv')
    frame.loc[frame.split.eq('train') & frame.high_count_review_flag,
              ['station', 'exits', 'same_station_exits']].to_csv(reports / 'training_high_count_review.csv')
    # Only train/validation outcomes are profiled. Test outcomes are reserved for final evaluation.
    development = frame.loc[frame.split.ne('test') & frame.target_observed]
    development.groupby(['is_weekend', 'hour']).exits.agg(['count', 'mean', 'median']).to_csv(reports / 'development_hourly_profile.csv')
    results = {'config': config, 'years': audits, 'features': FEATURES,
               'training_high_count_threshold_99_5_percentile': threshold,
               'split_summary': frame.groupby('split').agg(calendar_hours=('exits','size'),
                   observed_target_hours=('exits','count'), model_ready_hours=('eligible_for_model','sum')).to_dict('index')}
    (reports / 'audit.json').write_text(json.dumps(results, indent=2) + '\n')
    (processed / 'feature_columns.json').write_text(json.dumps(FEATURES, indent=2) + '\n')
    print('Saved audit, source OD subset, hourly table, and train/validation/test files.', flush=True)


if __name__ == '__main__':
    main()
