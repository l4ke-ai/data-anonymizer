import tempfile
import unittest
from pathlib import Path

from anonymizer.spans import Span
from eval.labels import label_matches
from eval.metrics import Candidate, Document, evaluate, find_leaks, normalize
from eval.report import Row, gold_rows, markdown_table, summary_row, write_csv


def doc(text, *values):
    """Эталон по подстрокам: (значение, метка)."""
    gold = []
    for value, label in values:
        start = text.index(value)
        gold.append(Span(start, start + len(value), label))
    return Document("d1", text, tuple(gold))


def fixed(*spans):
    return Candidate("fixed", lambda _text: list(spans))


class LeakTests(unittest.TestCase):
    def test_masked_value_does_not_leak(self):
        d = doc("Звонить Ивану: 89001234567", ("89001234567", "PHONE"))
        self.assertEqual(find_leaks(d, "Звонить Ивану: [PHONE]"), [])

    def test_value_left_in_output_leaks(self):
        d = doc("Звонить Ивану: 89001234567", ("89001234567", "PHONE"))
        self.assertEqual(find_leaks(d, d.text), list(d.gold))

    def test_short_value_present_elsewhere_is_not_a_leak(self):
        d = doc("Дом 5, этаж 5.", ("5", "HOUSE"))
        self.assertEqual(find_leaks(d, "Дом [ADDRESS], этаж 5."), [])
        self.assertEqual(len(find_leaks(d, d.text)), 1)

    def test_whitespace_case_and_zero_width_do_not_hide_leak(self):
        d = doc("Иван\nПетров", ("Иван\nПетров", "PERSON"))
        self.assertEqual(len(find_leaks(d, "ИВАН  пет\u200bров")), 1)
        self.assertEqual(normalize(" A\u00adb\n c "), "ab c")

    def test_substring_of_longer_word_is_not_a_leak(self):
        d = doc("Иван Иванович", ("Иван", "FIRST_NAME"))
        self.assertEqual(find_leaks(d, "[PER] Иванович"), [])


class ScoreTests(unittest.TestCase):
    def test_recall_precision_and_over_masking(self):
        d = doc("Анна, ИНН 123456789012, Москва", ("Анна", "FIRST_NAME"), ("123456789012", "INN"))
        anna, inn, moscow = d.gold[0], d.gold[1], Span(24, 30, "LOC")
        predicted = fixed(Span(anna.start, anna.end, "LOC"), Span(inn.start, inn.end, "ID"), moscow)
        tally = evaluate(predicted, [d])
        row = summary_row("fixed", "unit", tally)
        self.assertEqual(row["leak_rate"], 0.0)
        self.assertEqual(row["recall_any"], 1.0)
        self.assertEqual(row["recall_label"], 0.5)  # Анна помечена LOC
        self.assertEqual(row["precision_any"], round(2 / 3, 4))
        self.assertEqual(row["precision_label"], round(1 / 3, 4))
        self.assertEqual(row["over_masking"], round(6 / 22, 4))

    def test_full_partial_and_no_coverage_of_gold(self):
        d = doc(
            "Анна Петрова, 89001234567, a@b.invalid",
            ("Анна Петрова", "PERSON"),
            ("89001234567", "PHONE"),
            ("a@b.invalid", "EMAIL"),
        )
        person, phone, _email = d.gold
        tally = evaluate(
            fixed(
                Span(person.start, person.end, "PER"), Span(phone.start, phone.start + 3, "PHONE")
            ),
            [d],
        )
        row = summary_row("fixed", "unit", tally)
        self.assertEqual(row["recall_full"], round(1 / 3, 4))
        self.assertEqual(row["partially_masked"], round(1 / 3, 4))
        self.assertEqual(row["recall_any"], round(2 / 3, 4))
        by_label = {r["gold_label"]: r for r in gold_rows("fixed", "unit", tally)}
        self.assertEqual(by_label["PHONE"]["partially_masked"], 1.0)
        self.assertEqual(by_label["PERSON"]["recall_full"], 1.0)

    def test_leak_examples_and_doc_share(self):
        d = doc("Почта a@b.invalid", ("a@b.invalid", "EMAIL"))
        tally = evaluate(fixed(), [d, d])
        self.assertEqual(tally.docs_with_leak, 2)
        self.assertEqual(tally.leaks[0].value, "a@b.invalid")
        self.assertIn("«a@b.invalid»", tally.leaks[0].context)
        self.assertEqual(gold_rows("fixed", "unit", tally)[0]["leak_rate"], 1.0)

    def test_unknown_gold_label_fails_loudly(self):
        self.assertTrue(label_matches("PASSPORT", "DOCUMENT"))
        self.assertTrue(label_matches("CUSTOM", "CUSTOM"))
        with self.assertRaises(KeyError):
            label_matches("CUSTOM", "PER")


class ReportTests(unittest.TestCase):
    def test_csv_and_markdown(self):
        rows: list[Row] = [{"candidate": "a|b", "leak_rate": 0.5}]
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "out" / "s.csv"
            write_csv(path, rows)
            self.assertEqual(path.read_text(encoding="utf-8").splitlines()[1], "a|b,0.5")
        self.assertIn("a\\|b", markdown_table(rows))


class CleanDocTests(unittest.TestCase):
    def test_clean_documents_and_characters_are_counted_separately(self):
        result = summary_row(
            "fixed",
            "clean",
            evaluate(
                fixed(Span(0, 2, "NAME")),
                [
                    Document("a", "hello", ()),
                    Document("b", "world", ()),
                ],
            ),
        )
        self.assertEqual(result["clean_docs"], 2)
        self.assertEqual(result["clean_docs_modified"], 1.0)
        self.assertEqual(result["clean_chars_masked"], 0.4)
