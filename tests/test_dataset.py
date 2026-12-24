import json
import unittest
from pathlib import Path

from godeng.config import RAW_DATA_DIR
from godeng.data import build_examples, clean_text, write_jsonl


class DatasetTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.examples = build_examples(RAW_DATA_DIR)

    def test_clean_text_keeps_nuer_letters(self) -> None:
        self.assertEqual(clean_text("  Ɣän  kɛ  jɛn\u200b "), "Ɣän kɛ jɛn")

    def test_all_bilingual_sources_are_compiled(self) -> None:
        sources = {example.source for example in self.examples}
        self.assertGreater(len(self.examples), 10_000)
        self.assertTrue({"dictionary", "ELB vocabulary", "ELB conversation", "ELB grammar", "ELB structures", "curated examples", "African Storybook", "English–Nuer indexed dictionary"} <= sources)
        self.assertTrue(all(example.messages[-1]["content"] for example in self.examples))
        self.assertTrue(all("Gɔdɛŋ" in example.messages[0]["content"] for example in self.examples))

    def test_jsonl_has_auditable_manifest(self) -> None:
        from tempfile import TemporaryDirectory

        with TemporaryDirectory() as directory:
            target = Path(directory)
            manifest = write_jsonl(self.examples, target)
            self.assertGreater(manifest["counts"]["train"], manifest["counts"]["validation"])
            record = json.loads((target / "train.jsonl").read_text(encoding="utf-8").splitlines()[0])
            self.assertEqual(record["messages"][2]["role"], "assistant")
            self.assertTrue(record["source"])
