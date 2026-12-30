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

## Graph features

```python
from fraudgraph.data import generate
from fraudgraph.graph import FEATURES, extract
print(dict(zip(FEATURES, extract(generate(20))[-1].values)))
```

Each row combines the current transaction amount with prior directed graph degrees, recurring/reverse edges, shared neighbors, recent 60-minute activity and relative amounts. The current transaction updates the graph **after** feature extraction. See [feature design](docs/graph-features.md).

## Machine learning baseline

```bash
python -m fraudgraph.model --seed 42
```

The report in `output/baseline.json` contains the feature order, training-only scaler, coefficients and train/validation log losses. A logistic classifier learns from the first 60% of the chronologically ordered stream, validates on the next 20% and reserves the last 20% for evaluation. No anomaly label or future graph edge is included in the features. See [model design](docs/model.md).

## Held-out evaluation

```bash
python -m fraudgraph.evaluate --seed 42
```

Inspect `output/evaluation.json` for validation-selected F1 threshold, test confusion matrix, precision/recall/F1, tie-aware ROC AUC and average precision, Brier score and five calibration bins. Undefined ranking metrics on one-class sets are reported as null. Results are synthetic only. See [evaluation methodology](docs/evaluation.md).

## Explain synthetic cases

```bash
python -m fraudgraph.casebook --seed 42
```

The ranked held-out cases in `output/casebook.json` include transaction context, model score, validation-threshold flag, exact additive logit contributions and up to eight earlier incident edges. Synthetic labels are included only for comparison, never as explanatory inputs. See [interpretation notes](docs/casebook.md).

## Interactive local dashboard

```bash
python -m fraudgraph.web
```

Open http://127.0.0.1:8000 in a browser. Search synthetic transaction/account IDs, toggle flagged-only filtering, select a ranked case, inspect its current/prior directed network and read signed logit contributions. The server binds only to loopback, serves generated synthetic data read-only and loads no external scripts.

Browser interaction checks and real screenshot/video capture are available from the GitHub Actions **dashboard-walkthrough** artifact. To reproduce locally, install Playwright and Chromium:

```bash
python -m pip install playwright==1.51.0
python -m playwright install chromium
python -m fraudgraph.demo.browser
```

Captures appear in `output/browser/`. See [dashboard guide](docs/dashboard.md).

## Patch 07 — Validated SQLite transaction archive

Create an immutable synthetic snapshot and replay it through the strict schema:

```sh
python -m fraudgraph.storage output/archive.sqlite
python -m fraudgraph.storage output/archive.sqlite --verify
```

[Storage guide](docs/storage.md) explains validated CSV import and integrity limits.

## Patch 08 — Historical graph communities

```sh
python -m fraudgraph.communities --database output/archive.sqlite --window 1440
```

Explore mutually reachable account groups in a bounded historical window,
with directed-edge density and internal transaction totals. [Method and limitations](docs/communities.md).

## Patch 09 — Archive-backed research API

```sh
python -m fraudgraph.web --database output/archive.sqlite
curl http://127.0.0.1:8000/api/source
curl 'http://127.0.0.1:8000/api/communities?window=1440'
```

The server verifies the optional synthetic archive at startup and returns
read-only casebook, source and graph-community endpoints. [API guide](docs/api.md).

## Patch 10 — Historical community dashboard

While the local app is running, scroll to **Historical graph communities**.
Choose the cutoff minute and window length, compare internal transaction
counts and density, and expand a group's member IDs. The display handles
empty windows and adapts to narrow screens. [Dashboard guide](docs/dashboard.md).

## Patch 11 — Matched multi-seed graph feature ablation

```sh
python -m fraudgraph.study --seed 42 --seed 43 --seed 44 --count 600
```

Compare amount-only and causal graph logistic models using the same held-out
transactions and separately tuned validation thresholds. The report includes
source hashes, per-seed measures and paired differences. [Research method](docs/study.md).

## Patch 12 — Reproducible evidence bundle

```sh
python -m fraudgraph.bundle output/archive.sqlite output/evidence
python -m fraudgraph.bundle output/archive.sqlite output/evidence --verify
```

Export the synthetic held-out casebook and historical community summaries
with an independent source-integrity replay and per-file hashes. See the
[evidence guide](docs/evidence.md) for reproducibility and integrity limits.

### Actual dashboard previews

![Synthetic investigation dashboard](docs/media/dashboard.png)

![Historical community explorer](docs/media/communities.png)

[Mobile view](docs/media/communities-mobile.png) · [Short browser demo (WebM)](docs/media/dashboard-demo.webm) · [Capture provenance](docs/media/capture.md)

## Patch 13 — Temporal robustness diagnostics

```sh
python -m fraudgraph.drift --windows 4 --bins 5
```

Compare held-out chronological windows with training-only feature and score
distributions, fixed validation thresholds, and outcome metrics. See
[drift methodology](docs/drift.md).

## Patch 14 — Frozen model artifact

```sh
python -m fraudgraph.artifact --seed 42
```

Export a versioned, strictly validated JSON model with the causal feature
contract, training-only scaler, validation threshold, and training/validation
prefix fingerprint. See [artifact format](docs/artifact.md).

## Patch 15 — Verified offline inference replay

```sh
python -m fraudgraph.replay output/model-artifact.json --seed 42
python -m fraudgraph.replay output/model-artifact.json --seed 42 --verify
```

Reconstruct the verified history without retraining, score only subsequent
synthetic transactions, and independently reproduce the analysis report.
See [replay guide](docs/replay.md).
