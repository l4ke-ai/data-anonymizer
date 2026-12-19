"""Локальная end-to-end оценка Telegram JSON → CLI → TXT на вымышленных диалогах."""

import argparse
import contextlib
import io
import json
import re
import tempfile
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from pathlib import Path

from anonymizer.cli import main as cli_main
from anonymizer.redactor import Redactor
from anonymizer.spans import Span
from eval.metrics import Candidate, Document, evaluate, find_leaks
from eval.report import Row, markdown_table, summary_row, write_csv


@dataclass(frozen=True)
class Message:
    speaker: int
    text: str
    gold: tuple[tuple[str, str], ...] = ()
    rich: bool = False


# Ручная разметка, не Faker и не шаблоны основного benchmark. Домены .invalid,
# идентификаторы/имена вымышлены. Разделённая между сообщениями запись — диагностика.
DIALOGUES: tuple[tuple[Message, ...], ...] = (
    (
        Message(1, "добрый вечер, я не понимаю, что писать в заявлении"),
        Message(2, "Расскажите, что произошло."),
        Message(
            1,
            "я Тихон Радужнов, почта tihon-test@example.invalid",
            (("Тихон Радужнов", "PERSON"), ("tihon-test@example.invalid", "EMAIL")),
        ),
        Message(2, "Понял, начнём с обстоятельств."),
    ),
    (
        Message(1, "связь через @mock_dialogue_q7", (("@mock_dialogue_q7", "TELEGRAM"),)),
        Message(2, "Спасибо, ответим здесь."),
        Message(1, "тел +7 000 111-22-33", (("+7 000 111-22-33", "PHONE"),), True),
    ),
    (
        Message(1, "Обращение про тётю — Сильвия Лунникова.", (("Сильвия Лунникова", "PERSON"),)),
        Message(2, "Ей нужно подать заявление лично?"),
        Message(1, "да, лунникова сама не может прийти", (("лунникова", "LAST_NAME"),)),
    ),
    (
        Message(2, "Уточните адрес для ответа."),
        Message(
            1,
            "ул. Вымышленная, д. 71, кв. 46",
            (("Вымышленная", "STREET"), ("71", "HOUSE"), ("46", "APARTMENT")),
        ),
        Message(2, "Хорошо, записали."),
    ),
    (
        Message(1, "В документе паспорт 00 00 123456", (("00 00 123456", "PASSPORT"),)),
        Message(2, "Не присылайте фотографию паспорта."),
        Message(1, "там СНИЛС 000-000-000 00", (("000-000-000 00", "SNILS"),)),
    ),
    (
        Message(1, "письмо от alex mockson", (("alex mockson", "PERSON"),)),
        Message(2, "Можете пересказать его своими словами?"),
        Message(
            1,
            "пересылаю: https://example.invalid/case/mock",
            (("https://example.invalid/case/mock", "URL"),),
            True,
        ),
    ),
    (
        Message(2, "Какой номер указан?"),
        Message(1, "первая часть 00000", (("00000", "PASSPORT"),)),
        Message(1, "и вторая 11111", (("11111", "PASSPORT"),)),
        Message(2, "Этого достаточно."),
    ),
    (
        Message(1, "Здравствуйте, Коллеги!"),
        Message(2, "Передай Всем, что встреча переносится."),
        Message(1, "Документы уже отправили; ждём ответ."),
    ),
    (
        Message(1, "В 24 г. Договор подписан."),
        Message(2, "Скажите, поступил ответ?"),
        Message(1, "Напиши Ответ в свободной форме."),
    ),
    (
        Message(
            1,
            "Это Агафья, мой номер +7 000 222-33-44",
            (("Агафья", "FIRST_NAME"), ("+7 000 222-33-44", "PHONE")),
        ),
        Message(2, "Что требуется уточнить?"),
        Message(
            1,
            "Почта: fake.test (at) example.invalid",
            (("fake.test (at) example.invalid", "EMAIL"),),
        ),
    ),
    (
        Message(1, "Я пока не знаю, когда смогу прийти."),
        Message(2, "Можно ответить позже; не переживайте."),
        Message(1, "Спасибо за консультацию."),
    ),
    (
        Message(
            1, "«Сапфирова А. В.» так подписано в письме", (("Сапфирова А. В.", "PERSON"),), True
        ),
        Message(2, "Хорошо. Какие обстоятельства указаны?"),
        Message(1, "Обнаружилась ошибка в справке."),
    ),
)

MASK = re.compile(r"\[[A-Z_]+\]")
ROLE = re.compile(r"(?m)^Участник \d+: ")


def export_case(index: int, messages: tuple[Message, ...]) -> dict[str, object]:
    rows = []
    for number, message in enumerate(messages, 1):
        value: object = message.text
        if message.rich:
            middle = len(message.text) // 2
            value = [message.text[:middle], {"type": "bold", "text": message.text[middle:]}]
        rows.append(
            {
                "type": "message",
                "id": 100000 + number,
                "date": "2026-01-01T12:34:56",
                "from": f"MOCK_AUTHOR_{message.speaker}_Q9",
                "from_id": f"user9999000{message.speaker}",
                "forwarded_from": "MOCK_FORWARDED_Q9",
                "text": value,
            }
        )
    return {
        "name": f"MOCK_CHAT_{index}_Q9",
        "type": "personal_chat",
        "id": 987650000 + index,
        "messages": rows,
    }


def reference(index: int, messages: tuple[Message, ...]) -> Document:
    """Ожидаемый порядок и роли задаются разметкой, независимо от production reader."""
    roles: dict[int, int] = {}
    chunks = []
    spans = []
    offset = 0
    for message in messages:
        role = roles.setdefault(message.speaker, len(roles) + 1)
        prefix = f"Участник {role}: "
        chunk = prefix + message.text
        for value, label in message.gold:
            start = message.text.index(value) + offset + len(prefix)
            spans.append(Span(start, start + len(value), label))
        chunks.append(chunk)
        offset += len(chunk) + 2
    return Document(f"dialogue-{index:03}", "\n\n".join(chunks), tuple(spans))


def infer_spans(source: str, output: str) -> list[Span] | None:
    """Проверить, что TXT отличается только заменой на метки; вывести их координаты.

    В fixture нет буквальных меток. Даже при смежных масках объединённое покрытие
    определяется однозначно; сохранение символов вне масок проверяется целиком.
    """
    parts = MASK.split(output)
    labels = MASK.findall(output)
    pattern = re.escape(parts[0]) + "".join("(.+?)" + re.escape(part) for part in parts[1:])
    match = re.fullmatch(pattern, source, flags=re.DOTALL)
    if match is None:
        return None
    return [Span(*match.span(i), label[1:-1]) for i, label in enumerate(labels, 1)]


def _clean_message_stats(doc: Document, spans: list[Span]) -> tuple[int, int]:
    roles = list(ROLE.finditer(doc.text))
    clean = modified = 0
    for i, role in enumerate(roles):
        start = role.end()
        end = roles[i + 1].start() - 2 if i + 1 < len(roles) else len(doc.text)
        if any(s.start < end and start < s.end for s in doc.gold):
            continue
        clean += 1
        modified += any(s.start < end and start < s.end for s in spans)
    return clean, modified


def score_output(mode: str, docs: list[Document], outputs: list[str]) -> Row:
    """Метрики по фактическому TXT, а не по отдельному вызову NER."""
    if len(docs) != len(outputs):
        raise ValueError("Количество файлов результата не совпало с эталоном")
    predicted: dict[str, list[Span]] = {}
    order_errors = metadata_leaks = 0
    clean_messages = clean_messages_modified = 0
    for doc, output in zip(docs, outputs, strict=True):
        spans = infer_spans(doc.text, output)
        if spans is None or ROLE.findall(doc.text) != ROLE.findall(output):
            order_errors += 1
            spans = []
        predicted[doc.text] = spans
        clean, changed = _clean_message_stats(doc, spans)
        clean_messages += clean
        clean_messages_modified += changed
        metadata_leaks += bool(
            re.search(
                r"MOCK_(?:AUTHOR|CHAT|FORWARDED)|user9999000|2026-01-01T12:34:56|9876500|\b10000[1-9]\b",
                output,
            )
        )
    tally = evaluate(Candidate(mode, lambda text: predicted[text]), docs)
    # Утечки считаем непосредственно в выходе, даже при структурной ошибке документа.
    tally.leaked.clear()
    tally.docs_with_leak = 0
    for doc, output in zip(docs, outputs, strict=True):
        leaks = find_leaks(doc, output)
        tally.docs_with_leak += bool(leaks)
        for span in leaks:
            tally.leaked[span.label] += 1
    row = summary_row(mode, "dso-dialogues", tally)
    row["docs_per_sec"] = "n/a"  # измерение координат, не времени CLI
    row["structure_errors"] = order_errors
    row["metadata_leaks"] = metadata_leaks
    row["clean_messages"] = clean_messages
    row["clean_messages_modified"] = clean_messages_modified
    row["leaks_by_type"] = (
        "; ".join(f"{label}: {count}" for label, count in sorted(tally.leaked.items())) or "—"
    )
    return row


def run_mode(mode: str, factory: Callable[[], Redactor] | None = None) -> Row:
    with tempfile.TemporaryDirectory() as root:
        source, output = Path(root) / "input", Path(root) / "output"
        source.mkdir()
        docs = []
        for index, messages in enumerate(DIALOGUES):
            data = export_case(index, messages)
            (source / f"{index:03}.json").write_text(
                json.dumps(data, ensure_ascii=False), encoding="utf-8"
            )
            docs.append(reference(index, messages))
        args = [str(source), str(output)]
        if mode == "pipeline+rubert":
            args.append("--rubert")
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            code = cli_main(args, factory)
        if code not in (0, 2):
            raise RuntimeError(f"CLI failed: {code}")
        outputs = [p.read_text(encoding="utf-8") for p in sorted(output.glob("document_*.txt"))]
        row = score_output(mode, docs, outputs)
        row["cli_exit"] = code
        return row


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--modes",
        nargs="+",
        choices=("pipeline", "pipeline+rubert"),
        default=["pipeline", "pipeline+rubert"],
    )
    parser.add_argument("--out", type=Path, default=Path("reports"))
    args = parser.parse_args(argv)
    rows = [run_mode(mode) for mode in args.modes]
    write_csv(args.out / "dialogues.csv", rows)
    (args.out / "dialogues.md").write_text(
        "# Независимые вымышленные диалоги ДСО\n\n"
        "Telegram JSON → CLI → TXT; только вымышленные данные.\n\n" + markdown_table(rows) + "\n"
        "Нулевая утечка на этой выборке не гарантирует анонимность. "
        "Разделённые между сообщениями идентификаторы — диагностические случаи. "
        "Косвенные признаки личности не размечены.\n",
        encoding="utf-8",
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
