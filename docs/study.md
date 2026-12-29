# Reproducible graph-feature ablation study

```sh
python -m fraudgraph.study --seed 42 --seed 43 --seed 44 --count 600
```

Each seed creates the same synthetic transaction stream for two predictors.
The amount-only model retains only the current log amount and zeros historical
graph features; the full model uses the established causal graph features.
Both use the same regularized logistic training and chronological 60/20/20
split. Threshold selection uses validation F1 separately, never test labels.

The JSON contains per-seed source digests, matched supports, thresholds,
held-out confusion and ranking metrics, Brier score, descriptive mean/min/max,
and paired graph-minus-amount differences. Null ranking metrics stay null
for one-class evaluations; aggregate support counts are explicit.
Lower Brier is better; higher F1/ROC AUC/AP is generally better. Seed variation
is a sensitivity exercise, not a confidence interval or evidence of
generalization to actual fraud. No real transaction data is supported.
