"""Военная выборка юридических консультаций: реальные тексты Solyanka + вымышленные вставки.

Исходные тексты остаются локально и в отчёты не попадают. Эталон — только вставленные
значения: ПДн, которые уже есть в исходном тексте, не размечены, поэтому неразмеченное
нельзя считать отрицательным примером (leak_rate и recall относятся лишь к вставкам).
"""

import hashlib
import random
import re
from dataclasses import dataclass
from pathlib import Path

from eval.metrics import Document
from eval.synthetic import Builder, Generator, Item

CONFIG = "9111_questions_qa"
TOPIC = re.compile(
    r"призыв|призыва|мобилизац|военкомат|военн\w+ комиссариат|военн\w+ билет|отсрочк"
    r"|срочн\w+ служб|военнослужащ|контракт\w* (?:с )?(?:минобороны|вс рф)|повестк\w+ (?:в|из) "
    r"военкомат|военно-учетн|воинск\w+ (?:учет|служб|част)",
    re.IGNORECASE,
)
MIN_CHARS, MAX_CHARS = 80, 2000
DEFAULT_LIMIT = 400
HEAD_SHARE = 0.5  # доля документов со вставкой в начале


@dataclass(frozen=True)
class Selection:
    """Что осталось после фильтра: только числа, без текстов."""

    total: int
    matched: int
    duplicates: int
    out_of_length: int
    taken: int


def file_sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _normalize(text: str) -> str:
    return " ".join(text.lower().split())


def select_texts(
    pairs: list[tuple[str, str]], seed: int, limit: int = DEFAULT_LIMIT
) -> tuple[list[str], Selection]:
    """Тематические вопросы и ответы без повторов; чётные позиции — вопрос, нечётные — ответ."""
    seen: set[str] = set()
    pool: list[tuple[str, str]] = []
    matched = duplicates = out_of_length = 0
    for anchor, positive in pairs:
        if not (TOPIC.search(anchor) or TOPIC.search(positive)):
            continue
        matched += 1
        key = _normalize(anchor)
        if key in seen:
            duplicates += 1
            continue
        seen.add(key)
        if not MIN_CHARS <= len(anchor) <= MAX_CHARS or not (
            MIN_CHARS <= len(positive) <= MAX_CHARS
        ):
            out_of_length += 1
            continue
        pool.append((anchor, positive))
    random.Random(seed).shuffle(pool)
    chosen = pool[:limit]
    texts = [pair[index % 2] for index, pair in enumerate(chosen)]
    return texts, Selection(len(pairs), matched, duplicates, out_of_length, len(texts))


def _insertion(gen: Generator, template: int) -> list[Item]:
    person = gen.person()
    ticket = ("MILITARY_ID", str(gen.fake.bothify("??? #######", letters="АБВГДЕ")))
    templates: list[list[Item]] = [
        [
            "Я, ",
            *person.full(),
            ", ",
            gen.dob(),
            " г.р., проживаю по адресу: ",
            *gen.address(),
            ".",
        ],
        [
            "Мой телефон ",
            gen.phone(),
            ", почта ",
            gen.email(),
            ". Меня зовут ",
            *person.full(),
            ".",
        ],
        ["Паспорт ", gen.passport(), ", военный билет ", ticket, ", ", *person.initials(), "."],
        ["Обращается ", *person.full("nomn", "fl"), ", ", *gen.address(), ", ", gen.phone(), "."],
    ]
    return templates[template % len(templates)]


def build_documents(texts: list[str], seed: int) -> list[Document]:
    """Добавляет к каждому тексту одну вымышленную вставку в начале или в конце."""
    gen = Generator(seed)
    documents: list[Document] = []
    for index, text in enumerate(texts):
        insertion = _insertion(gen, gen.rng.randrange(4))
        builder = Builder()
        if gen.rng.random() < HEAD_SHARE:
            builder.add(*insertion, "\n", text)
        else:
            builder.add(text, "\n", *insertion)
        documents.append(builder.build(f"military-{index:04d}"))
    return documents


def load_military(
    path: Path, seed: int, limit: int = DEFAULT_LIMIT
) -> tuple[list[Document], Selection]:
    import pyarrow.parquet as pq  # noqa: PLC0415  (зависимость только для оценки)

    table = pq.read_table(path, columns=["anchor", "positive"])
    pairs = list(
        zip(table.column("anchor").to_pylist(), table.column("positive").to_pylist(), strict=True)
    )
    texts, selection = select_texts(pairs, seed, limit)
    return build_documents(texts, seed), selection
