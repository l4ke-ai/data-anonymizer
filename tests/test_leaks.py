"""Регрессии на найденные пропуски. Только синтетические данные."""

import re
import time
import unittest

from anonymizer.detectors.patterns import PATTERNS
from tests.fakes import offline_redactor

NBSP = "\u00a0"
DASH = "\u2013"


class LeakTests(unittest.TestCase):
    def setUp(self):
        self.clean = offline_redactor().clean

    def test_secret_is_hidden_completely(self):
        cases = [
            ("Паспорт AB1234567", "Паспорт [DOCUMENT]"),
            ("Паспорт N 12345678", "Паспорт [DOCUMENT]"),
            ("IBAN KZ86125KZT5004100100", "IBAN [IBAN]"),
            ("iban kz86125kzt5004100100", "iban [IBAN]"),
            ("IBAN GB82 WEST 1234 5698 7654 32", "IBAN [IBAN]"),
            (DASH.join(["тел. 8", "900", "123", "45", "67"]), "тел. [PHONE]"),
            (NBSP.join(["карта 1234", "5678", "9012", "3456"]), "карта [ID]"),
            ("Тел. +7\u200b900\u200b123\u200b45\u200b67", "Тел. [PHONE]"),
            ("ИНН 7712\u2060345\u2060678\u206090", "ИНН [ID]"),
            ("IP 2001:db8::1", "IP [IP]"),
            ("IP:2001:db8::1.", "IP:[IP]."),
            ("шлюз fe80::1ff:fe23:4567:890a, порт", "шлюз [IP], порт"),
            ("ссылка tg://user?id=123456", "ссылка [URL]"),
            ("Телефон: +7 900 123-45-67", "Телефон: [PHONE]"),
            ("т. (495) 123-45-67", "т. [PHONE]"),
            ("тел. + 7 ( 916 ) 123 - 45 - 67.", "тел. [PHONE]."),
            ("Звоните: 8/900/123/45/67 после обеда", "Звоните: [PHONE] после обеда"),
            ("тел. +7/900/123/45/67", "тел. [PHONE]"),
            ("СНИЛС: 123-456-789 00", "СНИЛС: [ID]"),
            ("ИНН 771122233344", "ИНН [ID]"),
            ("карта 4111.1111.1111.1111.", "карта [ID]."),
            ("ИНН 77(11)222(333)44", "ИНН [ID]"),
            ("паспорт пять два два три девять девять восемь пять семь семь", "паспорт [ID]"),
            ("СНИЛС ноль пять восемь\u2011пять девять два\u2011три девять три ноль", "СНИЛС [ID]"),
            ("СНИЛС шестьсот тридцать шесть - семьсот пятьдесят шесть - сорок", "СНИЛС [ID]"),
            ("почта ivan @ mail . ru", "почта [EMAIL]"),
            ("почта Tk - shchebengrupp @ mail . ru", "почта [EMAIL]"),
            ("почта ivan.petrov@gmail . com,", "почта [EMAIL],"),
            ("почта тест@пример.рф", "почта [EMAIL]"),
            ("почта ivan..petrov@mail.ru", "почта [EMAIL]"),
            # Документы, контакты и адреса из doc/limitations.md (#22).
            ("паспорт ab1234567", "паспорт [DOCUMENT]"),
            ("Паспорт: ab 123456", "Паспорт: [DOCUMENT]"),
            ("паспорт 88 15, номер 451234", "паспорт [DOCUMENT]"),
            ("серия 88 15 номер 451234", "[DOCUMENT] номер [ID]"),
            ("Серия у меня АВ", "[DOCUMENT]"),
            ("name (at) example.com", "[EMAIL]"),
            ("name[at]example[dot]com", "[EMAIL]"),
            ("name (собака) example.com", "[EMAIL]"),
            ("пр. 5", "[ADDRESS]"),
            ("Дмитровское шоссе, дом 10", "[ADDRESS]"),
            ("Ленинский проспект, д. 5", "[ADDRESS]"),
            ("ул Жукова", "[ADDRESS]"),
            ("ul. Abaya D. 10", "[ADDRESS]"),
            ("в д. 200, оф. 18", "в [ADDRESS], [ADDRESS]"),
            ("кв.5", "[ADDRESS]"),
            ("сайт example.com/path?x=1", "сайт [URL]"),
            ("пишите на mail.ru", "пишите на [URL]"),
            ("почта ivan.@mail.ru", "почта [EMAIL]"),
            ("почта ivan@mail..ru", "почта [EMAIL]"),
            # Лишняя маскировка, а не утечка: см. doc/limitations.md.
            ("СНИЛС: 812-345-678 90", "СНИЛС: [PHONE]"),
            ("Привет. Иван @ mail.ru", "[EMAIL]"),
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

    def test_rules_are_fast_on_long_input(self):
        sources = ("a-" * 20000 + "@ b", "a." * 20000 + "@b", "a @ " + "b." * 20000)
        for label in ("EMAIL", "URL"):
            rules = [re.compile(p) for name, p in PATTERNS if name == label]
            started = time.monotonic()
            for rule in rules:
                for source in sources:
                    list(rule.finditer(source))
            with self.subTest(label=label):
                self.assertLess(time.monotonic() - started, 1.0)

    def test_url_glued_to_previous_word(self):
        self.assertNotIn("example", self.clean("см123https://example.invalid/x"))

    def test_time_after_date_is_not_part_of_number(self):
        output = self.clean("[25.09.2022 12:29] привет")
        self.assertIn("12:29", output)
        self.assertEqual(self.clean("номер 123456 готов"), "номер [ID] готов")

    def test_neutral_text_preserved(self):
        cases = [
            "Приём в 10:00:00, перерыв 13:00-14:00",
            "справки, выписки и пр. документы",
            "сокращения бул., наб. и ш. в словаре",
            "серия из 5 книг и серия 12345",
            "std::vector и a::b()",
            "статья 12, пункт 3",
            "8/10 баллов, 7/12",
            "девятьсот девяносто девять рублей и пять копеек",
            "семь раз отмерь",
            "напиши @ в чат . Потом",
            "в доме 5 этажей, на втором доме нет",
            "версия 1.2.3 и файл report.txt",
            "сайт, где точка в конце.Да",
            "Серия у меня неплохая",
            "a@b . Потом",
            f"Москва{NBSP}{DASH} столица".replace("Москва", "Город"),
        ]
        for source in cases:
            with self.subTest(source=source):
                self.assertEqual(self.clean(source), source)
