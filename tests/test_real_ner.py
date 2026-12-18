import importlib.util
import os
import unittest

from anonymizer.detectors import RubertDetector
from anonymizer.redactor import Redactor, build_redactor
from anonymizer.spans import Span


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


class RubertDetectorTests(unittest.TestCase):
    def detector(self, found_by_line):
        detector = RubertDetector.__new__(RubertDetector)  # без загрузки модели
        detector._ner = lambda line, stride: found_by_line[line]
        return detector

    def test_offsets_per_line_and_labels_mapped(self):
        found = {
            "Иван\n": [{"entity_group": "FIRST_NAME", "start": 0, "end": 4}],
            "ИНН 7707083893": [
                {"entity_group": "INN", "start": 4, "end": 14},
                {"entity_group": "EMAIL", "start": 0, "end": 3},
            ],
        }
        spans = list(self.detector(found).detect("Иван\n\nИНН 7707083893"))
        self.assertEqual(spans, [Span(0, 4, "PER"), Span(10, 20, "DOCUMENT"), Span(6, 9, "EMAIL")])


class RealRubertTests(unittest.TestCase):
    redactor: Redactor

    @classmethod
    def setUpClass(cls):
        if not importlib.util.find_spec("transformers"):
            raise unittest.SkipTest("transformers not installed; see requirements-rubert.txt")
        cls.redactor = build_redactor(rubert=True)

    def test_lower_case_name_and_neutral_text(self):
        output = self.redactor.clean("пиши агата лукина, срок 30 дней")
        self.assertNotIn("лукина", output)
        self.assertIn("срок 30 дней", output)


if __name__ == "__main__":
    unittest.main()
