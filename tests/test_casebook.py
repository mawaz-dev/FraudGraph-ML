import unittest
from fraudgraph.data import generate,Transaction
from fraudgraph.graph import FEATURES,extract
from fraudgraph.model import fit,split,sigmoid
from fraudgraph.casebook import explain,recent_evidence,build_casebook

class CasebookTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data=generate(500)
        cls.report=build_casebook(cls.data)
    def test_exact_decomposition(self):
        train,_,test=split(extract(self.data))
        model=fit(train)
        e=explain(model,test[0])
        self.assertAlmostEqual(e["intercept"]+sum(c["logit_contribution"] for c in e["contributions"]),e["logit"],places=12)
        self.assertAlmostEqual(sigmoid(e["logit"]),e["score"],places=12)
        self.assertEqual({c["feature"] for c in e["contributions"]},set(FEATURES))
    def test_casebook_test_only(self):
        cases=self.report["cases"]
        self.assertEqual({c["tx_id"] for c in cases},{t.tx_id for t in self.data[400:]})
        self.assertEqual([c["explanation"]["score"] for c in cases],sorted([c["explanation"]["score"] for c in cases],reverse=True))
    def test_flags_match_threshold(self):
        for c in self.report["cases"]:
            self.assertEqual(c["flagged"],c["explanation"]["score"]>=self.report["threshold"])
    def test_causal_edges(self):
        for c in self.report["cases"]:
            self.assertLessEqual(len(c["prior_edges"]),8)
            for e in c["prior_edges"]:
                self.assertLess(e["minute"],c["minute"])
                self.assertNotIn("label",e)
                self.assertTrue({e["sender"],e["receiver"]}&{c["sender"],c["receiver"]})
    def test_prefix_and_limit(self):
        all_e=recent_evidence(self.data,2)
        prefix=recent_evidence(self.data[:20],2)
        self.assertEqual({k:all_e[k] for k in prefix},prefix)
        self.assertTrue(all(len(v)<=2 for v in all_e.values()))
    def test_duplicates(self):
        rows=[Transaction("T0000001",1,"A0001","A0002",100,0),Transaction("T0000002",2,"A0002","A0001",120,1)]
        self.assertEqual(len(recent_evidence(rows)["T0000002"]),1)
    def test_invalid_limit(self):
        with self.assertRaises(ValueError): recent_evidence(self.data,0)
