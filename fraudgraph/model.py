"""Chronological training and dependency-free regularized logistic regression."""
from dataclasses import dataclass
import argparse
import json
import math
from pathlib import Path
from statistics import fmean, pstdev
from fraudgraph.graph import FEATURES, extract
from fraudgraph.data import generate, read_csv

def sigmoid(logit):
    if logit >= 0:
        return 1 / (1 + math.exp(-logit))
    e = math.exp(logit)
    return e / (1 + e)

def split(rows):
    """60% train, 20% validation, 20% test; no shuffled leakage."""
    rows = list(rows)
    if len(rows) < 10 or any(a.minute >= b.minute for a,b in zip(rows,rows[1:])):
        raise ValueError("need at least 10 ordered feature rows")
    a,b = int(len(rows)*0.6),int(len(rows)*0.8)
    return rows[:a],rows[a:b],rows[b:]

@dataclass(frozen=True)
class LogisticModel:
    mean: tuple
    scale: tuple
    weights: tuple
    bias: float

    def standardized(self, values):
        if len(values)!=len(self.weights) or not all(math.isfinite(x) for x in values):
            raise ValueError("invalid feature vector")
        return tuple((x-m)/s for x,m,s in zip(values,self.mean,self.scale))

    def logit(self, values):
        return self.bias + sum(x*w for x,w in zip(self.standardized(values),self.weights))

    def probability(self, values):
        return sigmoid(self.logit(values))

def fit(rows, epochs=200, rate=0.3, penalty=0.01):
    rows=list(rows)
    if len(rows)<2 or {r.label for r in rows}!={0,1}:
        raise ValueError("training requires both classes")
    if type(epochs) is not int or epochs<1 or not math.isfinite(rate) or rate<=0 or not math.isfinite(penalty) or penalty<0:
        raise ValueError("invalid optimization settings")
    if any(len(r.values)!=len(FEATURES) or not all(math.isfinite(v) for v in r.values) for r in rows):
        raise ValueError("invalid features")
    cols=list(zip(*(r.values for r in rows)))
    mean=tuple(fmean(c) for c in cols)
    scale=tuple(pstdev(c) or 1.0 for c in cols)
    X=[tuple((x-m)/s for x,m,s in zip(r.values,mean,scale)) for r in rows]
    w=[0.0]*len(FEATURES)
    b=0.0
    n=len(rows)
    for _ in range(epochs):
        grad=[0.0]*len(w)
        gb=0.0
        for x,row in zip(X,rows):
            err=sigmoid(b+sum(a*v for a,v in zip(x,w)))-row.label
            gb+=err
            for j,val in enumerate(x): grad[j]+=err*val
        w=[v-rate*(g/n+penalty*v) for v,g in zip(w,grad)]
        b-=rate*gb/n
    if not all(math.isfinite(a) for a in (*w,b)):
        raise ValueError("optimization diverged")
    return LogisticModel(mean,scale,tuple(w),b)

def log_loss(model,rows):
    """Stable binary cross-entropy in logit space."""
    if not rows: raise ValueError("empty evaluation set")
    z=[model.logit(r.values) for r in rows]
    return fmean(max(a,0)-r.label*a+math.log1p(math.exp(-abs(a))) for a,r in zip(z,rows))

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--csv")
    parser.add_argument("--seed",type=int,default=42)
    parser.add_argument("--output",default="output/baseline.json")
    args=parser.parse_args()
    rows=extract(read_csv(args.csv) if args.csv else generate(1200,80,args.seed))
    train,validation,test=split(rows)
    model=fit(train)
    report={"feature_names":FEATURES,"sizes":{"train":len(train),"validation":len(validation),"test_reserved":len(test)},"training_log_loss":log_loss(model,train),"validation_log_loss":log_loss(model,validation),"model":{"mean":model.mean,"scale":model.scale,"weights":model.weights,"bias":model.bias}}
    path=Path(args.output)
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(json.dumps(report,indent=2,allow_nan=False)+"\n")
    print(f"Baseline saved to {path}; test data reserved")

if __name__=="__main__": main()
