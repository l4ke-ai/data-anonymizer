"""Судебная выборка: фильтр и вставки проверяются на вымышленных текстах."""

import tempfile
import unittest
from pathlib import Path

from eval.courts import MAX_CHARS, MIN_CHARS, build_documents, load_courts, select_texts

BODY = "Вымышленное описание хода заседания без реальных лиц. " * 40


def _row(article: str, marker: str = "") -> tuple[str, str]:
    return article, marker + BODY


class SelectTextsTest(unittest.TestCase):
    def test_matches_by_article_or_keyword(self) -> None:
        rows = [
            _row("ст.328 ч.1 УК РФ"),
            _row("ст.158 ч.2 УК РФ", "Подсудимый военнослужащий. "),
            _row("ст.158 ч.2 УК РФ", "Кража велосипеда. "),
        ]
        texts, stats = select_texts(iter(rows), seed=1)
        self.assertEqual((stats.total, stats.matched, len(texts)), (3, 2, 2))

    def test_article_pattern_ignores_neighbouring_numbers(self) -> None:
        texts, stats = select_texts(iter([_row("ст.3281 ч.1"), _row("ст.3280")]), seed=1)
        self.assertEqual((stats.matched, texts), (0, []))

    def test_article_range_boundaries(self) -> None:
        inside = [f"ст.{n} ч.1 УК РФ" for n in (328, 332, 335, 339)]
        outside = [f"ст.{n} ч.1 УК РФ" for n in (327, 329, 331, 340)]
        rows = [_row(a, f"Дело {a}. ") for a in inside + outside]
        _, stats = select_texts(iter(rows), seed=1)
        self.assertEqual(stats.matched, len(inside))

    def test_drops_duplicates_and_short_texts(self) -> None:
        rows = [_row("ст.328"), _row("ст.328"), ("ст.328", "Коротко. " * 3)]
        texts, stats = select_texts(iter(rows), seed=1)
        self.assertEqual(stats.duplicates, 1)
        self.assertEqual(stats.out_of_length, 1)
        self.assertEqual(len(texts), 1)
        self.assertGreater(MIN_CHARS, len("Коротко. " * 3))

    def test_long_text_is_cut_at_word_boundary(self) -> None:
        texts, _ = select_texts(iter([("ст.328", "слово " * 5000)]), seed=1)
        self.assertLessEqual(len(texts[0]), MAX_CHARS)
        self.assertTrue(texts[0].endswith("слово"))

    def test_seed_and_limit(self) -> None:
        rows = [_row("ст.328", f"Дело {i}. ") for i in range(20)]
        first, _ = select_texts(iter(rows), seed=4, limit=5)
        again, _ = select_texts(iter(rows), seed=4, limit=5)
        other, _ = select_texts(iter(rows), seed=5, limit=5)
        self.assertEqual(first, again)
        self.assertEqual(len(first), 5)
        self.assertNotEqual(first, other)


class BuildDocumentsTest(unittest.TestCase):
    def test_gold_points_at_inserted_values_only(self) -> None:
        text = "Выдуманное решение. " * 60
        documents = build_documents([text] * 40, seed=2026)
        labels = set()
        for doc in documents:
            start = doc.text.index(text)
            for span in doc.gold:
                labels.add(span.label)
                self.assertTrue(doc.text[span.start : span.end].strip())
                self.assertTrue(span.end <= start or span.start >= start + len(text))
        self.assertIn("DOC_NUMBER", labels)
        self.assertIn("LAST_NAME", labels)

    def test_ids_do_not_expose_source_records(self) -> None:
        self.assertEqual(build_documents(["Выдуманное решение."], 1)[0].doc_id, "court-0000")

    def test_deterministic(self) -> None:
        self.assertEqual(build_documents(["Текст."] * 5, 3), build_documents(["Текст."] * 5, 3))


try:
    import pyarrow as pa
    import pyarrow.parquet as pq
except ImportError:  # pyarrow нужен только для оценки
    pa = None


@unittest.skipIf(pa is None, "pyarrow не установлен")
class LoadCourtsTest(unittest.TestCase):
    def test_reads_parquet_in_batches(self) -> None:
        rows = [_row("ст.328", f"Дело {i}. ") for i in range(6)]
        table = pa.table({"offense_article": [r[0] for r in rows], "text": [r[1] for r in rows]})
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "fake.parquet"
            pq.write_table(table, path)
            documents, stats = load_courts(path, seed=1, limit=4)
        self.assertEqual((stats.total, len(documents)), (6, 4))


if __name__ == "__main__":
    unittest.main()
