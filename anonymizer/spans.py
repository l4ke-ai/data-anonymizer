"""Найденные фрагменты: объединение пересечений и замена на метки."""

from collections.abc import Iterable
from dataclasses import dataclass

MIXED_LABEL = "PII"


@dataclass(frozen=True, order=True)
class Span:
    """Полуинтервал [start, end) в исходном тексте с меткой типа."""

    start: int
    end: int
    label: str


def merge_spans(spans: Iterable[Span]) -> list[Span]:
    """Объединяет пересекающиеся интервалы, чтобы не оставить кусок ПДн."""
    merged: list[Span] = []
    for span in sorted(spans):
        if merged and span.start < merged[-1].end:
            last = merged[-1]
            label = last.label if last.label == span.label else MIXED_LABEL
            merged[-1] = Span(last.start, max(last.end, span.end), label)
        else:
            merged.append(span)
    return merged


def apply_spans(text: str, spans: Iterable[Span]) -> str:
    """Заменяет непересекающиеся отсортированные интервалы на [МЕТКА]."""
    for span in reversed(list(spans)):
        text = f"{text[: span.start]}[{span.label}]{text[span.end :]}"
    return text
