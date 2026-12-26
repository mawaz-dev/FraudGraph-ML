# Synthetic transaction contract

| Field | Type | Contract |
|---|---|---|
| tx_id | string | Unique T followed by seven digits |
| minute | integer | Nonnegative, strictly increases across the file |
| sender / receiver | string | A followed by four digits; distinct |
| amount_cents | integer | Positive, capped at 1,000,000,000 |
| label | integer | 0 ordinary, 1 injected anomaly |

The seeded simulator draws account pairs and log-normal ordinary amounts and injects a mixture of concentrated recurring account pairs and larger-amount flows. The generator does not represent a bank, criminal network, or actual payment system. Labels are artificial ground truth; never use them as model features. Future graph features must be calculated only from observations preceding a transaction.

CSV has an exact header and rejects malformed fields, duplicate IDs and out-of-order timestamps. Generated files are ignored by Git.
