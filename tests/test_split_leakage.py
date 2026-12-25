import unittest

from godeng.data import _record, grouped_split_names


class SplitLeakageTests(unittest.TestCase):
    def test_connected_alternatives_stay_together_and_order_independent(self):
        pairs = [("Translate this into Nuer: house", "a"), ("Write this in Nuer: house", "b"),
                 ("Translate this into Nuer: home", "b"), ("Translate this into Nuer: different", "c")]
        records = [_record(en, nuer, "test", "test", "test") for en, nuer in pairs]
        splits = grouped_split_names(records, 20)
        self.assertEqual(len(set(splits[:3])), 1)
        self.assertEqual(splits, list(reversed(grouped_split_names(list(reversed(records)), 20))))

    def test_story_pages_and_duplicate_sources_share_one_split(self):
        first = _record("Translate this into Nuer: first", "one", "test", "test", "test")
        second = _record("Translate this into Nuer: second", "two", "test", "test", "test")
        other = _record("Translate this into Nuer: other", "three", "test", "test", "test")
        first.provenance.append({"book_id": "story-1"})
        second.provenance.extend([{"book_id": "story-1"}, {"book_id": "story-2"}])
        other.provenance.append({"book_id": "story-2"})
        for percent in (5, 20, 50, 90):
            self.assertEqual(len(set(grouped_split_names([first, second, other], percent))), 1)

    def test_reverse_translation_stays_with_forward_pair(self):
        forward = _record("Translate this into Nuer: house", "nuer", "test", "test", "translation")
        reverse = _record("Translate this into English: nuer", "house", "test", "test", "translation_nuer_to_english")
        for percent in (5, 20, 50, 90):
            self.assertEqual(len(set(grouped_split_names([forward, reverse], percent))), 1)
