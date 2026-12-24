"""Translate English from the local bilingual corpus or a trained adapter."""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

from .config import DEFAULT_ADAPTER_DIR, RAW_DATA_DIR
from .data import clean_text, english_nuer_pairs
from .feedback import DEFAULT_FEEDBACK, read_corrections

PART_OF_SPEECH = re.compile(r"\s+(?:n|noun|v|verb|adj|adjective|adv|adverb|pron|pronoun|prep|preposition)\.?$", re.IGNORECASE)
WORD_OR_SHORT_PHRASE = re.compile(r"^[^\W\d_]+(?:[ '-][^\W\d_]+){0,2}$", re.UNICODE)


def lookup_key(text: str) -> str:
    return clean_text(text).casefold().strip(" \t.!?")


def dictionary_headwords(english: str, source: str) -> list[str]:
    """Extract only clearly marked dictionary headwords, never words from sentences."""
    if source not in {"dictionary", "English–Nuer indexed dictionary"}:
        return []
    stripped = PART_OF_SPEECH.sub("", clean_text(english))
    candidates = [piece.strip() for piece in stripped.split(",")]
    if not all(WORD_OR_SHORT_PHRASE.fullmatch(piece) for piece in candidates):
        return []
    return candidates


class Translator:
    def __init__(self, raw_dir: Path = RAW_DATA_DIR, adapter_dir: Path = DEFAULT_ADAPTER_DIR, feedback_file: Path = DEFAULT_FEEDBACK) -> None:
        self.raw_dir = raw_dir
        self.adapter_dir = adapter_dir
        self.feedback_file = feedback_file
        self.pairs: dict[str, list[tuple[str, str]]] = {}
        self.headwords: dict[str, list[tuple[str, str]]] = {}
        for english, nuer, source, _ in english_nuer_pairs(raw_dir):
            results = self.pairs.setdefault(lookup_key(english), [])
            if not any(answer == nuer for answer, _ in results):
                results.append((nuer, source))
            for word in dictionary_headwords(english, source):
                entries = self.headwords.setdefault(lookup_key(word), [])
                if not any(answer == nuer for answer, _ in entries):
                    entries.append((nuer, f"{source}: {english}"))
        self.model = None
        self.glossary = None

    def translate(self, text: str) -> tuple[list[tuple[str, str]], str]:
        text = clean_text(text)
        if not text:
            return [], "Please enter English text."
        approved = [(item["nuer"], f"community correction, reviewed by {item['reviewer']}")
                    for item in read_corrections(self.feedback_file).values()
                    if item.get("status") == "approved" and lookup_key(item["english"]) == lookup_key(text)]
        if approved:
            return approved, "Reviewed community translation"
        matches = self.pairs.get(lookup_key(text), [])
        if matches:
            return matches, "Matches from the bilingual corpus (ignoring capitalization and final punctuation)"
        matches = self.headwords.get(lookup_key(text), [])
        if matches:
            return matches, "Dictionary headword matches; check context and meaning"
        if not (self.adapter_dir / "training_config.json").is_file():
            return [], "No exact match in the corpus. A trained model is required to translate new sentences."
        from .api import GenerationRequest, LocalGenerator
        from .retrieval import VerifiedGlossary

        if self.model is None:
            self.model = LocalGenerator(self.adapter_dir)
            self.glossary = VerifiedGlossary(self.raw_dir)
        answer = self.model.generate(
            GenerationRequest(prompt=f"Translate into Nuer: {text}", content_type="translation", temperature=0),
            self.glossary.context(text),
        )
        return ([(answer, "trained model")] if answer else []), "Model-generated translation; review with a Nuer speaker."


def show(translator: Translator, text: str) -> bool:
    matches, status = translator.translate(text)
    print(status)
    for nuer, source in matches:
        print(f"Nuer: {nuer}  [source: {source}]")
    return bool(matches)


def main() -> None:
    parser = argparse.ArgumentParser(description="Translate English to Nuer using your local data.")
    parser.add_argument("text", nargs="?", help="English word or sentence; omit for an interactive session")
    parser.add_argument("--raw-dir", type=Path, default=RAW_DATA_DIR)
    parser.add_argument("--adapter-dir", type=Path, default=DEFAULT_ADAPTER_DIR)
    parser.add_argument("--feedback-file", type=Path, default=DEFAULT_FEEDBACK)
    args = parser.parse_args()
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    try:
        translator = Translator(args.raw_dir, args.adapter_dir, args.feedback_file)
        if args.text is not None:
            if not show(translator, args.text):
                raise SystemExit(1)
            return
        print("English to Nuer. Type quit to exit.")
        while True:
            try:
                text = input("English: ")
            except (EOFError, KeyboardInterrupt):
                print()
                break
            if text.strip().casefold() in {"quit", "exit"}:
                break
            show(translator, text)
    except (OSError, ValueError) as error:
        raise SystemExit(f"Unable to load translation data: {error}") from error


if __name__ == "__main__":
    main()
