# Directed community exploration

This descriptive research view groups accounts with mutual directed
reachability in a historical transaction window. An iterative two-pass
Kosaraju traversal finds strongly connected components. A singleton is
counted but not shown as a multi-account group. Within each group, the report
gives unique directed edges, internal transaction count, exact cents,
reciprocal edge count and edge density. Inter-group edges are excluded.

```sh
python -m fraudgraph.communities --database output/archive.sqlite --window 1440
python -m fraudgraph.communities --seed 42 --cutoff 4000 --window 240
```

Window semantics are (cutoff - window, cutoff]; events after the cutoff and
injected labels are not used. The default cutoff is the last synthetic event.
Groups indicate graph topology, not actual fraud, intent or guilt.
