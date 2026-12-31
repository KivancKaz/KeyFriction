import io
import json
import unittest
from contextlib import redirect_stdout, redirect_stderr
from pathlib import Path
from tempfile import TemporaryDirectory

import keyfriction as app


class Limits(unittest.TestCase):
    def check_limit(self, option, field, bad, good):
        with TemporaryDirectory() as d:
            p, q = Path(d)/"l.csv", Path(d)/"r.csv"
            p.write_text("id\na\nA\nx\nx\n \n", encoding="utf8")
            q.write_text("id\na\na\nA\nz\n \n", encoding="utf8")
            argv = [str(p), str(q), "--left-key", "id", "--rules", "trim", "fold"]
            for flags in ([], ["--disk"]):
                for limit, expected in [(bad, 1), (good, 0)]:
                    with redirect_stdout(io.StringIO()) as buf:
                        status = app.main(argv + flags + [option, str(limit)])
                    self.assertEqual(status, expected)
                    data = json.loads(buf.getvalue())
                    rows = data if isinstance(data, list) else [data]
                    self.assertEqual(any(field in row.get("violations", {}) for row in rows),
                                     bool(expected))
            with redirect_stderr(io.StringIO()), self.assertRaises(SystemExit) as error:
                app.main(argv + [option, "-1"])
            self.assertEqual(error.exception.code, 2)

    def test_max_left_only(self):
        self.check_limit("--max-left-only", "left_only", 1, 2)

    def test_max_right_only(self):
        self.check_limit("--max-right-only", "right_only", 0, 1)

    def test_max_left_duplicates(self):
        self.check_limit("--max-left-duplicates", "left_duplicates", 1, 2)

    def test_max_right_duplicates(self):
        self.check_limit("--max-right-duplicates", "right_duplicates", 0, 1)

    def test_max_left_frequency(self):
        self.check_limit("--max-left-frequency", "left_frequency", 1, 2)

    def test_max_right_frequency(self):
        self.check_limit("--max-right-frequency", "right_frequency", 2, 3)

    def test_max_group_pairs(self):
        self.check_limit("--max-group-pairs", "group_pairs", 5, 6)

    def test_max_skipped(self):
        self.check_limit("--max-skipped", "skipped", 1, 2)

    def test_max_ambiguous(self):
        self.check_limit("--max-ambiguous", "ambiguous", 2, 3)

    def test_max_exact_loss(self):
        self.check_limit("--max-exact-loss", "exact_loss", 0, 1)

    def test_all_skipped(self):
        row = app.report({(" ",): 9}, {(" ",): 2}, ["trim"])
        self.assertEqual(row["skipped_left"], 9)
        self.assertTrue(all(row[k] == 0 for k in app.GROUP_METRICS))
