"""Общие тестовые подмены. Только синтетические данные."""

from collections.abc import Iterator

from anonymizer.detectors import Ipv6Detector, RegexDetector
from anonymizer.redactor import Redactor
from anonymizer.spans import Span

NAMES = {"Иван Иванович Иванов": "PER", "Анна Петрова": "PER", "Москва": "LOC"}


class FakeNerDetector:
    """Детерминированная замена NER для проверки смещений и форматов без модели."""

    def detect(self, text: str) -> Iterator[Span]:
        for name, label in NAMES.items():
            start = text.find(name)
            if start >= 0:
                yield Span(start, start + len(name), label)


def offline_redactor() -> Redactor:
    return Redactor([FakeNerDetector(), RegexDetector(), Ipv6Detector()])
