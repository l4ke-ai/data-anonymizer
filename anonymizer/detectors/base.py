"""Контракт детектора."""

from collections.abc import Iterable
from typing import Protocol

from anonymizer.spans import Span


class Detector(Protocol):
    """Находит в тексте фрагменты с персональными данными."""

    def detect(self, text: str) -> Iterable[Span]:
        """Возвращает интервалы в координатах переданного текста."""
        ...
