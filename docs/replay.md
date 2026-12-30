# Offline frozen-model replay

```sh
python -m fraudgraph.artifact --seed 42
python -m fraudgraph.replay output/model-artifact.json --seed 42
python -m fraudgraph.replay output/model-artifact.json --seed 42 --verify
```

Use equivalent `--database` or `--csv` sources for both commands. The input
must begin with exactly the training/validation transactions from the artifact.
Replay validates that prefix's digest and boundary, seeds the original
causal history, then scores only later rows, updating history after each
feature calculation. The threshold and coefficients never change.
Injected labels affect retrospective metrics only, not predictions.
Later suffix rows may be appended without changing earlier scores.

The JSON contains source/model fingerprints, ordered predictions, confusion
metrics, calibration and ranking metrics. Verification recomputes all bytes
from input and artifact; it rejects missing, changed or symlinked reports.
The output is exclusively created and is not a signed audit or a production
inference service. Use fictional data only.
