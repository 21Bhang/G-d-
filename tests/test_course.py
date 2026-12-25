import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from godeng.course import course_pairs, read_course, summarize_course
from godeng.data import build_examples, write_jsonl
from godeng.translate import Translator


class CourseTests(unittest.TestCase):
    def test_bom_unicode_and_blank_exercise_are_preserved(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "course.csv"
            path.write_text('topic_id,category,lesson_title,item_number,english,nuer\n1,Grammar,Exercise,1,Hello,"Ɣän i̱"\n1,Grammar,Exercise,2,Fill blank,\n', encoding="utf-8-sig")
            rows = list(read_course(path))
            self.assertEqual(rows[0]["nuer"], "Ɣän i̱")
            self.assertEqual(rows[1]["nuer"], "")
            self.assertEqual(summarize_course(path), {"rows": 2, "lessons": 1, "unanswered": 1, "categories": {"Grammar": 2}})

    def test_rejects_missing_columns(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "bad.csv"
            path.write_text("english,nuer\na,b\n", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "expected columns"):
                list(read_course(path))

    def test_training_skips_blank_and_retains_duplicate_provenance(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "course.csv"
            path.write_text('topic_id,category,lesson_title,item_number,english,nuer\n249,Phrases,Greetings,1,Hi,Malɛ\n249,Phrases,Exercise,2,Fill blank,\n', encoding="utf-8-sig")
            pairs = list(course_pairs(path))
            self.assertEqual(len(pairs), 1)
            self.assertEqual(pairs[0][4]["topic_id"], "249")
            existing = [("Hi", "Malɛ", "existing", "unknown", {"file": "existing.json"})]
            with patch("godeng.data.english_nuer_pairs", return_value=iter(existing)):
                examples = build_examples(Path(directory), course_csv=path)
            self.assertEqual(len(examples), 3)
            self.assertEqual({p["file"] for p in examples[0].provenance}, {"existing.json", "course.csv"})
            self.assertTrue(all(example.messages[-1]["content"] for example in examples))
            manifest = write_jsonl(examples, Path(directory) / "output", raw_data_dir=Path(directory), course_csv=path)
            self.assertEqual(manifest["course_csv"]["rows"], 2)
            self.assertEqual(manifest["course_csv"]["unanswered"], 1)
            self.assertEqual(len(manifest["course_csv"]["sha256"]), 64)
            with patch("godeng.translate.english_nuer_pairs", return_value=iter([])):
                translator = Translator(Path(directory), Path(directory), Path(directory) / "feedback.jsonl", path)
            self.assertEqual(translator.translate("Hi")[0][0][0], "Malɛ")
            self.assertEqual(translator.translate("Malɛ", "nuer-en")[0][0][0], "Hi")
            self.assertFalse(translator.translate("Fill blank")[0])
