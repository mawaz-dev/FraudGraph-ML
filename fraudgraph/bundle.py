"""Export and independently replay a deterministic synthetic research evidence bundle."""
import argparse
import hashlib
import json
from pathlib import Path
import sqlite3

from fraudgraph.casebook import build_casebook
from fraudgraph.communities import community_report
from fraudgraph.storage import digest, load_stream


def canonical(value):
    return (json.dumps(value, sort_keys=True, indent=2, allow_nan=False,
                       ensure_ascii=True) + "\n").encode("utf-8")


def snapshot(database, cutoff=None, window=1440):
    rows = load_stream(database)
    cutoff = rows[-1].minute if cutoff is None else cutoff
    graph = community_report(rows, cutoff, window)
    files = {
        "casebook.json": canonical(build_casebook(rows)),
        "communities.json": canonical(graph),
    }
    manifest = {
        "schema_version": 1, "synthetic_only": True,
        "source": {"sha256": digest(rows), "rows": len(rows)},
        "community_parameters": {"cutoff_minute": cutoff, "window_minutes": window},
        "files": {name: {"sha256": hashlib.sha256(data).hexdigest(), "bytes": len(data)}
                  for name, data in sorted(files.items())},
        "disclaimer": "Reproducible synthetic research evidence, not a fraud finding or a signed audit.",
    }
    files["manifest.json"] = canonical(manifest)
    return files


def export_bundle(database, destination, cutoff=None, window=1440):
    """Never overwrite an existing destination, including unrelated outputs."""
    files = snapshot(database, cutoff, window)
    destination = Path(destination)
    destination.mkdir(parents=False, exist_ok=False)
    created = []
    try:
        for name, data in sorted(files.items()):
            path = destination / name
            with path.open("xb") as output:
                created.append(path)
                output.write(data)
    except BaseException:
        for path in created:
            path.unlink(missing_ok=True)
        try:
            destination.rmdir()
        except OSError:
            pass
        raise
    return json.loads(files["manifest.json"])


def verify_bundle(database, destination, cutoff=None, window=1440):
    """Rebuild from the verified archive; reject extra, missing or changed files."""
    expected = snapshot(database, cutoff, window)
    destination = Path(destination)
    if destination.is_symlink() or not destination.is_dir():
        raise ValueError("bundle must be a real directory")
    actual = {path.name: path for path in destination.iterdir()}
    if set(actual) != set(expected):
        raise ValueError("bundle file set mismatch")
    for name, data in sorted(expected.items()):
        path = actual[name]
        if path.is_symlink() or not path.is_file() or path.stat().st_size != len(data):
            raise ValueError(f"bundle file integrity mismatch: {name}")
        if path.read_bytes() != data:
            raise ValueError(f"bundle file integrity mismatch: {name}")
    return json.loads(expected["manifest.json"])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("database")
    parser.add_argument("destination")
    parser.add_argument("--cutoff", type=int)
    parser.add_argument("--window", type=int, default=1440)
    parser.add_argument("--verify", action="store_true")
    args = parser.parse_args()
    operation = verify_bundle if args.verify else export_bundle
    try:
        manifest = operation(args.database, args.destination, args.cutoff, args.window)
    except (OSError, ValueError, sqlite3.Error) as exc:
        parser.error(str(exc))
    print(json.dumps({"action": "verified" if args.verify else "exported",
                      "source": manifest["source"], "files": manifest["files"]}, sort_keys=True))


if __name__ == "__main__":
    main()
