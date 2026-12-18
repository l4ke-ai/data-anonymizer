"""Адаптер над моделью redmadrobot-rnd/rubert-base-pii-ner (transformers, CPU)."""

from collections.abc import Callable, Iterator
from typing import Any

from anonymizer.spans import Span

RUBERT_MODEL = "redmadrobot-rnd/rubert-base-pii-ner"

# Метки модели -> метки остальных детекторов: одинаковая метка на пересечении не даёт [PII].
_LABELS = {
    "FIRST_NAME": "PER",
    "MIDDLE_NAME": "PER",
    "LAST_NAME": "PER",
    "COUNTRY": "LOC",
    "REGION": "LOC",
    "DISTRICT": "LOC",
    "CITY": "LOC",
    "STREET": "LOC",
    "HOUSE": "LOC",
    "PASSPORT": "DOCUMENT",
    "INN": "DOCUMENT",
    "SNILS": "DOCUMENT",
    "OMS": "DOCUMENT",
    "DRIVER_LICENSE": "DOCUMENT",
    "MILITARY_ID": "DOCUMENT",
    "BIRTH_CERTIFICATE": "DOCUMENT",
    "CREDIT_CARD": "ID",
    "IP_ADDRESS": "IP",
}


class RubertDetector:
    """Имена, адреса, контакты и номера документов. Модель работает локально."""

    def __init__(self, model: str = RUBERT_MODEL) -> None:
        # Импорт отложен: torch и transformers ставятся отдельно (requirements-rubert.txt).
        from transformers import pipeline  # noqa: PLC0415

        self._ner: Callable[..., Any] = pipeline(
            "token-classification", model=model, aggregation_strategy="first", device=-1
        )

    def detect(self, text: str) -> Iterator[Span]:
        # Построчно, как NatashaDetector: длинную строку модель режет окнами с перекрытием.
        offset = 0
        for line in text.splitlines(keepends=True):
            if line.strip():
                for found in self._ner(line, stride=64):
                    label = str(found["entity_group"])
                    start, end = int(found["start"]), int(found["end"])
                    yield Span(offset + start, offset + end, _LABELS.get(label, label))
            offset += len(line)
