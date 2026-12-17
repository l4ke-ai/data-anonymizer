"""Детектор на регулярных выражениях."""

import re
from collections.abc import Iterable, Iterator

from anonymizer.detectors.normalize import normalize
from anonymizer.detectors.patterns import PATTERNS
from anonymizer.spans import Span


class RegexDetector:
    """Ищет идентификаторы по таблице правил."""

    def __init__(self, patterns: Iterable[tuple[str, str]] = PATTERNS) -> None:
        self._rules = [(label, re.compile(pattern)) for label, pattern in patterns]

    def detect(self, text: str) -> Iterator[Span]:
        # Ищем и в исходном, и в нормализованном тексте: замена тире не должна
        # отменять совпадения, которые были бы найдены без неё.
        variants = dict.fromkeys((text, normalize(text)))
        for label, rule in self._rules:
            for variant in variants:
                for match in rule.finditer(variant):
                    yield Span(match.start(), match.end(), label)
