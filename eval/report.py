"""Таблицы метрик: CSV для машин, markdown для людей."""

import csv
from collections.abc import Sequence
from pathlib import Path

from eval.metrics import Tally

Row = dict[str, str | int | float]
TOTAL = "ALL"


def _ratio(part: int, whole: int) -> float:
    return round(part / whole, 4) if whole else 0.0


def summary_row(candidate: str, dataset: str, tally: Tally) -> Row:
    gold, leaked = sum(tally.gold.values()), sum(tally.leaked.values())
    predicted = sum(tally.predicted.values())
    return {
        "candidate": candidate,
        "dataset": dataset,
        "docs": tally.docs,
        "gold": gold,
        "leak_rate": _ratio(leaked, gold),
        "docs_with_leak": _ratio(tally.docs_with_leak, tally.docs),
        "recall_any": _ratio(sum(tally.found_any.values()), gold),
        "recall_full": _ratio(sum(tally.fully_masked.values()), gold),
        "partially_masked": _ratio(sum(tally.partially_masked.values()), gold),
        "recall_label": _ratio(sum(tally.found_label.values()), gold),
        "precision_any": _ratio(sum(tally.correct_any.values()), predicted),
        "precision_label": _ratio(sum(tally.correct_label.values()), predicted),
        "over_masking": _ratio(tally.masked_non_pii_chars, tally.masked_chars),
        "clean_docs": tally.clean_docs,
        "clean_docs_modified": _ratio(tally.clean_docs_modified, tally.clean_docs),
        "clean_chars_masked": _ratio(tally.clean_chars_masked, tally.clean_chars),
        "docs_per_sec": round(tally.docs / tally.seconds, 1) if tally.seconds else 0.0,
    }


def gold_rows(candidate: str, dataset: str, tally: Tally) -> list[Row]:
    """Полнота и утечки по типу эталона."""
    return [
        {
            "candidate": candidate,
            "dataset": dataset,
            "gold_label": label,
            "gold": total,
            "leak_rate": _ratio(tally.leaked[label], total),
            "recall_any": _ratio(tally.found_any[label], total),
            "recall_full": _ratio(tally.fully_masked[label], total),
            "partially_masked": _ratio(tally.partially_masked[label], total),
            "recall_label": _ratio(tally.found_label[label], total),
        }
        for label, total in sorted(tally.gold.items())
    ]


def predicted_rows(candidate: str, dataset: str, tally: Tally) -> list[Row]:
    """Точность по метке кандидата."""
    return [
        {
            "candidate": candidate,
            "dataset": dataset,
            "predicted_label": label,
            "predicted": total,
            "precision_any": _ratio(tally.correct_any[label], total),
            "precision_label": _ratio(tally.correct_label[label], total),
        }
        for label, total in sorted(tally.predicted.items())
    ]


def leak_rows(candidate: str, dataset: str, tally: Tally) -> list[Row]:
    return [
        {
            "candidate": candidate,
            "dataset": dataset,
            "doc_id": leak.doc_id,
            "label": leak.label,
            "value": leak.value,
            "context": leak.context,
        }
        for leak in tally.leaks
    ]


def write_csv(path: Path, rows: Sequence[Row]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as stream:
        if rows:
            writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
            writer.writeheader()
            writer.writerows(rows)


def markdown_table(rows: Sequence[Row]) -> str:
    if not rows:
        return "_нет данных_\n"
    header = list(rows[0])
    lines = ["| " + " | ".join(header) + " |", "|" + " --- |" * len(header)]
    for row in rows:
        cells = (str(row[key]).replace("|", "\\|") for key in header)
        lines.append("| " + " | ".join(cells) + " |")
    return "\n".join(lines) + "\n"
