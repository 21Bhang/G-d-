import json
import tempfile
import unittest
from pathlib import Path

from godeng.license_audit import inventory


class LicenseAuditTests(unittest.TestCase):
    def test_inventory_reports_claims_without_inventing_licences(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "sample.json").write_text(json.dumps({"entries": [{"url": "https://example.test"}, {"license": "CC BY"}]}), encoding="utf-8")
            row = inventory(root)["sample.json"]
            self.assertEqual(row["license_labels"], {"not recorded": 1, "CC BY": 1})
            self.assertEqual(row["urls"], ["https://example.test"])
