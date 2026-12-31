import io
import json
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from tempfile import TemporaryDirectory

import keyfriction as app


class Insights(unittest.TestCase):
    def cli(self, *args):
        with redirect_stdout(io.StringIO()) as buf:
            self.assertEqual(app.main(list(args)), 0)
        return json.loads(buf.getvalue())

    def test_empty_coverage(self):
        self.assertIsNone(app.coverage(app.report({}, {}, []))["all_rate"])

    def test_skipped_denominator(self):
        with TemporaryDirectory() as d:
            p = Path(d)/"x.csv"
            p.write_text("id\na\n \n", encoding="utf8")
            for flags in ([], ["--disk"]):
                row = self.cli(str(p), str(p), "--left-key", "id", "--rules", "trim",
                               "--coverage", *flags)[1]["coverage"]
                self.assertEqual((row["valid_rate"], row["all_rate"]), (1, 0.5))

    def test_negative_delta(self):
        with TemporaryDirectory() as d:
            p = Path(d)/"x.csv"
            p.write_text("id\na\n \n", encoding="utf8")
            rows = self.cli(str(p), str(p), "--left-key", "id", "--rules", "trim",
                            "--baseline-delta", "--disk")
            self.assertEqual([r["baseline_delta"]["pairs"] for r in rows], [0, -1])

    def test_fanout_delta(self):
        keys = {("a",): 1, ("A",): 1}
        diff = app.delta(app.report(keys, keys, ["fold"]), app.report(keys, keys, []))
        self.assertEqual((diff["fanout_left"], diff["matched_left"]), (2, 0))

    def test_subset_prefix(self):
        with TemporaryDirectory() as d:
            p = Path(d)/"x.csv"
            p.write_text("id\na\nA\n \n", encoding="utf8")
            for flags in ([], ["--disk"]):
                rows = self.cli(str(p), str(p), "--left-key", "id", "--rules", "trim", "fold",
                                "--all", "--step-delta", "--baseline-delta", *flags)
                self.assertIsNone(rows[0]["step_delta"])
                self.assertEqual(rows[-1]["step_delta"]["pairs"], 2)
                self.assertEqual(rows[-1]["baseline_delta"]["pairs"], 1)

    def test_single_step(self):
        rows = app.compare({("A",): 1}, {("a",): 1}, ["fold"])
        app.annotate_steps(rows)
        self.assertEqual(rows[1]["step_delta"]["matched_left"], 1)

    def test_unicode_spaces(self):
        self.assertEqual(app.transform("  A\t\u00a0B\n", ["spaces"]), " A B ")
        self.assertEqual(app.transform("  A\t\u00a0B\n", ["spaces", "trim"]), "A B")
        self.assertEqual(app.transform("A  B", app.RULES[:3]), "a  b")

    def test_spaces_collision(self):
        with TemporaryDirectory() as d:
            p = Path(d)/"x.csv"
            p.write_text("id\nA B\nA  B\n", encoding="utf8")
            args = [str(p), str(p), "--left-key", "id", "--rules", "spaces"]
            rows = self.cli(*args)
            self.assertEqual(rows, self.cli(*args, "--disk"))
            self.assertEqual(rows[1]["ambiguous_new_pairs"], 2)

    def test_protect_different_headers(self):
        with TemporaryDirectory() as d:
            a, b = Path(d)/"a.csv", Path(d)/"b.csv"
            a.write_text("shop,id\nTR,007\ntr,007\n", encoding="utf8")
            b.write_text("code,region\n7,TR\n", encoding="utf8")
            args = [str(a), str(b), "--left-key", "shop", "id", "--right-key",
                    "region", "code", "--rules", "fold", "zeros", "--all"]
            self.assertEqual(self.cli(*args)[-1]["pairs"], 2)
            args += ["--protect-key", "shop"]
            rows = self.cli(*args)
            self.assertEqual(rows, self.cli(*args, "--disk"))
            self.assertEqual(rows[-1]["pairs"], 1)
            self.assertEqual(rows[-1]["protected_keys"], [dict(left="shop", right="region")])
            self.assertEqual(self.cli(*args, "--protect-key", "id")[-1]["pairs"], 0)

    def test_unknown_protected_column(self):
        from contextlib import redirect_stderr
        with redirect_stderr(io.StringIO()), self.assertRaises(SystemExit) as error:
            app.main(["a", "b", "--left-key", "shop", "--protect-key", "other"])
        self.assertEqual(error.exception.code, 2)

    def test_cardinality(self):
        with TemporaryDirectory() as d:
            p = Path(d)/"a.csv"
            p.write_text("id\na\nA\n", encoding="utf8")
            rows = self.cli(str(p), str(p), "--left-key", "id", "--rules", "fold",
                            "--cardinality", "--disk")
            self.assertEqual([r["cardinality"] for r in rows], ["one-to-one", "many-to-many"])

    def test_shortlist(self):
        with TemporaryDirectory() as d:
            a, b = Path(d)/"a", Path(d)/"b"
            a.write_text("id\n A\n", encoding="utf8")
            b.write_text("id\nA\na\n", encoding="utf8")
            rows = self.cli(str(a), str(b), "--left-key", "id", "--rules", "trim", "fold",
                            "--shortlist")
            self.assertEqual([r["shortlisted"] for r in rows], [False, True, False])

    def test_reasons(self):
        keys = {(" ",): 1}
        rows = app.compare(keys, keys, ["trim"])
        self.assertEqual(app.risk_reasons(rows[0]), [])
        self.assertEqual(app.risk_reasons(rows[1]),
                         ["lost_exact_pairs", "skipped_left", "skipped_right"])

    def test_compact_failure(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        p = Path(tmp.name)/"demo.csv"
        p.write_text("id\na\nA\n", encoding="utf8")
        args = [str(p), str(p), "--left-key", "id", "--rules", "fold", "--check"]
        with redirect_stdout(io.StringIO()) as out:
            self.assertEqual(app.main(args + ["--compact"]), 1)
        row = json.loads(out.getvalue())
        self.assertEqual(len(out.getvalue().splitlines()), 1)
        with redirect_stdout(io.StringIO()) as original:
            self.assertEqual(app.main(args), 1)
        self.assertEqual(row, json.loads(original.getvalue()))

    def test_summary_failure(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        p = Path(tmp.name)/"demo.csv"
        p.write_text("id\na\nA\n", encoding="utf8")
        args = [str(p), str(p), "--left-key", "id", "--rules", "fold", "--check"]
        with redirect_stdout(io.StringIO()) as out:
            self.assertEqual(app.main(args + ["--summary", "--compact"]), 1)
        row = json.loads(out.getvalue())
        self.assertEqual(row["exit_code"], 1)
        self.assertIn("risk_scenarios", row)
        self.assertNotIn("examples", row)

    def test_envelope_failure(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        p = Path(tmp.name)/"demo.csv"
        p.write_text("id\na\nA\n", encoding="utf8")
        args = [str(p), str(p), "--left-key", "id", "--rules", "fold", "--check"]
        with redirect_stdout(io.StringIO()) as out:
            self.assertEqual(app.main(args + ["--envelope", "--compact"]), 1)
        row = json.loads(out.getvalue())
        self.assertEqual((row["tool"], row["version"], row["exit_code"]),
                         ("keyfriction", app.__version__, 1))
        self.assertEqual(row["mode"], "detail")
        with redirect_stdout(io.StringIO()) as buf:
            self.assertEqual(app.main(args + ["--envelope", "--summary"]), 1)
        self.assertEqual(json.loads(buf.getvalue())["data"]["exit_code"], 1)
