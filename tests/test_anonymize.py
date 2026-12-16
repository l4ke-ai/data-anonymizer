"""Synthetic tests only: never put real consultations in this repository."""
import contextlib
import importlib.util
import io
import json
import os
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import anonymize


class FakeDoc:
    """Deterministic NER substitute to test offsets and formatting offline."""
    def __init__(self, text):
        self.text = text
        self.spans = []

    def segment(self, _segmenter):
        pass

    def tag_ner(self, _tagger):
        for name in ("Иван Иванович Иванов", "Анна Петрова", "Москва"):
            start = self.text.find(name)
            if start >= 0:
                self.spans.append(SimpleNamespace(
                    start=start, stop=start + len(name),
                    type="LOC" if name == "Москва" else "PER",
                ))


def offline_redactor():
    obj = anonymize.Redactor.__new__(anonymize.Redactor)
    obj.Doc = FakeDoc
    obj.segmenter = None
    obj.tagger = None
    return obj


class RulesTests(unittest.TestCase):
    def setUp(self):
        self.clean = offline_redactor().clean

    def test_sensitive_identifiers(self):
        cases = [
            ("Почта: test@example.invalid", "test@example.invalid"),
            ("Телефон: +7 900 123-45-67", "+7 900 123-45-67"),
            ("СНИЛС: 123-456-789 00", "123-456-789 00"),
            ("Паспорт: 1234 567890", "1234 567890"),
            ("ИНН: 123456789012", "123456789012"),
            ("Ссылка: https://example.invalid/path", "https://example.invalid/path"),
            ("Ник: @synthetic_test", "@synthetic_test"),
            ("Sender: user987654321", "user987654321"),
            ("IP: 192.0.2.15", "192.0.2.15"),
            ("Дата: 01.02.2000", "01.02.2000"),
            ("Дата: 2000-02-01", "2000-02-01"),
            ("дело № 123/2026", "123/2026"),
            ("адрес: улица Тестовая, дом 15", "Тестовая"),
            ("ФИО: Неизвестный Тест", "Неизвестный Тест"),
        ]
        for source, secret in cases:
            with self.subTest(source=source):
                result = self.clean(source)
                self.assertNotIn(secret, result)
                self.assertIn("[", result)

    def test_neutral_text_preserved(self):
        text = "Как подать заявление?\nСрок составляет 30 дней."
        self.assertEqual(self.clean(text), text)

    def test_empty_and_whitespace(self):
        for source in ("", " ", "\n\t"):
            with self.subTest(source=source):
                self.assertEqual(self.clean(source), source)

    def test_ner_multiline_and_offset(self):
        self.assertEqual(
            self.clean("Анна Петрова\nМосква\nНужна консультация."),
            "[PER]\n[LOC]\nНужна консультация.",
        )

    def test_overlapping_rule_and_ner(self):
        result = self.clean("ФИО: Иван Иванович Иванов")
        self.assertEqual(result, "[PII]")
        self.assertNotIn("Иван", result)


class FormatTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.clean = offline_redactor().clean

    def process(self, name, content):
        path = self.root / name
        path.write_text(content, encoding="utf-8")
        return anonymize.process(path, self.clean)

    def test_txt_and_markdown(self):
        for extension in ("txt", "md"):
            with self.subTest(extension=extension):
                self.assertEqual(
                    self.process(f"input.{extension}", "Анна Петрова\nКак подать заявление?"),
                    "[PER]\nКак подать заявление?",
                )

    def test_json_nested_private_fields(self):
        data = {
            "email": "not-a-real-email",
            "answer": {"phone": "private-number", "text": "Анна Петрова"},
            "ids": [1234567890, 21],
        }
        output = json.loads(self.process("input.json", json.dumps(data)))
        self.assertEqual(output["email"], "[PII]")
        self.assertEqual(output["answer"]["phone"], "[PII]")
        self.assertEqual(output["answer"]["text"], "[PER]")
        self.assertNotIn("1234567890", str(output["ids"]))

    def test_jsonl(self):
        output = self.process("input.jsonl", '\n'.join(
            json.dumps(x) for x in [{"text": "Анна Петрова"}, {"text": "Как подать заявление?"}]
        ))
        self.assertNotIn("Анна Петрова", output)
        self.assertIn("Как подать заявление?", output)

    def test_telegram_author_mapping_and_metadata(self):
        def message(author_id, text):
            return {
                "type": "message", "from": "SECRET_AUTHOR", "from_id": author_id,
                "date": "SECRET_DATE", "file": "SECRET_FILE", "text": text,
            }

        data = {
            "name": "SECRET_CHAT", "id": 999999999,
            "messages": [
                message("user123456789", ["Здравствуйте, ", {"type": "bold", "text": "Анна Петрова"}]),
                message("user987654321", "Как подать заявление?"),
                message("user123456789", "Спасибо."),
                {"type": "service", "text": "SECRET_SERVICE"},
                message("user123456789", ""),
            ],
        }
        output = self.process("result.json", json.dumps(data))
        self.assertEqual(
            output,
            "Участник 1: Здравствуйте, [PER]\n\n"
            "Участник 2: Как подать заявление?\n\nУчастник 1: Спасибо.",
        )
        for secret in ("SECRET_", "123456789", "987654321", "999999999", "Анна Петрова"):
            self.assertNotIn(secret, output)

    def test_csv_known_private_columns(self):
        output = self.process("data.csv", "name;email;question\nSECRET_NAME;SECRET_EMAIL;Как подать заявление?\n")
        self.assertNotIn("SECRET_", output)
        self.assertIn("Как подать заявление?", output)
        self.assertIn("[PII] | [PII]", output)

    @unittest.skipUnless(importlib.util.find_spec("docx"), "python-docx not installed")
    def test_docx_extract_paragraph_and_table_without_metadata(self):
        from docx import Document
        document = Document()
        document.core_properties.author = "SECRET_METADATA"
        document.add_paragraph("Анна Петрова")
        document.add_table(rows=1, cols=1).cell(0, 0).text = "Как подать заявление?"
        path = self.root / "document.docx"
        document.save(path)
        output = anonymize.process(path, self.clean)
        self.assertNotIn("SECRET_METADATA", output)
        self.assertNotIn("Анна Петрова", output)
        self.assertIn("Как подать заявление?", output)


class CLITests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.source = self.root / "input"
        self.source.mkdir()
        self.output = self.root / "output"

    def invoke(self):
        redactor = offline_redactor()
        with patch("sys.argv", ["anonymize.py", str(self.source), str(self.output)]), \
             patch.object(anonymize, "Redactor", return_value=redactor), \
             contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            return anonymize.main()

    def test_recursive_processing_preserves_originals_and_sanitizes_filenames(self):
        nested = self.source / "nested"
        nested.mkdir()
        one = self.source / "SECRET_NAME.txt"
        two = nested / "another.md"
        one.write_text("Анна Петрова", encoding="utf-8")
        two.write_text("Как подать заявление?", encoding="utf-8")
        self.assertEqual(self.invoke(), 0)
        self.assertEqual(one.read_text(encoding="utf-8"), "Анна Петрова")
        self.assertEqual(two.read_text(encoding="utf-8"), "Как подать заявление?")
        paths = sorted(self.output.iterdir())
        self.assertEqual([p.name for p in paths], ["document_00001.txt", "document_00002.txt"])
        self.assertNotIn("Анна Петрова", "".join(p.read_text(encoding="utf-8") for p in paths))

    def test_unsupported_files_not_copied(self):
        (self.source / "good.txt").write_text("Допустимый текст", encoding="utf-8")
        (self.source / "private.pdf").write_bytes(b"SECRET_FILE")
        self.assertEqual(self.invoke(), 1)
        self.assertEqual(len(list(self.output.iterdir())), 1)

    def test_malformed_json_not_copied(self):
        (self.source / "broken.json").write_text('{"secret": "SECRET"', encoding="utf-8")
        self.assertEqual(self.invoke(), 1)
        self.assertEqual(list(self.output.iterdir()), [])

    def test_existing_output_rejected(self):
        self.output.mkdir()
        with self.assertRaises(SystemExit):
            self.invoke()

    def test_output_inside_source_rejected(self):
        self.output = self.source / "output"
        with self.assertRaises(SystemExit):
            self.invoke()


class RealNERTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if not importlib.util.find_spec("natasha"):
            if os.environ.get("REQUIRE_NER") == "1":
                raise RuntimeError("CI requires the real Natasha dependency")
            raise unittest.SkipTest("Natasha not installed; run pip install -r requirements.txt")
        cls.redactor = anonymize.Redactor()

    def test_real_ner_recognizes_name(self):
        output = self.redactor.clean("Иван Иванович Иванов обратился за консультацией.")
        self.assertNotIn("Иван", output)
        self.assertIn("консультацией", output)

    def test_real_ner_and_rules(self):
        text = "Иван Иванович Иванов, телефон +7 900 123-45-67, test@example.invalid"
        output = self.redactor.clean(text)
        for value in ("Иван", "900 123", "test@example.invalid"):
            self.assertNotIn(value, output)

    def test_real_ner_neutral_legal_question(self):
        text = "Как подать заявление? Срок составляет 30 дней."
        self.assertEqual(self.redactor.clean(text), text)


if __name__ == "__main__":
    unittest.main()
