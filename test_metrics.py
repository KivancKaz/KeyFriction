import io
import json
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from tempfile import TemporaryDirectory

import keyfriction as app


class Metrics(unittest.TestCase):
    def arguments(self):
        d = Path(__file__).parent / "examples"
        return [str(d/"orders.csv"), str(d/"catalog.csv"), "--left-key", "code",
                "--rules", "trim", "fold", "zeros", "--all"]

    def check(self, key, expected, flags):
        with redirect_stdout(io.StringIO()) as buf:
            self.assertEqual(app.main(self.arguments() + ["--metric", key] + flags), 0)
        row = json.loads(buf.getvalue())
        self.assertAlmostEqual(row["metrics"][key], expected)

    def test_mean_pairs(self):
        self.check("mean_pairs", 3, ['--summary'])

    def test_mean_left_only(self):
        self.check("mean_left_only", 2, [])

    def test_mean_right_only(self):
        self.check("mean_right_only", 0.75, ['--summary', '--disk'])

    def test_mean_ambiguous_new_pairs(self):
        self.check("mean_ambiguous_new_pairs", 1, [])

    def test_mean_changed_groups(self):
        self.check("mean_changed_groups", 1.75, ['--summary'])

    def test_mean_left_duplicates(self):
        self.check("mean_left_duplicates", 0.75, ['--disk'])

    def test_mean_group_pairs(self):
        self.check("mean_group_pairs", 1.625, ['--summary'])

    def test_mean_new_pairs(self):
        self.check("mean_new_pairs", 2, [])

    def test_mean_matched_left(self):
        self.check("mean_matched_left", 3, ['--summary', '--disk'])

    def test_mean_new_fanout_left(self):
        self.check("mean_new_fanout_left", 0, [])

    def test_median_pairs(self):
        self.check("median_pairs", 3.0, ['--summary'])

    def test_median_left_only(self):
        self.check("median_left_only", 2.0, ['--disk'])

    def test_median_right_only(self):
        self.check("median_right_only", 1.0, ['--summary'])

    def test_median_ambiguous_new_pairs(self):
        self.check("median_ambiguous_new_pairs", 1.0, [])

    def test_median_changed_groups(self):
        self.check("median_changed_groups", 1.5, ['--summary', '--disk'])

    def test_median_left_duplicates(self):
        self.check("median_left_duplicates", 1.0, [])

    def test_median_group_pairs(self):
        self.check("median_group_pairs", 2.0, ['--summary'])

    def test_median_new_pairs(self):
        self.check("median_new_pairs", 2.0, ['--disk'])

    def test_median_matched_left(self):
        self.check("median_matched_left", 3.0, ['--summary'])

    def test_median_new_fanout_left(self):
        self.check("median_new_fanout_left", 0.0, [])

    def test_p90_pairs(self):
        self.check("p90_pairs", 5, ['--summary', '--disk'])

    def test_p90_left_only(self):
        self.check("p90_left_only", 4, [])

    def test_p90_right_only(self):
        self.check("p90_right_only", 2, ['--summary'])

    def test_p90_ambiguous_new_pairs(self):
        self.check("p90_ambiguous_new_pairs", 3, ['--disk'])

    def test_p90_changed_groups(self):
        self.check("p90_changed_groups", 3, ['--summary'])

    def test_p90_left_duplicates(self):
        self.check("p90_left_duplicates", 2, [])

    def test_p90_group_pairs(self):
        self.check("p90_group_pairs", 2, ['--summary', '--disk'])

    def test_p90_new_pairs(self):
        self.check("p90_new_pairs", 4, [])

    def test_p90_matched_left(self):
        self.check("p90_matched_left", 5, ['--summary'])

    def test_p90_new_fanout_left(self):
        self.check("p90_new_fanout_left", 0, ['--disk'])

    def test_range_pairs(self):
        self.check("range_pairs", 4, ['--summary'])

    def test_range_left_only(self):
        self.check("range_left_only", 4, [])

    def test_range_right_only(self):
        self.check("range_right_only", 2, ['--summary', '--disk'])

    def test_range_ambiguous_new_pairs(self):
        self.check("range_ambiguous_new_pairs", 3, [])

    def test_range_changed_groups(self):
        self.check("range_changed_groups", 3, ['--summary'])

    def test_range_left_duplicates(self):
        self.check("range_left_duplicates", 2, ['--disk'])

    def test_range_group_pairs(self):
        self.check("range_group_pairs", 1, ['--summary'])

    def test_range_new_pairs(self):
        self.check("range_new_pairs", 4, [])

    def test_range_matched_left(self):
        self.check("range_matched_left", 4, ['--summary', '--disk'])

    def test_range_new_fanout_left(self):
        self.check("range_new_fanout_left", 0, [])

    def test_metric_count_pairs(self):
        self.check("count_pairs", 8, ["--summary"])

    def test_metric_count_left_only(self):
        self.check("count_left_only", 8, ["--summary"])

    def test_metric_count_right_only(self):
        self.check("count_right_only", 8, ["--summary"])

    def test_metric_count_ambiguous_new_pairs(self):
        self.check("count_ambiguous_new_pairs", 8, ["--summary"])

    def test_metric_count_changed_groups(self):
        self.check("count_changed_groups", 8, ["--summary"])

    def test_metric_count_left_duplicates(self):
        self.check("count_left_duplicates", 8, ["--summary"])

    def test_metric_count_group_pairs(self):
        self.check("count_group_pairs", 8, ["--summary"])

    def test_metric_count_new_pairs(self):
        self.check("count_new_pairs", 8, ["--summary"])

    def test_metric_count_matched_left(self):
        self.check("count_matched_left", 8, ["--summary"])

    def test_metric_count_new_fanout_left(self):
        self.check("count_new_fanout_left", 8, ["--summary"])

    def test_metric_stdev_pairs(self):
        self.check("stdev_pairs", 1.224744871391589, ["--summary"])

    def test_metric_stdev_left_only(self):
        self.check("stdev_left_only", 1.224744871391589, ["--summary"])

    def test_metric_stdev_right_only(self):
        self.check("stdev_right_only", 0.6614378277661477, ["--summary"])

    def test_metric_stdev_ambiguous_new_pairs(self):
        self.check("stdev_ambiguous_new_pairs", 1.0, ["--summary"])

    def test_metric_stdev_changed_groups(self):
        self.check("stdev_changed_groups", 1.0897247358851685, ["--summary"])

    def test_metric_stdev_left_duplicates(self):
        self.check("stdev_left_duplicates", 0.6614378277661477, ["--summary"])

    def test_metric_stdev_group_pairs(self):
        self.check("stdev_group_pairs", 0.4841229182759271, ["--summary"])

    def test_metric_stdev_new_pairs(self):
        self.check("stdev_new_pairs", 1.224744871391589, ["--summary"])

    def test_metric_stdev_matched_left(self):
        self.check("stdev_matched_left", 1.224744871391589, ["--summary"])

    def test_metric_stdev_new_fanout_left(self):
        self.check("stdev_new_fanout_left", 0.0, ["--summary"])

    def test_metric_mad_pairs(self):
        self.check("mad_pairs", 1.0, ["--summary"])

    def test_metric_mad_left_only(self):
        self.check("mad_left_only", 1.0, ["--summary"])

    def test_metric_mad_right_only(self):
        self.check("mad_right_only", 0.5, ["--summary"])

    def test_metric_mad_ambiguous_new_pairs(self):
        self.check("mad_ambiguous_new_pairs", 1.0, ["--summary"])

    def test_metric_mad_changed_groups(self):
        self.check("mad_changed_groups", 1.0, ["--summary"])

    def test_metric_mad_left_duplicates(self):
        self.check("mad_left_duplicates", 0.5, ["--summary"])

    def test_metric_mad_group_pairs(self):
        self.check("mad_group_pairs", 0.0, ["--summary"])

    def test_metric_mad_new_pairs(self):
        self.check("mad_new_pairs", 1.0, ["--summary"])

    def test_metric_mad_matched_left(self):
        self.check("mad_matched_left", 1.0, ["--summary"])

    def test_metric_mad_new_fanout_left(self):
        self.check("mad_new_fanout_left", 0.0, ["--summary"])

    def verify_bound(self, kind, key, expected):
        from decimal import Decimal
        boundary = Decimal(str(expected))
        if kind == "drift":
            boundary = Decimal("1")
        for delta in (0, 1):
            limit = boundary + (delta if kind == "floor" else -delta)
            if limit < 0:
                self.assertEqual(app.evaluate_limits({(kind, key): boundary},
                                                     {key: None}, {})[0]["status"], "unavailable")
                continue
            args = self.arguments() + ["--" + kind, f"{key}={limit}", "--envelope", "--summary"]
            if kind == "drift":
                tmp = TemporaryDirectory()
                self.addCleanup(tmp.cleanup)
                path = Path(tmp.name)/"base.json"
                path.write_text(json.dumps(dict(schema=1, tool=app.__name__, data=dict(
                    metrics={key: expected + 1}))), encoding="utf8")
                args += ["--baseline", str(path)]
            with redirect_stdout(io.StringIO()) as buf:
                self.assertEqual(app.main(args), delta)
            row = json.loads(buf.getvalue())
            self.assertEqual(row["exit_code"], delta)
            result = row["data"]["limits"][0]
            self.assertEqual(result["status"], "fail" if delta else "pass")
            self.assertAlmostEqual(result["actual"], expected)

    def test_ceiling_mean_pairs(self):
        self.verify_bound("ceiling", "mean_pairs", 3.0)

    def test_ceiling_mean_left_only(self):
        self.verify_bound("ceiling", "mean_left_only", 2.0)

    def test_ceiling_mean_right_only(self):
        self.verify_bound("ceiling", "mean_right_only", 0.75)

    def test_ceiling_mean_ambiguous_new_pairs(self):
        self.verify_bound("ceiling", "mean_ambiguous_new_pairs", 1.0)

    def test_ceiling_mean_changed_groups(self):
        self.verify_bound("ceiling", "mean_changed_groups", 1.75)

    def test_ceiling_mean_left_duplicates(self):
        self.verify_bound("ceiling", "mean_left_duplicates", 0.75)

    def test_ceiling_mean_group_pairs(self):
        self.verify_bound("ceiling", "mean_group_pairs", 1.625)

    def test_ceiling_mean_new_pairs(self):
        self.verify_bound("ceiling", "mean_new_pairs", 2.0)

    def test_ceiling_mean_matched_left(self):
        self.verify_bound("ceiling", "mean_matched_left", 3.0)

    def test_ceiling_mean_new_fanout_left(self):
        self.verify_bound("ceiling", "mean_new_fanout_left", 0.0)

    def test_ceiling_median_pairs(self):
        self.verify_bound("ceiling", "median_pairs", 3.0)

    def test_ceiling_median_left_only(self):
        self.verify_bound("ceiling", "median_left_only", 2.0)

    def test_ceiling_median_right_only(self):
        self.verify_bound("ceiling", "median_right_only", 1.0)

    def test_ceiling_median_ambiguous_new_pairs(self):
        self.verify_bound("ceiling", "median_ambiguous_new_pairs", 1.0)

    def test_ceiling_median_changed_groups(self):
        self.verify_bound("ceiling", "median_changed_groups", 1.5)

    def test_ceiling_median_left_duplicates(self):
        self.verify_bound("ceiling", "median_left_duplicates", 1.0)

    def test_ceiling_median_group_pairs(self):
        self.verify_bound("ceiling", "median_group_pairs", 2.0)

    def test_ceiling_median_new_pairs(self):
        self.verify_bound("ceiling", "median_new_pairs", 2.0)

    def test_ceiling_median_matched_left(self):
        self.verify_bound("ceiling", "median_matched_left", 3.0)

    def test_ceiling_median_new_fanout_left(self):
        self.verify_bound("ceiling", "median_new_fanout_left", 0.0)

    def test_ceiling_p90_pairs(self):
        self.verify_bound("ceiling", "p90_pairs", 5)

    def test_ceiling_p90_left_only(self):
        self.verify_bound("ceiling", "p90_left_only", 4)

    def test_ceiling_p90_right_only(self):
        self.verify_bound("ceiling", "p90_right_only", 2)

    def test_ceiling_p90_ambiguous_new_pairs(self):
        self.verify_bound("ceiling", "p90_ambiguous_new_pairs", 3)

    def test_ceiling_p90_changed_groups(self):
        self.verify_bound("ceiling", "p90_changed_groups", 3)

    def test_ceiling_p90_left_duplicates(self):
        self.verify_bound("ceiling", "p90_left_duplicates", 2)

    def test_ceiling_p90_group_pairs(self):
        self.verify_bound("ceiling", "p90_group_pairs", 2)

    def test_ceiling_p90_new_pairs(self):
        self.verify_bound("ceiling", "p90_new_pairs", 4)

    def test_ceiling_p90_matched_left(self):
        self.verify_bound("ceiling", "p90_matched_left", 5)

    def test_ceiling_p90_new_fanout_left(self):
        self.verify_bound("ceiling", "p90_new_fanout_left", 0)

    def test_ceiling_range_pairs(self):
        self.verify_bound("ceiling", "range_pairs", 4)

    def test_ceiling_range_left_only(self):
        self.verify_bound("ceiling", "range_left_only", 4)

    def test_ceiling_range_right_only(self):
        self.verify_bound("ceiling", "range_right_only", 2)

    def test_ceiling_range_ambiguous_new_pairs(self):
        self.verify_bound("ceiling", "range_ambiguous_new_pairs", 3)

    def test_ceiling_range_changed_groups(self):
        self.verify_bound("ceiling", "range_changed_groups", 3)

    def test_ceiling_range_left_duplicates(self):
        self.verify_bound("ceiling", "range_left_duplicates", 2)

    def test_ceiling_range_group_pairs(self):
        self.verify_bound("ceiling", "range_group_pairs", 1)

    def test_ceiling_range_new_pairs(self):
        self.verify_bound("ceiling", "range_new_pairs", 4)

    def test_ceiling_range_matched_left(self):
        self.verify_bound("ceiling", "range_matched_left", 4)

    def test_ceiling_range_new_fanout_left(self):
        self.verify_bound("ceiling", "range_new_fanout_left", 0)

    def test_floor_mean_pairs(self):
        self.verify_bound("floor", "mean_pairs", 3.0)

    def test_floor_mean_left_only(self):
        self.verify_bound("floor", "mean_left_only", 2.0)

    def test_floor_mean_right_only(self):
        self.verify_bound("floor", "mean_right_only", 0.75)

    def test_floor_mean_ambiguous_new_pairs(self):
        self.verify_bound("floor", "mean_ambiguous_new_pairs", 1.0)

    def test_floor_mean_changed_groups(self):
        self.verify_bound("floor", "mean_changed_groups", 1.75)

    def test_floor_mean_left_duplicates(self):
        self.verify_bound("floor", "mean_left_duplicates", 0.75)

    def test_floor_mean_group_pairs(self):
        self.verify_bound("floor", "mean_group_pairs", 1.625)

    def test_floor_mean_new_pairs(self):
        self.verify_bound("floor", "mean_new_pairs", 2.0)

    def test_floor_mean_matched_left(self):
        self.verify_bound("floor", "mean_matched_left", 3.0)

    def test_floor_mean_new_fanout_left(self):
        self.verify_bound("floor", "mean_new_fanout_left", 0.0)

    def test_floor_median_pairs(self):
        self.verify_bound("floor", "median_pairs", 3.0)

    def test_floor_median_left_only(self):
        self.verify_bound("floor", "median_left_only", 2.0)

    def test_floor_median_right_only(self):
        self.verify_bound("floor", "median_right_only", 1.0)

    def test_floor_median_ambiguous_new_pairs(self):
        self.verify_bound("floor", "median_ambiguous_new_pairs", 1.0)

    def test_floor_median_changed_groups(self):
        self.verify_bound("floor", "median_changed_groups", 1.5)

    def test_floor_median_left_duplicates(self):
        self.verify_bound("floor", "median_left_duplicates", 1.0)

    def test_floor_median_group_pairs(self):
        self.verify_bound("floor", "median_group_pairs", 2.0)

    def test_floor_median_new_pairs(self):
        self.verify_bound("floor", "median_new_pairs", 2.0)

    def test_floor_median_matched_left(self):
        self.verify_bound("floor", "median_matched_left", 3.0)

    def test_floor_median_new_fanout_left(self):
        self.verify_bound("floor", "median_new_fanout_left", 0.0)

    def test_floor_p90_pairs(self):
        self.verify_bound("floor", "p90_pairs", 5)

    def test_floor_p90_left_only(self):
        self.verify_bound("floor", "p90_left_only", 4)

    def test_floor_p90_right_only(self):
        self.verify_bound("floor", "p90_right_only", 2)

    def test_floor_p90_ambiguous_new_pairs(self):
        self.verify_bound("floor", "p90_ambiguous_new_pairs", 3)

    def test_floor_p90_changed_groups(self):
        self.verify_bound("floor", "p90_changed_groups", 3)

    def test_floor_p90_left_duplicates(self):
        self.verify_bound("floor", "p90_left_duplicates", 2)

    def test_floor_p90_group_pairs(self):
        self.verify_bound("floor", "p90_group_pairs", 2)

    def test_floor_p90_new_pairs(self):
        self.verify_bound("floor", "p90_new_pairs", 4)

    def test_floor_p90_matched_left(self):
        self.verify_bound("floor", "p90_matched_left", 5)

    def test_floor_p90_new_fanout_left(self):
        self.verify_bound("floor", "p90_new_fanout_left", 0)

    def test_floor_range_pairs(self):
        self.verify_bound("floor", "range_pairs", 4)

    def test_floor_range_left_only(self):
        self.verify_bound("floor", "range_left_only", 4)

    def test_floor_range_right_only(self):
        self.verify_bound("floor", "range_right_only", 2)

    def test_floor_range_ambiguous_new_pairs(self):
        self.verify_bound("floor", "range_ambiguous_new_pairs", 3)

    def test_floor_range_changed_groups(self):
        self.verify_bound("floor", "range_changed_groups", 3)

    def test_floor_range_left_duplicates(self):
        self.verify_bound("floor", "range_left_duplicates", 2)

    def test_floor_range_group_pairs(self):
        self.verify_bound("floor", "range_group_pairs", 1)

    def test_floor_range_new_pairs(self):
        self.verify_bound("floor", "range_new_pairs", 4)

    def test_floor_range_matched_left(self):
        self.verify_bound("floor", "range_matched_left", 4)

    def test_floor_range_new_fanout_left(self):
        self.verify_bound("floor", "range_new_fanout_left", 0)

    def test_drift_mean_pairs(self):
        self.verify_bound("drift", "mean_pairs", 3.0)

    def test_drift_mean_left_only(self):
        self.verify_bound("drift", "mean_left_only", 2.0)

    def test_drift_mean_right_only(self):
        self.verify_bound("drift", "mean_right_only", 0.75)

    def test_drift_mean_ambiguous_new_pairs(self):
        self.verify_bound("drift", "mean_ambiguous_new_pairs", 1.0)

    def test_drift_mean_changed_groups(self):
        self.verify_bound("drift", "mean_changed_groups", 1.75)

    def test_drift_mean_left_duplicates(self):
        self.verify_bound("drift", "mean_left_duplicates", 0.75)

    def test_drift_mean_group_pairs(self):
        self.verify_bound("drift", "mean_group_pairs", 1.625)

    def test_drift_mean_new_pairs(self):
        self.verify_bound("drift", "mean_new_pairs", 2.0)

    def test_drift_mean_matched_left(self):
        self.verify_bound("drift", "mean_matched_left", 3.0)

    def test_drift_mean_new_fanout_left(self):
        self.verify_bound("drift", "mean_new_fanout_left", 0.0)

    def test_drift_median_pairs(self):
        self.verify_bound("drift", "median_pairs", 3.0)

    def test_drift_median_left_only(self):
        self.verify_bound("drift", "median_left_only", 2.0)

    def test_drift_median_right_only(self):
        self.verify_bound("drift", "median_right_only", 1.0)

    def test_drift_median_ambiguous_new_pairs(self):
        self.verify_bound("drift", "median_ambiguous_new_pairs", 1.0)

    def test_drift_median_changed_groups(self):
        self.verify_bound("drift", "median_changed_groups", 1.5)

    def test_drift_median_left_duplicates(self):
        self.verify_bound("drift", "median_left_duplicates", 1.0)

    def test_drift_median_group_pairs(self):
        self.verify_bound("drift", "median_group_pairs", 2.0)

    def test_drift_median_new_pairs(self):
        self.verify_bound("drift", "median_new_pairs", 2.0)

    def test_drift_median_matched_left(self):
        self.verify_bound("drift", "median_matched_left", 3.0)

    def test_drift_median_new_fanout_left(self):
        self.verify_bound("drift", "median_new_fanout_left", 0.0)

    def test_drift_p90_pairs(self):
        self.verify_bound("drift", "p90_pairs", 5)

    def test_drift_p90_left_only(self):
        self.verify_bound("drift", "p90_left_only", 4)

    def test_drift_p90_right_only(self):
        self.verify_bound("drift", "p90_right_only", 2)

    def test_drift_p90_ambiguous_new_pairs(self):
        self.verify_bound("drift", "p90_ambiguous_new_pairs", 3)

    def test_drift_p90_changed_groups(self):
        self.verify_bound("drift", "p90_changed_groups", 3)

    def test_drift_p90_left_duplicates(self):
        self.verify_bound("drift", "p90_left_duplicates", 2)

    def test_drift_p90_group_pairs(self):
        self.verify_bound("drift", "p90_group_pairs", 2)

    def test_drift_p90_new_pairs(self):
        self.verify_bound("drift", "p90_new_pairs", 4)

    def test_drift_p90_matched_left(self):
        self.verify_bound("drift", "p90_matched_left", 5)

    def test_drift_p90_new_fanout_left(self):
        self.verify_bound("drift", "p90_new_fanout_left", 0)

    def test_drift_range_pairs(self):
        self.verify_bound("drift", "range_pairs", 4)

    def test_drift_range_left_only(self):
        self.verify_bound("drift", "range_left_only", 4)

    def test_drift_range_right_only(self):
        self.verify_bound("drift", "range_right_only", 2)

    def test_drift_range_ambiguous_new_pairs(self):
        self.verify_bound("drift", "range_ambiguous_new_pairs", 3)

    def test_drift_range_changed_groups(self):
        self.verify_bound("drift", "range_changed_groups", 3)

    def test_drift_range_left_duplicates(self):
        self.verify_bound("drift", "range_left_duplicates", 2)

    def test_drift_range_group_pairs(self):
        self.verify_bound("drift", "range_group_pairs", 1)

    def test_drift_range_new_pairs(self):
        self.verify_bound("drift", "range_new_pairs", 4)

    def test_drift_range_matched_left(self):
        self.verify_bound("drift", "range_matched_left", 4)

    def test_drift_range_new_fanout_left(self):
        self.verify_bound("drift", "range_new_fanout_left", 0)
