import unittest
from pathlib import Path
from unittest.mock import patch

from godeng.data import english_nuer_pairs


class AlternativeTests(unittest.TestCase):
    def test_alternative_translations_are_separate_pairs(self):
        row = {"id": "42", "english": "word", "nuer": "first", "alternatives": ["second", "", "first"]}
        def fake_read(path):
            if path.name == "unified_dictionary.json":
                return {"entries": [row]}
            return {"index": {}} if path.name == "english_nuer_indexed.json" else {"entries": []}
        with patch("godeng.data.read_json", side_effect=fake_read):
            pairs = list(english_nuer_pairs(Path("unused")))
        self.assertEqual([pair[1] for pair in pairs], ["first", "second"])
        self.assertIn("entry 42", pairs[1][2])
