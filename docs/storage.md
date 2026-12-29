# Synthetic transaction archive

Run from the repository root with Python 3.10+ and SQLite 3.37+ (STRICT tables):

```sh
python -m fraudgraph.storage output/archive.sqlite --seed 42
python -m fraudgraph.storage output/archive.sqlite --verify
python -m fraudgraph.storage output/other.sqlite --csv output/transactions.csv
```

The CSV path must contain fictional synthetic transactions only. Validation
checks IDs, chronology, amounts and labels before writing; integer cents and
strict table constraints preserve numeric values. Indexes support account/time
queries; a read-only transaction replays all rows chronologically and checks the
canonical JSON digest and row count. Reimport of identical rows is idempotent;
a different or damaged archive is rejected, never overwritten. A digest detects
accidental changes, not trusted provenance or deliberate modification of both
rows and digest. Keep the archive on a trusted local filesystem.
