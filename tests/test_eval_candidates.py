import json
import tempfile
import unittest
from pathlib import Path

from anonymizer.spans import Span
from eval.candidates import (
    _from_detectors,
    cache_key,
    cached_llm_candidate,
    check_allowed,
    parse_answer,
    values_to_spans,
)
from eval.metrics import Document, evaluate
from tests.fakes import FakeNerDetector


class LlmCacheTests(unittest.TestCase):
    def test_values_become_all_occurrences(self):
        text = "Анна и снова Анна, тел. 123"
        spans = values_to_spans(text, [("FIRST_NAME", "Анна"), ("PHONE", ""), ("X", "нет")])
        self.assertEqual(spans, [Span(0, 4, "FIRST_NAME"), Span(13, 17, "FIRST_NAME")])

    def test_answer_in_markdown_fence(self):
        answer = '```json\n{"pii": [{"type": "EMAIL", "value": "a@b.invalid"}]}\n```'
        self.assertEqual(parse_answer(answer), [("EMAIL", "a@b.invalid")])

    def test_cached_candidate_covers_only_answered_texts(self):
        answered, missing = "Почта a@b.invalid", "Почта c@d.invalid"
        answer = json.dumps({"pii": [{"type": "EMAIL", "value": "a@b.invalid"}]})
        with tempfile.TemporaryDirectory() as tmp:
            cache = Path(tmp) / "m.jsonl"
            cache.write_text(json.dumps({"key": cache_key("m", answered), "answer": answer}) + "\n")
            candidate = cached_llm_candidate("m", cache)
        self.assertTrue(candidate.external)
        self.assertTrue(candidate.covers(answered))
        self.assertFalse(candidate.covers(missing))
        docs = [Document("a", answered, (Span(6, 17, "EMAIL"),)), Document("b", missing, ())]
        tally = evaluate(candidate, docs)
        self.assertEqual(tally.docs, 1)
        self.assertEqual(tally.leaked.total(), 0)

    def test_external_candidate_only_on_synthetic(self):
        external = cached_llm_candidate("m", Path("/nonexistent.jsonl"))
        check_allowed(external, "synthetic")
        check_allowed(external, "hard")
        with self.assertRaises(PermissionError):
            check_allowed(external, "pii_benchmark")
        check_allowed(_from_detectors("local", []), "pii_benchmark")


class DetectorCandidateTests(unittest.TestCase):
    def test_spans_from_all_detectors(self):
        candidate = _from_detectors("fake", [FakeNerDetector(), FakeNerDetector()])
        self.assertEqual(candidate.detect("Москва"), [Span(0, 6, "LOC")] * 2)
