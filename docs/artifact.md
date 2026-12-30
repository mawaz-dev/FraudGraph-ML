# Frozen model artifact

```sh
python -m fraudgraph.artifact --seed 42
# Or use a verified synthetic archive:
python -m fraudgraph.artifact --database output/archive.sqlite --output output/archive-model.json
```

The strict v1 JSON format records the fixed feature order and causal window,
training-only scaler, coefficients, bias, validation-only threshold, and
SHA-256 of the exact training/validation prefix. Held-out labels and values
do not enter the artifact. It uses no serialized executable objects.
A bounded loader rejects unexpected fields, duplicate JSON keys, unsupported
versions, invalid vectors and non-finite values.

Save is exclusive: use a new file name to train again. The reference digest
identifies the prefix and cannot establish authenticity or real-world validity.
The model is for synthetic educational experiments only.
