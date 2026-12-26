import unittest
from dataclasses import replace
from fraudgraph.data import Transaction, generate
from fraudgraph.graph import FEATURES, extract, GraphHistory

def t(i, minute, s, r, amount=100, label=0):
    return Transaction(f"T{i:07d}", minute, f"A{s:04d}", f"A{r:04d}", amount, label)

class GraphTests(unittest.TestCase):
    def test_cold_start(self):
        row = extract([t(1,1,1,2)])[0]
        self.assertEqual(row.values[1:10], (0.0,)*9)
        self.assertEqual(len(row.values),len(FEATURES))
    def test_known_directed_graph(self):
        rows=extract([t(1,1,1,2),t(2,2,2,1),t(3,3,1,2)])
        self.assertEqual(rows[2].values[1:10], (1,1,1,1,1,1,1,1,0))
    def test_window_boundary(self):
        rows=extract([t(1,1,1,2),t(2,61,1,2),t(3,62,1,2)],60)
        self.assertEqual(rows[1].values[7:9],(1,1))
        self.assertEqual(rows[2].values[7:9],(1,1))
    def test_no_future_leakage(self):
        rows=generate(200)
        self.assertEqual(extract(rows)[:80],extract(rows[:80]))
    def test_no_label_leakage(self):
        rows=generate(50)
        flipped=[replace(t,label=1-t.label) for t in rows]
        self.assertEqual([r.values for r in extract(rows)],[r.values for r in extract(flipped)])
    def test_invalid_sequence(self):
        h=GraphHistory()
        h.observe(t(1,1,1,2))
        with self.assertRaises(ValueError): h.observe(t(1,2,2,1))
        with self.assertRaises(ValueError): h.observe(t(2,1,2,1))
    def test_shared_neighbor(self):
        rows=extract([t(1,1,1,3),t(2,2,3,2),t(3,3,1,2)])
        self.assertEqual(rows[-1].values[9],1)
