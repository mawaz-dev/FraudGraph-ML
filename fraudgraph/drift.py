"""Chronological synthetic drift diagnostics using frozen training reference bins."""
import argparse
from bisect import bisect_right
import json
from pathlib import Path
from statistics import fmean

from fraudgraph.data import generate, read_csv
from fraudgraph.evaluate import choose_threshold, metrics, ranking_metrics
from fraudgraph.graph import FEATURES, extract
from fraudgraph.model import fit, split
from fraudgraph.storage import digest


def reference_edges(values, bins=5):
    """Interior training quantiles, collapsed at ties; constant inputs have one split."""
    if type(bins) is not int or not 2 <= bins <= 20 or not values:
        raise ValueError("requires reference values and 2..20 bins")
    ordered = sorted(values)
    return tuple(sorted({ordered[len(ordered) * i // bins] for i in range(1, bins)}))


def distribution(values, edges):
    if not values:
        raise ValueError("empty distribution")
    counts = [0] * (len(edges) + 1)
    for value in values:
        counts[bisect_right(edges, value)] += 1
    return [n / len(values) for n in counts]


def total_variation(reference, current):
    return sum(abs(a - b) for a, b in zip(reference, current)) / 2


def drift_report(transactions, windows=4, bins=5):
    tx = list(transactions)
    train, val, test = split(extract(tx))
    if type(windows) is not int or not 1 <= windows <= min(20, len(test)):
        raise ValueError("windows must be 1..20 and no greater than test size")
    model = fit(train)
    threshold = choose_threshold([r.label for r in val],
                                 [model.probability(r.values) for r in val])
    train_columns = list(zip(*(r.values for r in train)))
    train_scores = [model.probability(r.values) for r in train]
    keys = (*FEATURES, "model_score")
    reference = {}
    for key, values in zip(keys, (*train_columns, train_scores)):
        edges = reference_edges(values, bins)
        reference[key] = {"edges": edges, "proportions": distribution(values, edges)}
    reports = []
    for i in range(windows):
        rows = test[i * len(test) // windows:(i + 1) * len(test) // windows]
        scores = [model.probability(r.values) for r in rows]
        labels = [r.label for r in rows]
        columns = zip(*(r.values for r in rows))
        changes = {}
        for key, values in zip(keys, (*columns, scores)):
            base = reference[key]
            proportions = distribution(values, base["edges"])
            changes[key] = {"proportions": proportions,
                            "total_variation": total_variation(base["proportions"], proportions)}
        reports.append({"first_minute": rows[0].minute, "last_minute": rows[-1].minute,
                        "rows": len(rows), "mean_score": fmean(scores),
                        "injected_anomaly_rate": fmean(labels),
                        "flag_rate": fmean(s >= threshold for s in scores),
                        "evaluation": {**metrics(labels, scores, threshold),
                                       **ranking_metrics(labels, scores)},
                        "distribution_shift": changes})
    return {"schema_version": 1, "synthetic_only": True,
            "source_sha256": digest(tx), "threshold": threshold,
            "reference_rows": len(train), "validation_rows": len(val), "test_rows": len(test),
            "reference": reference, "windows": reports,
            "limitations": "Diagnostic only. Bins and model fit on training; threshold on validation. Shift is not proof of fraud or failure."}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--csv")
    p.add_argument("--seed", type=int, default=42)
    p.add_argument("--windows", type=int, default=4)
    p.add_argument("--bins", type=int, default=5)
    p.add_argument("--output", default="output/drift.json")
    a = p.parse_args()
    try:
        report = drift_report(read_csv(a.csv) if a.csv else generate(1200, 80, a.seed),
                              a.windows, a.bins)
        path = Path(a.output)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(report, sort_keys=True, indent=2, allow_nan=False) + "\n")
    except (OSError, ValueError) as exc:
        p.error(str(exc))
    print(f"Saved {len(report['windows'])} chronological drift windows to {path}")


if __name__ == "__main__":
    main()
