"""Контроль регрессий: сравнение метрик с зафиксированным baseline."""

import json
from collections.abc import Sequence
from pathlib import Path
from typing import Any

from eval.report import Row

# Метрика -> направление: «max» не должна вырасти, «min» не должна упасть.
SUMMARY_METRICS = {
    "leak_rate": "max",
    "over_masking": "max",
    "recall_any": "min",
    "recall_full": "min",
    "precision_any": "min",
}
DEFAULT_TOLERANCE = {"summary": 0.005, "by_gold": 0.02}


def snapshot(summary: Sequence[Row], by_gold: Sequence[Row]) -> dict[str, dict[str, float]]:
    """Только детерминированные метрики: скорость в baseline не попадает."""
    return {
        "summary": {
            f"{r['candidate']}/{r['dataset']}/{metric}": float(r[metric])
            for r in summary
            for metric in SUMMARY_METRICS
        },
        "by_gold": {
            f"{r['candidate']}/{r['dataset']}/{r['gold_label']}": float(r["leak_rate"])
            for r in by_gold
        },
    }


def write_baseline(path: Path, summary: Sequence[Row], by_gold: Sequence[Row]) -> None:
    data = {"tolerance": DEFAULT_TOLERANCE, **snapshot(summary, by_gold)}
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def compare(baseline: dict[str, Any], summary: Sequence[Row], by_gold: Sequence[Row]) -> list[str]:
    """Список нарушений; пустой список — регрессий нет.

    Пара из baseline, которой нет в текущем прогоне, тоже нарушение: иначе гейт
    молча перестаёт проверять удалённый кандидат или набор.
    """
    current = snapshot(summary, by_gold)
    tolerance = {**DEFAULT_TOLERANCE, **baseline.get("tolerance", {})}
    problems: list[str] = []
    for group, expected in (("summary", baseline["summary"]), ("by_gold", baseline["by_gold"])):
        for key, was in expected.items():
            now = current[group].get(key)
            if now is None:
                problems.append(f"{key}: нет в текущем прогоне")
                continue
            tol = tolerance[group]
            direction = (
                SUMMARY_METRICS.get(key.rsplit("/", 1)[-1], "max") if group == "summary" else "max"
            )
            if direction == "max" and now > was + tol:
                problems.append(f"{key}: {was} -> {now} (допуск +{tol})")
            if direction == "min" and now < was - tol:
                problems.append(f"{key}: {was} -> {now} (допуск -{tol})")
    return problems


def check_baseline(path: Path, summary: Sequence[Row], by_gold: Sequence[Row]) -> list[str]:
    baseline = json.loads(path.read_text(encoding="utf-8"))
    return compare(baseline, summary, by_gold)
