"""Interactive terminal chat using the local Gɔdɛŋ generation API."""

from __future__ import annotations

import argparse
import json
import sys
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


def request_response(url: str, prompt: str, history: list[dict[str, str]]) -> str:
    body = json.dumps({"prompt": prompt, "history": history[-20:]}, ensure_ascii=False).encode("utf-8")
    request = Request(url.rstrip("/") + "/v1/generate", data=body,
                      headers={"Content-Type": "application/json; charset=utf-8"}, method="POST")
    try:
        with urlopen(request, timeout=300) as response:
            data = json.load(response)
    except HTTPError as error:
        try:
            detail = json.loads(error.read().decode("utf-8")).get("detail", error.reason)
        except (ValueError, UnicodeError):
            detail = error.reason
        raise RuntimeError(f"Generation API returned HTTP {error.code}: {detail}") from error
    except (URLError, TimeoutError, OSError) as error:
        raise RuntimeError(f"Cannot reach the generation API at {url}. Start it with godeng-serve. {error}") from error
    if not isinstance(data, dict) or not isinstance(data.get("text"), str) or not data["text"].strip():
        raise RuntimeError("Generation API returned an invalid response.")
    return data["text"]


def main() -> None:
    parser = argparse.ArgumentParser(description="Chat with a running local Gɔdɛŋ API.")
    parser.add_argument("--url", default="http://127.0.0.1:8000", help="Base URL of the running API")
    args = parser.parse_args()
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    history: list[dict[str, str]] = []
    print("Gɔdɛŋ chat. Type quit to exit; /clear resets conversation history.")
    while True:
        try:
            prompt = input("You: ").strip()
        except (EOFError, KeyboardInterrupt):
            print()
            return
        if prompt.casefold() in {"quit", "exit"}:
            return
        if prompt == "/clear":
            history.clear()
            print("Conversation cleared.")
            continue
        if not prompt:
            continue
        try:
            answer = request_response(args.url, prompt, history)
        except RuntimeError as error:
            print(error)
            continue
        print(f"Gɔdɛŋ: {answer}")
        history.extend([{"role": "user", "content": prompt}, {"role": "assistant", "content": answer}])
        history = history[-20:]


if __name__ == "__main__":
    main()
