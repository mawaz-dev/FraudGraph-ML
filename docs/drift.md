# Temporal robustness diagnostics

Run `python -m fraudgraph.drift --windows 4 --bins 5` to create
`output/drift.json`. A supplied CSV must contain only synthetic transactions.

The first 60% of transactions fit the model and empirical quantile edges.
Tied edges collapse; the edge itself is assigned to the upper bin. The next
20% selects the F1 threshold. Contiguous, non-overlapping windows cover
every held-out row exactly once. Each feature and the score has a reference
and window histogram; total variation is half the L1 distance between their
proportions (0 = identical; 1 = disjoint). Flag rate and injected label rate
are separate; single-class windows have null ranking metrics.

The report freezes the reference and threshold before reading held-out
outcomes. It does not retrain, recommend actions, or infer fraud from drift.
Bias and uncertainty from synthetic generation remain; small windows can
produce noisy histograms and metrics.
