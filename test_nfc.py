import contextlib
import io
import json
from pathlib import Path
import tempfile
import unittest
import keyfriction as k


class Canonical(unittest.TestCase):
    def test_nfc_vs_nfkc(self):
        left = k.Counter([("e\u0301",), ("２",), ("①",)])
        right = k.Counter([("é",), ("2",), ("1",)])
        self.assertEqual(k.report(left,right,["nfc"])["pairs"], 1)
        self.assertEqual(k.report(left,right,["nfkc"])["pairs"], 3)

    def test_disk_matches_memory_and_ci(self):
        with tempfile.TemporaryDirectory() as tmp:
            a,b = Path(tmp)/"a.csv",Path(tmp)/"b.csv"
            a.write_text("id\ne\u0301\n２\n", encoding="utf8")
            b.write_text("id\né\n2\n", encoding="utf8")
            args = [str(a),str(b),"--left-key","id","--rules","nfc","--check-new-pairs"]
            results=[]
            for mode in ([], ["--disk"]):
                out=io.StringIO()
                with contextlib.redirect_stdout(out):
                    self.assertEqual(k.main(args+mode),1)
                results.append(json.loads(out.getvalue()))
            self.assertEqual(*results)
            self.assertEqual(results[0][-1]["ambiguous_new_pairs"],0)
            self.assertEqual(results[0][-1]["new_pairs"],1)

    def test_exact_only_passes(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/"a.csv"
            p.write_text("id\nx\n",encoding="utf8")
            with contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(k.main([str(p),str(p),"--left-key","id","--rules","nfc","--check-new-pairs"]),0)
