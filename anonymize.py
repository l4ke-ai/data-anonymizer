#!/usr/bin/env python3
"""Локальное обезличивание текстов и Telegram JSON для передачи третьим лицам.

Установка (Python 3.10–3.12):
    python -m pip install natasha python-docx
Запуск:
    python anonymize.py input output
input — файл или папка с исходниками; output — новая папка.
Результат: пронумерованные TXT без исходных имён файлов и метаданных.
Поддержка: TXT, MD, CSV, JSON (включая экспорт Telegram), JSONL, DOCX.
Автоматическая обработка не гарантирует анонимность. Перед передачей
просмотрите результаты вручную. PDF, изображения и вложения не обрабатываются.
"""

import argparse
import csv
import json
import re
import sys
from pathlib import Path

SUPPORTED = {".txt", ".md", ".csv", ".json", ".jsonl", ".docx"}
# Предпочитаем лишнюю маскировку пропуску идентификатора.
RULES = [
    ("EMAIL", r"(?i)\b[\w.+-]+@[\w.-]+\.[a-zа-я]{2,}\b"),
    ("URL", r"(?i)(?:https?://|www\.|t\.me/)\S+"),
    ("TELEGRAM", r"(?<!\w)@[\w]{3,32}\b"),
    ("USER_ID", r"(?i)\b(?:user|channel|chat)\d{4,}\b"),
    ("IP", r"(?<!\d)(?:\d{1,3}\.){3}\d{1,3}(?!\d)"),
    ("DATE", r"\b(?:\d{1,2}[./-]\d{1,2}[./-]\d{2,4}|\d{4}-\d{2}-\d{2})\b"),
    ("PHONE", r"(?<!\w)\+?\d(?:[ ().-]*\d){9,14}(?!\w)"),
    ("ID", r"(?<!\w)\d(?:[ -]*\d){5,}(?!\w)"),
    ("CASE", r"(?i)\b(?:дело|дела|делу|договор|договору|повестка|повестки)\s*№?\s*[а-яa-z]?\d[\w/.-]*"),
    ("ADDRESS", r"(?i)\b(?:адрес(?: регистрации| проживания)?\s*[:—-]|ул\.|улица|проспект|пр-т|переулок|пер\.)[^\n;]{1,150}"),
    ("NAME", r"(?i)\b(?:фио|фамилия|имя|отчество)\s*[:—-]\s*[^\n;,]{1,100}"),
    ("DOB", r"(?i)\b(?:дата рождения|родил(?:ся|ась))\s*[:—-]?\s*[^\n;,]{1,50}"),
]
RULES = [(name, re.compile(pattern)) for name, pattern in RULES]
PRIVATE_KEYS = {
    "name", "first_name", "last_name", "middle_name", "full_name", "fio",
    "username", "from", "from_id", "actor", "actor_id", "sender", "sender_id",
    "phone", "phone_number", "email", "address", "passport", "inn", "snils",
    "id", "user_id", "chat_id", "date", "date_unixtime", "birth_date",
    "file", "photo", "thumbnail", "media", "link", "url", "token", "password",
    "latitude", "longitude", "location", "contact", "contact_information",
    "имя", "фамилия", "отчество", "фио", "телефон", "адрес", "паспорт", "инн", "снилс",
}


class Redactor:
    def __init__(self):
        from natasha import Segmenter, NewsEmbedding, NewsNERTagger, Doc
        self.Doc = Doc
        self.segmenter = Segmenter()
        self.tagger = NewsNERTagger(NewsEmbedding())

    def clean(self, text):
        if not text.strip():
            return text
        # NER видит исходный контекст; затем добавляем совпадения правил.
        spans = []
        # Обрабатываем абзацы независимо, сохраняя переносы исходного текста.
        offset = 0
        for line in text.splitlines(keepends=True):
            if line.strip():
                doc = self.Doc(line)
                doc.segment(self.segmenter)
                doc.tag_ner(self.tagger)
                spans.extend((offset+s.start, offset+s.stop, s.type) for s in doc.spans)
            offset += len(line)
        for label, pattern in RULES:
            spans.extend((m.start(), m.end(), label) for m in pattern.finditer(text))
        # Объединение пересекающихся интервалов — чтобы не оставить кусок ПДн.
        merged = []
        for start, end, label in sorted(spans):
            if merged and start < merged[-1][1]:
                a, b, old = merged[-1]
                merged[-1] = (a, max(b, end), old if old == label else "PII")
            else:
                merged.append((start, end, label))
        for start, end, label in reversed(merged):
            text = text[:start] + "[" + label + "]" + text[end:]
        return text


def telegram_text(value):
    if isinstance(value, str):
        return value
    if isinstance(value, list):
        return "".join(telegram_text(x) for x in value)
    if isinstance(value, dict):
        return telegram_text(value.get("text", ""))
    return ""


def json_text(data, redact):
    # Telegram Desktop: сохраняем только текст и условные номера авторов.
    if isinstance(data, dict) and isinstance(data.get("messages"), list):
        authors = {}
        lines = []
        for msg in data["messages"]:
            if not isinstance(msg, dict) or msg.get("type", "message") != "message":
                continue
            content = telegram_text(msg.get("text", ""))
            if not content.strip():
                continue
            author = str(msg.get("from_id") or msg.get("from") or "unknown")
            number = authors.setdefault(author, len(authors) + 1)
            lines.append(f"Участник {number}: {redact(content)}")
        return "\n\n".join(lines)
    # Остальные JSON: метаданные с известными личными полями удаляем,
    # неизвестные поля и строки также пропускаем через распознавание.
    def walk(value):
        if isinstance(value, dict):
            out = {}
            for key, v in value.items():
                clean_key = redact(str(key))
                if clean_key in out:
                    clean_key += f"_{len(out)}"
                out[clean_key] = "[PII]" if str(key).casefold() in PRIVATE_KEYS else walk(v)
            return out
        if isinstance(value, list):
            return [walk(v) for v in value]
        if isinstance(value, str):
            return redact(value)
        if isinstance(value, (int, float)) and not isinstance(value, bool):
            return redact(str(value))
        return value
    return json.dumps(walk(data), ensure_ascii=False, indent=2)


def process(path, redact):
    suffix = path.suffix.lower()
    if suffix == ".docx":
        from docx import Document
        doc = Document(path)
        blocks = [p.text for p in doc.paragraphs]
        for table in doc.tables:
            for row in table.rows:
                blocks.append(" | ".join(cell.text for cell in row.cells))
        return redact("\n".join(blocks))
    raw = path.read_text(encoding="utf-8-sig")
    if suffix == ".json":
        return json_text(json.loads(raw), redact)
    if suffix == ".jsonl":
        return "\n\n".join(json_text(json.loads(line), redact)
                            for line in raw.splitlines() if line.strip())
    if suffix == ".csv":
        try:
            dialect = csv.Sniffer().sniff(raw[:8192], delimiters=",;\t")
        except csv.Error:
            dialect = csv.excel
        rows = list(csv.reader(raw.splitlines(keepends=True), dialect))
        if not rows:
            return ""
        headers = rows[0]
        private = {i for i, name in enumerate(headers) if name.strip().casefold() in PRIVATE_KEYS}
        return "\n".join(" | ".join("[PII]" if i in private and n else redact(cell)
                                     for i, cell in enumerate(row))
                         for n, row in enumerate(rows))
    return redact(raw)


def main():
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("input", type=Path, help="файл или папка")
    parser.add_argument("output", type=Path, help="новая папка для результатов")
    args = parser.parse_args()
    src, dst = args.input.resolve(), args.output.resolve()
    if not src.exists() or not (src.is_file() or src.is_dir()):
        parser.error("Не найден источник.")
    if dst.exists() or (src.is_dir() and dst.is_relative_to(src)):
        parser.error("Выходная папка должна быть новой и вне исходной папки.")
    candidates = [src] if src.is_file() else sorted(p for p in src.rglob("*") if p.is_file())
    files = [p for p in candidates if not p.is_symlink() and p.suffix.lower() in SUPPORTED]
    skipped = len(candidates) - len(files)
    if not files:
        parser.error("Нет поддерживаемых файлов.")
    try:
        redact = Redactor().clean
        probe = redact("Иван Иванович Иванов, телефон +7 900 123-45-67, test@example.com")
        if "Иванов" in probe or "900 123" in probe or "test@example.com" in probe:
            raise RuntimeError("Проверка детектора не прошла")
    except Exception as exc:
        print(f"Не удалось запустить детектор ({type(exc).__name__}). Результаты не созданы.",
              file=sys.stderr)
        return 1
    dst.mkdir(parents=True, mode=0o700)
    failures = 0
    for i, path in enumerate(files, 1):
        try:
            result = process(path, redact)
            # Не копируем исходные имена, EXIF, вложения и другие метаданные.
            (dst / f"document_{i:05d}.txt").write_text(result, encoding="utf-8")
        except Exception as exc:
            failures += 1
            print(f"Файл #{i}: ошибка {type(exc).__name__}", file=sys.stderr)
    print(f"Обработано: {len(files)-failures}; ошибок: {failures}; пропущено: {skipped}.")
    print("Перед передачей проверьте каждый результат вручную; исходники не отправляйте.")
    return int(bool(failures or skipped))


if __name__ == "__main__":
    sys.exit(main())
