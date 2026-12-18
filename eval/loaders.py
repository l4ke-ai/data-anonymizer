"""Загрузчики внешних наборов. Данные лежат вне репозитория, путь передаётся аргументом."""

import csv
import json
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
