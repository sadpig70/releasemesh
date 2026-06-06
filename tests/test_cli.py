"""Tests for the ReleaseMesh CLI."""

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from releasemesh.cli import main, sample_release


class TestCli(unittest.TestCase):
    def test_sample_then_vet_then_report(self):
        with tempfile.TemporaryDirectory() as tmp:
            spec = Path(tmp) / "release.json"
            report = Path(tmp) / "report.md"

            self.assertEqual(main(["sample", "--output", str(spec)]), 0)
            self.assertTrue(spec.exists())

            # Sample is a large-fleet safety release without canary -> staged -> exit 0.
            self.assertEqual(main(["vet", "--input", str(spec)]), 0)

            self.assertEqual(main(["report", "--input", str(spec), "--output", str(report)]), 0)
            text = report.read_text(encoding="utf-8")
            self.assertIn("Verdict:", text)
            self.assertIn("Ledger Entry", text)
            self.assertIn("does not push software", text)

    def test_vet_unsigned_exits_one(self):
        with tempfile.TemporaryDirectory() as tmp:
            spec = Path(tmp) / "bad.json"
            data = sample_release()
            data["signed"] = False
            spec.write_text(json.dumps(data), encoding="utf-8")
            self.assertEqual(main(["vet", "--input", str(spec)]), 1)

    def test_missing_file_exits_two(self):
        self.assertEqual(main(["vet", "--input", "does-not-exist.json"]), 2)


if __name__ == "__main__":
    unittest.main()
