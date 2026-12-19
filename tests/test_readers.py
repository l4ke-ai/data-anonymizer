import importlib.util
import json
import tempfile
import unittest
from pathlib import Path

from anonymizer.readers import default_registry
from tests.fakes import offline_redactor


class FormatTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.clean = offline_redactor().clean
        self.readers = default_registry()

    def process(self, name, content):
        path = self.root / name
        path.write_text(content, encoding="utf-8")
        return self.readers[path.suffix.lower()].read(path, self.clean)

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
        output = self.process(
            "input.jsonl",
            "\n".join(
                json.dumps(x) for x in [{"text": "Анна Петрова"}, {"text": "Как подать заявление?"}]
            ),
        )
        self.assertNotIn("Анна Петрова", output)
        self.assertIn("Как подать заявление?", output)

    def test_telegram_author_mapping_and_metadata(self):
        def message(author_id, text):
            return {
                "id": 1,
                "type": "message",
                "from": "SECRET_AUTHOR",
                "from_id": author_id,
                "date": "SECRET_DATE",
                "file": "SECRET_FILE",
                "text": text,
            }

        data = {
            "name": "SECRET_CHAT",
            "id": 999999999,
            "messages": [
                message(
                    "user123456789", ["Здравствуйте, ", {"type": "bold", "text": "Анна Петрова"}]
                ),
                message("user987654321", "Как подать заявление?"),
                message("user123456789", "Спасибо."),
                {"id": 2, "type": "service", "date": "d", "text": "SECRET_SERVICE"},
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
        output = self.process(
            "data.csv", "name;email;question\nSECRET_NAME;SECRET_EMAIL;Как подать заявление?\n"
        )
        self.assertNotIn("SECRET_", output)
        self.assertIn("Как подать заявление?", output)
        self.assertIn("[PII] | [PII]", output)

    def test_foreign_json_with_messages_list_is_not_telegram(self):
        data = {"messages": ["abc"], "code": "xyz"}
        output = json.loads(self.process("input.json", json.dumps(data)))
        self.assertEqual(output, data)

    def test_telegram_export_with_extra_field_keeps_text_joining_and_field(self):
        parts = ["+7 900 ", {"type": "bold", "text": "123-45"}, "-67"]
        message = {"id": 1, "type": "message", "date": "d", "from_id": "u1", "text": parts}
        data = {"name": "chat", "id": 1, "messages": [message], "code": "xyz"}
        output = self.process("input.json", json.dumps(data))
        self.assertIn("[PHONE]", output)
        for fragment in ("900", "123-45", "-67"):
            self.assertNotIn(fragment, output)
        self.assertIn("Участник 1:", output)
        self.assertIn('"code": "xyz"', output)

    def test_json_key_collisions_keep_all_values(self):
        data = {"[EMAIL]_2": "a", "a@example.com": "b", "b@example.com": "c"}
        output = json.loads(self.process("input.json", json.dumps(data)))
        self.assertEqual(sorted(output.values()), ["a", "b", "c"])

    def test_csv_ragged_rows_rejected(self):
        with self.assertRaises(ValueError):
            self.process("data.csv", "password;note\nabcxyz;ok\nhelloworld;test;more\n")

    def test_csv_undetected_delimiter_rejected(self):
        with self.assertRaises(ValueError):
            self.process("data.csv", "password\tnote\nabcxyz\n")

    def test_csv_wrong_delimiter_in_later_header_cell_rejected(self):
        with self.assertRaises(ValueError):
            self.process("data.csv", "name;password,note\nSECRET_A,b;x\nSECRET_C,d;y\n")
        self.assertIn("[PII]", self.process("data.csv", "name;note\nSECRET;x\n"))

    def test_csv_header_with_spaces_is_private(self):
        output = self.process("data.csv", " password ;note\nSECRET_PW;ok\nSECRET_PW2;ok2\n")
        self.assertNotIn("SECRET_PW", output)

    def test_json_key_with_spaces_is_private(self):
        output = self.process("input.json", json.dumps({" password ": "SECRET_PW"}))
        self.assertNotIn("SECRET_PW", output)

    @unittest.skipUnless(importlib.util.find_spec("docx"), "python-docx not installed")
    def test_docx_extract_paragraph_and_table_without_metadata(self):
        from docx import Document  # noqa: PLC0415

        document = Document()
        document.core_properties.author = "SECRET_METADATA"
        document.add_paragraph("Анна Петрова")
        document.add_table(rows=1, cols=1).cell(0, 0).text = "Как подать заявление?"
        path = self.root / "document.docx"
        document.save(str(path))
        output = self.readers[".docx"].read(path, self.clean)
        self.assertNotIn("SECRET_METADATA", output)
        self.assertNotIn("Анна Петрова", output)
        self.assertIn("Как подать заявление?", output)

    @unittest.skipUnless(importlib.util.find_spec("docx"), "python-docx not installed")
    def test_docx_header_and_footer_read_once(self):
        from docx import Document  # noqa: PLC0415

        document = Document()
        document.add_paragraph("Текст")
        document.sections[0].header.paragraphs[0].text = "Исполнитель: Анна Петрова"
        document.sections[0].footer.paragraphs[0].text = "Как подать заявление?"
        document.add_section()  # колонтитулы второго раздела связаны с первым
        path = self.root / "document.docx"
        document.save(str(path))
        output = self.readers[".docx"].read(path, self.clean)
        self.assertNotIn("Анна Петрова", output)
        self.assertEqual(output.count("Исполнитель"), 1)
        self.assertEqual(output.count("Как подать заявление?"), 1)

    @unittest.skipUnless(importlib.util.find_spec("docx"), "python-docx not installed")
    def test_docx_first_page_header_and_header_table(self):
        from docx import Document  # noqa: PLC0415
        from docx.shared import Inches  # noqa: PLC0415

        document = Document()
        document.add_paragraph("Текст")
        section = document.sections[0]
        section.different_first_page_header_footer = True
        section.first_page_header.paragraphs[0].text = "Исполнитель: Анна Петрова"
        section.even_page_footer.add_table(1, 1, Inches(6)).cell(0, 0).text = "Москва"
        path = self.root / "document.docx"
        document.save(str(path))
        output = self.readers[".docx"].read(path, self.clean)
        self.assertEqual(output, "Текст\nИсполнитель: [PER]\n[LOC]")

    @unittest.skipUnless(importlib.util.find_spec("docx"), "python-docx not installed")
    def test_docx_without_headers_adds_nothing(self):
        from docx import Document  # noqa: PLC0415

        document = Document()
        document.add_paragraph("Текст")
        path = self.root / "document.docx"
        document.save(str(path))
        self.assertEqual(self.readers[".docx"].read(path, self.clean), "Текст")
