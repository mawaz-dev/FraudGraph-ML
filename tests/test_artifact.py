from copy import deepcopy
from dataclasses import replace
from pathlib import Path
import tempfile
import unittest

from fraudgraph.artifact import create_artifact, load_artifact, save_artifact, validate_artifact
from fraudgraph.data import generate
from fraudgraph.evaluate import experiment
from fraudgraph.storage import digest


class ArtifactTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows = generate(300, 30, 42)
        cls.artifact = create_artifact(cls.rows)

    def test_roundtrip_and_reference(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "model.json"
            save_artifact(path, self.artifact)
            restored = load_artifact(path)
            self.assertEqual(restored, self.artifact)
            with self.assertRaises(FileExistsError):
                save_artifact(path, restored)
        model, threshold, _, test = experiment(self.rows)
        restored_model = validate_artifact(restored)
        self.assertEqual(threshold, restored["threshold"])
        self.assertEqual(restored["reference"]["prefix_sha256"], digest(self.rows[:240]))
        self.assertEqual([model.probability(r.values) for r in test],
                         [restored_model.probability(r.values) for r in test])

    def test_test_suffix_does_not_affect_artifact(self):
        changed = self.rows[:240] + [replace(r, label=1-r.label, amount_cents=100)
                                    for r in self.rows[240:]]
        self.assertEqual(create_artifact(changed), self.artifact)

    def test_invalid_schemas(self):
        changes = [
            (["schema_version"], 2), (["synthetic_only"], 1),
            (["threshold"], True), (["threshold"], float("nan")),
            (["feature_names"], ["wrong"]), (["model", "scale"], [0] * 11),
            (["model", "bias"], 10**500), (["model", "weights"], [1]),
            (["reference", "prefix_sha256"], "wrong"),
            (["reference", "training_rows"], -1),
        ]
        for keys, value in changes:
            with self.subTest(keys=keys, value=value):
                bad = deepcopy(self.artifact)
                target = bad
                for key in keys[:-1]:
                    target = target[key]
                target[keys[-1]] = value
                with self.assertRaises(ValueError):
                    validate_artifact(bad)

    def test_reject_invalid_json(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "model.json"
            for text in ('{"a":1,"a":2}', "[]", "[" * 2000, " " * 33000):
                path.write_text(text)
                with self.assertRaises(ValueError):
                    load_artifact(path)
