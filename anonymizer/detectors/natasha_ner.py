"""Адаптер над NER из библиотеки Natasha."""

from collections.abc import Iterator
from typing import NamedTuple

from anonymizer.detectors.noise import is_noise, title_all, title_odd_case
from anonymizer.detectors.variants import Variant, hyphen_variant, latin_variant
from anonymizer.labels import PERSON
from anonymizer.spans import Span


class _PersonCopy(NamedTuple):
    """Человек, найденный в копии текста; `noisy` — копия шумнее оригинала (заглавные буквы)."""

    span: Span
    noisy: bool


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
        found = [span for span in found if not is_noise(text, span)]
        yield from found
        # Копии с заглавными буквами шумнее: там, где оригинал уже нашёл фрагмент, их ответ
        # не нужен (иначе имя «Иванов» расширяется до «Иванов просит»).
        # Склеенный перенос, наоборот, достраивает уже найденную половину имени.
        for copy in self._persons_only(text):
            span = copy.span
            if not copy.noisy or not any(
                span.start < old.end and old.start < span.end for old in found
            ):
                yield span

    def _persons_only(self, text: str) -> Iterator[_PersonCopy]:
        """Люди по копиям текста: всё с заглавной буквы, латиница как кириллица, склеенные переносы.

        Копии шумнее оригинала (заглавная буква у каждого слова), поэтому берутся только `PER`.
        """
        for span in self._persons(Variant(title_all(text), ())):
            yield _PersonCopy(span, noisy=True)
        latin, hyphen = latin_variant(text), hyphen_variant(text)
        if latin is not None:
            for span in self._persons(latin):
                yield _PersonCopy(span, noisy=True)
        if hyphen is not None:
            for span in self._persons(hyphen):
                yield _PersonCopy(span, noisy=False)

    def _persons(self, variant: Variant) -> Iterator[Span]:
        offset = 0
        for line in variant.text.splitlines(keepends=True):
            if line.strip():
                for found in self._tag(line, offset):
                    if found.label == PERSON:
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
