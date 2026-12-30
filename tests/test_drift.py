from dataclasses import replace
import unittest

from fraudgraph.data import generate
from fraudgraph.drift import distribution, drift_report, reference_edges, total_variation
from fraudgraph.evaluate import experiment


class DriftTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows = generate(300, 30, 42)
        cls.report = drift_report(cls.rows, 7)

    def test_distribution_and_ties(self):
        edges = reference_edges([0, 0, 0, 0], 5)
        self.assertEqual(edges, (0,))
        self.assertEqual(distribution([0, 0], edges), [0, 1])
        self.assertEqual(total_variation([0, 1], [1, 0]), 1)
        self.assertEqual(total_variation([0, 1], [0, 1]), 0)

    def test_disjoint_complete_test_coverage(self):
        windows = self.report["windows"]
        self.assertEqual(sum(w["rows"] for w in windows), self.report["test_rows"])
        self.assertTrue(all(a["last_minute"] < b["first_minute"] for a, b in zip(windows, windows[1:])))
        self.assertEqual(windows[0]["first_minute"], self.rows[240].minute)
        self.assertEqual(windows[-1]["last_minute"], self.rows[-1].minute)
        for w in windows:
            for entry in w["distribution_shift"].values():
                self.assertAlmostEqual(sum(entry["proportions"]), 1)
                self.assertGreaterEqual(entry["total_variation"], 0)
                self.assertLessEqual(entry["total_variation"], 1 + 1e-12)

    def test_test_changes_do_not_affect_reference_or_threshold(self):
        changed = self.rows[:240] + [replace(r, amount_cents=200000, label=1-r.label)
                                    for r in self.rows[240:]]
        result = drift_report(changed, 7)
        self.assertEqual(result["reference"], self.report["reference"])
        self.assertEqual(result["threshold"], self.report["threshold"])
        self.assertNotEqual(result["source_sha256"], self.report["source_sha256"])

    def test_matches_reference_threshold_and_determinism(self):
        self.assertEqual(self.report["threshold"], experiment(self.rows)[1])
        self.assertEqual(self.report, drift_report(self.rows, 7))

    def test_invalid_configuration(self):
        for windows, bins in ((0, 5), (21, 5), (2, 1), (2, 21)):
            with self.assertRaises(ValueError):
                drift_report(self.rows, windows, bins)
