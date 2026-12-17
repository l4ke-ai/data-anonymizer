"""Адаптер над NER из библиотеки Natasha."""

from collections.abc import Iterator

from anonymizer.spans import Span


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
                doc = self._doc(line)
                doc.segment(self._segmenter)
                doc.tag_ner(self._tagger)
                for found in doc.spans:
                    yield Span(offset + found.start, offset + found.stop, found.type)
            offset += len(line)
