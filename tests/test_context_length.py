import unittest

from godeng.api import validate_context_length


class ContextLengthTests(unittest.TestCase):
    def test_prompt_and_output_must_fit_smallest_real_limit(self):
        validate_context_length(80, 20, 100, 10**30)
        with self.assertRaisesRegex(ValueError, "context limit is 100"):
            validate_context_length(81, 20, 200, 100)
        with self.assertRaisesRegex(ValueError, "unknown"):
            validate_context_length(1, 1, None, 10**30)
