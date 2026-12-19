"""Адаптер над моделью redmadrobot-rnd/rubert-base-pii-ner (transformers, CPU)."""

import os
from collections.abc import Callable, Iterator
from pathlib import Path
from typing import Any

from anonymizer.labels import DOCUMENT, IDENTIFIER, IP, LOCATION, PERSON
from anonymizer.spans import Span

RUBERT_MODEL = "redmadrobot-rnd/rubert-base-pii-ner"
# Устройство: `cpu` (по умолчанию), `cuda` или `cuda:1`; задаётся переменной окружения.
DEVICE_ENV = "ANONYMIZER_RUBERT_DEVICE"
REVISION_ENV = "ANONYMIZER_RUBERT_REVISION"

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
        self._requested_revision = os.environ.get(REVISION_ENV)
        self._ner: Callable[..., Any] = pipeline(
            "token-classification",
            model=model,
            aggregation_strategy="first",
            device=self.device,
            revision=self._requested_revision,
        )

    @property
    def revision(self) -> str:
        config = getattr(getattr(self._ner, "model", None), "config", None)
        revision = getattr(config, "_commit_hash", None)
        if revision:
            return str(revision)
        # У новых transformers _commit_hash может отсутствовать. Снимок config.json
        # хранится в каталоге snapshots/<commit>; не делаем сетевой запрос.
        from huggingface_hub import try_to_load_from_cache  # noqa: PLC0415

        cached = try_to_load_from_cache(
            self.model_name, "config.json", revision=self._requested_revision
        )
        if isinstance(cached, str):
            snapshot = Path(cached).parent
            if snapshot.parent.name == "snapshots":
                return snapshot.name
        return "unknown"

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
