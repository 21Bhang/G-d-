import tempfile
import unittest
from pathlib import Path

from godeng.api import LocalGenerator


class AdapterErrorTests(unittest.TestCase):
    def test_missing_and_invalid_adapter_report_actionable_errors(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            with self.assertRaisesRegex(RuntimeError, "No trained adapter"):
                LocalGenerator(root)
            (root / "training_config.json").write_text("{}", encoding="utf-8")
            with self.assertRaisesRegex(RuntimeError, "Invalid adapter training configuration"):
                LocalGenerator(root)
            (root / "training_config.json").write_text('{"base_model":"example"}', encoding="utf-8")
            with self.assertRaisesRegex(RuntimeError, "Adapter configuration is missing"):
                LocalGenerator(root)
            (root / "adapter_config.json").write_text("{}", encoding="utf-8")
            with self.assertRaisesRegex(RuntimeError, "Adapter weights are missing"):
                LocalGenerator(root)
