"""CLI regression tests, including refusal to spend on invalid destinations."""
from contextlib import redirect_stderr
import csv
import io
import json
from pathlib import Path
import subprocess
import sys
import tempfile
from unittest import TestCase
from unittest.mock import patch

import cli

ROOT = Path(__file__).resolve().parents[1]


class CommandLine(TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.path = self.root / "订单.txt"
        self.path.write_text("品名：卡片；数量：18 张；交期：明日", encoding="utf-8-sig")

    def run_cli(self, *args):
        return subprocess.run([sys.executable, "-B", "-X", "utf8", str(ROOT / "cli.py"), str(self.path), *args],
                              capture_output=True, cwd=self.root, timeout=15, check=False)

    def test_stdout_csv_and_separate_diagnostics(self):
        r = self.run_cli()
        self.assertEqual(r.returncode, 0)
        self.assertIn(b"offline | 1 row | 1 to check", r.stderr)
        cell = next(csv.DictReader(io.StringIO(r.stdout.decode("utf-8"))))
        self.assertEqual((cell["品名"], cell["数量"], cell["预算"]), ("卡片", "18 张", ""))

    def test_new_csv_file_has_utf8_bom_and_is_not_overwritten(self):
        output = self.root / "out.csv"
        r = self.run_cli("-o", str(output))
        self.assertEqual((r.returncode, r.stdout), (0, b""))
        self.assertTrue(output.read_bytes().startswith(b"\xef\xbb\xbf"))
        output.write_bytes(b"saved")
        self.assertNotEqual(self.run_cli("-o", str(output)).returncode, 0)
        self.assertEqual(output.read_bytes(), b"saved")

    def test_json_custom_fields(self):
        dest = self.root / "out.json"
        result = self.run_cli("-o", str(dest), "--fields", "交期|预算")
        self.assertEqual(result.returncode, 0)
        data = json.loads(dest.read_text("utf-8"))
        self.assertEqual(data["rows"][0], {"row": 1, "交期": "明日", "预算": "",
                                           "missing": "预算", "review": ""})
        self.assertEqual(data["source_offsets"][0]["交期"][1], len(self.path.read_text("utf-8-sig")))

    def test_preflight_checks_before_network(self):
        with patch("http.client.HTTPSConnection", side_effect=AssertionError("network")) as connection, \
             redirect_stderr(io.StringIO()):
            saved = self.root / "saved.csv"
            saved.write_bytes(b"keep")
            for target in (saved, self.root/"unknown.pdf", self.root/"missing"/"new.csv"):
                with self.assertRaises(SystemExit):
                    cli.main([str(self.path), "--live", "-o", str(target)])
            connection.assert_not_called()

    def test_rejects_invalid_and_missing_files_without_tracebacks(self):
        self.path.write_bytes(b"\x80")
        result = self.run_cli()
        self.assertEqual(result.returncode, 2)
        self.assertIn(b"UTF-8", result.stderr)
        self.assertNotIn(b"Traceback", result.stderr)
        self.path.unlink()
        result = self.run_cli()
        self.assertEqual(result.returncode, 2)
        self.assertNotIn(b"Traceback", result.stderr)
