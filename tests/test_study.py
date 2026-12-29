import unittest
from fraudgraph.data import generate
from fraudgraph.graph import extract
from fraudgraph.evaluate import experiment
from fraudgraph.study import ablate, study

class StudyTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.report=study((42,43),300,30)
    def test_zero_history_only(self):
        original=extract(generate(20,10,42))
        for a,b in zip(original,ablate(original)):
            self.assertEqual((a.tx_id,a.minute,a.label,a.values[0]),(b.tx_id,b.minute,b.label,b.values[0]))
            self.assertTrue(all(v==0 for v in b.values[1:]))
    def test_graph_reference_parity(self):
        _,threshold,reference,_=experiment(generate(300,30,42))
        graph=self.report["runs"][0]["models"]["graph"]
        self.assertEqual(graph["threshold"],threshold)
        self.assertEqual(graph["test"]["f1"],reference["test"]["f1"])
        self.assertEqual(graph["test"]["brier"],reference["test"]["calibration"]["brier"])
    def test_matched_support_and_paired_delta(self):
        runs=self.report["runs"]
        for run in runs:
            m=run["models"]
            self.assertEqual(m["graph"]["test_transactions"],m["amount_only"]["test_transactions"])
            self.assertEqual(m["graph"]["test_injected_anomalies"],m["amount_only"]["test_injected_anomalies"])
        deltas=[r["models"]["graph"]["test"]["f1"]-r["models"]["amount_only"]["test"]["f1"] for r in runs]
        self.assertAlmostEqual(self.report["paired"]["f1"]["mean_graph_minus_amount"],sum(deltas)/2)
    def test_deterministic(self):
        self.assertEqual(self.report,study((42,43),300,30))
    def test_invalid_configuration(self):
        for seeds,count,accounts in (((),300,30),((42,42),300,30),((42,),299,30),((42,),300,7)):
            with self.assertRaises(ValueError): study(seeds,count,accounts)
