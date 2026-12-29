from dataclasses import replace
import unittest
from fraudgraph.communities import strongly_connected, community_report
from fraudgraph.data import Transaction

def tx(n,m,s,r,amount=100,label=0):
    return Transaction(f"T{n:07d}",m,f"A{s:04d}",f"A{r:04d}",amount,label)

class CommunityTests(unittest.TestCase):
    def test_directed_components(self):
        self.assertEqual(strongly_connected({"a":{"b"},"b":{"c"},"c":{"a","d"},"d":{"e"}}),
                         [["a","b","c"],["d"],["e"]])

    def test_deep_chain(self):
        a={str(i):{str(i+1)} for i in range(2000)}
        self.assertEqual(len(strongly_connected(a)),2001)

    def test_exact_summary_and_window_cutoff(self):
        rows=[tx(0,1,0,2),tx(1,10,0,1,200),tx(2,11,1,0,300),tx(3,12,0,1,400),tx(4,13,1,2),tx(5,14,2,1)]
        out=community_report(rows,13,12)
        self.assertEqual(out["window_transaction_count"],4)
        self.assertEqual(out["communities"],[{"members":["A0000","A0001"],"account_count":2,
          "distinct_directed_edges":2,"transactions":3,"amount_cents":900,"reciprocal_directed_edges":2,"density":1.0}])

    def test_prefix_and_labels_invariant(self):
        rows=[tx(0,1,0,1),tx(1,2,1,0),tx(2,3,1,2),tx(3,4,2,1)]
        first=community_report(rows[:2],2,3)
        self.assertEqual(first,community_report(rows,2,3))
        self.assertEqual(first,community_report([replace(r,label=1) for r in rows],2,3))

    def test_empty_and_invalid(self):
        self.assertEqual(community_report([],0,1)["communities"],[])
        for cutoff,window in ((-1,1),(0,0),(0,10081),(True,1)):
            with self.assertRaises(ValueError): community_report([],cutoff,window)
