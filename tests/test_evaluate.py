import unittest
from dataclasses import replace
from fraudgraph.data import generate
from fraudgraph.evaluate import metrics, ranking_metrics, choose_threshold, calibration, experiment

class EvaluateTests(unittest.TestCase):
    def test_confusion(self):
        m=metrics([1,0,1,0],[.9,.7,.1,.2],.5)
        self.assertEqual((m["tp"],m["fp"],m["tn"],m["fn"]),(1,1,1,1))
        self.assertEqual(m["f1"],.5)
    def test_auc_perfect(self):
        self.assertEqual(ranking_metrics([1,0,1,0],[.9,.3,.8,.1]),{"roc_auc":1,"average_precision":1})
    def test_tied_scores(self):
        self.assertEqual(ranking_metrics([0,1],[.5,.5]),{"roc_auc":.5,"average_precision":.5})
        self.assertEqual(ranking_metrics([1,0],[.5,.5]),{"roc_auc":.5,"average_precision":.5})
    def test_one_class(self):
        self.assertIsNone(ranking_metrics([1,1],[.5,.6])["roc_auc"])
        with self.assertRaises(ValueError): choose_threshold([1,1],[.5,.6])
    def test_choose_threshold(self):
        self.assertEqual(choose_threshold([0,1,1,0],[.1,.8,.6,.4]),.6)
    def test_calibration(self):
        c=calibration([0,1],[0,1],2)
        self.assertEqual(c["brier"],0)
        self.assertEqual([b["count"] for b in c["bins"]],[1,1])
    def test_bad_inputs(self):
        with self.assertRaises(ValueError): metrics([1],[float("nan")],.5)
        with self.assertRaises(ValueError): metrics([1],[.4],1.1)
    def test_test_label_does_not_change_threshold(self):
        data=generate(500)
        a=experiment(data)
        b=experiment(data[:400]+[replace(t,label=1-t.label) for t in data[400:]])
        self.assertEqual(a[0],b[0])
        self.assertEqual(a[1],b[1])
        self.assertNotEqual(a[2]["test"],b[2]["test"])
