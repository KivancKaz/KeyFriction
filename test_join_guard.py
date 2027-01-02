import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path
import keyfriction as app


class Guard(unittest.TestCase):
    def test_disjoint_outer(self):
        with tempfile.TemporaryDirectory() as root:
            a,b = Path(root,"a.csv"),Path(root,"b.csv")
            a.write_text("id\na\nb\n")
            b.write_text("id\nc\nd\n")
            for mode in ([],["--disk"]):
                for limit in (3,4):
                    with contextlib.redirect_stdout(io.StringIO()) as out:
                        status = app.main([str(a),str(b),"--left-key","id","--rules","trim",
                                           "--join-limit","inner=0","--join-limit",f"full={limit}",
                                           "--summary",*mode])
                    self.assertEqual(status,int(limit<4))
                    self.assertEqual(json.loads(out.getvalue())["join_sizes"][0]["full"],4)

    def test_right_anti(self):
        with tempfile.TemporaryDirectory() as root:
            a,b = Path(root,"a.csv"),Path(root,"b.csv")
            a.write_text("id\na\na\n")
            b.write_text('id\na\nb\nb\n""\n')
            for mode in ([],["--disk"]):
                with contextlib.redirect_stdout(io.StringIO()) as out:
                    code = app.main([str(a),str(b),"--left-key","id","--rules","trim",
                                     "--join-limit","right_anti=2","--summary",*mode])
                self.assertEqual(code,1)
                self.assertEqual(json.loads(out.getvalue())["join_sizes"][-1]["right_anti"],3)

    def test_right_semi_avoids_fanout(self):
        with tempfile.TemporaryDirectory() as root:
            a,b = Path(root,"a.csv"),Path(root,"b.csv")
            a.write_text("id\na\na\n")
            b.write_text("id\na\nA\nb\n")
            for mode in ([],["--disk"]):
                with contextlib.redirect_stdout(io.StringIO()) as out:
                    result = app.main([str(a),str(b),"--left-key","id","--rules","fold",
                                       "--join-limit","right_semi=1","--summary",*mode])
                self.assertEqual(result,1)
                sizes=json.loads(out.getvalue())["join_sizes"]
                self.assertEqual([(x["inner"],x["right_semi"]) for x in sizes],[(2,1),(4,2)])

    def test_right_coverage_counts_skipped(self):
        with tempfile.TemporaryDirectory() as root:
            a,b = Path(root,"a.csv"),Path(root,"b.csv")
            a.write_text("id\na\na\n")
            b.write_text('id\na\na\n""\n')
            for pct in (66,67):
                with contextlib.redirect_stdout(io.StringIO()) as out:
                    result=app.main([str(a),str(b),"--left-key","id","--rules","trim",
                                     "--min-right-coverage",str(pct),"--summary"])
                self.assertEqual(result,int(pct==67))
                self.assertEqual(json.loads(out.getvalue())["violations"],
                                 [] if pct==66 else ["right_coverage_shortfall"])

    def test_row_floor_after_trim(self):
        with tempfile.TemporaryDirectory() as root:
            a,b = Path(root,"a.csv"),Path(root,"b.csv")
            a.write_text("id\na\nb\n")
            b.write_text("id\na\n  \n")
            with contextlib.redirect_stdout(io.StringIO()) as out:
                code=app.main([str(a),str(b),"--left-key","id","--rules","trim","--disk",
                               "--min-valid-rows","2","--summary"])
            self.assertEqual(code,1)
            self.assertEqual(json.loads(out.getvalue())["violations"],["right_valid_shortfall"])

    def test_both_coverages_in_summary(self):
        with tempfile.TemporaryDirectory() as root:
            a,b = Path(root,"a.csv"),Path(root,"b.csv")
            a.write_text("id\na\na\n")
            b.write_text('id\nA\nb\n""\n')
            with contextlib.redirect_stdout(io.StringIO()) as out:
                app.main([str(a),str(b),"--left-key","id","--rules","fold","--disk","--coverage","--summary"])
            cov=json.loads(out.getvalue())["coverage"]
            self.assertEqual(cov["exact"]["right_all_rate"],0)
            self.assertEqual(cov["final"]["right_valid_rate"],.5)
            self.assertEqual(cov["final"]["right_all_rate"],1/3)
            self.assertEqual(cov["final"]["all_rate"],1)

    def test_coverage_lows_exclude_unknown(self):
        with tempfile.TemporaryDirectory() as root:
            a,b = Path(root,"a.csv"),Path(root,"b.csv")
            a.write_text("id\n  \n")
            b.write_text("id\n  \n")
            with contextlib.redirect_stdout(io.StringIO()) as out:
                app.main([str(a),str(b),"--left-key","id","--rules","trim","fold","--all","--coverage","--summary"])
            lows=json.loads(out.getvalue())["coverage"]["lows"]
            self.assertEqual(lows["right_valid_rate"],dict(rate=1,rules=[]))
            self.assertEqual(lows["all_rate"],dict(rate=0,rules=["trim"]))

    def test_bilateral_expansion(self):
        self.assertEqual(app.expansion(dict(pairs=6,matched_left=2,matched_right=3)),
            dict(left=dict(extra_rows=4,factor=3),right=dict(extra_rows=3,factor=2)))
        self.assertIsNone(app.expansion(dict(pairs=0,matched_left=0,matched_right=0))["left"]["factor"])

    def test_fractional_expansion(self):
        with tempfile.TemporaryDirectory() as root:
            a,b=Path(root,"a"),Path(root,"b")
            a.write_text("id\na\nb\n")
            b.write_text("id\na\na\nb\n")
            for cap in ["1.5","1.499999999"]:
                with contextlib.redirect_stdout(io.StringIO()) as out:
                    status=app.main([str(a),str(b),"--left-key","id","--rules","trim","--summary",
                                     "--max-expansion",cap])
                self.assertEqual(status,int(cap!="1.5"))
                self.assertEqual(json.loads(out.getvalue())["violations"],[] if not status else ["left_extra_over_limit"])

    def test_expansion_ties_and_precision(self):
        n=10**17
        rows=[dict(pairs=n,matched_left=n,matched_right=n,rules=[]),
              dict(pairs=n+1,matched_left=n,matched_right=n+1,rules=["fold"])]
        peaks=app.peak_expansion(rows)
        self.assertEqual(peaks["left"]["rules"],["fold"])
        self.assertEqual(peaks["right"]["rules"],[])
        self.assertIsNone(app.peak_expansion([])["left"])

    def test_prefix_expansion_context(self):
        rows = app.scenarios({("a",):1},{("a",):1,(" A",):1},["trim","fold"])
        self.assertEqual(app.expansion_steps(rows),
            [dict(rules=["trim","fold"],extra_delta={"left":1,"right":0})])

    def test_invalid_rows_mask_apparent_improvement(self):
        rows=app.compare({(" ",):2},{("a",):1},["trim"])
        self.assertEqual(app.unmatched_changes(rows),[dict(rules=["trim"],side="left",
            valid_only_delta=-2,skipped_delta=2,unmatched_delta=0)])

    def test_right_turnover_hidden_by_flat_count(self):
        exact,final=app.compare({(" ",):2,("a",):1},{(" ",):2,(" a",):2},["trim"])
        self.assertEqual(final["matched_right"],exact["matched_right"])
        self.assertEqual((final["gained_matched_right"],final["lost_matched_right"]),(2,2))
        stats=app.right_match_retention(final,exact)
        self.assertEqual((stats["right_retention_rate"],stats["right_recovery_rate"]),(0,1))

    def test_right_gate_ignores_compensating_gains(self):
        with tempfile.TemporaryDirectory() as root:
            a,b=Path(root,"a"),Path(root,"b")
            a.write_text("id\n \na\n")
            b.write_text("id\n \n \n a\n a\n")
            for mode in ([],["--disk"]):
                with contextlib.redirect_stdout(io.StringIO()) as out:
                    code=app.main([str(a),str(b),"--left-key","id","--rules","trim",
                                   "--preserve-right-matches","--summary",*mode])
                self.assertEqual(code,1)
                self.assertEqual(json.loads(out.getvalue())["violations"],["lost_matched_right"])

    def test_retention_not_coverage(self):
        with tempfile.TemporaryDirectory() as root:
            a,b=Path(root,"a"),Path(root,"b")
            a.write_text("id\n \na\n")
            b.write_text("id\n \na\na\n a\n")
            for pct in [66,67]:
                with contextlib.redirect_stdout(io.StringIO()) as out:
                    result=app.main([str(a),str(b),"--left-key","id","--rules","trim",
                        "--min-right-retention-pct",str(pct),"--summary"])
                self.assertEqual(result,int(pct==67))
                self.assertEqual(json.loads(out.getvalue())["violations"],[] if pct==66 else ["right_retention_shortfall"])

    def test_retention_threshold_details(self):
        exact,trim=app.compare({(" ",):1,("a",):1},{(" ",):1,("a",):2},["trim"])
        self.assertEqual(app.retention_check(trim,exact,"right",67),
            dict(original=3,required=3,retained=2,percent=67,passed=False,shortfall=1,margin=-1))
        self.assertTrue(app.retention_check(trim,exact,"left",50)["passed"])

    def test_first_retention_loss(self):
        with tempfile.TemporaryDirectory() as root:
            a=Path(root,"ids")
            a.write_text("id\n \na\n")
            with contextlib.redirect_stdout(io.StringIO()) as out:
                app.main([str(a),str(a),"--left-key","id","--rules","trim","fold",
                          "--min-retention-pct","100","--summary","--all"])
            self.assertEqual(json.loads(out.getvalue())["retention_failures"],
                [dict(rules=["trim"],side="left",shortfall=1)])

    def test_worst_retention_shortest_tie(self):
        with tempfile.TemporaryDirectory() as root:
            a=Path(root,"ids")
            a.write_text("id\n \na\n")
            with contextlib.redirect_stdout(io.StringIO()) as out:
                app.main([str(a),str(a),"--left-key","id","--rules","trim","fold",
                          "--min-retention-pct","100","--min-right-retention-pct","0","--summary","--all"])
            worst=json.loads(out.getvalue())["worst_retention"]
            self.assertEqual((worst["left"]["rules"],worst["left"]["shortfall"]),(["trim"],1))
            self.assertEqual((worst["right"]["rules"],worst["right"]["shortfall"]),([],0))

    def test_closest_retention_identifies_passing_near_miss(self):
        with tempfile.TemporaryDirectory() as root:
            a=Path(root,"ids")
            a.write_text("id\n \na\nb\n")
            with contextlib.redirect_stdout(io.StringIO()) as out:
                app.main([str(a),str(a),"--left-key","id","--rules","trim","fold",
                          "--min-retention-pct","66","--summary","--all"])
            data=json.loads(out.getvalue())
            self.assertEqual(data["worst_retention"]["left"]["rules"],[])
            close=data["closest_retention"]["left"]
            self.assertEqual((close["rules"],close["margin"],close["passed"]),(["trim"],0,True))

    def test_retention_coverage_joint_and_disk_parity(self):
        with tempfile.TemporaryDirectory() as root:
            a=Path(root,"ids")
            a.write_text("id\n \na\n")
            for flags in ([],["--disk"]):
                with contextlib.redirect_stdout(io.StringIO()) as out:
                    app.main([str(a),str(a),"--left-key","id","--rules","trim","fold",
                              "--min-retention-pct","100","--min-right-retention-pct","0","--summary","--all",*flags])
                coverage=json.loads(out.getvalue())["retention_coverage"]
                self.assertEqual(coverage,dict(tested=4,joint_passed=2,joint_failed=2,
                    by_side=dict(left=dict(passed=2,failed=2),right=dict(passed=4,failed=0))))

    def test_absolute_retention_floor_combines_with_percentage(self):
        with tempfile.TemporaryDirectory() as root:
            a=Path(root,"ids")
            a.write_text("id\n \na\nb\n")
            for flags in ([],["--disk"]):
                with contextlib.redirect_stdout(io.StringIO()) as out:
                    code=app.main([str(a),str(a),"--left-key","id","--rules","trim",
                              "--min-retention-pct","50","--min-retained-left","3",
                              "--min-retained-right","4","--summary",*flags])
                rows=json.loads(out.getvalue())["retention_checks"]
                self.assertEqual(code,1)
                self.assertEqual((rows[1]["left"]["required"],rows[1]["left"]["shortfall"]),(3,1))
                self.assertEqual((rows[0]["right"]["percent"],rows[0]["right"]["shortfall"]),(None,1))

    def test_right_matched_floor_is_not_pair_count(self):
        with tempfile.TemporaryDirectory() as root:
            a=Path(root,"left");b=Path(root,"right")
            a.write_text("id\na\na\na\n");b.write_text("id\na\nb\n")
            for flags in ([],["--disk"]):
                with contextlib.redirect_stdout(io.StringIO()) as out:
                    code=app.main([str(a),str(b),"--left-key","id","--min-matched-left","3",
                           "--min-matched-right","2",*flags])
                rows=json.loads(out.getvalue())
                self.assertEqual(code,1)
                self.assertEqual((rows[0]["pairs"],rows[0]["matched_right"]),(3,1))
                self.assertEqual(rows[0]["violations"],{"matched_right_shortfall":1})

    def test_summary_distinguishes_left_and_right_match_bounds(self):
        with tempfile.TemporaryDirectory() as root:
            a=Path(root,"left");b=Path(root,"right")
            a.write_text("id\na\na\n a\n");b.write_text("id\na\nb\n")
            with contextlib.redirect_stdout(io.StringIO()) as out:
                app.main([str(a),str(b),"--left-key","id","--rules","trim","fold","--all","--summary"])
            bounds=json.loads(out.getvalue())["match_bounds"]
            self.assertEqual(bounds["left"],dict(minimum=2,maximum=3,minimum_rules=[],maximum_rules=["trim"]))
            self.assertEqual(bounds["right"],dict(minimum=1,maximum=1,minimum_rules=[],maximum_rules=[]))
