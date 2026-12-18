"""Адаптер над NER из библиотеки Natasha."""

import re
from collections.abc import Iterator

from anonymizer.spans import Span

_WORD = re.compile(r"[^\W\d_]{2,}")


def title_odd_case(text: str) -> str:
    """«ИВАНОВ», «КАлАШНИКоВ» → «Иванов»: NER опирается на заглавную букву. Длина не меняется."""

    def fix(match: re.Match[str]) -> str:
        word = match.group()
        fixed = word.title()
        # «ß» → «Ss»: смена длины сдвинула бы спаны, такие слова не трогаем.
        return word if word in (word.lower(), fixed) or len(fixed) != len(word) else fixed

    return _WORD.sub(fix, text)


class NatashaDetector:
    """Распознаёт имена, организации и места моделью Natasha."""

    def __init__(self) -> None:
        # Импорт отложен: модель тяжёлая и не нужна тестам с подменой детектора.
        from natasha import Doc, NewsEmbedding, NewsNERTagger, Segmenter  # noqa: PLC0415

        self._doc = Doc
        self._segmenter = Segmenter()
        self._tagger = NewsNERTagger(NewsEmbedding())

    def detect(self, text: str) -> Iterator[Span]:
        # Абзацы обрабатываются независимо, смещения считаются от начала текста.
        offset = 0
        for line in text.splitlines(keepends=True):
            if line.strip():
                # Второй проход по копии с исправленным регистром, если она отличается.
                for variant in dict.fromkeys((line, title_odd_case(line))):
                    yield from self._tag(variant, offset)
            offset += len(line)

    def _tag(self, line: str, offset: int) -> Iterator[Span]:
        doc = self._doc(line)
        doc.segment(self._segmenter)
        doc.tag_ner(self._tagger)
        for found in doc.spans:
            yield Span(offset + found.start, offset + found.stop, found.type)
