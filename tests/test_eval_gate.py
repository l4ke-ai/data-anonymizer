import json
import tempfile
import unittest
from pathlib import Path
from typing import Any

from eval.gate import compare, write_baseline
from eval.report import Row
from eval.run import main

SUMMARY: list[Row] = [
    {
        "candidate": "pipeline",
        "dataset": "hard",
        "leak_rate": 0.10,
        "over_masking": 0.10,
        "recall_any": 0.90,
        "recall_full": 0.80,
        "precision_any": 0.90,
    }
]
BY_GOLD: list[Row] = [
    {"candidate": "pipeline", "dataset": "hard", "gold_label": "PHONE", "leak_rate": 0.1}
]


def baseline() -> dict[str, Any]:
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "baseline.json"
        write_baseline(path, SUMMARY, BY_GOLD)
        data: dict[str, Any] = json.loads(path.read_text(encoding="utf-8"))
        return data


class CompareTests(unittest.TestCase):
    def test_same_metrics_pass(self):
        self.assertEqual(compare(baseline(), SUMMARY, BY_GOLD), [])

    def test_leak_growth_fails(self):
        worse = [{**SUMMARY[0], "leak_rate": 0.2}]
        problems = compare(baseline(), worse, BY_GOLD)
        self.assertEqual(len(problems), 1)
        self.assertIn("pipeline/hard/leak_rate", problems[0])

    def test_recall_drop_fails(self):
        worse = [{**SUMMARY[0], "recall_any": 0.5}]
        self.assertIn("recall_any", compare(baseline(), worse, BY_GOLD)[0])

    def test_full_recall_drop_fails(self):
        worse = [{**SUMMARY[0], "recall_full": 0.5}]
        self.assertIn("recall_full", compare(baseline(), worse, BY_GOLD)[0])

    def test_improvement_and_small_noise_pass(self):
        better = [{**SUMMARY[0], "leak_rate": 0.0, "recall_any": 0.903}]
        self.assertEqual(compare(baseline(), better, BY_GOLD), [])

    def test_category_leak_growth_fails(self):
        worse = [{**BY_GOLD[0], "leak_rate": 0.5}]
        self.assertIn("PHONE", compare(baseline(), SUMMARY, worse)[0])

    def test_missing_pair_fails(self):
        self.assertTrue(compare(baseline(), [], []))


class BaselineTests(unittest.TestCase):
    def test_repository_baseline_holds(self):
        """Быстрый гейт CI: синтетика и hard cases против eval/baseline.json."""
        baseline_path = Path(__file__).parent.parent / "eval" / "baseline.json"
        with tempfile.TemporaryDirectory() as tmp:
            code = main(
                [
                    "--datasets", "synthetic", "hard",
                    "--candidates", "pipeline", "regex",
                    "--synthetic-count", "200",
                    "--out", tmp,
                    "--check", str(baseline_path),
                ]
            )  # fmt: skip
        self.assertEqual(code, 0)
