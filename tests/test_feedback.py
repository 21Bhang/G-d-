import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from godeng.data import build_examples
from godeng.feedback import approve, read_corrections, submit
from godeng.translate import Translator


class FeedbackTests(unittest.TestCase):
    def test_only_reviewed_corrections_are_used(self):
        with TemporaryDirectory() as directory:
            root = Path(directory)
            path = root / "feedback.jsonl"
            with self.assertRaises(ValueError):
                submit(path, "hello", "Malɛ", False)
            record = submit(path, "hello", "Malɛ", True)
            self.assertEqual(read_corrections(path)[record]["status"], "pending")
            with patch("godeng.data.english_nuer_pairs", return_value=iter([])):
                self.assertEqual(build_examples(root, path), [])
            with patch("godeng.translate.english_nuer_pairs", return_value=iter([])):
                translator = Translator(root, root, path)
                self.assertFalse(translator.translate("hello")[0])
                approve(path, record, "Nuer reviewer")
                self.assertEqual(translator.translate("hello")[0][0][0], "Malɛ")
            with patch("godeng.data.english_nuer_pairs", return_value=iter([])):
                examples = build_examples(root, path)
                self.assertEqual(len(examples), 2)
                self.assertEqual(examples[0].messages[-1]["content"], "Malɛ")


if __name__ == "__main__":
    unittest.main()
