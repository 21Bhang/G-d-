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
