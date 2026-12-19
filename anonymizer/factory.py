"""Сборка рабочей конфигурации: единственное место, знающее конкретные детекторы."""

from collections.abc import Callable, Collection, Iterator

from anonymizer.detectors import (
    Detector,
    Ipv6Detector,
    NatashaDetector,
    RegexDetector,
    RubertDetector,
)
from anonymizer.labels import LOCATION, PERSON
from anonymizer.redactor import Redactor
from anonymizer.spans import Span

# Необязательные детекторы по имени: новый добавляется записью сюда, без новых флагов.
OPTIONAL_DETECTORS: dict[str, Callable[[], Detector]] = {"rubert": RubertDetector}


class _PersonPlaceOnly:
    """Для аудита важны только люди и места: организации Natasha путает с заголовками."""

    def __init__(self, inner: Detector) -> None:
        self._inner = inner

    def detect(self, text: str) -> Iterator[Span]:
        return (span for span in self._inner.detect(text) if span.label in {PERSON, LOCATION})


def base_detectors() -> tuple[NatashaDetector, RegexDetector, Ipv6Detector]:
    """Обязательный набор: общий для рабочей сборки и для оценки качества (eval)."""
    return NatashaDetector(), RegexDetector(), Ipv6Detector()


def build_redactor(optional: Collection[str] = ()) -> Redactor:
    """Рабочая конфигурация: NER и регулярные выражения плюс выбранные необязательные детекторы."""
    names = set(optional)
    unknown = names - OPTIONAL_DETECTORS.keys()
    if unknown:
        raise ValueError(f"Неизвестные детекторы: {', '.join(sorted(unknown))}")
    natasha, regex, ipv6 = base_detectors()
    detectors: list[Detector] = [natasha, regex, ipv6]
    detectors.extend(OPTIONAL_DETECTORS[name]() for name in sorted(names))
    return Redactor(detectors, reviewers=[_PersonPlaceOnly(natasha)])
