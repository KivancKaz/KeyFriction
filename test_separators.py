import io
import tempfile
import json
import unittest
import sys
from contextlib import redirect_stdout
from pathlib import Path
from keyfriction import main

class Separators(unittest.TestCase):
    def test_mixed(self):
        with tempfile.TemporaryDirectory() as d:
            a,b = Path(d,"a"),Path(d,"b")
            a.write_text('key,v\n"x,y",1\na;b,2\n')
            b.write_text('key;v\nx,y;3\n"a;b";4\n')
            for mode in ([],["--disk"]):
                with redirect_stdout(io.StringIO()) as out:
                    self.assertEqual(main([str(a),str(b),"--left-key","key","--rules","trim",
                                           "--right-delimiter",";",*mode]),0)
                self.assertEqual(json.loads(out.getvalue())[0]["pairs"],2)

    def test_error_location(self):
        import keyfriction as k
        with tempfile.TemporaryDirectory() as d:
            p = Path(d,"b.csv")
            p.write_text('id\n"bad\n')
            with self.assertRaisesRegex(ValueError,"right table: CSV error at line 2"):
                k.read(p,["id"],label="right")

    def test_preambles(self):
        from keyfriction import read
        with tempfile.TemporaryDirectory() as d:
            a,b = Path(d,"a"),Path(d,"b")
            a.write_text('"report\nid\nx\n')
            b.write_text('A\nB\nid\nx\n')
            for mode in ([],["--disk"]):
                with redirect_stdout(io.StringIO()) as out:
                    self.assertEqual(main([str(a),str(b),"--left-key","id","--rules","trim",
                                           "--skip-left","1","--skip-right","2",*mode]),0)
                self.assertEqual(json.loads(out.getvalue())[0]["pairs"],1)
            b.write_text('A\nB\nid\nx,y\n')
            with self.assertRaisesRegex(ValueError,"line 4"):
                read(b,["id"],skip=2)

    def test_blank_records(self):
        from keyfriction import read
        with tempfile.TemporaryDirectory() as d:
            a = Path(d,"a")
            a.write_bytes(b'\nid\n\n""\n"a\n\nb"\n')
            self.assertEqual(read(a,["id"],skip_blank=True),{("",):1,("a\n\nb",):1})
            for mode in ([],["--disk"]):
                with redirect_stdout(io.StringIO()) as out:
                    self.assertEqual(main([str(a),str(a),"--left-key","id","--rules","trim",
                                           "--skip-blank",*mode]),0)
                row = json.loads(out.getvalue())[0]
                self.assertEqual((row["pairs"],row["skipped_left"],row["skipped_right"]),(1,1,1))

    def test_utf16_bom(self):
        from keyfriction import read
        with tempfile.TemporaryDirectory() as d:
            a,b = Path(d,"a"),Path(d,"b")
            a.write_text("id\nİzmir\n",encoding="utf-8")
            for order in ("le","be"):
                b.write_bytes("\ufeffid\r\nİzmir\r\n".encode("utf-16-"+order))
                for mode in ([],["--disk"]):
                    with redirect_stdout(io.StringIO()) as out:
                        self.assertEqual(main([str(a),str(b),"--left-key","id","--rules","trim",*mode]),0)
                    self.assertEqual(json.loads(out.getvalue())[0]["pairs"],1)
            b.write_text("id\nx",encoding="utf-32")
            with self.assertRaisesRegex(ValueError,"UTF-32"):
                read(b,["id"])

    def test_bad_bytes(self):
        from keyfriction import read
        with tempfile.TemporaryDirectory() as d:
            p = Path(d,"bad.csv")
            for prefix, tail in [(b"id\n"+b"x\n"*32766,b"\xe2\x81!"),
                                 ("id\nx".encode("utf-16"),b"\x00")]:
                p.write_bytes(prefix+tail)
                with self.assertRaisesRegex(ValueError,f"right table: Invalid .*offset {len(prefix)}[.]"):
                    read(p,["id"],label="right")

    def test_missing_bom(self):
        from keyfriction import read
        with tempfile.TemporaryDirectory() as d:
            p = Path(d,"csv")
            for encoding in ("utf-16-le","utf-16-be"):
                p.write_bytes("id\n123\n".encode(encoding))
                expected = ("left table: CSV error.*[Nn][Uu][Ll]" if sys.version_info < (3, 11)
                            else "left table: NUL.*without a BOM")
                with self.assertRaisesRegex(ValueError,expected):
                    read(p,["id"],label="left")
            p.write_bytes(b"id\nabc\x00def\n")
            if sys.version_info < (3, 11):
                with self.assertRaisesRegex(ValueError,"CSV error.*[Nn][Uu][Ll]"):
                    read(p,["id"])
            else:
                self.assertEqual(read(p,["id"]),{("abc\x00def",):1})

    def test_header_positions(self):
        from keyfriction import read
        with tempfile.TemporaryDirectory() as d:
            p = Path(d,"data.csv")
            p.write_text("a,private,b,private\n")
            with self.assertRaisesRegex(ValueError,"right table: Duplicate header at columns 2 and 4$"):
                read(p,["a"],label="right")
            p.write_text("a,b\n")
            with self.assertRaisesRegex(ValueError,"1, 3$"):
                read(p,["x","b","z"])

    def test_ambiguous_header_hint(self):
        from keyfriction import read
        with tempfile.TemporaryDirectory() as d:
            p = Path(d,"csv")
            p.write_text(" CAFÉ ,x,cafe\u0301\n",encoding="utf8")
            with self.assertRaisesRegex(ValueError,"key 1 resembles column.*1, 3$") as err:
                read(p,["café"])
            self.assertNotIn("CAF",str(err.exception))

    def test_header_collisions(self):
        from keyfriction import read, disk_compare
        with tempfile.TemporaryDirectory() as d:
            p = Path(d,"csv")
            p.write_text("id, İ ,i\u0307\nx,y,z\n",encoding="utf8")
            self.assertEqual(read(p,["id"]),{("x",):1})
            with self.assertRaisesRegex(ValueError,"columns 2 and 3"):
                read(p,["id"],strict_headers=True)
            with self.assertRaisesRegex(ValueError,"left table: Header collision"):
                disk_compare(p,p,["id"],["id"],["trim"],strict_headers=True)

    def test_no_named_header(self):
        from keyfriction import read
        with tempfile.TemporaryDirectory() as d:
            p = Path(d,"data")
            p.write_text("id,\u00a0\nx,y\n",encoding="utf8")
            self.assertEqual(read(p,["id"]),{("x",):1})
            with self.assertRaisesRegex(ValueError,"Blank header at column 2"):
                read(p,["id"],strict_headers=True)
            p.write_text("preamble\n\n")
            with self.assertRaisesRegex(ValueError,"No CSV header"):
                read(p,["id"],skip=1,skip_blank=True)

    def test_empty_table_gate(self):
        with tempfile.TemporaryDirectory() as d:
            a,b = Path(d,"a"),Path(d,"b")
            a.write_text("id\n")
            b.write_text('id\n""\n')
            for mode in ([],["--disk"]):
                with redirect_stdout(io.StringIO()) as out:
                    self.assertEqual(main([str(a),str(b),"--left-key","id","--rules","trim",
                                           "--require-data",*mode]),1)
                self.assertEqual(json.loads(out.getvalue())[0]["violations"],{"empty_left":1})

    def test_minimum_matched(self):
        with tempfile.TemporaryDirectory() as d:
            a,b = Path(d,"a"),Path(d,"b")
            a.write_text("id\na\nb\n")
            b.write_text("id\na\na\na\n")
            for mode in ([],["--disk"]):
                with redirect_stdout(io.StringIO()) as out:
                    self.assertEqual(main([str(a),str(b),"--left-key","id","--rules","trim",
                                           "--min-matched-left","2",*mode]),1)
                row = json.loads(out.getvalue())[0]
                self.assertEqual((row["pairs"],row["violations"]["matched_left_shortfall"]),(3,1))

    def test_churn(self):
        from keyfriction import compare, read, disk_compare
        with tempfile.TemporaryDirectory() as d:
            a,b = Path(d,"a"),Path(d,"b")
            a.write_text("id\n \n x\n")
            b.write_text("id\n \n \nx\n")
            memory = compare(read(a,["id"]),read(b,["id"]),["trim"])
            self.assertEqual(memory,disk_compare(a,b,["id"],["id"],["trim"]))
            row = memory[-1]
            self.assertEqual((row["lost_matched_left"],row["gained_matched_left"],row["lost_exact_pairs"]),(1,1,2))

    def test_preserve_matches(self):
        with tempfile.TemporaryDirectory() as d:
            a,b = Path(d,"a"),Path(d,"b")
            a.write_text("id\n \n x\n y\n")
            b.write_text("id\n \nx\ny\n")
            for mode in ([],["--disk"]):
                with redirect_stdout(io.StringIO()) as out:
                    self.assertEqual(main([str(a),str(b),"--left-key","id","--rules","trim",
                                           "--preserve-matches",*mode]),1)
                exact,trim = json.loads(out.getvalue())
                self.assertGreater(trim["matched_left"],exact["matched_left"])
                self.assertEqual(trim["violations"]["lost_matched_left"],1)

    def test_grid_parent(self):
        from keyfriction import scenarios
        from collections import Counter
        a = Counter({(" ",):1,("A",):1})
        b = Counter({(" ",):1,("a",):1})
        rows = {tuple(r["rules"]):r for r in scenarios(a,b,["trim","fold"])}
        self.assertEqual(rows["fold",]["last_step"]["matched_delta"],1)
        self.assertEqual(rows["trim",]["last_step"]["lost_delta"],1)
        self.assertEqual(rows["trim","fold"]["last_step"]["matched_delta"],1)

    def test_loss_context(self):
        from keyfriction import scenarios, step_risks
        from collections import Counter
        data = Counter({(" ",):2,("word",):3})
        changes = step_risks(scenarios(data,data,["fold","trim"]))
        self.assertEqual([x["rules"] for x in changes],[["fold","trim"],["trim"]])
        self.assertEqual([x["lost_delta"] for x in changes],[2,2])

    def test_retention(self):
        from keyfriction import compare, match_retention
        from collections import Counter
        a = Counter({(" ",):1,("x",):2,(" a",):2,("",):2})
        b = Counter({(" ",):3,("x",):4,("a",):1})
        exact,trim = compare(a,b,["trim"])
        self.assertEqual(match_retention(trim,exact),dict(retained_left=2,retention_rate=2/3,recovery_rate=0.5))
        empty = compare({}, {}, [])[0]
        self.assertIsNone(match_retention(empty,empty)["retention_rate"])

    def test_retention_gate(self):
        with tempfile.TemporaryDirectory() as d:
            a = Path(d,"a")
            a.write_text("id\na\nb\n \n")
            for pct, code in [(66,0),(67,1)]:
                for mode in ([],["--disk"]):
                    with redirect_stdout(io.StringIO()):
                        self.assertEqual(main([str(a),str(a),"--left-key","id","--rules","trim",
                                               "--min-retention-pct",str(pct),*mode]),code)

    def test_preview_opt_in(self):
        with tempfile.TemporaryDirectory() as d:
            a,b = Path(d,"a"),Path(d,"b")
            a.write_text("id\n A \n")
            b.write_text("id\na\n")
            for flag in ([],["--show-keys"]):
                with redirect_stdout(io.StringIO()) as out:
                    main([str(a),str(b),"--left-key","id","--rules","trim","fold",*flag])
                sample = json.loads(out.getvalue())[-1]["examples"][0]
                if flag:
                    self.assertEqual(sample["first_left_steps"],[{"rule":"trim","key":["A"]},{"rule":"fold","key":["a"]}])
                else:
                    self.assertNotIn("first_left_steps",sample)

    def test_pair_convergence(self):
        from keyfriction import explain_pair
        e = {"left":[("A"," X")],"right":[(" a "," X")]}
        explain_pair(e,["trim","fold"],{1})
        self.assertEqual(e["first_equal_step"],2)
        self.assertEqual(e["first_right_steps"],[{"rule":"trim","key":("a"," X")}])
        e["right"] = e["left"]
        explain_pair(e,["trim"],set())
        self.assertEqual(e["first_equal_step"],0)

    def test_new_match_witness(self):
        with tempfile.TemporaryDirectory() as d:
            a = Path(d,"a")
            a.write_text("id\nA\na\n")
            for mode in ([],["--disk"]):
                with redirect_stdout(io.StringIO()) as out:
                    main([str(a),str(a),"--left-key","id","--rules","fold","--show-keys",*mode])
                sample = json.loads(out.getvalue())[-1]["examples"][0]
                self.assertEqual(sample["first_equal_step"],0)
                self.assertEqual(sample["new_match"],dict(left=["A"],right=["a"],step=1))

    def test_column_changes(self):
        from keyfriction import column_changes
        self.assertEqual(column_changes(("A"," x","p","01"),("a","x","p","1"),
                                        ["trim","fold","zeros"],{3}),
                         [dict(position=1,rule="fold",step=2),dict(position=2,rule="trim",step=1)])

    def test_rule_effects(self):
        from keyfriction import scenarios,rule_effects
        from collections import Counter
        rows = scenarios(Counter({(" A",):1}),Counter({("a",):1}),["trim","fold"])
        effects = rule_effects(rows)
        for name in ("trim","fold"):
            effect = effects[name]
            self.assertEqual((effect["contexts"],effect["improved"],effect["min_delta"],effect["max_delta"]),(2,1,0,1))

    def test_interaction_contrasts(self):
        from keyfriction import scenarios,pair_effects
        from collections import Counter
        a = Counter({(" A",):2})
        b = Counter({("a",):3})
        effect = pair_effects(scenarios(a,b,["trim","fold"]))[0]["interaction"]
        self.assertEqual((effect["matched_left"],effect["pairs"]),(2,6))
        self.assertEqual(pair_effects(scenarios(a,a,["trim","fold"])),[])

    def test_reverse_order(self):
        with tempfile.TemporaryDirectory() as d:
            a,b = Path(d,"a"),Path(d,"b")
            a.write_text("id\n 001\n")
            b.write_text("id\n1\n")
            for mode in ([],["--disk"],["--all","--disk"]):
                with redirect_stdout(io.StringIO()) as out:
                    main([str(a),str(b),"--left-key","id","--rules","trim","zeros",
                          "--order-check","--summary",*mode])
                reverse = json.loads(out.getvalue())["reverse_order"]
                self.assertEqual(reverse["rules"],["zeros","trim"])
                self.assertEqual(reverse["differences"]["pairs"],-1)

    def test_compatibility_case_swap(self):
        from keyfriction import compare
        result = compare({("ℌ",):1,("h",):1},{("h",):1},["trim","nfkc","fold"],order_check=True)[-1]
        self.assertEqual(result["pairs"],2)
        swaps = result["reverse_order"]["impactful_swaps"]
        self.assertEqual([r["index"] for r in swaps],[1])
        self.assertEqual(swaps[0]["differences"]["pairs"],-1)

    def test_swap_duplicate_without_match(self):
        from keyfriction import compare
        row = compare({("ℌ",):1,("h",):1},{("x",):1},["nfkc","fold"],order_check=True)[-1]
        change, = row["reverse_order"]["impactful_swaps"]
        self.assertEqual((change["before"],change["after"]),("many-to-one","one-to-one"))
        self.assertEqual(change["differences"]["pairs"],0)

    def test_cardinality_relative_to_exact(self):
        with tempfile.TemporaryDirectory() as d:
            a,b = Path(d,"a"),Path(d,"b")
            a.write_text("id\nA\na\n")
            b.write_text("id\n  \n  \na\n")
            for mode in ([],["--disk"]):
                with redirect_stdout(io.StringIO()) as out:
                    main([str(a),str(b),"--left-key","id","--rules","trim","fold",
                          "--cardinality","--summary",*mode])
                self.assertEqual(json.loads(out.getvalue())["uniqueness_changes"],
                                 {"left":"lost","right":"restored"})

    def test_preserve_unique_only_fails_new_duplicates(self):
        with tempfile.TemporaryDirectory() as d:
            a,b = Path(d,"a"),Path(d,"b")
            a.write_text("id\nA\na\n")
            b.write_text("id\na\na\n")
            for side in ("left","right","both"):
                with redirect_stdout(io.StringIO()) as out:
                    code = main([str(a),str(b),"--left-key","id","--rules","fold",
                         "--preserve-unique",side,"--disk","--summary"])
                self.assertEqual(code,int(side!="right"))
                self.assertEqual(json.loads(out.getvalue())["violations"],
                                 [] if side=="right" else ["left_uniqueness_lost"])

    def test_uniqueness_contexts(self):
        from keyfriction import scenarios, uniqueness_steps
        rows = scenarios({("a ",):1,("A",):1},{("x",):1},["trim","fold"])
        self.assertEqual(uniqueness_steps(rows),[dict(rules=["trim","fold"],side="left",
            change="lost",before=0,after=1)])
