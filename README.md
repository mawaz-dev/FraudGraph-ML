# FraudGraph-ML

A reproducible graph-based transaction anomaly research sandbox using entirely synthetic financial transactions. It is not a production fraud detection system or a financial decision system.

## Quick start

Requires Python 3.10+; no third-party packages needed for the core tools.

```bash
python -m fraudgraph.data --count 1000 --accounts 80 --seed 42
python -m unittest discover -s tests -v
```

The generator writes `output/transactions.csv`. Each transaction has a unique synthetic ID, strictly increasing minute, sender/receiver account IDs, integer amount in cents, and a binary **injected anomaly label** used only for research evaluation. No personal or real transaction data is included.

## Development milestones

- Synthetic transaction generator and schema (Patch 01)
- Time-aware graph features
- Leakage-safe machine learning baseline
- Threshold selection and evaluation
- Explainable transaction risk reports
- Local interactive investigation dashboard
- Robustness, deployment and release auditing

See [data contract](docs/data-contract.md) and [progress](docs/portfolio-progress.md). Synthetic effects are intentionally illustrative and may not transfer to real-world financial activity.
