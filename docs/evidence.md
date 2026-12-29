# Synthetic research evidence bundles

Create the verified archive first, then export and replay:

```sh
python -m fraudgraph.storage output/archive.sqlite
python -m fraudgraph.bundle output/archive.sqlite output/evidence
python -m fraudgraph.bundle output/archive.sqlite output/evidence --verify
```

The destination's parent must exist. Export refuses to overwrite any existing
destination. For a bounded historical report, pass `--cutoff 2400 --window 720`
to both commands. With no cutoff, the final archive minute is used.

- `casebook.json`: held-out model scores, explanations, prior edges and metrics for
  the entire archived stream with the existing chronological evaluation method.
- `communities.json`: structural graph summary at the requested cutoff/window.
- `manifest.json`: schema version, synthetic-only flag, source row count and hash,
  community options, byte lengths and SHA-256 checksums for both reports.

The casebook models the complete archived history; the community cutoff only
controls the structural graph report. Replay independently rebuilds every file
from the verified source, rather than trusting hashes asserted in the manifest.
It rejects extra, missing, changed and symlinked files. The same implementation,
input and parameters produce byte-identical JSON in the same environment.
Floating-point implementation differences across platforms may change bytes;
replay is not a cryptographic signature, source authentication, or evidence of
real fraud. Use fictional synthetic data only. Do not publish real account data.
