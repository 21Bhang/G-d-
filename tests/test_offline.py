import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from godeng.offline import cache_base


class OfflineTests(unittest.TestCase):
    def test_cache_check_is_local_only_unless_download_requested(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            with self.assertRaisesRegex(ValueError, "No trained adapter"):
                cache_base(root)
            (root / "training_config.json").write_text('{"base_model":"owner/model"}', encoding="utf-8")
            (root / "adapter_config.json").touch()
            (root / "adapter_model.safetensors").touch()
            with patch("huggingface_hub.snapshot_download", return_value="cached") as snapshot:
                self.assertEqual(cache_base(root), "cached")
                snapshot.assert_called_with(repo_id="owner/model", local_files_only=True)
                cache_base(root, download=True)
                snapshot.assert_called_with(repo_id="owner/model", local_files_only=False)
