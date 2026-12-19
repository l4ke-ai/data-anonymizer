import importlib.util
import os
import unittest

from anonymizer.redactor import Redactor, build_redactor


class RealNERTests(unittest.TestCase):
    redactor: Redactor

    @classmethod
    def setUpClass(cls):
        if not importlib.util.find_spec("natasha"):
            if os.environ.get("REQUIRE_NER") == "1":
                raise RuntimeError("CI requires the real Natasha dependency")
            raise unittest.SkipTest("Natasha not installed; run pip install -r requirements.txt")
        cls.redactor = build_redactor()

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

    def test_real_ner_finds_upper_case_name(self):
        output = self.redactor.clean("Заявитель: ПЕТРОВА АННА СЕРГЕЕВНА, проживает в городе.")
        self.assertNotIn("ПЕТРОВА", output)
        self.assertIn("проживает в городе", output)

    def test_real_ner_finds_lowercase_name(self):
        output = self.redactor.clean("привет, пиши агата лукина в чат")
        self.assertNotIn("агата", output)
        self.assertNotIn("лукина", output)
        self.assertIn("в чат", output)

    def test_real_ner_finds_latin_name(self):
        output = self.redactor.clean("Zayavitel Petrov Sergey Ivanovich called")
        for value in ("Petrov", "Sergey", "Ivanovich"):
            self.assertNotIn(value, output)
        self.assertIn("called", output)

    def test_real_ner_finds_caps_fio_label(self):
        output = self.redactor.clean("ФИО ПОЛУЧАТЕЛЯ ВОЛКОВА ЕЛЕНА")
        self.assertNotIn("ВОЛКОВА", output)
        self.assertNotIn("ЕЛЕНА", output)

    def test_real_ner_does_not_mask_plain_english(self):
        text = "Please send the invoice to accounting by Friday"
        self.assertEqual(self.redactor.clean(text), text)

    def test_real_ner_variant_does_not_swallow_verb(self):
        output = self.redactor.clean("Договор с Морозовым расторгнут.")
        self.assertIn("расторгнут", output)


if __name__ == "__main__":
    unittest.main()
