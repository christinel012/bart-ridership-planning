"""Run: python -m unittest test_data -v. No network or modeling required."""
import tempfile
import unittest
import json
from pathlib import Path
import numpy as np
import pandas as pd
from prepare_data import (COLUMNS, FEATURES, clean_block, read_year, make_features,
                          select_fold, planning_tables, select_planning_day)

ROOT = Path(__file__).resolve().parent


class ContractTests(unittest.TestCase):
    def test_duplicates_and_conflicts(self):
        row = ['2023-01-01', 8, 'EMBR', 'DBRK', 5]
        clean, count = clean_block(pd.DataFrame([row, row], columns=COLUMNS))
        self.assertEqual((len(clean), count), (1, 1))
        with self.assertRaises(ValueError):
            clean_block(pd.DataFrame([row, row[:-1]+[7]], columns=COLUMNS))

    def test_chunk_boundaries_and_missing_hours(self):
        rows = [['2023-01-01',8,'EMBR','DBRK',5],
                ['2023-01-01',8,'EMBR','DBRK',5],
                ['2023-01-01',8,'RICH','DBRK',7],
                ['2023-01-01',9,'RICH','EMBR',9],
                ['2023-01-01',11,'EMBR','DBRK',0]]
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder)/'raw.csv'
            pd.DataFrame(rows).to_csv(path,index=False,header=False)
            h, _, audit = read_year(path,2023,'DBRK',chunksize=1)
        self.assertEqual(audit['exact_duplicates_removed'],1)
        self.assertEqual(h.loc['2023-01-01 08:00','exits'],12)
        self.assertEqual(h.loc['2023-01-01 09:00','coverage_status'],'no_station_records')
        self.assertEqual(h.loc['2023-01-01 10:00','coverage_status'],'no_system_records')
        f = make_features(h)
        self.assertTrue(f.loc['2023-01-01 11:00','zero_target_excluded'])
        self.assertTrue(pd.isna(f.loc['2023-01-01 11:00','exits']))

    def test_invalid_inputs(self):
        for rows in [
            [['2023-01-01',9,'EMBR','DBRK',1],['2023-01-01',8,'EMBR','DBRK',2]],
            [['2023-01-01',9,'EMBR','DBRK',-1]],
            [['2023-01-01',9,'EMBR','DBRK',1.5]]]:
            with tempfile.TemporaryDirectory() as folder:
                path=Path(folder)/'raw.csv'
                pd.DataFrame(rows).to_csv(path,index=False,header=False)
                with self.assertRaises(ValueError):
                    read_year(path,2023,'DBRK',chunksize=1)

    def fixture(self):
        idx = pd.date_range('2023-01-01','2023-04-01',freq='h',inclusive='left')
        return pd.DataFrame({'exits':np.arange(len(idx),dtype=float)+1},index=idx)

    def test_calendar_lags_zero_and_blank(self):
        raw=self.fixture()
        raw.loc['2023-02-01 12:00','exits']=np.nan
        raw.loc['2023-02-02 12:00','exits']=0
        f=make_features(raw)
        self.assertEqual(len(f),len(raw))
        for stamp in ['2023-02-03 12:00','2023-02-04 12:00']:
            self.assertTrue(pd.isna(f.loc[stamp,'lag_48h']))
            self.assertFalse(f.loc[stamp,'eligible_hour'])
        self.assertFalse(f.iloc[:672].features_complete.any())
        self.assertTrue(pd.isna(f.loc['2023-02-08 12:00','mean_same_hour_previous_4_weeks']))
        self.assertFalse(f.loc['2023-02-03'].eligible_staffing_day.any())

    def test_future_outcomes_do_not_change_past_features(self):
        raw=self.fixture()
        before=make_features(raw)
        raw.loc['2023-03-01':,'exits']=1e9
        after=make_features(raw)
        pd.testing.assert_frame_equal(before.loc[:'2023-02-28',FEATURES],after.loc[:'2023-02-28',FEATURES])


class SavedOutputTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.f=pd.read_csv(ROOT/'data/hourly.csv',index_col='timestamp',parse_dates=['timestamp'])
        cls.folds=pd.read_csv(ROOT/'data/folds.csv')

    def test_calendar_and_features(self):
        f=self.f
        self.assertTrue(f.index.equals(pd.date_range('2023-01-01','2025-10-01',freq='h',inclusive='left')))
        self.assertEqual(json.loads((ROOT/'data/feature_columns.json').read_text()),FEATURES)
        self.assertTrue(f.exits.dropna().gt(0).all())
        for lag in [48,168,336]:
            np.testing.assert_allclose(f[f'lag_{lag}h'],f.exits.shift(lag),equal_nan=True)
        weekly=pd.concat([f.exits.shift(168*n) for n in range(1,5)],axis=1)
        expected=weekly.mean(axis=1).where(weekly.notna().all(axis=1))
        np.testing.assert_allclose(f.mean_same_hour_previous_4_weeks,expected,equal_nan=True)
        self.assertTrue(f.eligible_hour.eq(f.exits.notna() & f[FEATURES].notna().all(axis=1)).all())

    def test_availability_at_issue_and_fit(self):
        f=self.f
        for lag in [48,168,336,504,672]:
            self.assertTrue((f.index-pd.Timedelta(hours=lag)+pd.Timedelta(hours=25)<=pd.to_datetime(f.forecast_issue_time)).all())
        for fold in self.folds.to_dict('records'):
            train, evaluation=select_fold(f,fold,'staffing_hours')
            self.assertTrue((train.index+pd.Timedelta(hours=25)<=pd.Timestamp(fold['fit_time'])).all())
            self.assertTrue((train.index<evaluation.index.min()).all())
            self.assertTrue(evaluation.hour.between(8,19).all())
            self.assertTrue(train[FEATURES+['exits']].notna().all().all())

    def test_nonoverlap_and_daily_completeness(self):
        evaluations=[]
        for fold in self.folds.to_dict('records'):
            _, e=select_fold(self.f,fold,'complete_staffing_days')
            self.assertTrue(e.groupby('date').size().eq(12).all())
            self.assertTrue(e.groupby('date').hour.agg(lambda x:set(x)==set(range(8,20))).all())
            if fold['evaluation_role']=='test':
                evaluations.append(set(e.index))
        self.assertFalse(evaluations[0] & evaluations[1])
        f=self.f
        expected=f.loc[f.staffing_hour].groupby('date').eligible_hour.sum().eq(12)
        self.assertTrue(f.eligible_staffing_day.eq(f.date.map(expected)).all())

    def test_coverage_and_summary(self):
        audit=pd.read_csv(ROOT/'data/hourly_coverage.csv',index_col='timestamp',parse_dates=['timestamp'])
        np.testing.assert_allclose(audit.exits,self.f.exits,equal_nan=True)
        self.assertTrue(audit.index.equals(self.f.index))
        summary=pd.read_csv(ROOT/'notes/fold_summary.csv')
        for record in summary.to_dict('records'):
            fold=self.folds.set_index('fold').loc[record['fold']]
            t,e=select_fold(self.f,fold,record['scope'])
            self.assertEqual((len(t),len(e),e.date.nunique()),(record['train_rows'],record['evaluation_rows'],record['evaluation_days']))

    def test_planning_selection_does_not_depend_on_outcomes(self):
        before, _ = planning_tables(self.f, self.folds)
        changed = self.f.copy()
        changed['exits'] = np.nan
        changed['eligible_hour'] = False
        changed['eligible_staffing_day'] = False
        after, outcomes = planning_tables(changed, self.folds)
        pd.testing.assert_frame_equal(before, after)
        self.assertFalse(outcomes.target_observed.any())
        day = before.loc[before.planning_day_ready, 'date'].iloc[0]
        self.assertEqual(len(select_planning_day(after, day)), 12)

    def test_saved_planning_files_and_guardrails(self):
        x = pd.read_csv(ROOT/'data/test_planning_inputs.csv', index_col='timestamp', parse_dates=['timestamp'])
        y = pd.read_csv(ROOT/'data/test_outcomes.csv', index_col='timestamp', parse_dates=['timestamp'])
        expected_x, expected_y = planning_tables(self.f, self.folds)
        pd.testing.assert_frame_equal(x, expected_x, check_dtype=False)
        pd.testing.assert_frame_equal(y, expected_y, check_dtype=False)
        self.assertEqual(len(x), 365*12)
        self.assertTrue(x.index.is_unique)
        self.assertEqual(set(x.fold), {'test_1','test_2'})
        self.assertFalse(set(['exits','actual_exits','eligible_staffing_day']) & set(x.columns))
        day = x.loc[x.planning_day_ready, 'date'].iloc[0]
        with self.assertRaises(ValueError):
            select_planning_day(x, '2023-10-01')
        with self.assertRaises(ValueError):
            select_planning_day(x, '2026-12-05')
        with self.assertRaises(ValueError):
            select_planning_day(x.assign(actual_exits=1), day)
        broken = x.copy()
        broken.loc[broken.date.eq(day), 'lag_48h'] = np.nan
        with self.assertRaises(ValueError):
            select_planning_day(broken, day)


if __name__=='__main__':
    unittest.main()
