"""Validation-only threshold selection and held-out synthetic evaluation."""
import argparse
import json
import math
from pathlib import Path
from statistics import fmean
from fraudgraph.data import generate,read_csv
from fraudgraph.graph import extract
from fraudgraph.model import fit,split

def pairs(labels,scores):
    labels,scores=list(labels),list(scores)
    if not labels or len(labels)!=len(scores) or any(y not in (0,1) for y in labels) or any(not math.isfinite(s) or not 0<=s<=1 for s in scores):
        raise ValueError("invalid evaluation data")
    return list(zip(labels,scores))

def metrics(labels,scores,threshold):
    if not math.isfinite(threshold) or not 0<=threshold<=1: raise ValueError("invalid threshold")
    data=pairs(labels,scores)
    tp=fp=tn=fn=0
    for y,s in data:
        if s>=threshold:
            if y: tp+=1
            else: fp+=1
        elif y: fn+=1
        else: tn+=1
    precision=tp/(tp+fp) if tp+fp else 0.0
    recall=tp/(tp+fn) if tp+fn else 0.0
    f1=2*precision*recall/(precision+recall) if precision+recall else 0.0
    return dict(tp=tp,fp=fp,tn=tn,fn=fn,precision=precision,recall=recall,f1=f1,accuracy=(tp+tn)/len(data))

def ranking_metrics(labels,scores):
    """Grouped scores make ROC AUC and average precision tie invariant."""
    data=pairs(labels,scores)
    pos=sum(y for y,s in data); neg=len(data)-pos
    if not pos or not neg: return {"roc_auc":None,"average_precision":None}
    ordered=sorted(data,key=lambda p:p[1],reverse=True)
    tp=fp=0; area=ap=0.0; i=0
    while i<len(ordered):
        j=i
        while j<len(ordered) and ordered[j][1]==ordered[i][1]: j+=1
        gp=sum(y for y,s in ordered[i:j]); gn=j-i-gp
        # trapezoid across all tied predictions
        area+=(gn/neg)*(tp/pos+(tp+gp)/pos)/2
        tp+=gp; fp+=gn
        ap+=(gp/pos)*(tp/(tp+fp))
        i=j
    return {"roc_auc":area,"average_precision":ap}

def choose_threshold(labels,scores):
    data=pairs(labels,scores)
    ys,ss=zip(*data)
    if set(ys)!={0,1}: raise ValueError("validation requires both classes")
    # Evaluate each distinct score and resolve equal F1 toward the higher threshold.
    best=max((metrics(ys,ss,t)["f1"],t) for t in set(ss)|{1.0})
    return best[1]

def calibration(labels,scores,bins=5):
    data=pairs(labels,scores)
    if type(bins) is not int or bins<1: raise ValueError("invalid bin count")
    buckets=[[] for _ in range(bins)]
    for y,s in data: buckets[min(bins-1,int(s*bins))].append((y,s))
    table=[]
    for i,bucket in enumerate(buckets):
        table.append({"lower":i/bins,"upper":(i+1)/bins,"count":len(bucket),"mean_score":fmean(s for y,s in bucket) if bucket else None,"observed_rate":fmean(y for y,s in bucket) if bucket else None})
    return {"brier":fmean((y-s)**2 for y,s in data),"bins":table}

def experiment(transactions):
    train,val,test=split(extract(transactions))
    model=fit(train)
    vy=[r.label for r in val]; vs=[model.probability(r.values) for r in val]
    threshold=choose_threshold(vy,vs)
    ty=[r.label for r in test]; ts=[model.probability(r.values) for r in test]
    report={"threshold":threshold,"threshold_source":"validation F1 only","sizes":{"train":len(train),"validation":len(val),"test":len(test)},"validation":metrics(vy,vs,threshold),"test":{**metrics(ty,ts,threshold),**ranking_metrics(ty,ts),"calibration":calibration(ty,ts)}}
    return model,threshold,report,test

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--csv"); p.add_argument("--seed",type=int,default=42)
    p.add_argument("--output",default="output/evaluation.json")
    args=p.parse_args()
    _,_,report,_=experiment(read_csv(args.csv) if args.csv else generate(1200,80,args.seed))
    path=Path(args.output); path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(json.dumps(report,indent=2,allow_nan=False)+"\n")
    print(f"Evaluation saved to {path}")

if __name__=="__main__": main()
