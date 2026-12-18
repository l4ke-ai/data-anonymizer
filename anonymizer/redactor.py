"""Обезличивание строки набором детекторов."""

from collections.abc import Callable, Sequence

from anonymizer.detectors import (
    Detector,
    Ipv6Detector,
    NatashaDetector,
    RegexDetector,
    RubertDetector,
)
from anonymizer.spans import apply_spans, merge_spans

Redact = Callable[[str], str]


class Redactor:
    """Объединяет находки всех детекторов и заменяет их метками."""

    def __init__(self, detectors: Sequence[Detector]) -> None:
        self._detectors = tuple(detectors)

    def clean(self, text: str) -> str:
        if not text.strip():
            return text
        spans = [span for detector in self._detectors for span in detector.detect(text)]
        return apply_spans(text, merge_spans(spans))


def build_redactor(rubert: bool = False) -> Redactor:
    """Рабочая конфигурация: NER и регулярные выражения; rubert — дополнительно модель rubert."""
    detectors: list[Detector] = [NatashaDetector(), RegexDetector(), Ipv6Detector()]
    if rubert:
        detectors.append(RubertDetector())
    return Redactor(detectors)
