"""Paired, reproducible multi-seed synthetic graph feature ablation."""
import argparse
from dataclasses import replace
import json
from pathlib import Path
from statistics import fmean
from fraudgraph.data import generate
from fraudgraph.graph import extract
from fraudgraph.model import fit, split
from fraudgraph.evaluate import choose_threshold, metrics, ranking_metrics, calibration
from fraudgraph.storage import digest

MODELS=("amount_only","graph")
MEASURES=("f1","precision","recall","roc_auc","average_precision","brier")

def ablate(rows):
    """Keep the same current amount and replace all historical features by zero."""
    return [replace(r,values=(r.values[0],)+(0.0,)*(len(r.values)-1)) for r in rows]

def evaluate_model(rows):
    train,val,test=split(rows)
    model=fit(train)
    labels=[r.label for r in val]
    scores=[model.probability(r.values) for r in val]
    threshold=choose_threshold(labels,scores)
    ty=[r.label for r in test]; ts=[model.probability(r.values) for r in test]
    result={**metrics(ty,ts,threshold),**ranking_metrics(ty,ts),
            "brier":calibration(ty,ts)["brier"]}
    return {"threshold":threshold,"validation_f1":metrics(labels,scores,threshold)["f1"],
            "test":result,"test_transactions":len(test),"test_injected_anomalies":sum(ty)}

def study(seeds=(42,43,44),count=600,accounts=80):
    seeds=tuple(seeds)
    if not 1<=len(seeds)<=10 or len(set(seeds))!=len(seeds) or any(type(s) is not int or not 0<=s<=2**31-1 for s in seeds):
        raise ValueError("use 1–10 distinct nonnegative integer seeds")
    if type(count) is not int or not 300<=count<=2000: raise ValueError("count must be 300..2000")
    if type(accounts) is not int or not 8<=accounts<=300: raise ValueError("accounts must be 8..300")
    runs=[]
    for seed in seeds:
        tx=generate(count,accounts,seed)
        rows=extract(tx)
        try:
            models={"amount_only":evaluate_model(ablate(rows)),"graph":evaluate_model(rows)}
        except ValueError as exc:
            raise ValueError(f"seed {seed}: model or validation could not be fitted") from exc
        runs.append({"seed":seed,"source_sha256":digest(tx),"models":models})
    aggregates={}
    for method in MODELS:
        aggregates[method]={}
        for metric in MEASURES:
            values=[run["models"][method]["test"][metric] for run in runs]
            valid=[v for v in values if v is not None]
            aggregates[method][metric]={"mean":fmean(valid) if valid else None,
                                       "min":min(valid) if valid else None,
                                       "max":max(valid) if valid else None,
                                       "seeds":len(valid)}
    paired={}
    for metric in MEASURES:
        deltas=[run["models"]["graph"]["test"][metric]-run["models"]["amount_only"]["test"][metric]
                for run in runs if all(run["models"][m]["test"][metric] is not None for m in MODELS)]
        paired[metric]={"mean_graph_minus_amount":fmean(deltas) if deltas else None,"seeds":len(deltas)}
    return {"schema_version":1,"synthetic_only":True,"count_per_seed":count,"accounts":accounts,
            "split":"chronological 60/20/20; independently chosen validation F1 thresholds",
            "runs":runs,"aggregates":aggregates,"paired":paired,
            "limitations":"Synthetic generator only; seeds are sensitivity checks, not independent real-world validation."}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--seed",type=int,action="append")
    p.add_argument("--count",type=int,default=600)
    p.add_argument("--accounts",type=int,default=80)
    p.add_argument("--output",default="output/study.json")
    a=p.parse_args()
    try: result=study(a.seed or (42,43,44),a.count,a.accounts)
    except ValueError as exc: p.error(str(exc))
    path=Path(a.output);path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(json.dumps(result,sort_keys=True,indent=2,allow_nan=False)+"\n")
    print(f"Saved {len(result['runs'])} paired seed studies to {path}")

if __name__=="__main__": main()
