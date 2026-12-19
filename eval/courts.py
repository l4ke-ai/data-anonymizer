"""Судебные решения по военной тематике: реальные тексты kamjke/federal-general-courts-ru
плюс вымышленные вставки.

Исходные решения остаются локально и в отчёты не попадают. В них встречаются настоящие ФИО,
поэтому тексты нельзя отправлять внешним сервисам и публиковать. Эталон — только вставленные
значения: неразмеченное не считается отрицательным примером.
"""

import random
import re
from collections.abc import Iterator
from pathlib import Path

from eval.metrics import Document
from eval.military import Selection, normalize
from eval.synthetic import Builder, Generator, Item

# Статьи УК РФ о преступлениях против военной службы (гл. 33): 328, 330-339.
ARTICLE = re.compile(r"ст\.?\s*(?:328|33[2-9])\b")
TOPIC = re.compile(
    r"военнослужащ|воинск\w+ (?:част|служб)|мобилизац|самовольн\w+ оставлен|дезертир"
    r"|уклонени\w+ от (?:прохождения )?(?:военн|призыв)|военн\w+ комиссариат",
    re.IGNORECASE,
)
MIN_CHARS, MAX_CHARS = 1000, 8000
DEFAULT_LIMIT = 300
HEAD_SHARE = 0.5  # доля документов со вставкой в начале
TEMPLATE_COUNT = 4
BATCH_ROWS = 500


def _case_number(gen: Generator) -> Item:
    year = gen.rng.choice([2025, 2026])
    forms = [f"1-{gen.rng.randint(1, 400)}/{year}", f"№ 1-{gen.rng.randint(1, 400)}/{year}"]
    return ("DOC_NUMBER", gen.rng.choice(forms))


def _insertion(gen: Generator, template: int) -> list[Item]:
    person = gen.person()
    ticket = ("MILITARY_ID", str(gen.fake.bothify("??? #######", letters="АБВГДЕ")))
    templates: list[list[Item]] = [
        [
            "Подсудимый ",
            *person.full(),
            ", ",
            gen.dob(),
            " г.р., проживающий по адресу: ",
            *gen.address(),
            ".",
        ],
        ["Дело ", _case_number(gen), ", паспорт ", gen.passport(), ", военный билет ", ticket, "."],
        [
            "Свидетель ",
            *person.full("nomn", "fl"),
            ", тел. ",
            gen.phone(),
            ", e-mail ",
            gen.email(),
            ".",
        ],
        ["Защитник ", *person.initials(), ", ИНН ", gen.inn(), ", СНИЛС ", gen.snils(), "."],
    ]
    return templates[template % len(templates)]


def _cut(text: str) -> str:
    """Начало решения до MAX_CHARS по границе слова."""
    if len(text) <= MAX_CHARS:
        return text
    return text[:MAX_CHARS].rsplit(" ", 1)[0]


def select_texts(
    rows: Iterator[tuple[str, str]], seed: int, limit: int = DEFAULT_LIMIT
) -> tuple[list[str], Selection]:
    """Тематические решения без повторов; rows — пары (статья, текст)."""
    seen: set[str] = set()
    pool: list[str] = []
    total = matched = duplicates = out_of_length = 0
    for article, text in rows:
        total += 1
        if not (ARTICLE.search(article or "") or TOPIC.search(text or "")):
            continue
        matched += 1
        key = normalize(text[:500])
        if key in seen:
            duplicates += 1
            continue
        seen.add(key)
        if len(text) < MIN_CHARS:
            out_of_length += 1
            continue
        pool.append(_cut(text))
    random.Random(seed).shuffle(pool)
    chosen = pool[:limit]
    return chosen, Selection(total, matched, duplicates, out_of_length, len(chosen))


def build_documents(texts: list[str], seed: int) -> list[Document]:
    """Одна вымышленная вставка в начале или в конце каждого решения."""
    gen = Generator(seed)
    documents: list[Document] = []
    for index, text in enumerate(texts):
        insertion = _insertion(gen, gen.rng.randrange(TEMPLATE_COUNT))
        builder = Builder()
        if gen.rng.random() < HEAD_SHARE:
            builder.add(*insertion, "\n", text)
        else:
            builder.add(text, "\n", *insertion)
        documents.append(builder.build(f"court-{index:04d}"))
    return documents


def _rows(path: Path) -> Iterator[tuple[str, str]]:
    import pyarrow.parquet as pq  # noqa: PLC0415  (зависимость только для оценки)

    parquet = pq.ParquetFile(path)
    for batch in parquet.iter_batches(batch_size=BATCH_ROWS, columns=["offense_article", "text"]):
        yield from zip(
            batch.column("offense_article").to_pylist(),
            batch.column("text").to_pylist(),
            strict=True,
        )


def load_courts(
    path: Path, seed: int, limit: int = DEFAULT_LIMIT
) -> tuple[list[Document], Selection]:
    texts, selection = select_texts(_rows(path), seed, limit)
    return build_documents(texts, seed), selection
