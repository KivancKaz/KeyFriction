import argparse
import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path
import keyfriction as app


class Profiles(unittest.TestCase):
    def load(self, **fields):
        parser = argparse.ArgumentParser(prog="keyfriction")
        with tempfile.TemporaryDirectory() as tmp, contextlib.redirect_stderr(io.StringIO()):
            path = Path(tmp) / "ayar.json"
            path.write_text(json.dumps({"schema": 1, "tool": "keyfriction", **fields}), encoding="utf-8")
            args = argparse.Namespace(profile=path, metric=[], audit=[], floor=[], ceiling=[], drift=[])
            app.apply_profile(parser, args)
            return args, app.parse_limits(parser, args)

    def metric(self, key):
        allowed = {kind: 3 for kind, keys in app.LIMITS.items() if key in keys}
        args, limits = self.load(metrics={key: allowed})
        self.assertEqual(args.metric, [key])
        self.assertEqual(limits, {(kind, key): 3 for kind in allowed})
        with self.assertRaises(SystemExit):
            self.load(metrics={key: {"floor": False}})

    def test_profile_351(self):
        self.metric("count_ambiguous_new_pairs")

    def test_profile_352(self):
        self.metric("count_changed_groups")

    def test_profile_353(self):
        self.metric("count_group_pairs")

    def test_profile_354(self):
        self.metric("count_left_duplicates")

    def test_profile_355(self):
        self.metric("count_left_only")

    def test_profile_356(self):
        self.metric("count_matched_left")

    def test_profile_357(self):
        self.metric("count_new_fanout_left")

    def test_profile_358(self):
        self.metric("count_new_pairs")

    def test_profile_359(self):
        self.metric("count_pairs")

    def test_profile_360(self):
        self.metric("count_right_only")

    def test_profile_361(self):
        self.metric("mad_ambiguous_new_pairs")

    def test_profile_362(self):
        self.metric("mad_changed_groups")

    def test_profile_363(self):
        self.metric("mad_group_pairs")

    def test_profile_364(self):
        self.metric("mad_left_duplicates")

    def test_profile_365(self):
        self.metric("mad_left_only")

    def test_profile_366(self):
        self.metric("mad_matched_left")

    def test_profile_367(self):
        self.metric("mad_new_fanout_left")

    def test_profile_368(self):
        self.metric("mad_new_pairs")

    def test_profile_369(self):
        self.metric("mad_pairs")

    def test_profile_370(self):
        self.metric("mad_right_only")

    def test_profile_371(self):
        self.metric("mean_ambiguous_new_pairs")

    def test_profile_372(self):
        self.metric("mean_changed_groups")

    def test_profile_373(self):
        self.metric("mean_group_pairs")

    def test_profile_374(self):
        self.metric("mean_left_duplicates")

    def test_profile_375(self):
        self.metric("mean_left_only")

    def test_profile_376(self):
        self.metric("mean_matched_left")

    def test_profile_377(self):
        self.metric("mean_new_fanout_left")

    def test_profile_378(self):
        self.metric("mean_new_pairs")

    def test_profile_379(self):
        self.metric("mean_pairs")

    def test_profile_380(self):
        self.metric("mean_right_only")

    def test_profile_381(self):
        self.metric("median_ambiguous_new_pairs")

    def test_profile_382(self):
        self.metric("median_changed_groups")

    def test_profile_383(self):
        self.metric("median_group_pairs")

    def test_profile_384(self):
        self.metric("median_left_duplicates")

    def test_profile_385(self):
        self.metric("median_left_only")

    def test_profile_386(self):
        self.metric("median_matched_left")

    def test_profile_387(self):
        self.metric("median_new_fanout_left")

    def test_profile_388(self):
        self.metric("median_new_pairs")

    def test_profile_389(self):
        self.metric("median_pairs")

    def test_profile_390(self):
        self.metric("median_right_only")

    def test_profile_391(self):
        self.metric("p90_ambiguous_new_pairs")

    def test_profile_392(self):
        self.metric("p90_changed_groups")

    def test_profile_393(self):
        self.metric("p90_group_pairs")

    def test_profile_394(self):
        self.metric("p90_left_duplicates")

    def test_profile_395(self):
        self.metric("p90_left_only")

    def test_profile_396(self):
        self.metric("p90_matched_left")

    def test_profile_397(self):
        self.metric("p90_new_fanout_left")

    def test_profile_398(self):
        self.metric("p90_new_pairs")

    def test_profile_399(self):
        self.metric("p90_pairs")

    def test_profile_400(self):
        self.metric("p90_right_only")

    def test_profile_401(self):
        self.metric("range_ambiguous_new_pairs")

    def test_profile_402(self):
        self.metric("range_changed_groups")

    def test_profile_403(self):
        self.metric("range_group_pairs")

    def test_profile_404(self):
        self.metric("range_left_duplicates")

    def test_profile_405(self):
        self.metric("range_left_only")

    def test_profile_406(self):
        self.metric("range_matched_left")

    def test_profile_407(self):
        self.metric("range_new_fanout_left")

    def test_profile_408(self):
        self.metric("range_new_pairs")

    def test_profile_409(self):
        self.metric("range_pairs")

    def test_profile_410(self):
        self.metric("range_right_only")

    def test_profile_411(self):
        self.metric("stdev_ambiguous_new_pairs")

    def test_profile_412(self):
        self.metric("stdev_changed_groups")

    def test_profile_413(self):
        self.metric("stdev_group_pairs")

    def test_profile_414(self):
        self.metric("stdev_left_duplicates")

    def test_profile_415(self):
        self.metric("stdev_left_only")

    def test_profile_416(self):
        self.metric("stdev_matched_left")

    def test_profile_417(self):
        self.metric("stdev_new_fanout_left")

    def test_profile_418(self):
        self.metric("stdev_new_pairs")

    def test_profile_419(self):
        self.metric("stdev_pairs")

    def test_profile_420(self):
        self.metric("stdev_right_only")

    def allowance(self, key, warn=False):
        fields = {"warn": [key]} if warn else {}
        args, _ = self.load(audit={key: 1}, **fields)
        audit = app.Audit(args.audit)
        sample = app.run_example(key)
        audit.check(sample["clean"])
        audit.check(sample["flagged"])
        self.assertEqual(app.audit_verdicts(audit.counts, args)[key]["status"], "pass")
        audit.check(sample["flagged"])
        decision = app.audit_verdicts(audit.counts, args)[key]
        self.assertEqual(decision, dict(actual=2, maximum=1, status="warn" if warn else "fail"))
        with self.assertRaises(SystemExit):
            self.load(audit={key: -1} if not warn else {}, **fields)

    def test_profile_421(self):
        self.allowance("fullwidth-ascii", warn=False)

    def test_profile_422(self):
        self.allowance("private-use", warn=False)

    def test_profile_423(self):
        self.allowance("join-control", warn=False)

    def test_profile_424(self):
        self.allowance("dash-variant", warn=False)

    def test_profile_425(self):
        self.allowance("fraction-id", warn=False)

    def test_profile_426(self):
        self.allowance("percent-id", warn=False)

    def test_profile_427(self):
        self.allowance("apostrophe", warn=False)

    def test_profile_428(self):
        self.allowance("hex-id", warn=False)

    def test_profile_429(self):
        self.allowance("grouped-number", warn=False)

    def test_profile_430(self):
        self.allowance("signed-id", warn=False)

    def test_profile_431(self):
        self.allowance("date-like", warn=False)

    def test_profile_432(self):
        self.allowance("decimal-id", warn=False)

    def test_profile_433(self):
        self.allowance("fold-expansion", warn=False)

    def test_profile_434(self):
        self.allowance("compatibility", warn=False)

    def test_profile_435(self):
        self.allowance("long-integer", warn=False)

    def test_profile_436(self):
        self.allowance("multiline", warn=False)

    def test_profile_437(self):
        self.allowance("null-word", warn=False)

    def test_profile_438(self):
        self.allowance("exponent", warn=False)

    def test_profile_439(self):
        self.allowance("unicode-digit", warn=False)

    def test_profile_440(self):
        self.allowance("leading-zero", warn=False)

    def test_profile_441(self):
        self.allowance("blank", warn=False)

    def test_profile_442(self):
        self.allowance("edge-space", warn=False)

    def test_profile_443(self):
        self.allowance("controls", warn=False)

    def test_profile_444(self):
        self.allowance("soft-hyphen", warn=False)

    def test_profile_445(self):
        self.allowance("bidi", warn=False)

    def test_profile_446(self):
        self.allowance("non-nfc", warn=False)

    def test_profile_447(self):
        self.allowance("embedded-bom", warn=False)

    def test_profile_448(self):
        self.allowance("replacement", warn=False)

    def test_profile_449(self):
        self.allowance("zero-width", warn=False)

    def test_profile_450(self):
        self.allowance("nbsp", warn=False)

    def test_profile_451(self):
        self.allowance("tab", warn=False)

    def test_profile_452(self):
        self.allowance("double-space", warn=False)

    def test_profile_453(self):
        self.allowance("fullwidth-ascii", warn=True)

    def test_profile_454(self):
        self.allowance("private-use", warn=True)

    def test_profile_455(self):
        self.allowance("join-control", warn=True)

    def test_profile_456(self):
        self.allowance("dash-variant", warn=True)

    def test_profile_457(self):
        self.allowance("fraction-id", warn=True)

    def test_profile_458(self):
        self.allowance("percent-id", warn=True)

    def test_profile_459(self):
        self.allowance("apostrophe", warn=True)

    def test_profile_460(self):
        self.allowance("hex-id", warn=True)

    def test_profile_461(self):
        self.allowance("grouped-number", warn=True)

    def test_profile_462(self):
        self.allowance("signed-id", warn=True)

    def test_profile_463(self):
        self.allowance("date-like", warn=True)

    def test_profile_464(self):
        self.allowance("decimal-id", warn=True)

    def test_profile_465(self):
        self.allowance("fold-expansion", warn=True)

    def test_profile_466(self):
        self.allowance("compatibility", warn=True)

    def test_profile_467(self):
        self.allowance("long-integer", warn=True)

    def test_profile_468(self):
        self.allowance("multiline", warn=True)

    def test_profile_469(self):
        self.allowance("null-word", warn=True)

    def test_profile_470(self):
        self.allowance("exponent", warn=True)

    def test_profile_471(self):
        self.allowance("unicode-digit", warn=True)

    def test_profile_472(self):
        self.allowance("leading-zero", warn=True)

    def test_profile_473(self):
        self.allowance("blank", warn=True)

    def test_profile_474(self):
        self.allowance("edge-space", warn=True)

    def test_profile_475(self):
        self.allowance("controls", warn=True)

    def test_profile_476(self):
        self.allowance("soft-hyphen", warn=True)

    def test_profile_477(self):
        self.allowance("bidi", warn=True)

    def test_profile_478(self):
        self.allowance("non-nfc", warn=True)

    def test_profile_479(self):
        self.allowance("embedded-bom", warn=True)

    def test_profile_480(self):
        self.allowance("replacement", warn=True)

    def test_profile_481(self):
        self.allowance("zero-width", warn=True)

    def test_profile_482(self):
        self.allowance("nbsp", warn=True)

    def test_profile_483(self):
        self.allowance("tab", warn=True)

    def test_profile_484(self):
        self.allowance("double-space", warn=True)

    def test_profile_485(self):
        args, _ = self.load(flags=["compact"])
        self.assertTrue(args.compact)
        with self.assertRaises(SystemExit):
            self.load(flags=["compact", "compact"])

    def test_profile_486(self):
        args, _ = self.load(flags=["summary"])
        self.assertTrue(args.summary)
        with self.assertRaises(SystemExit):
            self.load(flags=["summary", "summary"])

    def test_profile_487(self):
        args, _ = self.load(flags=["envelope"])
        self.assertTrue(args.envelope)
        with self.assertRaises(SystemExit):
            self.load(flags=["envelope", "envelope"])

    def test_profile_488(self):
        args, _ = self.load(flags=["positions"])
        self.assertTrue(args.positions)
        with self.assertRaises(SystemExit):
            self.load(flags=["positions", "positions"])

    def test_profile_489(self):
        args, _ = self.load(flags=["explain"])
        self.assertTrue(args.explain)
        with self.assertRaises(SystemExit):
            self.load(flags=["explain", "explain"])

    def test_profile_490(self):
        args, _ = self.load(flags=["coverage"])
        self.assertTrue(args.coverage)
        with self.assertRaises(SystemExit):
            self.load(flags=["coverage", "coverage"])

    def test_profile_491(self):
        args, _ = self.load(flags=["cardinality"])
        self.assertTrue(args.cardinality)
        with self.assertRaises(SystemExit):
            self.load(flags=["cardinality", "cardinality"])

    def test_profile_492(self):
        args, _ = self.load(flags=["risk-reasons"])
        self.assertTrue(args.risk_reasons)
        with self.assertRaises(SystemExit):
            self.load(flags=["risk-reasons", "risk-reasons"])

    def test_profile_493(self):
        args, _ = self.load(flags=["check"])
        self.assertTrue(args.check)
        with self.assertRaises(SystemExit):
            self.load(flags=["check", "check"])

    def test_profile_494(self):
        args, _ = self.load(flags=["check-fanout"])
        self.assertTrue(args.check_fanout)
        with self.assertRaises(SystemExit):
            self.load(flags=["check-fanout", "check-fanout"])

    def test_profile_495(self):
        args, _ = self.load(flags=["check-new-pairs"])
        self.assertTrue(args.check_new_pairs)
        with self.assertRaises(SystemExit):
            self.load(flags=["check-new-pairs", "check-new-pairs"])

    def test_profile_496(self):
        args, _ = self.load(flags=["check-many-to-many"])
        self.assertTrue(args.check_many_to_many)
        with self.assertRaises(SystemExit):
            self.load(flags=["check-many-to-many", "check-many-to-many"])

    def test_profile_497(self):
        output = io.StringIO()
        with contextlib.redirect_stdout(output), self.assertRaises(SystemExit) as result:
            app.main(["--profile-help"])
        self.assertEqual(result.exception.code, 0)
        self.assertEqual(json.loads(output.getvalue())["metrics"], sorted(app.METRICS))

    def test_profile_498(self):
        output = io.StringIO()
        with contextlib.redirect_stdout(output), self.assertRaises(SystemExit) as result:
            app.main(["--profile-help"])
        self.assertEqual(result.exception.code, 0)
        self.assertEqual(json.loads(output.getvalue())["bounds"], {k: sorted(v) for k, v in app.LIMITS.items()})

    def test_profile_499(self):
        output = io.StringIO()
        with contextlib.redirect_stdout(output), self.assertRaises(SystemExit) as result:
            app.main(["--profile-help"])
        self.assertEqual(result.exception.code, 0)
        self.assertEqual(json.loads(output.getvalue())["audit"], dict.fromkeys(app.AUDITS, True))

    def test_profile_500(self):
        output = io.StringIO()
        with contextlib.redirect_stdout(output), self.assertRaises(SystemExit) as result:
            app.main(["--profile-help"])
        self.assertEqual(result.exception.code, 0)
        self.assertEqual(json.loads(output.getvalue())["flags"], sorted(app.PROFILE_FLAGS))
