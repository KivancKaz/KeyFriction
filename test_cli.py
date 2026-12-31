import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path

import keyfriction as app


class CLI(unittest.TestCase):
    def setUp(self):
        root = Path(__file__).resolve().parent / "examples"
        self.args = [str(root / "orders.csv"), str(root / "catalog.csv"),
                     "--left-key", "code"]
        self.out = io.StringIO()
        self.ctx = contextlib.ExitStack()
        self.addCleanup(self.ctx.close)
        self.ctx.enter_context(contextlib.redirect_stdout(self.out))
        self.ctx.enter_context(contextlib.redirect_stderr(io.StringIO()))
        self.path = Path(self.ctx.enter_context(tempfile.TemporaryDirectory())) / "t.csv"

    def test_demo(self):
        self.assertEqual(app.main(self.args + ["--check", "--all", "--rules",
                                               "trim", "fold", "zeros"]), 1)
        rows = json.loads(self.out.getvalue())
        self.assertEqual(len(rows), 8)
        self.assertEqual(rows[-1]["ambiguous_new_pairs"], 3)
        self.assertNotIn("001", self.out.getvalue())

    def test_invalid(self):
        for data in ("code,code\nx,y", "code,name\na", 'code\n"aa'):
            self.path.write_text(data, encoding="utf8")
            self.assertEqual(app.main([str(self.path)] + self.args[1:]), 2)

    def test_bom(self):
        self.path.write_text('code;value\n"xyz";"quoted\nline"', encoding="utf-8-sig")
        self.assertEqual(app.read(self.path, ["code"], ";"), {("xyz",): 1})

    def test_check(self):
        self.assertEqual(app.main(self.args + ["--check", "--rules", "trim"]), 0)
