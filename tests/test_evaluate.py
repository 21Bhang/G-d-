import json
import tempfile
import unittest
from pathlib import Path

from godeng.evaluate import export_review_set


class EvaluationTests(unittest.TestCase):
    def test_export_is_held_out_unrated_and_never_overwrites(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            validation, output = root / "validation.jsonl", root / "review.jsonl"
            record = {"kind": "translation", "source": "test", "messages": [{"content": "sys"}, {"content": "Translate this into Nuer: hello"}, {"content": "Malɛ"}]}
            validation.write_text(json.dumps(record) + "\n", encoding="utf-8")
            self.assertEqual(export_review_set(validation, output), 1)
            row = json.loads(output.read_text(encoding="utf-8"))
            self.assertEqual(row["english"], "hello")
            self.assertEqual(row["generated_nuer"], "")
            self.assertIsNone(row["accuracy"])
            with self.assertRaises(FileExistsError):
                export_review_set(validation, output)
