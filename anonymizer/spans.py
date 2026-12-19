"""Найденные фрагменты: объединение пересечений и замена на метки."""

from collections.abc import Iterable
from dataclasses import dataclass

from anonymizer.labels import EMAIL, IDENTIFIER, MIXED, TELEGRAM, URL

MIXED_LABEL = MIXED
# Общая метка для длинных номеров: уступает более точной метке, которая её накрывает.
FALLBACK_LABEL = IDENTIFIER
_INSIDE_EMAIL = frozenset({URL, TELEGRAM})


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
            label = _merged_label(last, span)
            merged[-1] = Span(last.start, max(last.end, span.end), label)
        else:
            merged.append(span)
    return merged


def _merged_label(last: Span, span: Span) -> str:
    # last.start <= span.start: спаны отсортированы.
    if last.label == span.label:
        return last.label
    if span.label == FALLBACK_LABEL and span.end <= last.end:
        return last.label
    if last.label == FALLBACK_LABEL and span.start == last.start and span.end >= last.end:
        return span.label
    # Адрес сайта или ник внутри e-mail: «name (at) example.com» остаётся EMAIL.
    if last.label == EMAIL and span.label in _INSIDE_EMAIL and span.end <= last.end:
        return last.label
    return MIXED_LABEL


def apply_spans(text: str, spans: Iterable[Span]) -> str:
    """Заменяет непересекающиеся отсортированные интервалы на [МЕТКА]."""
    parts: list[str] = []
    cursor = 0
    for span in spans:
        parts.append(text[cursor : span.start])
        parts.append(f"[{span.label}]")
        cursor = span.end
    parts.append(text[cursor:])
    return "".join(parts)
