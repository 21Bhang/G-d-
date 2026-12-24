import unittest
from unittest.mock import patch

from godeng.retrieval import VerifiedGlossary


class RetrievalTests(unittest.TestCase):
    def test_common_words_do_not_drown_out_topic(self):
        rows = [("the house", "house", "test", "test"), ("peace", "peace-nuer", "test", "test")]
        with patch("godeng.retrieval.english_nuer_pairs", return_value=iter(rows)):
            glossary = VerifiedGlossary()
        self.assertEqual([x.english for x in glossary.search("write a post about the peace")], ["peace"])
        self.assertEqual(glossary.search("the")[0].english, "the house")
