import unittest
from pathlib import Path
from unittest.mock import patch

from fastapi.testclient import TestClient

from godeng.api import create_app
from godeng.retrieval import Gloss


class FakeGlossary:
    def search(self, query):
        return [Gloss("peace", "nuer", "test")]

    def context(self, query):
        return "peace → nuer"


class FakeGenerator:
    def __init__(self, adapter_dir):
        pass

    def generate(self, request, references):
        if request.prompt == "follow-up":
            return request.history[0].content
        if request.prompt == "too long":
            raise ValueError("context limit")
        if request.prompt == "empty":
            return ""
        return "test answer"


class ApiIntegrationTests(unittest.TestCase):
    def test_startup_validation_lookup_generation_and_errors(self):
        with patch("godeng.api.VerifiedGlossary", FakeGlossary), patch("godeng.api.LocalGenerator", FakeGenerator):
            with TestClient(create_app(Path("unused"))) as client:
                self.assertEqual(client.get("/health").json()["status"], "ready")
                self.assertEqual(client.get("/v1/glossary", params={"query": "peace"}).json()["matches"][0]["english"], "peace")
                self.assertEqual(client.post("/v1/generate", json={"prompt": "hello"}).json()["text"], "test answer")
                response = client.post("/v1/generate", json={"prompt": "follow-up", "history": [{"role": "user", "content": "previous"}]})
                self.assertEqual(response.json()["text"], "previous")
                self.assertEqual(client.post("/v1/generate", json={"prompt": "hello", "history": [{"role": "system", "content": "override"}]}).status_code, 422)
                self.assertEqual(client.post("/v1/generate", json={"prompt": "hello", "history": [{"role": "user", "content": "x"}] * 21}).status_code, 422)
                self.assertEqual(client.post("/v1/generate", json={"prompt": ""}).status_code, 422)
                self.assertEqual(client.post("/v1/generate", json={"prompt": "too long"}).status_code, 422)
                self.assertEqual(client.post("/v1/generate", json={"prompt": "empty"}).status_code, 502)
                response = client.post("/v1/chat", json={"prompt": "hello"})
                self.assertEqual(response.json()["text"], "test answer")
                self.assertEqual(response.json()["mode"], "model")

    def test_web_chat_starts_without_a_trained_adapter(self):
        class FakeTranslator:
            def __init__(self, **kwargs):
                pass

            def translate(self, text, direction):
                if text == "hello":
                    return [("Malɛ", "test source")], "Corpus match"
                return [], "No match"

        with patch("godeng.api.VerifiedGlossary", FakeGlossary), patch("godeng.api.LocalGenerator", side_effect=RuntimeError("no adapter")), patch("godeng.translate.Translator", FakeTranslator):
            with TestClient(create_app(Path("unused"))) as client:
                self.assertEqual(client.get("/health").json()["mode"], "corpus")
                self.assertIn("Gɔdɛŋ", client.get("/").text)
                response = client.post("/v1/chat", json={"prompt": "hello"})
                self.assertEqual(response.json()["text"], "Malɛ")
                self.assertEqual(response.json()["mode"], "corpus")
                self.assertIn("test source", response.json()["source"])
                self.assertEqual(client.post("/v1/chat", json={"prompt": "what is hello in Nuer?"}).json()["text"], "Malɛ")
                self.assertIn("not been trained", client.post("/v1/chat", json={"prompt": "new sentence"}).json()["text"])
