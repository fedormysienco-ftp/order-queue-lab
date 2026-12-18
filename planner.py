"""Plan a batch of independent jobs on a single workstation (Python 3.10+)."""
import argparse
import heapq
import json
import re
import sqlite3
from pathlib import Path

HERE = Path(__file__).resolve().parent


def validate(batch):
    if not isinstance(batch, list) or not batch:
        raise ValueError("Expected a non-empty list")
    seen = set()
    for row in batch:
        if not isinstance(row, dict) or set(row) != {"id", "minutes", "due"}:
            raise ValueError("Expected id, minutes and due")
        key = row["id"]
        if not isinstance(key, str) or not re.fullmatch(r"[A-Z0-9-]{1,24}", key):
            raise ValueError("Invalid job code")
        if key in seen:
            raise ValueError("Duplicate job: " + key)
        seen.add(key)
        for field in ("minutes", "due"):
            if type(row[field]) is not int or not 1 <= row[field] <= 10080:
                raise ValueError(f"{key}: {field} must be 1..10080 minutes")


def schedule(batch):
    """Moore-Hodgson. Equal lengths: defer the larger input index."""
    validate(batch)
    by_due = sorted(range(len(batch)), key=lambda i: batch[i]["due"])
    heap, deferred, elapsed = [], set(), 0
    for i in by_due:
        job = batch[i]
        elapsed += job["minutes"]
        heapq.heappush(heap, (-job["minutes"], -i))
        if elapsed > job["due"]:
            negative_length, negative_index = heapq.heappop(heap)
            elapsed += negative_length
            deferred.add(-negative_index)
    return [batch[i] for i in by_due if i not in deferred] + [
        batch[i] for i in by_due if i in deferred
    ]


def evaluate(sequence):
    finish = 0
    rows = []
    for pos, job in enumerate(sequence, 1):
        finish += job["minutes"]
        late = max(0, finish - job["due"])
        rows.append(dict(job, pos=pos, finish=finish, late=late,
                         action="review" if late else "pick"))
    return {"late_count": sum(r["late"] > 0 for r in rows),
            "max_delay": max(r["late"] for r in rows), "jobs": rows}


def plan(batch):
    sequence = schedule(batch)
    return {"fifo": evaluate(batch), "plan": evaluate(sequence)}


def save(batch, path):
    result = plan(batch)
    with sqlite3.connect(path) as db:
        db.execute("PRAGMA foreign_keys = ON")
        db.executescript((HERE / "schema.sql").read_text(encoding="utf-8"))
        db.execute("BEGIN IMMEDIATE")
        run = db.execute("SELECT COALESCE(MAX(run_id), 0)+1 FROM run").fetchone()[0]
        db.execute("INSERT INTO run VALUES (?, 'MH-1')", (run,))
        for i, job in enumerate(batch, 1):
            db.execute("INSERT INTO job VALUES (?, ?, ?, ?, ?)",
                       (run, job["id"], i, job["minutes"], job["due"]))
        for row in result["plan"]["jobs"]:
            db.execute("INSERT INTO slot VALUES (?, ?, ?, ?, ?)",
                       (run, row["id"], row["pos"], row["finish"], row["late"]))
    db.close()
    return run


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", nargs="?", type=Path, default=HERE / "sample.json")
    parser.add_argument("--db", help="Save a new run to this SQLite database")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()
    try:
        batch = json.loads(args.input.read_text(encoding="utf-8-sig"))
        result = plan(batch)
        if args.db:
            result["run_id"] = save(batch, args.db)
    except (OSError, ValueError, sqlite3.Error) as err:
        parser.error(str(err))
    if args.json:
        print(json.dumps(result, indent=2))
        return
    for name in ("fifo", "plan"):
        part = result[name]
        print(f"{name.upper()}: late={part['late_count']} max_delay={part['max_delay']} min")
        print("pos  job     work  due  finish  delay  action")
        for r in part["jobs"]:
            print("{pos:>3}  {id:<6} {minutes:>4} {due:>4} {finish:>7} {late:>6}  {action}".format(**r))


if __name__ == "__main__":
    main()

