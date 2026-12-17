"""Обычный текст."""

from pathlib import Path

from anonymizer.redactor import Redact

ENCODING = "utf-8-sig"


class PlainTextReader:
    suffixes: tuple[str, ...] = (".txt", ".md")

    def read(self, path: Path, redact: Redact) -> str:
        return redact(path.read_text(encoding=ENCODING))
