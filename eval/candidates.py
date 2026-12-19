"""Кандидаты: текущая сборка, абляция по детекторам, rubert, кэшированные ответы LLM."""

import hashlib
import json
import re
import time
from collections.abc import Callable, Iterable
from functools import lru_cache
from pathlib import Path

from anonymizer.detectors import Detector, RubertDetector
from anonymizer.factory import base_detectors
from anonymizer.spans import Span
from eval.metrics import Candidate

# Внешним моделям отдаём только синтетику, реальные документы — никогда.
EXTERNAL_ALLOWED = frozenset({"synthetic", "hard"})
LLM_LABELS = (
    "FIRST_NAME LAST_NAME MIDDLE_NAME DATE_OF_BIRTH COUNTRY REGION DISTRICT CITY STREET HOUSE "
    "APARTMENT EMAIL PHONE URL IP_ADDRESS TELEGRAM PASSPORT INN SNILS OMS CREDIT_CARD "
    "DRIVER_LICENSE MILITARY_ID BIRTH_CERTIFICATE"
)
PROMPT = f"""Ты проверяешь обезличивание русского текста. Найди все персональные данные.
Верни только JSON: {{"pii": [{{"type": "<тип>", "value": "<точная подстрока текста>"}}]}}.
Типы: {LLM_LABELS}.
Правила: value копируй из текста символ в символ (регистр, пробелы, переносы); каждое
значение один раз; ФИО дроби на части (фамилия, имя, отчество, инициалы — отдельно);
номер дома и квартиры — только число; названия организаций не ПДн.
Текст:
"""


def check_allowed(candidate: Candidate, dataset: str) -> None:
    if candidate.external and dataset not in EXTERNAL_ALLOWED:
        msg = f"{candidate.name}: внешней модели можно отдавать только {sorted(EXTERNAL_ALLOWED)}"
        raise PermissionError(msg)


def _from_detectors(name: str, detectors: Iterable[Detector]) -> Candidate:
    chosen = tuple(detectors)
    return Candidate(name, lambda text: [s for d in chosen for s in d.detect(text)])


Builder = Callable[[str, Iterable[Detector]], Candidate]


def cached_builder() -> Builder:
    """Переиспользовать результат одного детектора в абляции и ансамбле.

    Сохраняем исходное время каждого вызова, а не время чтения кэша:
    docs/s — оценка времени необъединённого запуска, без ускорения от кэша.
    """
    cache: dict[int, Callable[[str], tuple[list[Span], float]]] = {}

    def detector_cache(detector: Detector) -> Callable[[str], tuple[list[Span], float]]:
        @lru_cache(maxsize=8192)
        def detect(text: str) -> tuple[list[Span], float]:
            started = time.perf_counter()
            result = list(detector.detect(text))
            return result, time.perf_counter() - started

        return detect

    def build(name: str, detectors: Iterable[Detector]) -> Candidate:
        chosen = []
        for detector in detectors:
            key = id(detector)
            if key not in cache:
                cache[key] = detector_cache(detector)
            chosen.append(cache[key])

        def timed(text: str) -> tuple[list[Span], float]:
            spans: list[Span] = []
            seconds = 0.0
            for detect in chosen:
                found, elapsed = detect(text)
                spans.extend(found)
                seconds += elapsed
            return spans, seconds

        return Candidate(name, lambda text: timed(text)[0], timed_detect=timed)

    return build


def pipeline_candidates(
    rubert: Detector | None = None, builder: Builder = _from_detectors
) -> list[Candidate]:
    """Сборка как в build_redactor() и её части; с rubert — как с optional=("rubert",)."""
    natasha, regex, ipv6 = base_detectors()
    chosen = [
        builder("pipeline", [natasha, regex, ipv6]),
        builder("natasha", [natasha]),
        builder("regex", [regex, ipv6]),
    ]
    if rubert:
        chosen.append(builder("pipeline+rubert", [natasha, regex, ipv6, rubert]))
    return chosen


def rubert_candidate(rubert: RubertDetector, builder: Builder = _from_detectors) -> Candidate:
    return builder("rubert-pii", [rubert])


def cache_key(model: str, text: str) -> str:
    return hashlib.sha256(f"{model}\n{PROMPT}{text}".encode()).hexdigest()


def values_to_spans(text: str, values: Iterable[tuple[str, str]]) -> list[Span]:
    """Все вхождения каждого значения: LLM возвращает строки, а не смещения."""
    return [
        Span(m.start(), m.end(), label)
        for label, value in values
        if value
        for m in re.finditer(re.escape(value), text)
    ]


def parse_answer(answer: str) -> list[tuple[str, str]]:
    """Ответ модели: JSON с ключом pii; markdown-ограждение вокруг допускается."""
    body = answer[answer.find("{") : answer.rfind("}") + 1]
    return [(str(item["type"]), str(item["value"])) for item in json.loads(body)["pii"]]


def cached_llm_candidate(model: str, cache: Path) -> Candidate:
    """Ответы LLM из JSONL-кэша {key, answer}; документы без ответа не оцениваются."""
    answers: dict[str, str] = {}
    if cache.exists():
        for line in cache.read_text(encoding="utf-8").splitlines():
            entry = json.loads(line)
            answers[entry["key"]] = entry["answer"]

    def covers(text: str) -> bool:
        return cache_key(model, text) in answers

    def detect(text: str) -> list[Span]:
        return values_to_spans(text, parse_answer(answers[cache_key(model, text)]))

    return Candidate(model, detect, external=True, covers=covers)
