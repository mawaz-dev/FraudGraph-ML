"""Explain synthetic test-set risk scores with exact additive logit contributions."""
import argparse
import json
import math
from collections import defaultdict, deque
from pathlib import Path
from fraudgraph.data import generate,read_csv,validate_stream
from fraudgraph.evaluate import experiment
from fraudgraph.graph import FEATURES

def explain(model,row):
    z=model.standardized(row.values)
    contributions=[{"feature":name,"value":value,"standardized":std,"logit_contribution":std*w} for name,value,std,w in zip(FEATURES,row.values,z,model.weights)]
    contributions.sort(key=lambda r:(-abs(r["logit_contribution"]),r["feature"]))
    logit=model.logit(row.values)
    return {"intercept":model.bias,"logit":logit,"score":model.probability(row.values),"contributions":contributions}

def recent_evidence(transactions,limit=8):
    """Prior incident edges only; deduplicate and return newest first."""
    if type(limit) is not int or not 1<=limit<=100: raise ValueError("limit must be 1..100")
    queues=defaultdict(lambda:deque(maxlen=limit))
    results={}
    for tx in validate_stream(list(transactions)):
        candidates={t.tx_id:t for a in (tx.sender,tx.receiver) for t in queues[a]}
        prior=sorted(candidates.values(),key=lambda t:t.minute,reverse=True)[:limit]
        results[tx.tx_id]=[{"tx_id":t.tx_id,"minute":t.minute,"sender":t.sender,"receiver":t.receiver,"amount_cents":t.amount_cents} for t in prior]
        queues[tx.sender].append(tx)
        queues[tx.receiver].append(tx)
    return results

def build_casebook(transactions):
    transactions=validate_stream(list(transactions))
    model,threshold,summary,test=experiment(transactions)
    evidence=recent_evidence(transactions)
    by_id={tx.tx_id:tx for tx in transactions}
    cases=[]
    for row in test:
        tx=by_id[row.tx_id]
        details=explain(model,row)
        cases.append({"tx_id":tx.tx_id,"minute":tx.minute,"sender":tx.sender,"receiver":tx.receiver,"amount_cents":tx.amount_cents,"synthetic_label":tx.label,"flagged":details["score"]>=threshold,"explanation":details,"prior_edges":evidence[tx.tx_id]})
    cases.sort(key=lambda c:(-c["explanation"]["score"],c["tx_id"]))
    return {"disclaimer":"Synthetic research only. Scores and contributions are not evidence of actual fraud.","threshold":threshold,"evaluation":summary,"cases":cases}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--csv"); p.add_argument("--seed",type=int,default=42)
    p.add_argument("--output",default="output/casebook.json")
    args=p.parse_args()
    report=build_casebook(read_csv(args.csv) if args.csv else generate(1200,80,args.seed))
    path=Path(args.output); path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(json.dumps(report,indent=2,allow_nan=False)+"\n")
    print(f"Saved {len(report['cases'])} synthetic cases to {path}")

if __name__=="__main__": main()
