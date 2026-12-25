import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from godeng.translate import Translator


class TranslationTests(unittest.TestCase):
    def test_exact_match_preserves_nuer_and_reports_unknown(self):
        pairs = [("Good morning", "Malɛ kɛ runwaŋ", "sample", "test")]
        with TemporaryDirectory() as directory, patch("godeng.translate.english_nuer_pairs", return_value=iter(pairs)):
            translator = Translator(Path(directory), Path(directory))
            matches, _ = translator.translate("  GOOD morning ")
            self.assertEqual(matches, [("Malɛ kɛ runwaŋ", "sample")])
            self.assertEqual(translator.translate("Malɛ kɛ runwaŋ", "nuer-en")[0], [("Good morning", "sample")])
            matches, status = translator.translate("An unfamiliar sentence")
            self.assertFalse(matches)
            self.assertIn("trained model", status)

    def test_dictionary_headwords_do_not_extract_sentence_fragments(self):
        pairs = [
            ("Holiday n", "holiday-nuer", "dictionary", "test"),
            ("Trouble, catastrophe, problem", "problem-nuer", "dictionary", "test"),
            ("Why?", "why-nuer", "ELB structures", "test"),
            ("Some people think justice should be severe.", "not-think", "dictionary", "test"),
        ]
        with TemporaryDirectory() as directory, patch("godeng.translate.english_nuer_pairs", return_value=iter(pairs)):
            translator = Translator(Path(directory), Path(directory))
            self.assertEqual(translator.translate("Holiday")[0][0][0], "holiday-nuer")
            self.assertEqual(translator.translate("problem")[0][0][0], "problem-nuer")
            self.assertEqual(translator.translate("why")[0][0][0], "why-nuer")
            self.assertFalse(translator.translate("think")[0])


if __name__ == "__main__":
    unittest.main()
