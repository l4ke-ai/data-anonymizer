"""Пакетная обработка: выбор файлов и запись результатов."""

from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path

from anonymizer.readers import Reader
from anonymizer.redactor import Redact


@dataclass(frozen=True)
class Report:
    processed: int
    failed: int


def collect_files(source: Path, readers: Mapping[str, Reader]) -> tuple[list[Path], int]:
    """Возвращает поддерживаемые файлы и число пропущенных (включая симлинки)."""
    candidates = (
        [source] if source.is_file() else sorted(p for p in source.rglob("*") if p.is_file())
    )
    files = [p for p in candidates if not p.is_symlink() and p.suffix.lower() in readers]
    return files, len(candidates) - len(files)


def process_files(
    files: Sequence[Path],
    destination: Path,
    readers: Mapping[str, Reader],
    redact: Redact,
    on_error: Callable[[int, Exception], None],
) -> Report:
    """Пишет document_NNNNN.txt: исходные имена и метаданные не копируются."""
    destination.mkdir(parents=True, mode=0o700)
    failed = 0
    for number, path in enumerate(files, 1):
        try:
            result = readers[path.suffix.lower()].read(path, redact)
            (destination / f"document_{number:05d}.txt").write_text(result, encoding="utf-8")
        except Exception as error:  # один битый файл не останавливает пакет
            failed += 1
            on_error(number, error)
    return Report(processed=len(files) - failed, failed=failed)
