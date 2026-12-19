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


def read_raw(path: Path) -> str:
    """Читает без перевода строк: смещения в разметке считают \\r, и иначе они сдвинутся."""
    with path.open(encoding="utf-8", newline="") as stream:
        return stream.read()


_PLACE_ADJECTIVE = re.compile(
    r"[а-яё]{4,}(?:ий|ый|ой|ая|ое|ие|ые|ого|его|ому|ему|им|ым|ом|ем|ую|юю|их|ых|ими|ыми)", re.I
)
# Сокращения названий стран и союзов: сама страна не персональные данные.
_PLACE_ABBREVIATIONS = frozenset({"РФ", "ЕС"})
_PLACE_ORG_LABELS = frozenset(
    {"LOCATION", "ORGANIZATION", "CITY", "COUNTRY", "STATE_OR_PROVINCE", "DISTRICT"}
)


def is_personal(label: str, text: str) -> bool:
    """False для эталонных спанов, которые не идентифицируют конкретное место или организацию.

    Отсекаются сокращения РФ/ЕС, прилагательные («американский», «московского») и названия
    с маленькой буквы («правительство», «полиции»). Люди всегда остаются.
    """
    if label not in _PLACE_ORG_LABELS:
        return True
    text = text.strip()
    if text in _PLACE_ABBREVIATIONS or text[:1].islower():
        return False
    return not (" " not in text and _PLACE_ADJECTIVE.fullmatch(text))


def load_runne(directory: Path) -> list[Document]:
    """Каталог public_data RuNNE: тексты в test.jsonl, разметка в test_with_answers.jsonl.

    Разметка вложенная (как в NEREL), поэтому эталонные спаны могут пересекаться.
    """
    answers = {}
    with (directory / "test_with_answers.jsonl").open(encoding="utf-8") as handle:
        for line in handle:
            row = json.loads(line)
            answers[row["id"]] = row["ners"]
    docs = []
    with (directory / "test.jsonl").open(encoding="utf-8") as handle:
        for line in handle:
            row = json.loads(line)
            gold = [
                Span(start, end + 1, label)  # в RuNNE конец включительный
                for start, end, label in answers[row["id"]]
                if label in NEREL_TYPES
            ]
            gold = [g for g in gold if is_personal(g.label, row["sentences"][g.start : g.end])]
            docs.append(Document(f"runne-{row['id']}", row["sentences"], tuple(sorted(gold))))
    return docs


COLLECTION3_LABELS = {"PER": "PERSON", "ORG": "ORGANIZATION", "LOC": "LOCATION"}


def load_collection3(directory: Path) -> list[Document]:
    """Каталог Collection3 (brat: NNN.txt + NNN.ann с метками PER/ORG/LOC)."""
    docs = []
    for ann in sorted(directory.glob("*.ann")):
        text = read_raw(ann.with_suffix(".txt"))
        gold = []
        for line in ann.read_text(encoding="utf-8").splitlines():
            if not line.startswith("T"):
                continue
            _tid, info, _value = line.split("\t", 2)
            label, _sep, offsets = info.partition(" ")
            if label in COLLECTION3_LABELS and ";" not in offsets:
                start, end = map(int, offsets.split())
                gold.append(Span(start, end, COLLECTION3_LABELS[label]))
        gold = [g for g in gold if is_personal(g.label, text[g.start : g.end])]
        docs.append(Document(f"collection3-{ann.stem}", text, tuple(sorted(gold))))
    return docs


# Тип объекта FactRuEval -> метка; берутся только спаны-названия, без описаний
# («мэрии»), должностей и прилагательных.
FACTRUEVAL_OBJECTS = {
    "Person": "PERSON",
    "Org": "ORGANIZATION",
    "Location": "LOCATION",
    "LocOrg": "LOCATION",
}
FACTRUEVAL_SPANS = frozenset({"name", "surname", "patronymic", "nickname", "org_name", "loc_name"})


def load_factrueval(directory: Path) -> list[Document]:
    """Каталог devset или testset FactRuEval-2016 (book_N.txt, .spans, .objects)."""
    docs = []
    for txt in sorted(directory.glob("book_*.txt")):
        spans = {}
        for line in txt.with_suffix(".spans").read_text(encoding="utf-8").splitlines():
            fields = line.split("#")[0].split()
            spans[fields[0]] = (fields[1], int(fields[2]), int(fields[3]))
        owners: dict[str, str] = {}
        for line in txt.with_suffix(".objects").read_text(encoding="utf-8").splitlines():
            fields = line.split("#")[0].split()
            if fields[1] in FACTRUEVAL_OBJECTS:
                for span_id in fields[2:]:
                    owners.setdefault(span_id, FACTRUEVAL_OBJECTS[fields[1]])
        gold = [
            Span(start, start + length, owners[span_id])
            for span_id, (kind, start, length) in spans.items()
            if kind in FACTRUEVAL_SPANS and span_id in owners
        ]
        text = read_raw(txt)
        gold = [g for g in gold if is_personal(g.label, text[g.start : g.end])]
        docs.append(Document(f"factrueval-{txt.stem}", text, tuple(sorted(gold))))
    return docs
