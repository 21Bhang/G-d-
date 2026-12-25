import tempfile
import unittest
from pathlib import Path

from godeng.course import read_course, summarize_course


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
