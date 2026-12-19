"""Обезличивание строки набором детекторов."""

from collections.abc import Callable, Sequence

from anonymizer.audit import audit_text, strip_labels
from anonymizer.detectors import Detector
from anonymizer.spans import apply_spans, merge_spans

Redact = Callable[[str], str]
AuditRules = Callable[[str], list[str]]


class Redactor:
    """Объединяет находки всех детекторов и заменяет их метками."""

    def __init__(
        self,
        detectors: Sequence[Detector],
        reviewers: Sequence[Detector] = (),
        audit_rules: AuditRules = audit_text,
    ) -> None:
        self._detectors = tuple(detectors)
        # Вторая проверка результата: детекторы, которые не должны ничего найти в выходе.
        self._reviewers = tuple(reviewers)
        self._audit_rules = audit_rules

    def clean(self, text: str) -> str:
        if not text.strip():
            return text
        spans = [span for detector in self._detectors for span in detector.detect(text)]
        return apply_spans(text, merge_spans(spans))

    def audit(self, text: str) -> list[str]:
        """Признаки остаточных ПДн в уже обезличенном тексте; пусто — подозрений нет."""
        reasons = list(self._audit_rules(text))  # свой список: правила могут вернуть общий
        clean = strip_labels(text)
        if any(span for reviewer in self._reviewers for span in reviewer.detect(clean)):
            reasons.append("ner")
        return reasons
