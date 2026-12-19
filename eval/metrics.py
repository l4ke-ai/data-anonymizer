"""Метрики: утечки по наличию строки, полнота и точность по смещениям, лишняя маскировка."""

import re
import time
from collections import Counter, defaultdict
from collections.abc import Callable, Iterable
from dataclasses import dataclass, field

from anonymizer.spans import Span, apply_spans, merge_spans
from eval.labels import label_matches

Detect = Callable[[str], list[Span]]

_INVISIBLE = dict.fromkeys(map(ord, "\u00ad\u200b\u200c\u200d\u2060\ufeff"))
_CONTEXT = 40


@dataclass(frozen=True)
class Document:
    """Текст и эталонная разметка в его координатах."""

    doc_id: str
    text: str
    gold: tuple[Span, ...]


def _always(_text: str) -> bool:
    return True


@dataclass(frozen=True)
class Candidate:
    """Кандидат отдаёт спаны в координатах исходного текста, без объединения.

    external: текст уходит во внешнюю модель, допустима только синтетика.
    covers: для кэшированных ответов LLM — есть ли ответ на этот текст.
    """

    name: str
    detect: Detect
    external: bool = False
    covers: Callable[[str], bool] = _always
    timed_detect: Callable[[str], tuple[list[Span], float]] | None = None


@dataclass(frozen=True)
class Leak:
    doc_id: str
    label: str
    value: str
    context: str


@dataclass
class Tally:
    """Счётчики одного кандидата на одном наборе данных."""

    docs: int = 0
    docs_with_leak: int = 0
    clean_docs: int = 0
    clean_docs_modified: int = 0
    clean_chars: int = 0
    clean_chars_masked: int = 0
    seconds: float = 0.0
    masked_chars: int = 0
    masked_non_pii_chars: int = 0
    gold: Counter[str] = field(default_factory=Counter)
    leaked: Counter[str] = field(default_factory=Counter)
    found_any: Counter[str] = field(default_factory=Counter)
    fully_masked: Counter[str] = field(default_factory=Counter)
    partially_masked: Counter[str] = field(default_factory=Counter)
    found_label: Counter[str] = field(default_factory=Counter)
    predicted: Counter[str] = field(default_factory=Counter)
    correct_any: Counter[str] = field(default_factory=Counter)
    correct_label: Counter[str] = field(default_factory=Counter)
    leaks: list[Leak] = field(default_factory=list)


def normalize(text: str) -> str:
    """Регистр, невидимые символы и любые пробелы не должны прятать утечку."""
    return " ".join(text.translate(_INVISIBLE).casefold().split())


def _count(value: str, text: str) -> int:
    return len(re.findall(rf"(?<!\w){re.escape(value)}(?!\w)", text))


def find_leaks(doc: Document, redacted: str) -> list[Span]:
    """Эталонные спаны, значение которых осталось в выходном тексте.

    Значение считается утёкшим, если в выходе оно встречается чаще, чем в исходном
    тексте с вырезанной разметкой: так короткие значения вроде номера дома "5" не
    засчитываются из-за посторонних "5" в документе.
    """
    background = normalize(apply_spans(doc.text, merge_spans(doc.gold)))
    output = normalize(redacted)
    by_value: defaultdict[str, list[Span]] = defaultdict(list)
    for span in doc.gold:
        by_value[normalize(doc.text[span.start : span.end])].append(span)
    leaked: list[Span] = []
    for value, spans in by_value.items():
        extra = _count(value, output) - _count(value, background)
        leaked.extend(spans[: max(0, extra)])
    return leaked


def _overlaps(a: Span, b: Span) -> bool:
    return a.start < b.end and b.start < a.end


def _positions(spans: Iterable[Span]) -> set[int]:
    return {i for span in spans for i in range(span.start, span.end)}


def _context(text: str, span: Span) -> str:
    left = text[max(0, span.start - _CONTEXT) : span.start]
    right = text[span.end : span.end + _CONTEXT]
    return " ".join(f"{left}«{text[span.start : span.end]}»{right}".split())


def _predict(candidate: Candidate, text: str) -> tuple[list[Span], str, float]:
    started = time.perf_counter()
    if candidate.timed_detect is None:
        predicted = candidate.detect(text)
        elapsed = time.perf_counter() - started
    else:
        predicted, elapsed = candidate.timed_detect(text)
    started = time.perf_counter()
    redacted = apply_spans(text, merge_spans(predicted))
    return predicted, redacted, elapsed + time.perf_counter() - started


def evaluate(candidate: Candidate, docs: Iterable[Document]) -> Tally:
    tally = Tally()
    for doc in docs:
        if not candidate.covers(doc.text):
            continue
        predicted, redacted, elapsed = _predict(candidate, doc.text)
        tally.seconds += elapsed
        tally.docs += 1

        leaked = find_leaks(doc, redacted)
        tally.docs_with_leak += bool(leaked)
        for span in leaked:
            tally.leaked[span.label] += 1
            value = doc.text[span.start : span.end]
            tally.leaks.append(Leak(doc.doc_id, span.label, value, _context(doc.text, span)))

        for gold in doc.gold:
            hits = [p for p in predicted if _overlaps(gold, p)]
            tally.gold[gold.label] += 1
            tally.found_any[gold.label] += bool(hits)
            tally.found_label[gold.label] += any(label_matches(gold.label, p.label) for p in hits)

        for pred in predicted:
            hits = [g for g in doc.gold if _overlaps(g, pred)]
            tally.predicted[pred.label] += 1
            tally.correct_any[pred.label] += bool(hits)
            tally.correct_label[pred.label] += any(label_matches(g.label, pred.label) for g in hits)

        covered = _positions(predicted)
        for gold in doc.gold:
            inside = sum(i in covered for i in range(gold.start, gold.end))
            if inside == gold.end - gold.start:
                tally.fully_masked[gold.label] += 1
            elif inside:
                tally.partially_masked[gold.label] += 1

        if not doc.gold:
            tally.clean_docs += 1
            tally.clean_docs_modified += bool(covered)
            tally.clean_chars += len(doc.text)
            tally.clean_chars_masked += len(covered)

        masked = covered
        tally.masked_chars += len(masked)
        tally.masked_non_pii_chars += len(masked - _positions(doc.gold))
    return tally
