"""Военная выборка: фильтр и вставки проверяются на вымышленных текстах, без исходных данных."""

import tempfile
import unittest
from pathlib import Path

from eval.military import MAX_CHARS, MIN_CHARS, build_documents, load_military, select_texts

PAD = " Вымышленный текст для проверки длины фильтра. " * 3


def _pair(topic: str, answer: str = "Ответ про выдуманную ситуацию.") -> tuple[str, str]:
    return topic + PAD, answer + PAD


class SelectTextsTest(unittest.TestCase):
    def test_keeps_only_topic_pairs(self) -> None:
        pairs = [_pair("Как получить отсрочку от призыва?"), _pair("Как оформить аренду квартиры?")]
        texts, stats = select_texts(pairs, seed=1)
        self.assertEqual(stats.total, 2)
        self.assertEqual(stats.matched, 1)
        self.assertEqual(len(texts), 1)

    def test_drops_duplicate_questions(self) -> None:
        pair = _pair("Пришла повестка в военкомат, что делать?")
        texts, stats = select_texts([pair, pair, (pair[0].upper(), pair[1])], seed=1)
        self.assertEqual(stats.duplicates, 2)
        self.assertEqual(len(texts), 1)

    def test_counts_texts_out_of_length(self) -> None:
        short = ("Отсрочка от призыва?", "Да." + PAD)
        long = ("Отсрочка от призыва " + "x" * MAX_CHARS, "Да." + PAD)
        _, stats = select_texts([short, long], seed=1)
        self.assertEqual(stats.out_of_length, 2)
        self.assertEqual(stats.taken, 0)
        self.assertGreater(MIN_CHARS, len(short[0]))

    def test_same_seed_same_selection_and_limit(self) -> None:
        pairs = [_pair(f"Вопрос {i} про мобилизацию") for i in range(30)]
        first, _ = select_texts(pairs, seed=7, limit=10)
        again, _ = select_texts(pairs, seed=7, limit=10)
        other, _ = select_texts(pairs, seed=8, limit=10)
        self.assertEqual(first, again)
        self.assertEqual(len(first), 10)
        self.assertNotEqual(first, other)

    def test_alternates_question_and_answer(self) -> None:
        pairs = [_pair(f"Вопрос {i} про призыв", f"Ответ {i}") for i in range(4)]
        texts, _ = select_texts(pairs, seed=3)
        self.assertEqual(sum(t.startswith("Ответ") for t in texts), 2)


class BuildDocumentsTest(unittest.TestCase):
    def test_gold_offsets_point_at_inserted_values(self) -> None:
        texts = [f"Выдуманный вопрос {i} о призыве." for i in range(40)]
        documents = build_documents(texts, seed=2026)
        self.assertEqual(len(documents), 40)
        for doc in documents:
            self.assertTrue(doc.gold)
            for span in doc.gold:
                self.assertTrue(doc.text[span.start : span.end].strip())
            self.assertIn("о призыве.", doc.text)

    def test_source_text_is_not_labelled(self) -> None:
        doc = build_documents(["Выдуманный вопрос о призыве."], seed=1)[0]
        start = doc.text.index("Выдуманный вопрос")
        end = start + len("Выдуманный вопрос о призыве.")
        for span in doc.gold:
            self.assertTrue(span.end <= start or span.start >= end)

    def test_deterministic(self) -> None:
        texts = ["Выдуманный вопрос о призыве."] * 5
        self.assertEqual(build_documents(texts, 5), build_documents(texts, 5))

    def test_doc_ids_do_not_expose_source_records(self) -> None:
        doc = build_documents(["Выдуманный вопрос о призыве."], seed=1)[0]
        self.assertEqual(doc.doc_id, "military-0000")


try:
    import pyarrow as pa
    import pyarrow.parquet as pq
except ImportError:  # pyarrow нужен только для оценки
    pa = None


@unittest.skipIf(pa is None, "pyarrow не установлен")
class LoadMilitaryTest(unittest.TestCase):
    def test_reads_parquet_with_anchor_and_positive(self) -> None:
        pairs = [_pair(f"Вопрос {i} про отсрочку", f"Ответ {i}") for i in range(6)]
        table = pa.table({"anchor": [p[0] for p in pairs], "positive": [p[1] for p in pairs]})
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "fake.parquet"
            pq.write_table(table, path)
            documents, stats = load_military(path, seed=1, limit=4)
        self.assertEqual(stats.total, 6)
        self.assertEqual(len(documents), 4)


if __name__ == "__main__":
    unittest.main()
