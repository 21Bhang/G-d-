import unittest
from pathlib import Path
from unittest.mock import patch

from godeng.data import build_examples, english_nuer_pairs


class ProvenanceTests(unittest.TestCase):
    def test_deduplication_retains_both_source_records(self):
        rows = [
            ("hello", "Malɛ", "first", "license1", {"file": "a.json", "id": "1"}),
            ("hello", "Malɛ", "second", "license2", {"file": "b.json", "url": "https://example.test"}),
        ]
        with patch("godeng.data.english_nuer_pairs", return_value=iter(rows)):
            examples = build_examples(Path("unused"))
        self.assertEqual(len(examples), 2)
        self.assertEqual(len(examples[0].provenance), 2)
        self.assertEqual(examples[0].provenance[1]["url"], "https://example.test")

    def test_original_citation_and_identifier_are_captured(self):
        def fake_read(path):
            if path.name == "asb_corpus.json":
                return {"entries": [{"english_sentence": "hello", "nuer_sentence": "Malɛ", "book_id": "42", "citation": "credit"}]}
            return {"index": {}} if path.name == "english_nuer_indexed.json" else {"entries": []}
        with patch("godeng.data.read_json", side_effect=fake_read):
            pairs = list(english_nuer_pairs(Path("unused"), include_provenance=True))
        self.assertEqual(pairs[0][4]["book_id"], "42")
        self.assertEqual(pairs[0][4]["citation"], "credit")
