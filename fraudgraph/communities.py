"""Directed graph community summaries at explicit historical cutoffs (synthetic only)."""
import argparse
from collections import Counter, defaultdict
import json
from pathlib import Path
from fraudgraph.data import generate, validate_stream
from fraudgraph.storage import load_stream

def strongly_connected(adjacency):
    """Iterative Kosaraju: O(vertices + edges), without recursion depth limits."""
    nodes=set(adjacency)
    for neighbors in adjacency.values(): nodes.update(neighbors)
    reverse={v:set() for v in nodes}
    for u,neighbors in adjacency.items():
        for v in neighbors: reverse[v].add(u)
    seen=set()
    order=[]
    for root in sorted(nodes):
        if root in seen: continue
        seen.add(root)
        stack=[(root,iter(sorted(adjacency.get(root,()))))]
        while stack:
            u,neighbors=stack[-1]
            v=next(neighbors,None)
            if v is None:
                order.append(u)
                stack.pop()
            elif v not in seen:
                seen.add(v)
                stack.append((v,iter(sorted(adjacency.get(v,())))))
    assigned=set()
    groups=[]
    for root in reversed(order):
        if root in assigned: continue
        component=[]
        stack=[root]; assigned.add(root)
        while stack:
            u=stack.pop(); component.append(u)
            for v in sorted(reverse[u]):
                if v not in assigned:
                    assigned.add(v); stack.append(v)
        groups.append(sorted(component))
    return sorted(groups)

def community_report(rows, cutoff, window=1440):
    """Summarize reciprocal reachability, not proof of fraud; never inspect labels."""
    rows=validate_stream(list(rows))
    if type(cutoff) is not int or cutoff<0 or type(window) is not int or not 1<=window<=10080:
        raise ValueError("cutoff must be nonnegative; window must be 1..10080 minutes")
    edges=Counter()
    amounts=Counter()
    adjacency=defaultdict(set)
    selected=0
    for tx in rows:
        if tx.minute>cutoff: break
        if tx.minute<=cutoff-window: continue
        pair=(tx.sender,tx.receiver)
        adjacency[tx.sender].add(tx.receiver)
        edges[pair]+=1; amounts[pair]+=tx.amount_cents; selected+=1
    groups=strongly_connected(adjacency)
    owner={node:i for i,members in enumerate(groups) for node in members}
    internal=defaultdict(list)
    for pair in sorted(edges):
        if owner[pair[0]]==owner[pair[1]]:
            internal[owner[pair[0]]].append(pair)
    communities=[]
    for i,members in enumerate(groups):
        if len(members)<2: continue
        pairs=internal[i]
        reciprocal=sum((v,u) in edges for u,v in pairs)
        communities.append({"members":members,"account_count":len(members),
                            "distinct_directed_edges":len(pairs),
                            "transactions":sum(edges[pair] for pair in pairs),
                            "amount_cents":sum(amounts[pair] for pair in pairs),
                            "reciprocal_directed_edges":reciprocal,
                            "density":len(pairs)/(len(members)*(len(members)-1))})
    communities.sort(key=lambda g:(-g["transactions"],g["members"]))
    return {"synthetic_only":True,"cutoff_minute":cutoff,"window_minutes":window,
            "window_transaction_count":selected,"account_count":len(owner),
            "component_count":len(groups),"communities":communities,
            "disclaimer":"Structural summaries only; no finding or prediction of fraud."}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--database")
    p.add_argument("--seed",type=int,default=42)
    p.add_argument("--cutoff",type=int)
    p.add_argument("--window",type=int,default=1440)
    p.add_argument("--output",default="output/communities.json")
    a=p.parse_args()
    rows=load_stream(a.database) if a.database else generate(1200,80,a.seed)
    result=community_report(rows,rows[-1].minute if a.cutoff is None else a.cutoff,a.window)
    path=Path(a.output);path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(json.dumps(result,indent=2,sort_keys=True,allow_nan=False)+"\n")
    print(f"Saved {len(result['communities'])} structural groups to {path}")

if __name__=="__main__": main()
