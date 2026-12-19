import json
import tempfile
import unittest
from pathlib import Path

from anonymizer.spans import Span
from eval.candidates import (
    _from_detectors,
    cache_key,
    cached_builder,
    cached_llm_candidate,
    check_allowed,
    parse_answer,
    pipeline_candidates,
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


class BaseDetectorsTests(unittest.TestCase):
    def test_pipeline_candidate_uses_the_production_base_set(self):
        from unittest import mock  # noqa: PLC0415

        base = (FakeNerDetector(), FakeNerDetector(), FakeNerDetector())
        with mock.patch("eval.candidates.base_detectors", return_value=base):
            pipeline = pipeline_candidates()[0]
        self.assertEqual(pipeline.name, "pipeline")
        self.assertEqual(len(pipeline.detect("Едем в Москва")), 3)


class CachedBuilderTests(unittest.TestCase):
    def test_reuses_detections_without_changing_spans_or_inference_time(self):
        from unittest.mock import Mock  # noqa: PLC0415

        detector = Mock()
        detector.detect.return_value = [Span(0, 6, "LOC")]
        build = cached_builder()
        a = build("single", [detector])
        b = build("ensemble", [detector])
        assert a.timed_detect is not None and b.timed_detect is not None
        self.assertEqual(a.timed_detect("Москва"), b.timed_detect("Москва"))
        detector.detect.assert_called_once_with("Москва")
