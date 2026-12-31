from pathlib import Path
import random
import unittest
from unittest.mock import patch

import keyfriction as k


class Stores(unittest.TestCase):
    def test_cross_shop(self):
        folder = Path(__file__).parent / "examples"
        a, b = folder / "stores.csv", folder / "stock.csv"
        cols = ["shop", "code"]
        rules = ["trim", "nfkc", "zeros"]
        rows = k.compare(k.read(a, cols), k.read(b, cols), rules)
        self.assertEqual(rows, k.disk_compare(a, b, cols, cols, rules))
        self.assertEqual([r["pairs"] for r in rows], [4, 3, 3, 8])
        self.assertEqual(rows[-1]["lost_exact_pairs"], 1)
        self.assertEqual(rows[-1]["new_fanout_left"], 2)
        self.assertEqual(rows[-1]["ambiguous_new_pairs"], 4)
        self.assertEqual(rows[-1]["new_pairs"], 5)

    def test_no_disk_staging_for_baseline(self):
        folder = Path(__file__).parent / "examples"
        with patch.object(k, "_disk_groups", side_effect=AssertionError):
            row, = k.disk_compare(folder / "stores.csv", folder / "stock.csv",
                                  ["shop", "code"], ["shop", "code"], [])
        self.assertEqual(row["fanout_left"], 1)

    def test_baseline_matches_grouping(self):
        rng = random.Random(516)
        for _ in range(250):
            a, b = [k.Counter((rng.choice(["", " ", "1", "01", "b"]), rng.choice(["x", ""]))
                              for _ in range(rng.randrange(40))) for _ in range(2)]
            reference = k._summary(k._memory_groups(a, b, []), [], True, 5)
            self.assertEqual(k.report(a, b, [], True), reference)

    def test_rank_ties(self):
        a = k.Counter({(str(i),): 1 for i in range(30)})
        b = k.Counter({("0"+str(i),): 1 for i in reversed(range(30))})
        row = k.report(a, b, ["zeros"], True, 3)
        self.assertEqual([e["left"][0][0] for e in row["examples"]], ["0", "1", "10"])
        self.assertEqual(k.report(a, b, ["zeros"], False, 2)["changed_groups"], 30)
