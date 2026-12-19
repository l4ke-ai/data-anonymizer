"""Обезличивание строки набором детекторов."""

from collections.abc import Callable, Iterator, Sequence

from anonymizer.audit import audit_text, strip_labels
from anonymizer.detectors import (
    Detector,
    Ipv6Detector,
    NatashaDetector,
    RegexDetector,
    RubertDetector,
)
from anonymizer.spans import Span, apply_spans, merge_spans

Redact = Callable[[str], str]


class Redactor:
    """Объединяет находки всех детекторов и заменяет их метками."""

    def __init__(self, detectors: Sequence[Detector], reviewers: Sequence[Detector] = ()) -> None:
        self._detectors = tuple(detectors)
        # Вторая проверка результата: детекторы, которые не должны ничего найти в выходе.
        self._reviewers = tuple(reviewers)

    def clean(self, text: str) -> str:
        if not text.strip():
            return text
        spans = [span for detector in self._detectors for span in detector.detect(text)]
        return apply_spans(text, merge_spans(spans))

    def audit(self, text: str) -> list[str]:
        """Признаки остаточных ПДн в уже обезличенном тексте; пусто — подозрений нет."""
        reasons = audit_text(text)
        clean = strip_labels(text)
        if any(span for reviewer in self._reviewers for span in reviewer.detect(clean)):
            reasons.append("ner")
        return reasons


class _PersonPlaceOnly:
    """Для аудита важны только люди и места: организации Natasha путает с заголовками."""

    def __init__(self, inner: Detector) -> None:
        self._inner = inner

    def detect(self, text: str) -> Iterator[Span]:
        return (span for span in self._inner.detect(text) if span.label in {"PER", "LOC"})


def build_redactor(rubert: bool = False) -> Redactor:
    """Рабочая конфигурация: NER и регулярные выражения; rubert — дополнительно модель rubert."""
    natasha = NatashaDetector()
    detectors: list[Detector] = [natasha, RegexDetector(), Ipv6Detector()]
    if rubert:
        detectors.append(RubertDetector())
    return Redactor(detectors, reviewers=[_PersonPlaceOnly(natasha)])
