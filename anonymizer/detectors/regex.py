"""Детектор на регулярных выражениях."""

import re
from collections.abc import Iterable, Iterator

from anonymizer.detectors.normalize import normalize
from anonymizer.detectors.patterns import PATTERNS
from anonymizer.labels import LOCATION
from anonymizer.spans import Span

_YEAR = re.compile(
    r"(?i)(?:\b\d{4}|\b\d{1,2}\.\d{1,2}\.\d{2}|\b(?:в|от|до|с|за)[ \t]+\d{2})[ \t]*$"
)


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
                    # Контекстное «г.» после года, а не город. Проверяем префикс,
                    # в том числе несколько пробелов/табуляцию перед сокращением.
                    if (
                        label == LOCATION
                        and match.group().startswith("г.")
                        and _YEAR.search(variant[: match.start()])
                    ):
                        continue
                    yield Span(match.start(), match.end(), label)
