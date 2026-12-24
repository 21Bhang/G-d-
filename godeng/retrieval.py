"""Small, transparent retrieval layer for grounding generated Nuer text."""

from __future__ import annotations

import unicodedata
from dataclasses import dataclass
from pathlib import Path

from .config import RAW_DATA_DIR
from .data import clean_text, english_nuer_pairs

ENGLISH_STOPWORDS = frozenset("a an the and or of to in on for from with is are was were be this that it i we you he she they write create article post comment about please".split())


def terms(text: str) -> set[str]:
    tokens: list[str] = []
    current = ""
    for char in clean_text(text).casefold():
        category = unicodedata.category(char)
        if category.startswith(("L", "N")) or (current and category.startswith("M")):
            current += char
        else:
            if current:
                tokens.append(current)
            current = ""
    if current:
        tokens.append(current)
    return {word for word in tokens if sum(unicodedata.category(char).startswith(("L", "N")) for char in word) > 1}


@dataclass(frozen=True)
class Gloss:
    english: str
    nuer: str
    source: str


class VerifiedGlossary:
    """Lexical overlap retrieval; simple enough to inspect and run fully offline."""

    def __init__(self, raw_dir: Path = RAW_DATA_DIR) -> None:
        entries: dict[tuple[str, str], Gloss] = {}
        for english, nuer, source, _license in english_nuer_pairs(raw_dir):
            entries.setdefault((english.casefold(), nuer.casefold()), Gloss(english, nuer, source))
        self.entries = tuple(entries.values())

    def search(self, query: str, limit: int = 10) -> list[Gloss]:
        if limit <= 0:
            return []
        query_terms = terms(query)
        # Filter only when meaningful terms remain. Queries such as "the" may
        # themselves be dictionary lookups and must remain searchable.
        informative = query_terms - ENGLISH_STOPWORDS
        query_terms = informative or query_terms
        ranked: list[tuple[int, Gloss]] = []
        normalized_query = clean_text(query).casefold().strip(" .!?")
        for entry in self.entries:
            score = len(query_terms & terms(entry.english)) * 3 + len(query_terms & terms(entry.nuer))
            if normalized_query and normalized_query in {entry.english.casefold().strip(" .!?"), entry.nuer.casefold().strip(" .!?")}:
                score += 100
            if score:
                ranked.append((score, entry))
        ranked.sort(key=lambda item: (-item[0], len(item[1].english)))
        return [entry for _, entry in ranked[:limit]]

    def context(self, query: str, limit: int = 10) -> str:
        matches = self.search(query, limit)
        if not matches:
            return "No verified glossary entry matched this request. Do not invent terminology."
        return "\n".join(f"- {item.english} → {item.nuer} ({item.source})" for item in matches)


def grammar_reference(raw_dir: Path = RAW_DATA_DIR) -> str:
    """Return the human-authored grammar reference without pretending it is model output."""
    return (raw_dir / "THOK_NATH_GRAMMAR_RULES.md").read_text(encoding="utf-8")


def source_system_prompt(raw_dir: Path = RAW_DATA_DIR) -> str:
    """Expose the supplied source prompt for review without treating it as generated text."""
    return (raw_dir / "system_prompt.md").read_text(encoding="utf-8")
