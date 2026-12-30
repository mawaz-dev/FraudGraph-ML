from dataclasses import replace
from pathlib import Path
import tempfile
import unittest

from fraudgraph.artifact import create_artifact
from fraudgraph.data import generate
from fraudgraph.evaluate import experiment
from fraudgraph.replay import replay, write_replay


class ReplayTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows = generate(300, 30, 42)
        cls.artifact = create_artifact(cls.rows)
        cls.report = replay(cls.rows, cls.artifact)

    def test_exact_evaluation_parity(self):
        model, threshold, result, test = experiment(self.rows)
        self.assertEqual(self.report["threshold"], threshold)
        self.assertEqual(self.report["evaluation"], result["test"])
        self.assertEqual(self.report["verified_prefix_rows"], 240)
        self.assertEqual(self.report["scored_rows"], 60)
        for prediction, row in zip(self.report["predictions"], test):
            self.assertEqual(prediction["tx_id"], row.tx_id)
            self.assertEqual(prediction["score"], model.probability(row.values))

    def test_suffix_label_independence_and_causality(self):
        new_labels = self.rows[:240] + [replace(tx, label=1-tx.label) for tx in self.rows[240:]]
        labeled = replay(new_labels, self.artifact)
        self.assertEqual([p["score"] for p in labeled["predictions"]],
                         [p["score"] for p in self.report["predictions"]])
        short = replay(self.rows[:250], self.artifact)
        self.assertEqual(short["predictions"], self.report["predictions"][:10])
        changed_final = self.rows[:-1] + [replace(self.rows[-1], amount_cents=200_000)]
        self.assertEqual(replay(changed_final, self.artifact)["predictions"][:-1],
                         self.report["predictions"][:-1])

    def test_prefix_tampering_or_missing_suffix_rejected(self):
        changed = [replace(self.rows[0], label=1-self.rows[0].label)] + self.rows[1:]
        with self.assertRaisesRegex(ValueError, "prefix mismatch"):
            replay(changed, self.artifact)
        with self.assertRaises(ValueError):
            replay(self.rows[:240], self.artifact)
        with self.assertRaises(ValueError):
            replay(generate(300, 30, 43), self.artifact)

    def test_single_class_suffix_is_valid(self):
        rows = self.rows[:240] + [replace(tx, label=0) for tx in self.rows[240:]]
        result = replay(rows, self.artifact)
        self.assertIsNone(result["evaluation"]["roc_auc"])
        self.assertIsNone(result["evaluation"]["average_precision"])

    def test_replay_integrity_and_no_overwrite(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "replay.json"
            write_replay(path, self.report)
            write_replay(path, self.report, verify=True)
            with self.assertRaises(FileExistsError):
                write_replay(path, self.report)
            data = path.read_bytes()
            path.write_bytes(b" " + data[1:])
            with self.assertRaisesRegex(ValueError, "integrity"):
                write_replay(path, self.report, verify=True)
