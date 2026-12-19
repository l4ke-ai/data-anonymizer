"""Пакетная обработка: выбор файлов и запись результатов."""

from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path

from anonymizer.audit import Audit
from anonymizer.readers import Reader
from anonymizer.redactor import Redact


@dataclass(frozen=True)
class Report:
    processed: int
    failed: int
    # Номер документа и названия признаков (без самих значений): проверить вручную.
    suspicious: tuple[tuple[int, tuple[str, ...]], ...] = ()


def collect_files(source: Path, readers: Mapping[str, Reader]) -> tuple[list[Path], int]:
    """Возвращает поддерживаемые файлы и число пропущенных (включая симлинки)."""
    candidates = (
        [source] if source.is_file() else sorted(p for p in source.rglob("*") if p.is_file())
    )
    files = [p for p in candidates if not p.is_symlink() and p.suffix.lower() in readers]
    return files, len(candidates) - len(files)


@dataclass(frozen=True)
class Processing:
    """Чем обрабатывать файлы: читатели, обезличивание, реакция на ошибку, необязательный аудит."""

    readers: Mapping[str, Reader]
    redact: Redact
    on_error: Callable[[int, Exception], None]
    audit: Audit | None = None


def process_files(files: Sequence[Path], destination: Path, processing: Processing) -> Report:
    """Пишет document_NNNNN.txt: исходные имена и метаданные не копируются."""
    destination.mkdir(parents=True, mode=0o700)
    failed = 0
    suspicious: list[tuple[int, tuple[str, ...]]] = []
    for number, path in enumerate(files, 1):
        try:
            result = processing.readers[path.suffix.lower()].read(path, processing.redact)
            (destination / f"document_{number:05d}.txt").write_text(result, encoding="utf-8")
            if processing.audit is not None:
                reasons = _audited(processing.audit, result)
                if reasons:
                    suspicious.append((number, reasons))
        except Exception as error:  # один битый файл не останавливает пакет
            failed += 1
            processing.on_error(number, error)
    return Report(len(files) - failed, failed, tuple(suspicious))


def _audited(audit: Audit, result: str) -> tuple[str, ...]:
    try:
        return tuple(audit(result))
    except Exception:  # сбой проверки не должен выглядеть как «чисто»
        return ("audit-failed",)
