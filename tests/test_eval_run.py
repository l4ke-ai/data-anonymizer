import csv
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
