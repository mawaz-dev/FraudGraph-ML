import hashlib
import json
from pathlib import Path
import tempfile
import unittest

from fraudgraph.bundle import export_bundle, verify_bundle
from fraudgraph.data import generate
from fraudgraph.storage import digest, import_stream


class EvidenceBundleTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.database = self.root / "source.sqlite"
        self.rows = generate(300, 30, 42)
        import_stream(self.database, self.rows)
        self.bundle = self.root / "bundle"

    def test_exact_replay_and_manifest(self):
        result = export_bundle(self.database, self.bundle, window=45)
        self.assertEqual(result["source"], {"sha256": digest(self.rows), "rows": 300})
        self.assertTrue(result["synthetic_only"])
        self.assertEqual(result, verify_bundle(self.database, self.bundle, window=45))
        other = self.root / "other"
        export_bundle(self.database, other, window=45)
        for path in self.bundle.iterdir():
            self.assertEqual(path.read_bytes(), (other / path.name).read_bytes())
        for name, metadata in result["files"].items():
            content = (self.bundle / name).read_bytes()
            self.assertEqual(metadata, {"sha256": hashlib.sha256(content).hexdigest(),
                                        "bytes": len(content)})
        report = json.loads((self.bundle / "communities.json").read_bytes())
        self.assertEqual(report["window_minutes"], 45)
        self.assertEqual(report["cutoff_minute"], self.rows[-1].minute)

    def test_existing_destination_untouched(self):
        self.bundle.mkdir()
        marker = self.bundle / "unrelated"
        marker.write_text("do not overwrite")
        with self.assertRaises(FileExistsError):
            export_bundle(self.database, self.bundle)
        self.assertEqual(marker.read_text(), "do not overwrite")

    def test_modified_report_and_manifest_rejected(self):
        export_bundle(self.database, self.bundle)
        path = self.bundle / "casebook.json"
        payload = path.read_bytes()
        path.write_bytes(payload.replace(b"Synthetic", b"Fabricated", 1))
        # Even with a matching attacker-updated manifest, independent replay rejects it.
        manifest = self.bundle / "manifest.json"
        m = json.loads(manifest.read_bytes())
        data = path.read_bytes()
        m["files"][path.name] = {"sha256": hashlib.sha256(data).hexdigest(), "bytes": len(data)}
        manifest.write_text(json.dumps(m))
        with self.assertRaisesRegex(ValueError, "integrity"):
            verify_bundle(self.database, self.bundle)

    def test_extra_and_missing_files_rejected(self):
        export_bundle(self.database, self.bundle)
        extra = self.bundle / "extra.json"
        extra.write_text("{}")
        with self.assertRaisesRegex(ValueError, "file set"):
            verify_bundle(self.database, self.bundle)
        extra.unlink()
        (self.bundle / "communities.json").unlink()
        with self.assertRaisesRegex(ValueError, "file set"):
            verify_bundle(self.database, self.bundle)

    def test_different_source_or_parameters_rejected(self):
        export_bundle(self.database, self.bundle)
        other = self.root / "other.sqlite"
        import_stream(other, generate(300, 30, 43))
        with self.assertRaisesRegex(ValueError, "integrity"):
            verify_bundle(other, self.bundle)
        with self.assertRaisesRegex(ValueError, "integrity"):
            verify_bundle(self.database, self.bundle, window=45)

    def test_invalid_window_and_symlink_rejected(self):
        with self.assertRaises(ValueError):
            export_bundle(self.database, self.bundle, window=0)
        self.assertFalse(self.bundle.exists())
        export_bundle(self.database, self.bundle)
        path = self.bundle / "communities.json"
        other = self.root / "copy.json"
        path.rename(other)
        path.symlink_to(other)
        with self.assertRaisesRegex(ValueError, "integrity"):
            verify_bundle(self.database, self.bundle)
