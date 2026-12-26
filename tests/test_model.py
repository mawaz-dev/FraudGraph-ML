import unittest
from dataclasses import replace
from statistics import fmean
from fraudgraph.data import generate
from fraudgraph.graph import extract, FEATURES
from fraudgraph.model import fit, split, sigmoid, log_loss

class ModelTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows=extract(generate(500))
        cls.train,cls.val,cls.test=split(cls.rows)
        cls.model=fit(cls.train)
    def test_split_chronological(self):
        self.assertEqual([len(self.train),len(self.val),len(self.test)],[300,100,100])
        self.assertLess(self.train[-1].minute,self.val[0].minute)
        self.assertLess(self.val[-1].minute,self.test[0].minute)
    def test_training_only_scaler(self):
        self.assertAlmostEqual(self.model.mean[0],fmean(r.values[0] for r in self.train))
        self.assertNotAlmostEqual(self.model.mean[0],fmean(r.values[0] for r in self.rows))
    def test_deterministic(self):
        self.assertEqual(self.model,fit(self.train))
    def test_learning(self):
        weak=fit(self.train,epochs=1)
        self.assertLess(log_loss(self.model,self.train),log_loss(weak,self.train))
    def test_score_bounds(self):
        self.assertTrue(all(0<=self.model.probability(r.values)<=1 for r in self.val))
        self.assertEqual(sigmoid(1000),1)
        self.assertEqual(sigmoid(-1000),0)
    def test_one_class(self):
        with self.assertRaises(ValueError): fit([replace(r,label=0) for r in self.train])
    def test_bad_input(self):
        with self.assertRaises(ValueError): split(self.rows[::-1])
        with self.assertRaises(ValueError): self.model.probability((1,))
        with self.assertRaises(ValueError): fit(self.train,rate=float("nan"))
    def test_constant_column(self):
        rows=[replace(r,values=(3.0,)+r.values[1:]) for r in self.train]
        model=fit(rows,epochs=10)
        self.assertEqual(model.scale[0],1)
        self.assertEqual(model.standardized(rows[0].values)[0],0)
