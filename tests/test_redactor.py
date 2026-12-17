import unittest

from tests.fakes import offline_redactor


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
