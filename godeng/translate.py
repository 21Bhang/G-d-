"""Translate English from the local bilingual corpus or a trained adapter."""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

from .config import DEFAULT_ADAPTER_DIR, DEFAULT_COURSE_CSV, RAW_DATA_DIR
from .data import clean_text, english_nuer_pairs
from .course import course_pairs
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
    def __init__(self, raw_dir: Path = RAW_DATA_DIR, adapter_dir: Path = DEFAULT_ADAPTER_DIR, feedback_file: Path = DEFAULT_FEEDBACK, course_csv: Path | None = None, use_model: bool = True) -> None:
        self.raw_dir = raw_dir
        self.adapter_dir = adapter_dir
        self.feedback_file = feedback_file
        self.use_model = use_model
        self.pairs: dict[str, list[tuple[str, str]]] = {}
        self.reverse_pairs: dict[str, list[tuple[str, str]]] = {}
        self.headwords: dict[str, list[tuple[str, str]]] = {}
        pairs = list(english_nuer_pairs(raw_dir))
        if course_csv is not None:
            pairs.extend(pair[:4] for pair in course_pairs(course_csv))
        for english, nuer, source, _ in pairs:
            results = self.pairs.setdefault(lookup_key(english), [])
            if not any(answer == nuer for answer, _ in results):
                results.append((nuer, source))
            reverse = self.reverse_pairs.setdefault(lookup_key(nuer), [])
            if not any(answer == english for answer, _ in reverse):
                reverse.append((english, source))
            for word in dictionary_headwords(english, source):
                entries = self.headwords.setdefault(lookup_key(word), [])
                if not any(answer == nuer for answer, _ in entries):
                    entries.append((nuer, f"{source}: {english}"))
        self.model = None
        self.glossary = None

    def translate(self, text: str, direction: str = "en-nuer") -> tuple[list[tuple[str, str]], str]:
        text = clean_text(text)
        if not text:
            return [], "Please enter English text."
        if direction not in {"en-nuer", "nuer-en"}:
            raise ValueError("Unsupported translation direction")
        source_field, target_field = ("english", "nuer") if direction == "en-nuer" else ("nuer", "english")
        approved = [(item[target_field], f"community correction, reviewed by {item['reviewer']}")
                    for item in read_corrections(self.feedback_file).values()
                    if item.get("status") == "approved" and item.get("kind", "translation") == "translation" and lookup_key(item[source_field]) == lookup_key(text)]
        if approved:
            return approved, "Reviewed community translation"
        matches = (self.pairs if direction == "en-nuer" else self.reverse_pairs).get(lookup_key(text), [])
        if matches:
            return matches, "Matches from the bilingual corpus (ignoring capitalization and final punctuation)"
        matches = self.headwords.get(lookup_key(text), []) if direction == "en-nuer" else []
        if matches:
            return matches, "Dictionary headword matches; check context and meaning"
        if not self.use_model or not (self.adapter_dir / "training_config.json").is_file():
            return [], "No exact match in the corpus. A trained model is required to translate new sentences."
        from .api import GenerationRequest, LocalGenerator
        from .retrieval import VerifiedGlossary

        if self.model is None:
            self.model = LocalGenerator(self.adapter_dir)
            self.glossary = VerifiedGlossary(self.raw_dir)
        answer = self.model.generate(
            GenerationRequest(prompt=f"Translate into {'Nuer' if direction == 'en-nuer' else 'English'}: {text}", content_type="translation", target_language="nuer" if direction == "en-nuer" else "english", temperature=0),
            self.glossary.context(text),
        )
        return ([(answer, "trained model")] if answer else []), "Model-generated translation; review with a Nuer speaker."


def show(translator: Translator, text: str, direction: str = "en-nuer") -> bool:
    matches, status = translator.translate(text, direction)
    print(status)
    for nuer, source in matches:
        print(f"{'Nuer' if direction == 'en-nuer' else 'English'}: {nuer}  [source: {source}]")
    return bool(matches)


def main() -> None:
    parser = argparse.ArgumentParser(description="Translate English to Nuer using your local data.")
    parser.add_argument("text", nargs="?", help="English word or sentence; omit for an interactive session")
    parser.add_argument("--raw-dir", type=Path, default=RAW_DATA_DIR)
    parser.add_argument("--adapter-dir", type=Path, default=DEFAULT_ADAPTER_DIR)
    parser.add_argument("--feedback-file", type=Path, default=DEFAULT_FEEDBACK)
    parser.add_argument("--direction", choices=("en-nuer", "nuer-en"), default="en-nuer")
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--course-csv", type=Path, help="Path to English–Nuer course CSV")
    group.add_argument("--no-course", action="store_true", help="Exclude the default course CSV")
    args = parser.parse_args()
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    try:
        course = None if args.no_course else (args.course_csv or (DEFAULT_COURSE_CSV if DEFAULT_COURSE_CSV.is_file() else None))
        translator = Translator(args.raw_dir, args.adapter_dir, args.feedback_file, course)
        if args.text is not None:
            if not show(translator, args.text, args.direction):
                raise SystemExit(1)
            return
        print(f"{'English to Nuer' if args.direction == 'en-nuer' else 'Nuer to English'}. Type quit to exit.")
        while True:
            try:
                text = input("English: " if args.direction == "en-nuer" else "Nuer: ")
            except (EOFError, KeyboardInterrupt):
                print()
                break
            if text.strip().casefold() in {"quit", "exit"}:
                break
            show(translator, text, args.direction)
    except (OSError, ValueError) as error:
        raise SystemExit(f"Unable to load translation data: {error}") from error


if __name__ == "__main__":
    main()
