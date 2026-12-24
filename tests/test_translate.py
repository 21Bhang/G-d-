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
            matches, status = translator.translate("An unfamiliar sentence")
            self.assertFalse(matches)
            self.assertIn("trained model", status)


if __name__ == "__main__":
    unittest.main()
