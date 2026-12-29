"""Transactional synthetic transaction archive with deterministic integrity replay."""
import argparse
from contextlib import closing
import hashlib
import json
from pathlib import Path
import sqlite3
from fraudgraph.data import COLUMNS, Transaction, generate, read_csv, validate_stream

SCHEMA = """
CREATE TABLE archive_meta (id INTEGER PRIMARY KEY CHECK(id=1), version INTEGER NOT NULL CHECK(version=1),
  sha256 TEXT NOT NULL, rows INTEGER NOT NULL CHECK(rows>0)) STRICT;
CREATE TABLE transactions (
  tx_id TEXT PRIMARY KEY, minute INTEGER UNIQUE NOT NULL CHECK(minute>=0),
  sender TEXT NOT NULL, receiver TEXT NOT NULL CHECK(sender<>receiver),
  amount_cents INTEGER NOT NULL CHECK(amount_cents BETWEEN 1 AND 1000000000),
  label INTEGER NOT NULL CHECK(label IN (0,1))) STRICT;
CREATE INDEX sender_time ON transactions(sender, minute);
CREATE INDEX receiver_time ON transactions(receiver, minute);
"""

def digest(rows):
    payload = json.dumps([list(getattr(tx, field) for field in COLUMNS) for tx in rows],
                         separators=(",", ":"), ensure_ascii=True).encode()
    return hashlib.sha256(payload).hexdigest()

def import_stream(database, rows):
    rows = validate_stream(list(rows))
    if not rows:
        raise ValueError("empty synthetic stream")
    path = Path(database)
    expected = digest(rows)
    if path.exists():
        existing = load_stream(path)
        if existing != rows:
            raise ValueError("existing archive has different transactions")
        return expected
    path.parent.mkdir(parents=True, exist_ok=True)
    # Exclusive creation protects pre-existing unrelated databases.
    with path.open("xb"):
        pass
    try:
        with closing(sqlite3.connect(path)) as db, db:
            db.executescript(SCHEMA)
            db.executemany("INSERT INTO transactions VALUES (?,?,?,?,?,?)",
                           [tuple(getattr(tx, field) for field in COLUMNS) for tx in rows])
            db.execute("INSERT INTO archive_meta VALUES (1,1,?,?)", (expected,len(rows)))
        if load_stream(path) != rows:
            raise ValueError("archive replay mismatch")
    except BaseException:
        path.unlink(missing_ok=True)
        raise
    return expected

def load_stream(database):
    path = Path(database).resolve(strict=True)
    db = sqlite3.connect(path.as_uri()+"?mode=ro", uri=True)
    try:
        db.execute("BEGIN")
        meta = db.execute("SELECT version,sha256,rows FROM archive_meta WHERE id=1").fetchone()
        rows = validate_stream([Transaction(*r) for r in db.execute(
            "SELECT tx_id,minute,sender,receiver,amount_cents,label FROM transactions ORDER BY minute")])
        if not meta or meta != (1,digest(rows),len(rows)) or not rows:
            raise ValueError("archive checksum or row count mismatch")
        return rows
    finally:
        db.close()

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("database")
    p.add_argument("--csv", help="Only fictional/authorized synthetic CSV")
    p.add_argument("--seed",type=int,default=42)
    p.add_argument("--verify",action="store_true")
    a=p.parse_args()
    if a.verify and a.csv: p.error("--verify cannot be combined with --csv")
    try:
        if not a.verify:
            import_stream(a.database, read_csv(a.csv) if a.csv else generate(1200,80,a.seed))
        rows=load_stream(a.database)
        print(json.dumps({"rows":len(rows),"sha256":digest(rows),"verified":True},sort_keys=True))
    except (ValueError,OSError,sqlite3.Error) as exc:
        p.error(str(exc))

if __name__=="__main__": main()
