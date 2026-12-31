"""CLI contract under a different cwd, Unicode paths and alternate encodings."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

import keyfriction as app


class Portable(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.dir = Path(tmp.name) / "İzmir ölçüm 1"
        self.dir.mkdir()
        self.report = self.dir / "özet veri.json"
        self.inputs()

    def invoke(self, *args, code=0):
        result = subprocess.run(
            [sys.executable, "-I", str(Path(app.__file__).resolve()), *map(str, args)],
            cwd=self.dir, capture_output=True, timeout=30)
        self.assertEqual(result.returncode, code, result.stderr)
        self.assertNotIn(b"Traceback", result.stderr)
        if code == 2:
            self.assertTrue(result.stderr)
            self.assertEqual(result.stdout, b"")
        else:
            self.assertEqual(result.stderr, b"")
        return result.stdout

    def test_version(self):
        output = self.invoke("--version").decode("ascii").strip()
        self.assertEqual(output, f"keyfriction {app.__version__}")
        config = Path(__file__).with_name("pyproject.toml").read_text(encoding="utf8")
        self.assertIn(f'version = "{app.__version__}"', config)

    def test_file_equals_stdout_on_finding(self):
        self.assertEqual(self.invoke(*self.args, "--report", self.report, code=1), b"")
        data = self.report.read_bytes()
        self.assertTrue(data.endswith(b"\n"))
        self.assertNotIn(b"\r", data)
        self.assertEqual(json.loads(data), json.loads(self.invoke(*self.args, "--report", "-", code=1)))

    def test_no_overwrite(self):
        self.report.write_bytes(b"saved")
        self.invoke(*self.args, "--report", self.report, code=2)
        self.assertEqual(self.report.read_bytes(), b"saved")

    def test_reject_partial_options(self):
        self.invoke(*self.args, "--rep", self.report, code=2)
        self.assertFalse(self.report.exists())

    def test_missing_directory(self):
        self.invoke(*self.args, "--report", "missing/result.json", code=2)

    def inputs(self):
        (self.dir / "sol kayıt.tsv").write_bytes("kod\tveri\r\n001\tç\r\n".encode("utf-8-sig"))
        (self.dir / "sağ.tsv").write_bytes(b"id\tinfo\r\n1\ta\r\n1\tb\r\n")
        self.args = ["sol kayıt.tsv", "sağ.tsv", "--left-key", "kod", "--right-key", "id",
                     "--rules", "zeros", "--check-fanout", "--tabs"]

    def test_separators_conflict(self):
        for separator in (";", ","):
            self.invoke(*self.args, "--delimiter", separator, code=2)

    def test_no_partial_disclosure(self):
        self.invoke(*self.args, "--show", code=2)
        out = self.invoke(*self.args, code=1)
        self.assertNotIn(b"001", out)
        self.assertIn(b"001", self.invoke(*self.args, "--show-keys", code=1))

    def test_disk_tsv(self):
        result = json.loads(self.invoke(*self.args, "--disk", code=1))
        self.assertEqual(result[-1]["new_fanout_left"], 1)
        self.assertEqual(result, json.loads(self.invoke(*self.args, code=1)))
