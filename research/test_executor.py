"""Regression tests for the local snippet executor."""

from __future__ import annotations

import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "harness"))

import executor


class ExecutorTimeoutTests(unittest.TestCase):
    def test_re_compile_is_allowed_but_builtin_compile_is_not(self):
        self.assertIsNone(executor._check_code("import re\npattern = re.compile('x')"))
        self.assertEqual(
            executor._check_code("compile('print(1)', '<x>', 'exec')"),
            "disallowed name: compile",
        )
        self.assertEqual(
            executor._check_code("import json\njson.compile('x')"),
            "disallowed name: compile",
        )

    def test_timeout_output_bytes_are_decoded(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            init = root / "init.xlsx"
            out = root / "out.xlsx"
            init.write_bytes(b"placeholder")
            with mock.patch.object(
                executor.subprocess,
                "run",
                side_effect=subprocess.TimeoutExpired(
                    cmd=["python", "snippet.py"],
                    timeout=executor.TIMEOUT_S,
                    output=b'before\nSUMMARY_JSON={"status": "ok"}\n',
                    stderr=b"timeout stderr",
                ),
            ):
                result = executor.run_snippet(
                    "import json\nprint('hello')",
                    str(init),
                    str(out),
                )
        self.assertFalse(result["ok"])
        self.assertEqual(result["error"], f"timeout after {executor.TIMEOUT_S}s")
        self.assertIsInstance(result["stdout"], str)
        self.assertIn("SUMMARY_JSON=", result["stdout"])
        self.assertEqual(result["stderr"], "timeout stderr")
        self.assertEqual(result["summary"], {"status": "ok"})
        self.assertIsInstance(result["duration_ms"], int)
        self.assertGreaterEqual(result["duration_ms"], 0)


if __name__ == "__main__":
    unittest.main()
