"""Читатели форматов и их реестр."""

from collections.abc import Iterable, Mapping

from anonymizer.readers.base import Reader
from anonymizer.readers.csv_reader import CsvReader
from anonymizer.readers.docx_reader import DocxReader
from anonymizer.readers.json_reader import JsonLinesReader, JsonReader
from anonymizer.readers.plain import PlainTextReader

__all__ = ["Reader", "build_registry", "default_registry"]


def build_registry(readers: Iterable[Reader]) -> dict[str, Reader]:
    return {suffix: reader for reader in readers for suffix in reader.suffixes}


def default_registry() -> Mapping[str, Reader]:
    """Новый формат: написать Reader и добавить его в этот список."""
    return build_registry(
        [PlainTextReader(), CsvReader(), JsonReader(), JsonLinesReader(), DocxReader()]
    )
