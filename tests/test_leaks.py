"""Регрессии на найденные пропуски. Только синтетические данные."""

import unittest

from tests.fakes import offline_redactor

NBSP = "\u00a0"
DASH = "\u2013"


class LeakTests(unittest.TestCase):
    def setUp(self):
        self.clean = offline_redactor().clean

    def test_secret_is_hidden_completely(self):
        cases = [
            ("Паспорт AB1234567", "Паспорт [DOCUMENT]"),
            ("Паспорт N 12345678", "Паспорт [PII]"),
            ("IBAN KZ86125KZT5004100100", "IBAN [IBAN]"),
            ("iban kz86125kzt5004100100", "iban [IBAN]"),
            ("IBAN GB82 WEST 1234 5698 7654 32", "IBAN [PII]"),
            (DASH.join(["тел. 8", "900", "123", "45", "67"]), "тел. [PII]"),
            (NBSP.join(["карта 1234", "5678", "9012", "3456"]), "карта [PII]"),
            ("IP 2001:db8::1", "IP [IP]"),
            ("IP:2001:db8::1.", "IP:[IP]."),
            ("шлюз fe80::1ff:fe23:4567:890a, порт", "шлюз [IP], порт"),
            ("ссылка tg://user?id=123456", "ссылка [PII]"),
        ]
        for source, expected in cases:
            with self.subTest(source=source):
                self.assertEqual(self.clean(source), expected)

    def test_no_fragments_left(self):
        cases = [
            ("пр. Абая 10", "Абая"),
            ("по адресу: г. Тестоград, д. 4", "Тестоград"),
            ("бул. Тестовый, д. 6/2, кв. 161", "161"),
            ("наб. Тестовая, д. 5", "Тестовая"),
            ("ш. Тестовое, д. 7", "Тестовое"),
            ("алл. Тестовая, д. 3", "Тестовая"),
            ("набережная Тестовая, 8", "Тестовая"),
            ("паспорт серии «12 34» № 567890", "12 34"),
            ("удостоверение: серия 1234, номер 567890", "1234"),
            ("свидетельство о рождении серия IV-ТЕ", "ТЕ"),
            ("военный билет серии ТБ, номер 1234567", "ТБ"),
            ("Встреча 2026-12-01T10:00", "01T10"),
            ("Встреча 2026-12-01T10:00:00+05:00", "10:00"),
        ]
        for source, secret in cases:
            with self.subTest(source=source):
                self.assertNotIn(secret, self.clean(source))

    def test_url_glued_to_previous_word(self):
        self.assertNotIn("example", self.clean("см123https://example.invalid/x"))

    def test_neutral_text_preserved(self):
        cases = [
            "Приём в 10:00:00, перерыв 13:00-14:00",
            "справки, выписки и пр. документы",
            "сокращения бул., наб. и ш. в словаре",
            "серия из 5 книг и серия 12345",
            "std::vector и a::b()",
            "статья 12, пункт 3",
            f"Москва{NBSP}{DASH} столица".replace("Москва", "Город"),
        ]
        for source in cases:
            with self.subTest(source=source):
                self.assertEqual(self.clean(source), source)
