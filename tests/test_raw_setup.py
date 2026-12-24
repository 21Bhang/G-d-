import tempfile
import unittest
from pathlib import Path

from godeng.data import REQUIRED_RAW_FILES, validate_raw_files


class RawSetupTests(unittest.TestCase):
    def test_preflight_names_missing_files_and_accepts_complete_directory(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            with self.assertRaisesRegex(FileNotFoundError, "unified_dictionary.json"):
                validate_raw_files(root)
            for name in REQUIRED_RAW_FILES:
                (root / name).touch()
            validate_raw_files(root)
