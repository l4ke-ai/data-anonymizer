import random
import unittest
from collections.abc import Iterable

from anonymizer.spans import Span, apply_spans


def reference_apply_spans(text: str, spans: Iterable[Span]) -> str:
    """Прежняя реализация (замена с конца): эталон для проверки эквивалентности."""
    for span in reversed(list(spans)):
        text = f"{text[: span.start]}[{span.label}]{text[span.end :]}"
    return text


ALPHABET = "аб ßX\n\u200b😀e\u0301z-,."


def random_case(rng: random.Random) -> tuple[str, list[Span]]:
    text = "".join(rng.choice(ALPHABET) for _ in range(rng.randint(0, 60)))
    spans: list[Span] = []
    cursor = 0
    while cursor <= len(text) and rng.random() < 0.8:
        start = rng.randint(cursor, min(len(text), cursor + 5))
        end = rng.randint(start, min(len(text), start + 6))  # включая пустые и соседние
        spans.append(Span(start, end, rng.choice(("PER", "PHONE", "ID"))))
        cursor = end
    return text, spans


class ApplySpansTests(unittest.TestCase):
    def test_empty_spans_keep_text(self):
        self.assertEqual(apply_spans("абв", []), "абв")
        self.assertEqual(apply_spans("", []), "")

    def test_adjacent_spans(self):
        spans = [Span(0, 2, "A"), Span(2, 4, "B"), Span(4, 5, "C")]
        self.assertEqual(apply_spans("abcde", spans), "[A][B][C]")

    def test_span_at_edges_and_whole_text(self):
        self.assertEqual(apply_spans("abc", [Span(0, 3, "X")]), "[X]")
        self.assertEqual(apply_spans("abc", [Span(1, 2, "X")]), "a[X]c")

    def test_unicode_is_counted_in_code_points(self):
        text = "ßX 😀 e\u0301!"
        spans = [Span(0, 2, "A"), Span(3, 4, "B"), Span(5, 7, "C")]
        self.assertEqual(apply_spans(text, spans), "[A] [B] [C]!")

    def test_accepts_generator(self):
        spans = (span for span in (Span(0, 1, "A"), Span(2, 3, "B")))
        self.assertEqual(apply_spans("abc", spans), "[A]b[B]")

    def test_equivalent_to_reference_on_random_input(self):
        rng = random.Random(2026)  # noqa: S311  (детерминированные тестовые данные)
        for _ in range(2000):
            text, spans = random_case(rng)
            with self.subTest(text=text, spans=spans):
                self.assertEqual(apply_spans(text, spans), reference_apply_spans(text, spans))
                self.assertEqual(
                    apply_spans(text, iter(spans)), reference_apply_spans(text, iter(spans))
                )
