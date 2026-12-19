"""Локальное обезличивание текстов и Telegram JSON для передачи третьим лицам.

Установка (Python 3.10–3.12):
    python -m pip install natasha python-docx
Запуск:
    python anonymize.py input output
    python anonymize.py --rubert input output   # плюс модель rubert, см. requirements-rubert.txt
input — файл или папка с исходниками; output — новая папка.
Результат: пронумерованные TXT без исходных имён файлов и метаданных.
Поддержка: TXT, MD, CSV, JSON (включая экспорт Telegram), JSONL, DOCX.
Автоматическая обработка не гарантирует анонимность. Перед передачей
просмотрите результаты вручную. PDF, изображения и вложения не обрабатываются.
"""

import argparse
import functools
import sys
from collections.abc import Callable, Sequence
from pathlib import Path

from anonymizer.factory import build_redactor
from anonymizer.pipeline import Processing, collect_files, process_files
from anonymizer.readers import default_registry
from anonymizer.redactor import Redactor
from anonymizer.selfcheck import verify_audit, verify_detector


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument("input", type=Path, help="файл или папка")
    parser.add_argument("output", type=Path, help="новая папка для результатов")
    parser.add_argument(
        "--rubert",
        action="store_true",
        help="добавить модель rubert-base-pii-ner: меньше пропусков, медленнее в 10–20 раз; "
        "нужен pip install -r requirements-rubert.txt",
    )
    return parser


def report_error(number: int, error: Exception) -> None:
    # Только тип ошибки: текст исключения может содержать персональные данные.
    print(f"Файл #{number}: ошибка {type(error).__name__}", file=sys.stderr)


def main(
    argv: Sequence[str] | None = None,
    redactor_factory: Callable[[], Redactor] | None = None,
) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    source, destination = args.input.resolve(), args.output.resolve()
    if not source.exists() or not (source.is_file() or source.is_dir()):
        parser.error("Не найден источник.")
    if destination.exists() or (source.is_dir() and destination.is_relative_to(source)):
        parser.error("Выходная папка должна быть новой и вне исходной папки.")
    readers = default_registry()
    files, skipped = collect_files(source, readers)
    if not files:
        parser.error("Нет поддерживаемых файлов.")
    if redactor_factory is None:  # переданная фабрика сильнее флагов
        redactor_factory = functools.partial(
            build_redactor, optional=("rubert",) if args.rubert else ()
        )
    try:
        redactor = redactor_factory()
        redact, audit = redactor.clean, redactor.audit
        verify_detector(redact)
        verify_audit(audit)
    except Exception as error:
        print(
            f"Не удалось запустить детектор ({type(error).__name__}). Результаты не созданы.",
            file=sys.stderr,
        )
        return 1
    report = process_files(files, destination, Processing(readers, redact, report_error, audit))
    print(f"Обработано: {report.processed}; ошибок: {report.failed}; пропущено: {skipped}.")
    for number, reasons in report.suspicious:
        print(f"Документ #{number}: проверьте вручную ({', '.join(reasons)}).", file=sys.stderr)
    print("Перед передачей проверьте каждый результат вручную; исходники не отправляйте.")
    if report.failed or skipped:
        return 1
    return 2 if report.suspicious else 0
