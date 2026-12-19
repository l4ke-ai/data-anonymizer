import unittest

from anonymizer.spans import Span
from eval.dialogues import DIALOGUES, export_case, infer_spans, reference, run_mode, score_output
from tests.fakes import offline_redactor


class DialogueEvaluationTests(unittest.TestCase):
    def test_infer_spans_tracks_full_mask_and_rejects_lost_content(self):
        self.assertEqual(infer_spans("Привет Пётр!", "Привет [PER]!"), [Span(7, 11, "PER")])
        self.assertIsNone(infer_spans("Привет Пётр!", "Пётр!"))

    def test_score_counts_actual_leaks_and_metadata(self):
        doc = reference(0, DIALOGUES[0])
        row = score_output("test", [doc], [doc.text + "\nMOCK_CHAT_Q9"])
        self.assertEqual(row["structure_errors"], 1)
        self.assertEqual(row["metadata_leaks"], 1)
        self.assertEqual(row["leak_rate"], 1.0)

    def test_fixture_contains_rich_and_forwarded_metadata(self):
        exported = export_case(1, DIALOGUES[1])
        self.assertIn("MOCK_CHAT", str(exported))
        self.assertIn("forwarded_from", str(exported))
        self.assertIn("bold", str(exported))

    def test_real_cli_with_offline_detectors(self):
        row = run_mode("pipeline", offline_redactor)
        self.assertEqual(row["docs"], len(DIALOGUES))
        self.assertEqual(row["structure_errors"], 0)
        self.assertEqual(row["metadata_leaks"], 0)
        self.assertGreater(int(row["gold"]), 0)
