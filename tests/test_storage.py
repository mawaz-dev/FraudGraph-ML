import sqlite3
import tempfile
import unittest
from pathlib import Path
from fraudgraph.data import generate
from fraudgraph.storage import import_stream, load_stream, digest

class StorageTests(unittest.TestCase):
    def setUp(self):
        temp=tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.path=Path(temp.name)/"archive.db"
        self.rows=generate(25,8,42)

    def test_replay_and_idempotence(self):
        self.assertEqual(import_stream(self.path,self.rows),digest(self.rows))
        self.assertEqual(load_stream(self.path),self.rows)
        before=self.path.read_bytes()
        import_stream(self.path,self.rows)
        self.assertEqual(self.path.read_bytes(),before)

    def test_different_archive_preserved(self):
        import_stream(self.path,self.rows)
        with self.assertRaises(ValueError):
            import_stream(self.path,generate(25,8,43))
        self.assertEqual(load_stream(self.path),self.rows)

    def test_tampered_rows_rejected(self):
        import_stream(self.path,self.rows)
        with sqlite3.connect(self.path) as db:
            db.execute("UPDATE transactions SET amount_cents=1 WHERE tx_id=?",(self.rows[0].tx_id,))
        with self.assertRaises(ValueError): load_stream(self.path)

    def test_invalid_stream_doesnt_create_archive(self):
        for rows in ([],self.rows[::-1],self.rows+[self.rows[-1]]):
            with self.assertRaises(ValueError): import_stream(self.path,rows)
            self.assertFalse(self.path.exists())

    def test_foreign_database_not_overwritten(self):
        with sqlite3.connect(self.path) as db:
            db.execute("CREATE TABLE other(x)")
        original=self.path.read_bytes()
        with self.assertRaises(sqlite3.Error): import_stream(self.path,self.rows)
        self.assertEqual(self.path.read_bytes(),original)
