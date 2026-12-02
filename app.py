"""Reconcile synthetic booth inventory and find stockouts."""
from datetime import datetime, timezone
import json
from pathlib import Path
import sqlite3
import sys

QUERY = Path(__file__).with_name("turnover.sql")


def name(value):
    if not isinstance(value, str) or not value.strip():
        raise ValueError("Vendor and item names must be nonblank strings.")
    return value


def quantity(value, minimum=0):
    if type(value) is not int or not minimum <= value <= 1_000_000:
        raise ValueError(f"Use an integer quantity from {minimum} to 1000000.")
    return value


def event_time(value):
    if not isinstance(value, str):
        raise ValueError("Use an ISO date and time with an explicit UTC offset.")
    timestamp = datetime.fromisoformat(value)
    if timestamp.utcoffset() is None:
        raise ValueError("Movement times require an explicit UTC offset.")
    return timestamp.astimezone(timezone.utc).isoformat(timespec="microseconds")


def audit(document):
    if not isinstance(document["stock"], list) or not isinstance(document["movements"], list):
        raise ValueError("stock and movements must be arrays.")
    opening = [(name(row["vendor"]), name(row["item"]), quantity(row["opening"])) for row in document["stock"]]
    movements = []
    for row_number, row in enumerate(document["movements"], start=1):
        if row["action"] not in ("sell", "restock"):
            raise ValueError("Movement action must be sell or restock.")
        movements.append((row_number, event_time(row["at"]), name(row["vendor"]), name(row["item"]),
                          row["action"], quantity(row["quantity"], 1)))

    with sqlite3.connect(":memory:") as database:
        database.executescript("""
            PRAGMA foreign_keys = ON;
            CREATE TABLE stock (
                vendor TEXT NOT NULL, item TEXT NOT NULL, opening INTEGER NOT NULL,
                PRIMARY KEY (vendor, item)
            );
            CREATE TABLE movement (
                sequence INTEGER PRIMARY KEY, recorded_at TEXT NOT NULL, vendor TEXT NOT NULL,
                item TEXT NOT NULL, action TEXT NOT NULL, quantity INTEGER NOT NULL,
                FOREIGN KEY (vendor, item) REFERENCES stock (vendor, item)
            );
        """)
        database.executemany("INSERT INTO stock VALUES (?, ?, ?)", opening)
        database.executemany("INSERT INTO movement VALUES (?, ?, ?, ?, ?, ?)", movements)
        result = database.execute(QUERY.read_text(encoding="utf-8")).fetchall()

    items = {(vendor, item): {"vendor": vendor, "item": item, "closing": count, "sold": 0,
                              "restocked": 0, "reachedZero": count == 0, "deficitRows": []}
             for vendor, item, count in opening}
    for row_number, _, vendor, item, action, amount, remaining in result:
        entry = items[vendor, item]
        entry["closing"] = remaining
        entry["sold" if action == "sell" else "restocked"] += amount
        entry["reachedZero"] |= remaining <= 0
        if remaining < 0:
            entry["deficitRows"].append(row_number)
    return {"movementCount": len(result), "items": [items[key] for key in sorted(items)]}


if __name__ == "__main__":
    try:
        if len(sys.argv) != 2:
            raise ValueError("Usage: python app.py input.json")
        report = audit(json.loads(Path(sys.argv[1]).read_text(encoding="utf-8")))
        print(json.dumps(report))
    except (OSError, ValueError, TypeError, KeyError, OverflowError, sqlite3.Error) as error:
        print(error, file=sys.stderr)
        sys.exit(2)
