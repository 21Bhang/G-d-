import hashlib
import tempfile
import unittest
from pathlib import Path

from godeng.train import dataset_fingerprints


class ExperimentTests(unittest.TestCase):
    def test_fingerprint_records_exact_dataset_bytes(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory)
            (path / "train.jsonl").write_bytes(b"example\n")
            self.assertEqual(dataset_fingerprints(path), {"train.jsonl": hashlib.sha256(b"example\n").hexdigest()})
