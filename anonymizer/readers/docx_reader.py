"""DOCX: абзацы, таблицы, колонтитулы, сноски и концевые сноски, без метаданных."""

from pathlib import Path
from typing import Any

from anonymizer.redactor import Redact

_W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
_NOTES = ("/word/footnotes.xml", "/word/endnotes.xml")


class DocxReader:
    suffixes: tuple[str, ...] = (".docx",)

    def read(self, path: Path, redact: Redact) -> str:
        from docx import Document  # noqa: PLC0415  (зависимость нужна только для DOCX)

        document = Document(str(path))
        blocks = [paragraph.text for paragraph in document.paragraphs]
        for table in document.tables:
            blocks.extend(" | ".join(cell.text for cell in row.cells) for row in table.rows)
        for section in document.sections:
            for part in (
                section.header,
                section.footer,
                section.first_page_header,
                section.first_page_footer,
                section.even_page_header,
                section.even_page_footer,
            ):
                # Связанный уже прочитан в прошлом разделе; чтение текста создало бы пустую часть.
                if part.is_linked_to_previous:
                    continue
                blocks.extend(p.text for p in part.paragraphs if p.text)
                rows = (row for table in part.tables for row in table.rows)
                blocks.extend(" | ".join(cell.text for cell in row.cells) for row in rows)
        blocks.extend(_note_paragraphs(document))
        return redact("\n".join(blocks))


def _note_paragraphs(document: Any) -> list[str]:
    # python-docx не читает сноски: берём текст абзацев из XML его же парсером (без сущностей).
    from docx.oxml.parser import parse_xml  # noqa: PLC0415

    parts = document.part.package.iter_parts()
    roots = [parse_xml(part.blob) for part in parts if part.partname in _NOTES]
    paragraphs = (p for root in roots for p in root.iter(f"{_W}p"))
    texts = ("".join(t.text or "" for t in p.iter(f"{_W}t")) for p in paragraphs)
    return [text for text in texts if text.strip()]
