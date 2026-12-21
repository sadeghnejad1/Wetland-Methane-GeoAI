import unittest
import numpy as np
import pandas as pd
from benchmark import OUT, TARGET, distance, summarize


class BenchmarkTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows = pd.read_csv(OUT / 'predictions.csv')

    def test_coverage(self):
        m = self.rows
        self.assertEqual((len(m), m.id.nunique()), (1367, 31))
        self.assertFalse(m.duplicated(['id', 'month']).any())
        self.assertTrue(m.days.ge(25).all())
        self.assertTrue(np.isfinite(m.select_dtypes('number')).all().all())

    def test_buffer_and_seasonal_reference(self):
        m = self.rows
        for site, test in m.groupby('id'):
            train = m[distance(m, test.iloc[0]) > 100]
            self.assertNotIn(site, set(train.id))
            self.assertTrue(test.training_sites.eq(train.id.nunique()).all())
            ref = test.season.map(train.groupby('season')[TARGET].median())
            np.testing.assert_allclose(test.baseline, ref, atol=2e-6)

    def test_scores(self):
        scores, _ = summarize(self.rows)
        saved = pd.read_csv(OUT / 'scores.csv')
        pd.testing.assert_frame_equal(scores, saved, atol=2e-6)
