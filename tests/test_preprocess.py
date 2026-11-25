"""Behavioral tests for the preprocessing contract; run with unittest, no network."""
import sys
import tempfile
import unittest
from pathlib import Path
import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))
from preprocess import COLUMNS, FEATURES, clean_block, make_features, read_year


class PreprocessingTests(unittest.TestCase):
    def test_identical_duplicates_are_removed_but_conflicts_fail(self):
        row = ['2023-01-01', 8, 'EMBR', 'DBRK', 5]
        clean, count = clean_block(pd.DataFrame([row, row], columns=COLUMNS))
        self.assertEqual((len(clean), count), (1, 1))
        with self.assertRaises(ValueError):
            clean_block(pd.DataFrame([row, row[:-1] + [7]], columns=COLUMNS))

    def test_chunk_boundary_duplicates_and_missing_hours(self):
        rows = [
            ['2023-01-01', 8, 'EMBR', 'DBRK', 5],
            ['2023-01-01', 8, 'EMBR', 'DBRK', 5],
            ['2023-01-01', 8, 'RICH', 'DBRK', 7],
            ['2023-01-01', 9, 'RICH', 'EMBR', 9],
            ['2023-01-01', 11, 'EMBR', 'DBRK', 0],
        ]
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / 'test.csv.gz'
            pd.DataFrame(rows).to_csv(path, index=False, header=False)
            frame, od, audit = read_year(path, 2023, 'DBRK', chunksize=1)
        self.assertEqual(audit['exact_duplicates_removed'], 1)
        self.assertEqual(frame.loc['2023-01-01 08:00', 'exits'], 12)
        self.assertEqual(frame.loc['2023-01-01 09:00', 'coverage_status'], 'no_station_records')
        self.assertTrue(pd.isna(frame.loc['2023-01-01 09:00', 'exits']))
        self.assertEqual(frame.loc['2023-01-01 10:00', 'coverage_status'], 'no_system_records')
        self.assertEqual(frame.loc['2023-01-01 11:00', 'exits'], 0)
        self.assertEqual(od.exits.sum(), 12)

    def test_unsorted_and_negative_inputs_fail(self):
        for rows in [
            [['2023-01-01', 9, 'EMBR', 'DBRK', 1], ['2023-01-01', 8, 'EMBR', 'DBRK', 2]],
            [['2023-01-01', 9, 'EMBR', 'DBRK', -1]],
        ]:
            with tempfile.TemporaryDirectory() as folder:
                path = Path(folder) / 'test.csv.gz'
                pd.DataFrame(rows).to_csv(path, index=False, header=False)
                with self.assertRaises(ValueError):
                    read_year(path, 2023, 'DBRK', chunksize=1)

    def fixture(self):
        idx = pd.date_range('2023-01-01', '2023-04-01', inclusive='left', freq='h')
        raw = pd.DataFrame({'exits': np.arange(len(idx), dtype=float)}, index=idx)
        config = {'validation_start': '2023-02-15', 'test_start': '2023-03-01'}
        return raw, config

    def test_lags_use_calendar_hours_and_unknowns_stay_unknown(self):
        raw, config = self.fixture()
        raw.loc['2023-02-01 12:00', 'exits'] = np.nan
        f, _ = make_features(raw, config)
        self.assertTrue(pd.isna(f.loc['2023-02-03 12:00', 'lag_48h']))
        self.assertFalse(f.loc['2023-02-03 12:00', 'eligible_for_model'])
        self.assertTrue(pd.isna(f.loc['2023-02-08 12:00', 'mean_same_hour_previous_4_weeks']))
        self.assertFalse(f.iloc[:672].features_complete.any())

    def test_all_feature_sources_available_at_midnight_with_24h_delay(self):
        raw, config = self.fixture()
        f, _ = make_features(raw, config)
        for lag in [48, 168, 336, 504, 672]:
            available_at = f.index - pd.Timedelta(hours=lag) + pd.Timedelta(hours=25)
            self.assertTrue((available_at <= f.forecast_issue_time).all())

    def test_future_outcomes_do_not_change_earlier_features_or_threshold(self):
        raw, config = self.fixture()
        old, threshold = make_features(raw, config)
        changed = raw.copy()
        changed.loc['2023-03-01':, 'exits'] = 1e9
        new, new_threshold = make_features(changed, config)
        pd.testing.assert_frame_equal(old.loc[:'2023-02-28', FEATURES], new.loc[:'2023-02-28', FEATURES])
        self.assertEqual(threshold, new_threshold)
        self.assertEqual(old.loc['2023-02-15 00:00', 'split'], 'validation')
        self.assertEqual(old.loc['2023-03-01 00:00', 'split'], 'test')


if __name__ == '__main__':
    unittest.main()
