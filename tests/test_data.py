import tempfile
import unittest
from pathlib import Path
from fraudgraph.data import Transaction, generate, read_csv, write_csv, validate_stream

class DataTests(unittest.TestCase):
    def test_reproducibility(self):
        self.assertEqual(generate(seed=3), generate(seed=3))
        self.assertNotEqual(generate(seed=3), generate(seed=4))
    def test_schema_and_order(self):
        rows = generate(200, 20, 8)
        self.assertEqual(len(rows), 200)
        self.assertIs(validate_stream(rows), rows)
        self.assertEqual({r.label for r in rows}, {0,1})
        self.assertTrue(all(r.sender != r.receiver for r in rows))
    def test_roundtrip(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d)/"data.csv"
            rows = generate(100)
            write_csv(path, rows)
            self.assertEqual(rows, read_csv(path))
    def test_bad_csv(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d)/"data.csv"
            path.write_text("wrong,header\n")
            with self.assertRaises(ValueError): read_csv(path)
    def test_bad_transaction(self):
        for values in [("bad",2,"A0001","A0002",100,0),("T0000001",-1,"A0001","A0002",100,0),("T0000001",2,"A0001","A0001",100,0),("T0000001",2,"A0001","A0002",0,0),("T0000001",2,"A0001","A0002",1,2)]:
            with self.subTest(values=values), self.assertRaises(ValueError):
                Transaction(*values)
    def test_bad_stream(self):
        rows = generate(3)
        for stream in [rows[::-1], [rows[0], rows[0]]]:
            with self.assertRaises(ValueError): validate_stream(stream)
    def test_bad_configuration(self):
        for args in [(0,10), (1,7),(1000001,10),(1,10001)]:
            with self.assertRaises(ValueError): generate(*args)
