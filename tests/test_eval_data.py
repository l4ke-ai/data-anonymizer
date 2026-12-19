import importlib.util
import json
import tempfile
import unittest
import zipfile
from pathlib import Path

from anonymizer.readers.docx_reader import DocxReader
from anonymizer.spans import Span
from eval.hard_cases import build_docx, docx_lost_values, hard_cases
from eval.labels import LABEL_MAP
from eval.loaders import (
    bio_spans,
    join_tokens,
    load_nerel,
    load_pii_benchmark,
    load_pii_synthetic_ru,
    load_ru_pii_synthetic,
)
from eval.synthetic import inflect
from tests.fakes import offline_redactor

HAS_FAKER = importlib.util.find_spec("faker") is not None


def assert_gold_consistent(test, docs):
    for doc in docs:
        for span in doc.gold:
            test.assertIn(span.label, LABEL_MAP, doc.doc_id)
            test.assertTrue(doc.text[span.start : span.end].strip(), doc.doc_id)


class InflectionTests(unittest.TestCase):
    def test_name_forms(self):
        cases = [
            (("Кузнецов", "gent", "last", False), "Кузнецова"),
            (("Кузнецова", "datv", "last", True), "Кузнецовой"),
            (("Кузнецова", "accs", "last", True), "Кузнецову"),
            (("Красильников", "ablt", "last", False), "Красильниковым"),
            (("Пётр", "datv", "first", False), "Пётру"),
            (("Василий", "gent", "first", False), "Василия"),
            (("Анастасия", "datv", "first", True), "Анастасии"),
            (("Ольга", "gent", "first", True), "Ольги"),
            (("Сергеевна", "ablt", "middle", True), "Сергеевной"),
            (("Ильич", "accs", "middle", False), "Ильича"),
            (("Любовь", "gent", "first", True), "Любовь"),
        ]
        for args, expected in cases:
            with self.subTest(args=args):
                self.assertEqual(inflect(*args), expected)


@unittest.skipUnless(HAS_FAKER, "faker из requirements-eval.txt не установлен")
class SyntheticTests(unittest.TestCase):
    def test_deterministic_and_consistent(self):
        from eval.synthetic import TEMPLATES, generate  # noqa: PLC0415

        docs = generate(25, seed=7)
        self.assertEqual(docs, generate(25, seed=7))
        self.assertNotEqual(docs, generate(25, seed=8))
        self.assertEqual({d.doc_id.split("-")[1] for d in docs}, set(TEMPLATES))
        assert_gold_consistent(self, docs)

    def test_dates_bounded_by_reference_date_not_today(self):
        import datetime  # noqa: PLC0415

        from eval.synthetic import BIRTH_TO, REFERENCE_DATE, Generator  # noqa: PLC0415

        def parse(value):
            return datetime.datetime.strptime(value, "%d.%m.%Y").date()

        generator = Generator(1)
        for _ in range(300):
            self.assertLessEqual(parse(generator.date()), REFERENCE_DATE)
            self.assertLessEqual(parse(generator.dob()[1]), BIRTH_TO)


class HardCaseTests(unittest.TestCase):
    def test_cases_cover_limitations(self):
        docs = {d.doc_id: d for d in hard_cases()}
        assert_gold_consistent(self, docs.values())
        split = docs["hard-name-line-break"]
        self.assertEqual([split.text[s.start : s.end] for s in split.gold], ["Иван", "Петров"])
        self.assertIn("\u200b", docs["hard-phone-zero-width"].text)

    def test_docx_reader_keeps_header_footer_and_footnote(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "case.docx"
            build_docx(path)
            lost = docx_lost_values(path)
        self.assertEqual(lost, {"header": [], "footer": [], "footnote": []})

    @unittest.skipUnless(importlib.util.find_spec("docx"), "python-docx not installed")
    def test_docx_reader_keeps_endnote(self):
        with tempfile.TemporaryDirectory() as tmp:
            source, path = Path(tmp) / "foot.docx", Path(tmp) / "end.docx"
            build_docx(source)
            # Тот же файл, но сноска стала концевой: footnote → endnote во всех частях.
            with zipfile.ZipFile(source) as src, zipfile.ZipFile(path, "w") as dst:
                for item in src.namelist():
                    data = src.read(item).decode().replace("footnote", "endnote")
                    dst.writestr(item.replace("footnote", "endnote"), data)
            output = DocxReader().read(path, offline_redactor().clean)
        self.assertIn("предъявлен лично", output)
        self.assertNotIn("4512 345678", output)


class LoaderTests(unittest.TestCase):
    def test_bio_alignment_ignores_token_case(self):
        text = "Сайт www.example.ru, Иван Петров"
        tokens = ["Сайт", "WWW", ".", "EXAMPLE", ".", "RU", ",", "Иван", "Петров"]
        tags = ["O", "B-URL", "I-URL", "I-URL", "I-URL", "I-URL", "O"]
        tags += ["B-FIRST_NAME", "B-LAST_NAME"]
        spans = bio_spans(text, tokens, tags)
        self.assertEqual(
            spans, [Span(5, 19, "URL"), Span(21, 25, "FIRST_NAME"), Span(26, 32, "LAST_NAME")]
        )
        self.assertIsNone(bio_spans("abc", ["x"], ["O"]))

    def test_pii_benchmark_csv(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "test.csv"
            rows = [
                ("Иван звонил", ["Иван", "звонил"], ["B-FIRST_NAME", "O"]),
                ("сломано", ["нет"], ["O"]),
            ]
            lines = ["text,tokens,ner_tags"]
            for text, tokens, tags in rows:
                cells = [text, json.dumps(tokens), json.dumps(tags)]
                lines.append(",".join('"' + c.replace('"', '""') + '"' for c in cells))
            path.write_text("\n".join(lines), encoding="utf-8")
            docs, skipped = load_pii_benchmark(path)
        self.assertEqual(skipped, 1)
        self.assertEqual(docs[0].gold, (Span(0, 4, "FIRST_NAME"),))

    def test_nerel_brat(self):
        with tempfile.TemporaryDirectory() as tmp:
            Path(tmp, "1.txt").write_text("Жолт Хорняк из Еревана", encoding="utf-8")
            ann = "T1\tPERSON 0 11\tЖолт Хорняк\nT2\tCITY 15 22\tЕревана\n"
            ann += "T3\tPROFESSION 0 4\tЖолт\nT4\tPERSON 0 4;5 11\tЖолт Хорняк\n"
            ann += "R1\tX Arg1:T1 Arg2:T2\n"
            Path(tmp, "1.ann").write_text(ann, encoding="utf-8")
            docs = load_nerel(Path(tmp))
        self.assertEqual(docs[0].gold, (Span(0, 11, "PERSON"), Span(15, 22, "CITY")))


class HuggingFaceLoaderTests(unittest.TestCase):
    """Данные в тестах выдуманы: ни одной записи из наборов в репозитории нет."""

    def test_join_tokens_restores_spacing(self):
        tokens = ["Пишите", "на", "ivan", ".", "test", "@", "mail", ".", "ru", ",", "срочно", "."]
        text, starts = join_tokens(tokens)
        self.assertEqual(text, "Пишите на ivan.test@mail.ru, срочно.")
        for token, start in zip(tokens, starts, strict=True):
            self.assertEqual(text[start : start + len(token)], token)

    def test_ru_pii_synthetic(self):
        records = [
            {
                "tokenized_text": ["Звоните", "8", "900", "000", "00", "00", "."],
                "ner": [[1, 5, "phone"]],
            },
            {"tokenized_text": ["Группа", "АБ", "-", "12", "."], "ner": [[1, 3, "group code"]]},
            {"tokenized_text": [], "ner": []},
        ]
        with tempfile.TemporaryDirectory() as tmp:
            directory = Path(tmp)
            (directory / "synth_domain.json").write_text(json.dumps(records), encoding="utf-8")
            (directory / "synth_weak_v2.json").write_text("[]", encoding="utf-8")
            docs, skipped = load_ru_pii_synthetic(directory)
        self.assertEqual((len(docs), skipped), (2, 1))
        self.assertEqual(docs[0].gold[0].label, "PHONE")
        first = docs[0].gold[0]
        self.assertEqual(docs[0].text[first.start : first.end], "8 900 000 00 00")
        self.assertEqual(docs[1].gold, ())
        assert_gold_consistent(self, docs)

    def test_pii_synthetic_ru_finds_offsets(self):
        rows = [
            {
                "text": "Ивана Ивана ждут: ул. Тестовая, 1",
                "entities": [
                    {"text": "Ивана", "type": "NAME"},
                    {"text": "Ивана", "type": "NAME"},
                    {"text": "ул. Тестовая, 1", "type": "ADDRESS"},
                    {"text": "нет такого", "type": "ADDRESS"},
                ],
            },
            {"text": "Просто текст", "entities": []},
        ]
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "synthetic_pii.jsonl"
            path.write_text("\n".join(json.dumps(row, ensure_ascii=False) for row in rows) + "\n")
            docs, skipped = load_pii_synthetic_ru(path)
        self.assertEqual((len(docs), skipped), (2, 1))
        values = [(docs[0].text[g.start : g.end], g.label) for g in docs[0].gold]
        self.assertEqual(
            values, [("Ивана", "PERSON"), ("Ивана", "PERSON"), ("ул. Тестовая, 1", "ADDRESS")]
        )
        self.assertEqual(docs[0].gold[0].start, 0)
        self.assertEqual(docs[0].gold[1].start, 6)
        self.assertEqual(docs[1].gold, ())
