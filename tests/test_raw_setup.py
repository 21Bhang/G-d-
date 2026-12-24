import json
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
                path = root / name
                pair = {"english": "a", "nuer": "b"}
                if name == "english_nuer_indexed.json":
                    payload = {"index": {"A": [pair]}}
                else:
                    payload = {"examples" if name == "examples.json" else "entries": [pair]}
                path.write_text(json.dumps(payload) if name.endswith(".json") else "reference", encoding="utf-8")
            validate_raw_files(root)
            (root / "elb_vocabulary.json").write_text("{", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "Invalid JSON"):
                validate_raw_files(root)
            (root / "elb_vocabulary.json").write_text('{"entries":[{"english":"a"}]}', encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "entry 1"):
                validate_raw_files(root)
