"""DOCX: абзацы и таблицы основного текста, без метаданных."""

from pathlib import Path

from anonymizer.redactor import Redact


class DocxReader:
    suffixes: tuple[str, ...] = (".docx",)

    def read(self, path: Path, redact: Redact) -> str:
        from docx import Document  # noqa: PLC0415  (зависимость нужна только для DOCX)

        document = Document(str(path))
        blocks = [paragraph.text for paragraph in document.paragraphs]
        for table in document.tables:
            blocks.extend(" | ".join(cell.text for cell in row.cells) for row in table.rows)
        return redact("\n".join(blocks))
