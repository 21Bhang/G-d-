import unittest
from unittest.mock import patch

from godeng.retrieval import VerifiedGlossary, terms


class RetrievalTests(unittest.TestCase):
    def test_combining_marks_are_preserved_and_normalized(self):
        self.assertEqual(terms("Ri\u0331a\u0331ng"), {"ri\u0331a\u0331ng"})
        self.assertEqual(terms("a\u0308a"), terms("äa"))
        self.assertNotEqual(terms("Ri\u0331a\u0331ng"), terms("Riang"))

    def test_common_words_do_not_drown_out_topic(self):
        rows = [("the house", "house", "test", "test"), ("peace", "peace-nuer", "test", "test")]
        with patch("godeng.retrieval.english_nuer_pairs", return_value=iter(rows)):
            glossary = VerifiedGlossary()
        self.assertEqual([x.english for x in glossary.search("write a post about the peace")], ["peace"])
        self.assertEqual(glossary.search("the")[0].english, "the house")

    def test_exact_english_and_nuer_matches_rank_first(self):
        rows = [("peace and love", "other", "test", "test"), ("peace", "lɔc", "test", "test"),
                ("an example with lɔc", "another", "test", "test")]
        with patch("godeng.retrieval.english_nuer_pairs", return_value=iter(rows)):
            glossary = VerifiedGlossary()
        self.assertEqual(glossary.search("peace")[0].english, "peace")
        self.assertEqual(glossary.search("lɔc")[0].english, "peace")
        self.assertEqual(glossary.search("peace", 0), [])
