"""Replay synthetic suffix scoring with a frozen model and verified history."""
import argparse
import hashlib
import json
from pathlib import Path
import sqlite3

from fraudgraph.artifact import load_artifact, validate_artifact
from fraudgraph.bundle import canonical
from fraudgraph.data import generate, read_csv, validate_stream
from fraudgraph.evaluate import calibration, metrics, ranking_metrics
from fraudgraph.graph import GraphHistory
from fraudgraph.storage import digest, load_stream


def replay(transactions, artifact):
    """Verify training/validation prefix, reconstruct causal state, score later rows."""
    model = validate_artifact(artifact)
    rows = validate_stream(list(transactions))
    reference = artifact["reference"]
    count = reference["training_rows"] + reference["validation_rows"]
    if len(rows) <= count:
        raise ValueError("replay requires verified prefix and at least one later transaction")
    prefix = rows[:count]
    if prefix[-1].minute != reference["last_minute"] or digest(prefix) != reference["prefix_sha256"]:
        raise ValueError("training/validation prefix mismatch")
    history = GraphHistory(artifact["history_window_minutes"])
    for tx in prefix:
        history.observe(tx)
    threshold = artifact["threshold"]
    predictions = []
    for tx in rows[count:]:
        features = history.observe(tx)
        score = model.probability(features.values)
        predictions.append({"tx_id": tx.tx_id, "minute": tx.minute, "score": score,
                            "flagged": score >= threshold, "injected_label": tx.label})
    labels = [entry["injected_label"] for entry in predictions]
    scores = [entry["score"] for entry in predictions]
    return {"schema_version": 1, "synthetic_only": True,
            "model_sha256": hashlib.sha256(canonical(artifact)).hexdigest(),
            "source_sha256": digest(rows), "verified_prefix_rows": count,
            "scored_rows": len(predictions), "threshold": threshold,
            "evaluation": {**metrics(labels, scores, threshold),
                           **ranking_metrics(labels, scores),
                           "calibration": calibration(labels, scores)},
            "predictions": predictions,
            "limitations": "Frozen synthetic research scoring. Labels are used only for retrospective evaluation."}


def write_replay(path, report, verify=False):
    path = Path(path)
    content = canonical(report)
    if verify:
        if path.is_symlink() or not path.is_file() or path.stat().st_size != len(content):
            raise ValueError("replay report integrity mismatch")
        if path.read_bytes() != content:
            raise ValueError("replay report integrity mismatch")
    else:
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("xb") as f:
            f.write(content)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("artifact")
    source = parser.add_mutually_exclusive_group()
    source.add_argument("--database")
    source.add_argument("--csv")
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--output", default="output/replay.json")
    parser.add_argument("--verify", action="store_true")
    args = parser.parse_args()
    try:
        artifact = load_artifact(args.artifact)
        rows = (load_stream(args.database) if args.database else
                read_csv(args.csv) if args.csv else generate(1200, 80, args.seed))
        report = replay(rows, artifact)
        write_replay(args.output, report, args.verify)
    except (OSError, ValueError, sqlite3.Error) as exc:
        parser.error(str(exc))
    print(json.dumps({"action": "verified" if args.verify else "exported",
                      "scored_rows": report["scored_rows"],
                      "source_sha256": report["source_sha256"]}, sort_keys=True))


if __name__ == "__main__":
    main()
