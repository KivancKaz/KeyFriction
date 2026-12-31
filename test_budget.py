import io
import json
import unittest
from contextlib import redirect_stdout, redirect_stderr
from tempfile import TemporaryDirectory
from pathlib import Path

import keyfriction as k


class Budget(unittest.TestCase):
    def check_rows(self, limit, *flags):
        with TemporaryDirectory() as d, redirect_stdout(io.StringIO()) as out:
            p = Path(d)/"a.csv"
            p.write_text("id\na\na\nA\n", encoding="utf-8")
            status = k.main([str(p), str(p), "--left-key", "id", "--rules", "fold",
                             "--max-pairs", str(limit), *flags])
            return status, [r["excess_pairs"] for r in json.loads(out.getvalue())]

    def test_inclusive(self):
        self.assertEqual(self.check_rows(9), (0, [0, 0]))

    def test_growth(self):
        for flags in [[], ["--disk"]]:
            self.assertEqual(self.check_rows(5, *flags), (1, [0, 4]))
            self.assertEqual(self.check_rows(0, *flags), (1, [5, 9]))

    def test_invalid(self):
        with redirect_stderr(io.StringIO()), self.assertRaises(SystemExit) as exc:
            self.check_rows(-1)
        self.assertEqual(exc.exception.code, 2)
