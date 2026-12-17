"""Контракт читателя формата."""

from pathlib import Path
from typing import Protocol

from anonymizer.redactor import Redact


class Reader(Protocol):
    """Читает файл одного формата и возвращает обезличенный текст."""

    @property
    def suffixes(self) -> tuple[str, ...]:
        """Расширения в нижнем регистре, вместе с точкой."""
        ...

    def read(self, path: Path, redact: Redact) -> str:
        """Всё извлечённое содержимое должно пройти через redact."""
        ...
