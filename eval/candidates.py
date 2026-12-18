"""Кандидаты: текущая сборка, абляция по детекторам, rubert-pii, кэшированные ответы LLM."""

import hashlib
import json
import re
from collections.abc import Iterable
from pathlib import Path

from anonymizer.detectors import Detector, Ipv6Detector, NatashaDetector, RegexDetector
from anonymizer.spans import Span
from eval.metrics import Candidate

# Внешним моделям отдаём только синтетику, реальные документы — никогда.
EXTERNAL_ALLOWED = frozenset({"synthetic", "hard"})
RUBERT_MODEL = "redmadrobot-rnd/rubert-base-pii-ner"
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


def pipeline_candidates() -> list[Candidate]:
    """Сборка как в build_redactor() и её части по отдельности."""
    natasha, regex, ipv6 = NatashaDetector(), RegexDetector(), Ipv6Detector()
    return [
        _from_detectors("pipeline", [natasha, regex, ipv6]),
        _from_detectors("natasha", [natasha]),
        _from_detectors("regex", [regex, ipv6]),
    ]


def rubert_candidate(model: str = RUBERT_MODEL) -> Candidate:
    from transformers import pipeline  # noqa: PLC0415  (тяжёлая зависимость только для оценки)

    ner = pipeline("token-classification", model=model, aggregation_strategy="first", device=-1)

    def detect(text: str) -> list[Span]:
        # Построчно, как NatashaDetector: строки короче окна модели в 512 токенов.
        spans, offset = [], 0
        for line in text.splitlines(keepends=True):
            if line.strip():
                for found in ner(line, stride=64):
                    start, end = int(found["start"]), int(found["end"])
                    spans.append(Span(offset + start, offset + end, str(found["entity_group"])))
            offset += len(line)
        return spans

    return Candidate("rubert-pii", detect)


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
