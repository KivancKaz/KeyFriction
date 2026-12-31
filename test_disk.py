"""Cross-check disk and RAM reports, including normalization-induced fanout."""
import contextlib
import csv
import io
import json
from pathlib import Path
import random
import sys
import tempfile
import unittest
from unittest.mock import patch

import keyfriction as k


class Fanout(unittest.TestCase):
    def test_identical_right_repeats(self):
        left = k.Counter({("01",): 3, ("1",): 5})
        right = k.Counter({("1",): 2})
        base, clean = k.compare(left, right, ["zeros"])
        self.assertEqual((base["fanout_left"], base["new_fanout_left"]), (5, 0))
        self.assertEqual((clean["fanout_left"], clean["new_fanout_left"]), (8, 3))

    def test_gross_risk_not_net_change(self):
        x = k.Counter({(" ",): 5, ("T ",): 2})
        y = k.Counter({(" ",): 2, ("T",): 2})
        base, clean = k.compare(x, y, ["trim"])
        self.assertEqual(base["fanout_left"], 5)
        self.assertEqual(clean["fanout_left"], 2)
        self.assertEqual(clean["new_fanout_left"], 2)
        self.assertEqual(clean["lost_exact_pairs"], 10)
        self.assertEqual(clean["ambiguous_new_pairs"], 0)

    def test_frontier_retains_lower_fanout(self):
        left = k.Counter([("1 ",), ("02",), ("03",)])
        right = k.Counter([("1",), ("2",), ("2",), ("3",)])
        rows = k.scenarios(left, right, ["trim", "zeros"])
        self.assertTrue(rows[1]["frontier"])
        self.assertTrue(rows[2]["frontier"])

    def test_large_counts_without_join(self):
        row = k.report({("x",): 10**10}, {("X",): 10**10}, ["fold"])
        self.assertEqual(row["new_pairs"], 10**20)
        self.assertEqual(row["new_fanout_left"], 10**10)

    def test_oracle(self):
        rng = random.Random(197)
        for _ in range(400):
            left, right = [[(rng.choice(["A", "a", "２", "02", "2", "", " ", " A "]),)
                            for _ in range(10)] for side in range(2)]
            rules = rng.sample(k.RULES, rng.randint(0, 4))
            def norm(key):
                return k.transform(key[0], rules)
            multiple = [x for x in left if norm(x) and
                        sum(norm(y) == norm(x) for y in right) > 1]
            result = k.report(k.Counter(left), k.Counter(right), rules)
            self.assertEqual(result["fanout_left"], len(multiple))
            self.assertEqual(result["new_fanout_left"],
                             sum(right.count(x) <= 1 for x in multiple))


class Disk(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.a, self.b = self.root / "a.csv", self.root / "b.csv"
        self.args = [str(self.a), str(self.b), "--left-key", "id", "--rules", "zeros"]

    def write(self, left, right, header=("id",)):
        for dest, records in [(self.a, left), (self.b, right)]:
            with dest.open("w", newline="", encoding="utf-8-sig") as f:
                out = csv.writer(f)
                out.writerow(header)
                out.writerows(records)

    def test_csv_nul_handling(self):
        # Python 3.10 rejects NUL before a record can reach normalization.
        self.a.write_bytes(b"id\nA\x00B\n")
        if sys.version_info < (3, 11):
            with self.assertRaises((csv.Error, ValueError)):
                k.read(self.a, ["id"])
        else:
            self.assertEqual(k.read(self.a, ["id"]), {("A\0B",): 1})

    def test_all_subsets_parity(self):
        rng = random.Random(313)
        pool = ["X", "x", "x ", "ß", "SS", "İ", "i", "ı", "1", "01", "１",
                "0", "  ", "", 'a,"b', "a\nb", "A\0B" if sys.version_info >= (3, 11) else "A\x01B",
                "😄", "a|b", "é", "é"]
        for _ in range(12):
            data = [[(rng.choice(pool), rng.choice(pool)) for _ in range(80)]
                    for _ in range(2)]
            cols = ["id", "category"]
            self.write(*data, header=cols)
            rules = rng.sample(k.RULES, 4)
            expected = k.scenarios(*map(k.Counter, data), rules, True, 2)
            self.assertEqual(k.disk_compare(self.a, self.b, cols, cols, rules,
                                            grid=True, reveal=True, limit=2), expected)

    def test_big_single_group(self):
        self.write([(f"{i:012b}".replace("0", "a").replace("1", "A"),)
                    for i in range(4096)], [("a"*12,)] * 2)
        row = k.disk_compare(self.a, self.b, ["id"], ["id"], ["fold"], reveal=True)[1]
        self.assertEqual(row["new_pairs"], 8190)
        self.assertEqual(row["new_fanout_left"], 4095)
        self.assertEqual(len(row["examples"][0]["left"]), 3)

    def test_private_and_gate(self):
        self.write([("00123456",)] * 3, [("123456",)] * 2)
        outputs = []
        for mode in ([], ["--disk"]):
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                self.assertEqual(k.main(self.args + mode + ["--check-fanout"]), 1)
            self.assertNotIn("123456", out.getvalue())
            outputs.append(out.getvalue())
            row = json.loads(out.getvalue())[-1]
            self.assertEqual((row["new_fanout_left"], row["ambiguous_new_pairs"]), (3, 0))
            with contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(k.main(self.args + mode + ["--check"]), 0)
        self.assertEqual(*outputs)

    def test_empty_and_no_examples(self):
        self.write([], [])
        self.assertEqual(k.disk_compare(self.a, self.b, ["id"], ["id"], ["trim"]),
                         k.compare({}, {}, ["trim"]))
        self.write([("01",)], [("1",)])
        row = k.disk_compare(self.a, self.b, ["id"], ["id"], ["zeros"], limit=0)[1]
        self.assertEqual((row["changed_groups"], row["examples"]), (1, []))

    def test_cleanup_after_bad_input(self):
        self.write([("sensitive",)], [("broken", "row")])
        with patch.object(tempfile, "tempdir", str(self.root)), \
                contextlib.redirect_stderr(io.StringIO()) as err:
            self.assertEqual(k.main(self.args + ["--disk"]), 2)
        self.assertNotIn("sensitive", err.getvalue())
        self.assertEqual(set(self.root.iterdir()), {self.a, self.b})

    def test_distinct_headers_and_delimiter(self):
        self.a.write_text('id;notes\n"０1";"x\ny"\n', encoding="utf8")
        self.b.write_text('other\n1\n1\n', encoding="utf8")
        rows = k.disk_compare(self.a, self.b, ["id"], ["other"], ["nfkc", "zeros"], ";")
        self.assertEqual([r["new_fanout_left"] for r in rows], [0, 0, 1])
