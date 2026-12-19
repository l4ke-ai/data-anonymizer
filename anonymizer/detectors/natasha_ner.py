"""Адаптер над NER из библиотеки Natasha."""

import re
from collections.abc import Iterator

from anonymizer.detectors.variants import Variant, hyphen_variant, latin_variant
from anonymizer.spans import Span

_WORD = re.compile(r"[^\W\d_]{2,}")


# Слова заголовков («ЗАЯВЛЕНИЕ», «АНКЕТА ЧЛЕНА ОБЩЕСТВА»): Natasha видит в них организации.
_TITLE_WORDS = frozenset(
    (
        "заявление", "доверенность", "договор", "анкета", "справка", "расписка", "заявка",
        "протокол", "акт", "письмо", "жалоба", "ходатайство", "обращение", "согласие",
        "соглашение", "приказ", "уведомление", "члена", "общества",
    )
)  # fmt: skip
_MIN_LOC_LENGTH = 3


def _is_noise(text: str, span: Span) -> bool:
    """Заведомо не персональные находки: «Эл.» как место, заголовок капсом как организация."""
    value = text[span.start : span.end]
    if span.label == "LOC":
        return len(value.strip(". ")) < _MIN_LOC_LENGTH
    if span.label == "ORG":
        words = value.lower().split()
        return value.isupper() and all(word in _TITLE_WORDS for word in words)
    return False


def title_odd_case(text: str) -> str:
    """«ИВАНОВ», «КАлАШНИКоВ» → «Иванов»: NER опирается на заглавную букву. Длина не меняется."""

    def fix(match: re.Match[str]) -> str:
        word = match.group()
        fixed = word.title()
        # «ß» → «Ss»: смена длины сдвинула бы спаны, такие слова не трогаем.
        return word if word in (word.lower(), fixed) or len(fixed) != len(word) else fixed

    return _WORD.sub(fix, text)


def title_all(text: str) -> str:
    """«пишет иван петров» → «Пишет Иван Петров»: имя строчными тоже находится; длина та же."""
    return _WORD.sub(lambda match: match.group().title(), text)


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
        found: list[Span] = []
        offset = 0
        for line in text.splitlines(keepends=True):
            if line.strip():
                # Второй проход по копии с исправленным регистром, если она отличается.
                for variant in dict.fromkeys((line, title_odd_case(line))):
                    found.extend(self._tag(variant, offset))
            offset += len(line)
        found = [span for span in found if not _is_noise(text, span)]
        yield from found
        # Копии с заглавными буквами шумнее: там, где оригинал уже нашёл фрагмент, их ответ
        # не нужен (иначе имя «Иванов» расширяется до «Иванов просит»).
        # Склеенный перенос, наоборот, достраивает уже найденную половину имени.
        for span, noisy in self._persons_only(text):
            if not noisy or not any(span.start < old.end and old.start < span.end for old in found):
                yield span

    def _persons_only(self, text: str) -> Iterator[tuple[Span, bool]]:
        """Люди по копиям текста: всё с заглавной буквы, латиница как кириллица, склеенные переносы.

        Копии шумнее оригинала (заглавная буква у каждого слова), поэтому берутся только `PER`.
        """
        for span in self._persons(Variant(title_all(text), ())):
            yield span, True
        latin, hyphen = latin_variant(text), hyphen_variant(text)
        if latin is not None:
            for span in self._persons(latin):
                yield span, True
        if hyphen is not None:
            for span in self._persons(hyphen):
                yield span, False

    def _persons(self, variant: Variant) -> Iterator[Span]:
        offset = 0
        for line in variant.text.splitlines(keepends=True):
            if line.strip():
                for found in self._tag(line, offset):
                    if found.label == "PER":
                        start = variant.to_original(found.start, end=False)
                        end = variant.to_original(found.end, end=True)
                        yield Span(start, end, found.label)
            offset += len(line)

    def _tag(self, line: str, offset: int) -> Iterator[Span]:
        doc = self._doc(line)
        doc.segment(self._segmenter)
        doc.tag_ner(self._tagger)
        for found in doc.spans:
            yield Span(offset + found.start, offset + found.stop, found.type)
