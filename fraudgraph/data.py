"""Deterministic synthetic transaction stream and strict CSV schema."""
from dataclasses import dataclass, fields
import argparse
import csv
from pathlib import Path
import random
import re

ACCOUNT = re.compile(r"A[0-9]{4}\Z")
TXID = re.compile(r"T[0-9]{7}\Z")
MAX_AMOUNT = 10_000_000_00

@dataclass(frozen=True)
class Transaction:
    tx_id: str
    minute: int
    sender: str
    receiver: str
    amount_cents: int
    label: int

    def __post_init__(self):
        if not TXID.fullmatch(self.tx_id):
            raise ValueError("invalid transaction id")
        if type(self.minute) is not int or self.minute < 0:
            raise ValueError("invalid minute")
        if not ACCOUNT.fullmatch(self.sender) or not ACCOUNT.fullmatch(self.receiver) or self.sender == self.receiver:
            raise ValueError("invalid account pair")
        if type(self.amount_cents) is not int or not 0 < self.amount_cents <= MAX_AMOUNT:
            raise ValueError("invalid amount")
        if type(self.label) is not int or self.label not in (0, 1):
            raise ValueError("invalid label")

COLUMNS = tuple(f.name for f in fields(Transaction))

def generate(count=1000, accounts=80, seed=42):
    """Create illustrative benign and injected anomalous flows, not real fraud."""
    if type(count) is not int or not 1 <= count <= 1_000_000:
        raise ValueError("count must be 1..1000000")
    if type(accounts) is not int or not 8 <= accounts <= 10000:
        raise ValueError("accounts must be 8..10000")
    rng = random.Random(seed)
    ids = [f"A{i:04d}" for i in range(accounts)]
    rings = ids[: max(3, accounts // 10)]
    minute = 0
    result = []
    for i in range(count):
        minute += rng.randint(1, 8)
        anomalous = int(rng.random() < 0.12)
        if anomalous and rng.random() < 0.7:
            sender = rng.choice(rings)
            receiver = rng.choice([a for a in rings if a != sender])
            amount = rng.randint(10_000, 150_000)
        else:
            sender, receiver = rng.sample(ids, 2)
            amount = min(200_000, max(100, int(rng.lognormvariate(8.2 if not anomalous else 9.7, 1.15))))
        result.append(Transaction(f"T{i:07d}", minute, sender, receiver, amount, anomalous))
    return result

def validate_stream(rows):
    seen = set()
    last = -1
    for tx in rows:
        if not isinstance(tx, Transaction):
            raise ValueError("expected Transaction")
        if tx.tx_id in seen or tx.minute <= last:
            raise ValueError("duplicate id or non-increasing time")
        seen.add(tx.tx_id)
        last = tx.minute
    return rows

def write_csv(path, rows):
    rows = validate_stream(list(rows))
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(COLUMNS)
        writer.writerows(tuple(getattr(tx, field) for field in COLUMNS) for tx in rows)

def read_csv(path):
    with Path(path).open(newline="", encoding="utf-8") as f:
        reader = csv.reader(f)
        if tuple(next(reader, [])) != COLUMNS:
            raise ValueError("unexpected CSV schema")
        rows = []
        for line, row in enumerate(reader, 2):
            try:
                if len(row) != len(COLUMNS):
                    raise ValueError("column count")
                a,b,c,d,e,g = row
                rows.append(Transaction(a,int(b),c,d,int(e),int(g)))
            except (ValueError, TypeError) as exc:
                raise ValueError(f"invalid CSV row {line}") from exc
    return validate_stream(rows)

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--count", type=int, default=1000)
    parser.add_argument("--accounts", type=int, default=80)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--output", default="output/transactions.csv")
    args = parser.parse_args()
    try:
        rows = generate(args.count, args.accounts, args.seed)
        write_csv(args.output, rows)
    except ValueError as exc:
        parser.error(str(exc))
    print(f"Wrote {len(rows)} synthetic rows ({sum(r.label for r in rows)} injected anomalies) to {args.output}")

if __name__ == "__main__":
    main()
