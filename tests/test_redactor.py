import unittest
from unittest import mock

from anonymizer import labels
from anonymizer.detectors import Ipv6Detector, RegexDetector
from anonymizer.detectors.noise import title_all, title_odd_case
from anonymizer.detectors.patterns import PATTERNS
from anonymizer.redactor import Redactor
from anonymizer.spans import Span, merge_spans
from tests.fakes import FakeNerDetector, offline_redactor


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


class CityAfterAbbreviationTests(unittest.TestCase):
    def setUp(self):
        self.clean = offline_redactor().clean

    def test_city_after_g_is_masked(self):
        for text, city in [
            ("прописка г. Находка, бул. Речной", "Находка"),
            ("ДОГОВОР № 646/24 г. Аргаяш 17.10.2024", "Аргаяш"),
            ("Место жительства: г. Санкт-Петербург", "Петербург"),
            ("г. Новая Игирма, ул. Мира", "Игирма"),
            ("г. Оленегорск (Якут.), ш. Ленина", "Якут"),
            ("прописка респ. Чечня, ул. Мира", "Чечня"),
        ]:
            with self.subTest(text=text):
                self.assertNotIn(city, self.clean(text))

    def test_year_before_g_is_not_a_city(self):
        for text in ("в 2024 г. Иванов подписал акт", "от 12.05.24 г. Иванов", "в 2024г. Иванов"):
            with self.subTest(text=text):
                self.assertIn("[LOC]", self.clean("г. Тихвин " + text))
                self.assertNotIn("[LOC]", self.clean(text))


class NameAndPlaceContextTests(unittest.TestCase):
    """Правила по контексту для того, что Natasha пропускает."""

    def setUp(self):
        self.clean = offline_redactor().clean

    def assert_masked(self, text: str, *values: str) -> None:
        cleaned = self.clean(text)
        for value in values:
            self.assertNotIn(value, cleaned, text)

    def test_patronymic_anchors_full_name(self):
        self.assert_masked("от Шестаковой Лидии Олеговны проживающего", "Шестак", "Лидии", "Олегов")
        self.assert_masked("через Олимпиаду Болеславовну (тел.", "Олимпиаду", "Болеславовну")
        self.assert_masked("Я, Никонов Макар Ильич, 1990", "Никонов", "Макар", "Ильич")

    def test_patronymic_does_not_cross_lines(self):
        self.assertIn("ЗАЯВЛЕНИЕ", self.clean("ЗАЯВЛЕНИЕ\nИванова Мария Петровна"))
        self.assertIn("Договор", self.clean("Договор\nИванова Мария Петровна"))

    def test_chat_author_and_introduction(self):
        text = "[11.12.2023 22:49] Любим Журавлев: Привет! Это Любим, мой номер"
        self.assert_masked(text, "Любим", "Журавлев")
        self.assertIn("Это бумага, мой стол", self.clean("Это бумага, мой стол"))

    def test_greeting_and_addressee(self):
        self.assert_masked("Привет, Любовь. Скинь паспорт", "Любовь")
        self.assert_masked("Передай Вере Дьячковой, что встреча", "Вере", "Дьячковой")
        self.assertIn("Привет, друзья.", self.clean("Привет, друзья."))

    def test_surname_with_initials(self):
        self.assert_masked("Заказчик ________ Калашникова Е.В.", "Калашникова", "Е.В.")
        self.assert_masked("подпись Е. В. Калашникова", "Калашникова")
        self.assert_masked("заявил Д.Медведев на встрече", "Медведев")
        self.assert_masked("сказал С.Собянин, что", "Собянин")

    def test_region_abbreviation_and_dateline(self):
        self.assert_masked("прописка Еврейская АО, г. Ирбит", "Еврейская")
        self.assert_masked("ДОВЕРЕННОСТЬ\n\nЕршов, 24.08.2025\n", "Ершов")
        self.assertIn("Итого", self.clean("Итого, 24.08.2025 приняли"))


class MergeSpansTests(unittest.TestCase):
    def test_precise_label_wins_over_covered_id(self):
        cases = [
            ([Span(0, 8, "PHONE"), Span(1, 8, "ID")], [Span(0, 8, "PHONE")]),
            ([Span(0, 5, "ID"), Span(0, 8, "PHONE")], [Span(0, 8, "PHONE")]),
            ([Span(0, 5, "PHONE"), Span(2, 8, "ID")], [Span(0, 8, "PII")]),
            ([Span(0, 5, "ID"), Span(2, 8, "PHONE")], [Span(0, 8, "PII")]),
            ([Span(0, 5, "PER"), Span(3, 8, "PER")], [Span(0, 8, "PER")]),
            ([Span(0, 5, "ID"), Span(1, 8, "PHONE")], [Span(0, 8, "PII")]),
            ([Span(0, 5, "PER"), Span(3, 8, "LOC"), Span(4, 9, "ID")], [Span(0, 9, "PII")]),
            ([Span(0, 5, "ID"), Span(3, 8, "ID"), Span(0, 8, "PHONE")], [Span(0, 8, "PHONE")]),
        ]
        for spans, expected in cases:
            with self.subTest(spans=spans):
                self.assertEqual(merge_spans(spans), expected)


class OddCaseTests(unittest.TestCase):
    def test_title_all_keeps_length(self):
        for source in ("ßX привет", "агата лукина", "ǆ ǆa"):
            with self.subTest(source=source):
                self.assertEqual(len(title_all(source)), len(source))
        self.assertEqual(title_all("агата лукина"), "Агата Лукина")

    def test_title_odd_case_keeps_length_and_normal_words(self):
        cases = [
            ("ФИО ИВАНОВ Пётр", "Фио Иванов Пётр"),
            ("Тест КАлАШНИКоВ eaStWOoD", "Тест Калашников Eastwood"),
            ("обычный текст, Москва, 2026 г.", "обычный текст, Москва, 2026 г."),
            ("Я", "Я"),
            ("ßX ПЕТРОВА", "ßX Петрова"),
        ]
        for source, expected in cases:
            with self.subTest(source=source):
                self.assertEqual(title_odd_case(source), expected)


class FactoryTests(unittest.TestCase):
    def test_unknown_optional_detector_is_rejected(self):
        from anonymizer.factory import build_redactor  # noqa: PLC0415

        with self.assertRaises(ValueError):
            build_redactor(optional=("nonexistent",))

    def test_duplicate_optional_detector_is_built_once(self):
        from anonymizer.factory import build_redactor  # noqa: PLC0415

        built: list[int] = []

        def make() -> FakeNerDetector:
            built.append(1)
            return FakeNerDetector()

        base = (FakeNerDetector(), RegexDetector(), Ipv6Detector())
        with (
            mock.patch("anonymizer.factory.base_detectors", return_value=base),
            mock.patch.dict("anonymizer.factory.OPTIONAL_DETECTORS", {"fake": make}),
        ):
            build_redactor(optional=("fake", "fake"))
        self.assertEqual(len(built), 1)


class LabelTests(unittest.TestCase):
    def test_every_pattern_label_is_declared_in_labels_module(self):
        declared = {value for name, value in vars(labels).items() if name.isupper()}
        self.assertLessEqual({label for label, _pattern in PATTERNS}, declared)


class ContextFalsePositiveTests(unittest.TestCase):
    def test_neutral_contexts_do_not_trigger_regex(self):
        from eval.clean_context import TEXTS  # noqa: PLC0415

        clean = Redactor([RegexDetector()]).clean
        for text in TEXTS:
            with self.subTest(text=text):
                self.assertEqual(clean(text), text)

    def test_roles_and_years_are_preserved_but_names_still_masked(self):
        clean = Redactor([RegexDetector()]).clean
        self.assertEqual(clean("Заказчик Ольга Петровна"), "Заказчик [NAME]")
        self.assertEqual(clean("в 24 г. Иванов подписал"), "в 24 г. Иванов подписал")
        self.assertEqual(clean("г. Тихвин"), "[LOC]")
        self.assertEqual(
            clean("Передай Вере Дьячковой, что всё готово."), "Передай [NAME], что всё готово."
        )
