import csv
import json
import tempfile
import unittest
from pathlib import Path

from eval.run import OPUS, main


class RunTests(unittest.TestCase):
    def test_reports_from_hard_cases(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp)
            code = main(["--datasets", "hard", "--candidates", "regex", OPUS, "--out", tmp])
            self.assertEqual(code, 0)
            with (out / "summary.csv").open(encoding="utf-8") as stream:
                rows = {row["candidate"]: row for row in csv.DictReader(stream)}
            report = (out / "report.md").read_text(encoding="utf-8")
        self.assertEqual(set(rows), {"regex", OPUS})
        self.assertEqual(rows[OPUS]["docs"], "20")
        self.assertEqual(rows[OPUS]["docs_per_sec"], "n/a")
        self.assertIn("### regex / hard", report)
        self.assertIn("footer", report)

    def test_unavailable_dataset_and_requested_ref_are_reported(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "output"
            self.assertEqual(
                main(
                    [
                        "--datasets",
                        "clean_context",
                        "pii_benchmark",
                        "--pii-benchmark",
                        str(out / "absent.csv"),
                        "--candidates",
                        "regex",
                        "--source-ref",
                        "test-revision",
                        "--out",
                        str(out),
                    ]
                ),
                0,
            )
            manifest = json.loads((out / "manifest.json").read_text())
            self.assertEqual(manifest["source_ref"], "test-revision")
            self.assertEqual(manifest["missing_datasets"], ["pii_benchmark"])
            self.assertEqual(manifest["pending_datasets"], [])
            self.assertEqual(manifest["loaded_datasets"]["clean_context"]["docs"], 24)
            self.assertIn("test-revision", (out / "report.md").read_text())
