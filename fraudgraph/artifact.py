"""Versioned, strictly validated synthetic logistic model artifacts (plain JSON)."""
import argparse
import json
import math
from pathlib import Path
import re
import sqlite3

from fraudgraph.bundle import canonical
from fraudgraph.data import generate, read_csv, validate_stream
from fraudgraph.evaluate import choose_threshold
from fraudgraph.graph import FEATURES, extract
from fraudgraph.model import LogisticModel, fit, split
from fraudgraph.storage import digest, load_stream

MAX_BYTES = 32_768
SCHEMA_VERSION = 1


def create_artifact(transactions):
    rows = validate_stream(list(transactions))
    train_tx, val_tx, _ = split(rows)
    prefix = train_tx + val_tx
    features = extract(prefix)
    train, val = features[:len(train_tx)], features[len(train_tx):]
    model = fit(train)
    threshold = choose_threshold([r.label for r in val],
                                 [model.probability(r.values) for r in val])
    artifact = {"schema_version": SCHEMA_VERSION, "synthetic_only": True,
                "algorithm": "logistic-l2-v1", "feature_names": list(FEATURES),
                "history_window_minutes": 60, "threshold": threshold,
                "model": {"mean": list(model.mean), "scale": list(model.scale),
                          "weights": list(model.weights), "bias": model.bias},
                "reference": {"prefix_sha256": digest(prefix),
                              "training_rows": len(train), "validation_rows": len(val),
                              "last_minute": prefix[-1].minute}}
    validate_artifact(artifact)
    return artifact


def exact_keys(value, keys):
    if not isinstance(value, dict) or set(value) != set(keys):
        raise ValueError("unexpected artifact fields")


def number(value):
    if type(value) not in (int, float):
        raise ValueError("artifact numbers must be finite")
    try:
        if not math.isfinite(value) or abs(value) > 1e12:
            raise ValueError("artifact number outside supported range")
    except OverflowError as exc:
        raise ValueError("artifact number outside supported range") from exc
    return float(value)


def validate_artifact(value):
    """Return a usable model only for the exact supported schema; no pickle or eval."""
    exact_keys(value, ("schema_version", "synthetic_only", "algorithm", "feature_names",
                       "history_window_minutes", "threshold", "model", "reference"))
    if (type(value["schema_version"]) is not int or value["schema_version"] != SCHEMA_VERSION
            or value["synthetic_only"] is not True or value["algorithm"] != "logistic-l2-v1"
            or value["feature_names"] != list(FEATURES)
            or type(value["history_window_minutes"]) is not int or value["history_window_minutes"] != 60):
        raise ValueError("unsupported artifact schema, algorithm or feature order")
    if not 0 <= number(value["threshold"]) <= 1:
        raise ValueError("invalid threshold")
    raw = value["model"]
    exact_keys(raw, ("mean", "scale", "weights", "bias"))
    vectors = []
    for key in ("mean", "scale", "weights"):
        if type(raw[key]) is not list or len(raw[key]) != len(FEATURES):
            raise ValueError("invalid model vector length")
        vectors.append(tuple(number(v) for v in raw[key]))
    if any(v < 1e-12 for v in vectors[1]):
        raise ValueError("model scales must be positive and at least 1e-12")
    reference = value["reference"]
    exact_keys(reference, ("prefix_sha256", "training_rows", "validation_rows", "last_minute"))
    hashed = reference["prefix_sha256"]
    if not isinstance(hashed, str) or not re.fullmatch(r"[0-9a-f]{64}", hashed):
        raise ValueError("invalid reference hash")
    for key in ("training_rows", "validation_rows", "last_minute"):
        minimum = 0 if key == "last_minute" else 2
        if type(reference[key]) is not int or not minimum <= reference[key] <= 2**63-1:
            raise ValueError("invalid reference span")
    return LogisticModel(*vectors, number(raw["bias"]))


def unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate JSON field")
        result[key] = value
    return result


def load_artifact(path):
    with Path(path).open("rb") as f:
        raw = f.read(MAX_BYTES + 1)
    if len(raw) > MAX_BYTES:
        raise ValueError("artifact too large")
    try:
        value = json.loads(raw.decode("utf-8"), object_pairs_hook=unique_object)
    except (UnicodeError, ValueError, RecursionError) as exc:
        raise ValueError("invalid artifact JSON") from exc
    validate_artifact(value)
    return value


def save_artifact(path, value):
    validate_artifact(value)
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("xb") as f:
        f.write(canonical(value))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    source = parser.add_mutually_exclusive_group()
    source.add_argument("--database")
    source.add_argument("--csv")
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--output", default="output/model-artifact.json")
    args = parser.parse_args()
    try:
        tx = (load_stream(args.database) if args.database else
              read_csv(args.csv) if args.csv else generate(1200, 80, args.seed))
        artifact = create_artifact(tx)
        save_artifact(args.output, artifact)
    except (OSError, ValueError, sqlite3.Error) as exc:
        parser.error(str(exc))
    print(f"Saved validated synthetic model artifact to {args.output}")


if __name__ == "__main__":
    main()
