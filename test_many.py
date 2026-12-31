import io
import json
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from tempfile import TemporaryDirectory

import keyfriction as k


class Many(unittest.TestCase):
    def test_asymmetric(self):
        row = k.report({("x",): 1, ("y",): 3}, {("x",): 3, ("y",): 1}, [])
        self.assertEqual(row["many_to_many_groups"], 0)

    def test_empty_excluded(self):
        keys = {("",): 10, ("a",): 2, ("b",): 3}
        row = k.report(keys, keys, [])
        self.assertEqual((row["many_to_many_groups"], row["many_to_many_pairs"]), (2, 13))

    def test_fold(self):
        with TemporaryDirectory() as d:
            p = Path(d)/"data.csv"
            p.write_text("id\na\nA\n", encoding="utf8")
            for flags in ([], ["--disk"]):
                with redirect_stdout(io.StringIO()) as out:
                    status = k.main([str(p), str(p), "--left-key", "id", "--rules", "fold",
                                     "--check-many-to-many", *flags])
                self.assertEqual(status, 1)
                self.assertEqual([r["many_to_many_pairs"] for r in json.loads(out.getvalue())],
                                 [0, 4])
