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
