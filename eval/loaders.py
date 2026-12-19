"""Загрузчики внешних наборов. Данные лежат вне репозитория, путь передаётся аргументом."""

import csv
import json
import re
from pathlib import Path

from anonymizer.spans import Span
from eval.metrics import Document

# Из NEREL берём только сущности, которые оценивает Natasha (PER/LOC/ORG).
NEREL_TYPES = frozenset(
    {"PERSON", "ORGANIZATION", "COUNTRY", "CITY", "STATE_OR_PROVINCE", "DISTRICT", "LOCATION"}
)


def bio_spans(text: str, tokens: list[str], tags: list[str]) -> list[Span] | None:
    """Переводит BIO-разметку токенов в смещения текста; None, если токены не выровнялись.

    Токены pii_benchmark иногда отличаются регистром от текста ("WWW" и "www").
    """
    lowered = text.lower()
    spans: list[Span] = []
    position = 0
    for token, tag in zip(tokens, tags, strict=True):
        start = lowered.find(token.lower(), position)
        if start < 0:
            return None
        end = position = start + len(token)
        if tag.startswith("I-") and spans and spans[-1].label == tag[2:]:
            spans[-1] = Span(spans[-1].start, end, spans[-1].label)
        elif tag != "O":
            spans.append(Span(start, end, tag[2:]))
    return spans


def load_pii_benchmark(path: Path) -> tuple[list[Document], int]:
    """test.csv из redmadrobot-rnd/pii_benchmark. Возвращает документы и число пропущенных строк."""
    csv.field_size_limit(10**8)
    docs, skipped = [], 0
    with path.open(encoding="utf-8", newline="") as stream:
        for i, row in enumerate(csv.DictReader(stream)):
            text = row["text"]
            spans = bio_spans(text, json.loads(row["tokens"]), json.loads(row["ner_tags"]))
            if spans is None:
                skipped += 1
                continue
            docs.append(Document(f"pii-benchmark-{i:04d}", text, tuple(spans)))
    return docs, skipped


_NO_SPACE_BEFORE = frozenset(",;:!?)»%/@-")
_NO_SPACE_AFTER = frozenset("(«+/@-№")
_CONTINUES = re.compile(r"[a-z0-9]")


def join_tokens(tokens: list[str]) -> tuple[str, list[int]]:
    """Склеивает токены GLiNER в текст; возвращает текст и смещение начала каждого токена.

    Исходного текста в наборе нет, поэтому пробелы восстановлены правилами: без пробела до знаков
    препинания, вокруг «@», «/», «-», после «(», «+» и внутри доменов (`mail.ru`).
    """
    parts: list[str] = []
    starts: list[int] = []
    length = 0
    for i, word in enumerate(tokens):
        if i:
            before = tokens[i - 1]
            glued = (
                word[0] in _NO_SPACE_BEFORE
                or before[-1] in _NO_SPACE_AFTER
                or (word == "." and before[-1].isalnum())
                or (before == "." and bool(_CONTINUES.match(word[0])))
                or (word == "." and before == ".")
            )
            if not glued:
                parts.append(" ")
                length += 1
        starts.append(length)
        parts.append(word)
        length += len(word)
    return "".join(parts), starts


# Метки Sanorian/ru-pii-synthetic -> метки эталона. Номер группы («СТРбвд-2114в») не берётся.
RU_PII_LABELS = {
    "person": "PERSON",
    "organization": "ORGANIZATION",
    "phone": "PHONE",
    "email": "EMAIL",
    "url": "URL",
    "inn": "INN",
    "snils": "SNILS",
    "passport": "PASSPORT",
    "doc number": "DOC_NUMBER",
}


def load_ru_pii_synthetic(directory: Path) -> tuple[list[Document], int]:
    """synth_domain.json и synth_weak_v2.json из Sanorian/ru-pii-synthetic.

    Возвращает документы и число пропущенных сущностей (группы и неизвестные метки). Разметка
    частичная: у слабых примеров размечены только шаблонные поля.
    """
    docs, skipped = [], 0
    for name in ("synth_domain.json", "synth_weak_v2.json"):
        records = json.loads((directory / name).read_text(encoding="utf-8"))
        for i, record in enumerate(records):
            tokens = record["tokenized_text"]
            if not tokens:
                continue
            text, starts = join_tokens(tokens)
            spans = []
            for first, last, label in record["ner"]:
                if label not in RU_PII_LABELS or not 0 <= first <= last < len(tokens):
                    skipped += 1
                    continue
                spans.append(
                    Span(starts[first], starts[last] + len(tokens[last]), RU_PII_LABELS[label])
                )
            docs.append(Document(f"ru-pii-{name.split('.')[0]}-{i:04d}", text, tuple(spans)))
    return docs, skipped


_PII_SYNTHETIC_LABELS = {"NAME": "PERSON", "ADDRESS": "ADDRESS"}


def load_pii_synthetic_ru(path: Path) -> tuple[list[Document], int]:
    """synthetic_pii.jsonl из alrosait/pii-synthetic-ru: в наборе значения сущностей, не смещения.

    Каждое значение ищется в тексте после предыдущего; не найденные считаются пропущенными.
    Размечены только NAME и ADDRESS, остальные ПДн в текстах не размечены.
    """
    docs, skipped = [], 0
    with path.open(encoding="utf-8") as stream:
        for line_number, line in enumerate(stream):
            if not line.strip():
                continue
            record = json.loads(line)
            text, position, spans = record["text"], 0, []
            for entity in record["entities"]:
                label = _PII_SYNTHETIC_LABELS.get(entity["type"])
                start = text.find(entity["text"], position) if label else -1
                if start < 0:
                    skipped += 1
                    continue
                position = start + len(entity["text"])
                spans.append(Span(start, position, label or ""))
            docs.append(Document(f"pii-synthetic-ru-{line_number:05d}", text, tuple(spans)))
    return docs, skipped


def load_nerel(directory: Path) -> list[Document]:
    """Каталог split'а NEREL (brat: *.txt + *.ann). Разрывные сущности пропускаются."""
    docs = []
    for ann in sorted(directory.glob("*.ann")):
        text = ann.with_suffix(".txt").read_text(encoding="utf-8")
        gold = []
        for line in ann.read_text(encoding="utf-8").splitlines():
            if not line.startswith("T"):
                continue
            _tid, info, _value = line.split("\t", 2)
            label, _sep, offsets = info.partition(" ")
            if label in NEREL_TYPES and ";" not in offsets:
                start, end = map(int, offsets.split())
                gold.append(Span(start, end, label))
        docs.append(Document(f"nerel-{ann.stem}", text, tuple(sorted(gold))))
    return docs
