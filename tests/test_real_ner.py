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


if __name__ == "__main__":
    unittest.main()
