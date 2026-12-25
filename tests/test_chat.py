import io
import json
import unittest
from unittest.mock import patch
from urllib.error import URLError

from godeng.chat import request_response


class FakeResponse(io.BytesIO):
    pass


class ChatTests(unittest.TestCase):
    def test_sends_prompt_history_and_reads_generation(self):
        def fake_open(request, timeout):
            payload = json.loads(request.data)
            self.assertEqual(payload["prompt"], "hello")
            self.assertEqual(payload["history"][0]["content"], "earlier")
            return FakeResponse(b'{"text":"answer"}')
        with patch("godeng.chat.urlopen", side_effect=fake_open):
            self.assertEqual(request_response("http://localhost", "hello", [{"role": "user", "content": "earlier"}]), "answer")

    def test_connection_error_is_actionable(self):
        with patch("godeng.chat.urlopen", side_effect=URLError("offline")):
            with self.assertRaisesRegex(RuntimeError, "godeng-serve"):
                request_response("http://localhost", "hello", [])
