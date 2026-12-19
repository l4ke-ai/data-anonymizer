"""Адаптер над моделью redmadrobot-rnd/rubert-base-pii-ner (transformers, CPU)."""

import os
from collections.abc import Callable, Iterator
from typing import Any

from anonymizer.labels import DOCUMENT, IDENTIFIER, IP, LOCATION, PERSON
from anonymizer.spans import Span

RUBERT_MODEL = "redmadrobot-rnd/rubert-base-pii-ner"
# Устройство: `cpu` (по умолчанию), `cuda` или `cuda:1`; задаётся переменной окружения.
DEVICE_ENV = "ANONYMIZER_RUBERT_DEVICE"

# Метки модели -> метки остальных детекторов: одинаковая метка на пересечении не даёт [PII].
_LABELS = {
    "FIRST_NAME": PERSON,
    "MIDDLE_NAME": PERSON,
    "LAST_NAME": PERSON,
    "COUNTRY": LOCATION,
    "REGION": LOCATION,
    "DISTRICT": LOCATION,
    "CITY": LOCATION,
    "STREET": LOCATION,
    "HOUSE": LOCATION,
    "PASSPORT": DOCUMENT,
    "INN": DOCUMENT,
    "SNILS": DOCUMENT,
    "OMS": DOCUMENT,
    "DRIVER_LICENSE": DOCUMENT,
    "MILITARY_ID": DOCUMENT,
    "BIRTH_CERTIFICATE": DOCUMENT,
    "CREDIT_CARD": IDENTIFIER,
    "IP_ADDRESS": IP,
}


class RubertDetector:
    """Имена, адреса, контакты и номера документов. Модель работает локально."""

    def __init__(self, model: str = RUBERT_MODEL, device: str | None = None) -> None:
        # Импорт отложен: torch и transformers ставятся отдельно (requirements-rubert.txt).
        from transformers import pipeline  # noqa: PLC0415

        self.model_name = model
        self.device = device or os.environ.get(DEVICE_ENV, "cpu")
        self._ner: Callable[..., Any] = pipeline(
            "token-classification",
            model=model,
            aggregation_strategy="first",
            device=self.device,
        )

    @property
    def revision(self) -> str:
        config = getattr(getattr(self._ner, "model", None), "config", None)
        return str(getattr(config, "_commit_hash", None) or "unknown")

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
