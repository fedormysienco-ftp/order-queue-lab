from contextlib import closing
from itertools import permutations
import json
from pathlib import Path
import random
import sqlite3
import tempfile
import unittest

from energy import estimate
from planner import HERE, plan, save


class TestPlanner(unittest.TestCase):
    def setUp(self):
        self.rows = json.loads((HERE / "sample.json").read_text())

    def test_control(self):
        res = plan(self.rows)
        self.assertEqual([res[k]["late_count"] for k in ("fifo", "plan")], [6, 1])
        self.assertEqual([res[k]["max_delay"] for k in ("fifo", "plan")], [42, 68])
        self.assertEqual([j["id"] for j in res["plan"]["jobs"]],
                         "A03 A04 A06 A02 A05 A07 A08 A01".split())

    def test_exact_deadline(self):
        self.rows[0]["minutes"] = 30
        self.assertEqual(plan(self.rows[:1])["plan"]["late_count"], 0)

    def test_duplicate(self):
        with self.assertRaisesRegex(ValueError, "Duplicate"):
            plan(self.rows * 2)

    def test_invalid_inputs(self):
        for bad in ([], None, [{}], [dict(self.rows[0], name="x")],
                    [dict(self.rows[0], minutes=True)], [dict(self.rows[0], due=0)],
                    [dict(self.rows[0], minutes=-1)], [dict(self.rows[0], due=10081)]):
            with self.assertRaises(ValueError):
                plan(bad)

    def test_tie(self):
        rows = [dict(id=i, minutes=5, due=5) for i in ("B", "A")]
        self.assertEqual(plan(rows)["plan"]["jobs"][0]["id"], "B")

    def test_all_late(self):
        rows = [dict(row, due=1) for row in self.rows]
        self.assertEqual(plan(rows)["plan"]["late_count"], 8)

    def test_optimal_count(self):
        rng = random.Random(42)
        for _ in range(40):
            rows = [dict(id=str(i), minutes=rng.randint(1, 15), due=rng.randint(1, 50))
                    for i in range(6)]
            best = len(rows)
            for seq in permutations(rows):
                time = missed = 0
                for item in seq:
                    time += item["minutes"]
                    missed += time > item["due"]
                best = min(best, missed)
            self.assertEqual(plan(rows)["plan"]["late_count"], best)

    def test_snapshot_and_restore(self):
        with tempfile.TemporaryDirectory() as folder:
            f = Path(folder) / "main.db"
            backup = Path(folder) / "copy.db"
            self.assertEqual(save(self.rows, f), 1)
            self.assertEqual(save(self.rows, f), 2)
            with closing(sqlite3.connect(f)) as db, closing(sqlite3.connect(backup)) as dst:
                db.backup(dst)
            with closing(sqlite3.connect(backup)) as check:
                self.assertEqual(check.execute("PRAGMA integrity_check").fetchone(), ("ok",))
                self.assertEqual(check.execute("SELECT COUNT(*) FROM slot").fetchone(), (16,))
                self.assertEqual(check.execute("SELECT code, delay FROM slot WHERE delay>0"
                                               " AND run_id=2").fetchall(), [("A01", 68)])

    def test_energy(self):
        self.assertEqual(estimate(24000), (2, 1.24))
        self.assertEqual(estimate(288000), (24, 3.0))
        self.assertEqual(estimate(0), (0, 1.08))

    def test_capacity(self):
        with self.assertRaises(ValueError):
            estimate(288001)


if __name__ == "__main__":
    unittest.main()
