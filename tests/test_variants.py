import unittest

from anonymizer.detectors.variants import hyphen_variant, latin_variant, transliterate


class VariantTests(unittest.TestCase):
    def test_transliterate(self):
        self.assertEqual(transliterate("Zhukov"), "жуков")
        self.assertEqual(transliterate("Sergey"), "сергей")

    def test_latin_variant_maps_back(self):
        text = "Hi, Ivan Petrov wrote"
        variant = latin_variant(text)
        self.assertIsNotNone(variant)
        assert variant is not None
        start = variant.text.index("Иван")
        end = variant.text.index("Петров") + len("Петров")
        self.assertEqual(text[variant.to_original(start, end=False) :][:11], "Ivan Petrov")
        self.assertEqual(text[: variant.to_original(end, end=True)], "Hi, Ivan Petrov")

    def test_single_latin_word_untouched(self):
        self.assertIsNone(latin_variant("Please send Friday"))
        self.assertIsNone(latin_variant("hello world"))

    def test_hyphen_variant_joins_break(self):
        variant = hyphen_variant("Петро-\nвский")
        assert variant is not None
        self.assertEqual(variant.text, "Петровский")
        self.assertEqual(variant.to_original(len(variant.text), end=True), len("Петро-\nвский"))


if __name__ == "__main__":
    unittest.main()
