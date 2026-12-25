"""Deterministic, Unicode-safe conversion of the verified Nuer data to SFT records."""

from __future__ import annotations

import hashlib
import json
import re
import unicodedata
from collections import Counter
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any, Iterable

from .config import RAW_DATA_DIR, SPLIT_SEED, SYSTEM_PROMPT

SPACE = re.compile(r"\s+")
REQUIRED_RAW_FILES = (
    "unified_dictionary.json", "elb_vocabulary.json", "elb_conversation.json", "elb_grammar.json",
    "elb_structures.json", "grammar.json", "examples.json", "asb_corpus.json", "english_nuer_indexed.json",
    "system_prompt.md", "THOK_NATH_GRAMMAR_RULES.md",
)


def validate_raw_files(raw_dir: Path) -> None:
    missing = [name for name in REQUIRED_RAW_FILES if not (raw_dir / name).is_file()]
    if missing:
        raise FileNotFoundError(f"Missing raw data files in {raw_dir}: {', '.join(missing)}. Copy the original files into this folder or use --raw-dir.")
    for name in REQUIRED_RAW_FILES:
        path = raw_dir / name
        if path.stat().st_size == 0:
            raise ValueError(f"Raw data file is empty: {path}")
        if path.suffix != ".json":
            continue
        try:
            payload = read_json(path)
        except (json.JSONDecodeError, UnicodeError, ValueError) as error:
            raise ValueError(f"Invalid JSON in {path}: {error}") from error
        if name == "english_nuer_indexed.json":
            index = payload.get("index")
            if not isinstance(index, dict) or not all(isinstance(bucket, list) for bucket in index.values()):
                raise ValueError(f"{path}: index must be an object of lists")
            rows = [row for bucket in index.values() for row in bucket]
        else:
            rows = payload.get("examples" if name == "examples.json" else "entries")
        if not isinstance(rows, list) or not rows:
            raise ValueError(f"{path}: expected a non-empty list of entries")
        for position, row in enumerate(rows, 1):
            if not isinstance(row, dict) or not clean_text(row.get("english", row.get("english_sentence"))) or not clean_text(row.get("nuer", row.get("nuer_sentence"))):
                raise ValueError(f"{path}: entry {position} needs non-empty English and Nuer text")


@dataclass(frozen=True)
class TrainingExample:
    """One supervised chat exchange, with its provenance retained for audit."""

    messages: list[dict[str, str]]
    source: str
    license: str
    kind: str
    provenance: list[dict[str, str]] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def clean_text(value: object) -> str:
    """Preserve Nuer diacritics while removing only malformed spacing/control chars."""
    if not isinstance(value, str):
        return ""
    value = unicodedata.normalize("NFC", value).replace("\u200b", " ")
    value = "".join(char for char in value if char == "\n" or not unicodedata.category(char).startswith("C"))
    return SPACE.sub(" ", value).strip()


def read_json(path: Path) -> dict[str, Any]:
    with path.open("r", encoding="utf-8") as handle:
        payload = json.load(handle)
    if not isinstance(payload, dict):
        raise ValueError(f"{path} must contain a JSON object")
    return payload


def english_nuer_pairs(raw_dir: Path, include_provenance: bool = False) -> Iterable[tuple]:
    """Yield (English, Nuer, source, licence) pairs from every bilingual JSON source."""
    def item(english: str, nuer: str, source: str, license_name: str, filename: str, row: dict) -> tuple:
        base = (english, nuer, source, license_name)
        if not include_provenance:
            return base
        provenance = {"file": filename, "source": source, "license": license_name}
        for key in ("id", "book_id", "page", "topic_number", "row_number", "source", "url", "nuer_book_url", "english_book_url", "citation"):
            value = row.get(key)
            if isinstance(value, (str, int)) and str(value).strip():
                provenance["original_source" if key == "source" else key] = str(value)
        return base + (provenance,)
    standard_sources = (
        ("unified_dictionary.json", "dictionary", "Community contribution / Open Source"),
        ("elb_vocabulary.json", "ELB vocabulary", "Open Source"),
        ("elb_conversation.json", "ELB conversation", "Open Source"),
        ("elb_grammar.json", "ELB grammar", "Open Source"),
        ("elb_structures.json", "ELB structures", "Open Source"),
        ("grammar.json", "ELB grammar duplicate", "Open Source"),
        ("examples.json", "curated examples", "See examples metadata"),
        ("asb_corpus.json", "African Storybook", "CC BY 4.0"),
    )
    for filename, source, fallback_license in standard_sources:
        payload = read_json(raw_dir / filename)
        rows = payload.get("entries", payload.get("examples", []))
        for row in rows:
            if not isinstance(row, dict):
                continue
            english = clean_text(row.get("english", row.get("english_sentence")))
            nuer = clean_text(row.get("nuer", row.get("nuer_sentence")))
            license_name = clean_text(row.get("license")) or fallback_license
            if english and nuer:
                yield item(english, nuer, source, license_name, filename, row)
                if filename == "unified_dictionary.json":
                    alternatives = row.get("alternatives", [])
                    if isinstance(alternatives, list):
                        for alternate in alternatives:
                            alternate = clean_text(alternate)
                            if alternate and alternate != nuer:
                                yield item(english, alternate, f"{source} alternative (entry {row.get('id', 'unknown')})", license_name, filename, row)

    # The indexed dictionary stores its 2,676 entries under A–Z buckets.
    indexed = read_json(raw_dir / "english_nuer_indexed.json")
    for bucket in indexed.get("index", {}).values():
        if not isinstance(bucket, list):
            continue
        for row in bucket:
            if isinstance(row, dict):
                english, nuer = clean_text(row.get("english")), clean_text(row.get("nuer"))
                if english and nuer:
                    yield item(english, nuer, "English–Nuer indexed dictionary", "Community contribution / Open Source", "english_nuer_indexed.json", row)
                    alternatives = row.get("alternatives", [])
                    if isinstance(alternatives, list):
                        for alternate in alternatives:
                            alternate = clean_text(alternate)
                            if alternate and alternate != nuer:
                                yield item(english, alternate, f"English–Nuer indexed dictionary alternative (entry {row.get('id', 'unknown')})", "Community contribution / Open Source", "english_nuer_indexed.json", row)


def _record(user: str, assistant: str, source: str, license_name: str, kind: str) -> TrainingExample:
    return TrainingExample(
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": user},
            {"role": "assistant", "content": assistant},
        ],
        source=source,
        license=license_name,
        kind=kind,
    )


def build_examples(raw_dir: Path = RAW_DATA_DIR, feedback_file: Path | None = None, course_csv: Path | None = None) -> list[TrainingExample]:
    """Make bidirectional translation/instruction examples, then exact-deduplicate them.

    No artificial articles are created here: the corpus does not contain enough
    long-form Nuer text to honestly supervise article generation. A base instruct
    model learns composition; this corpus teaches its Nuer terminology and style.
    """
    examples: list[TrainingExample] = []
    seen: dict[tuple[str, str], TrainingExample] = {}
    pairs = list(english_nuer_pairs(raw_dir, include_provenance=True))
    if course_csv is not None:
        from .course import course_pairs

        pairs.extend(course_pairs(course_csv))
    writing_records = []
    if feedback_file is not None:
        from .feedback import read_corrections

        for record in read_corrections(feedback_file).values():
            if record.get("status") == "approved" and record.get("training_permission") is True:
                if record.get("kind", "translation") == "translation":
                    pairs.append((record["english"], record["nuer"], f"community correction {record['id']}", "Contributor permission for training", {"source": "community correction", "id": record["id"], "reviewer": record["reviewer"]}))
                elif record.get("kind") in {"article", "post", "comment"}:
                    writing_records.append(record)
    for pair in pairs:
        english, nuer, source, license_name = pair[:4]
        provenance = pair[4] if len(pair) > 4 else {"source": source, "license": license_name}
        # Translation and short writing requests teach the desired English → Nuer path.
        prompts = (
            (f"Translate this into Nuer: {english}", nuer, "translation"),
            (f"Write this in Nuer: {english}", nuer, "writing"),
            (f"Translate this into English: {nuer}", english, "translation_nuer_to_english"),
        )
        for prompt, answer, kind in prompts:
            key = (prompt.casefold(), answer.casefold())
            if key not in seen:
                example = _record(prompt, answer, source, license_name, kind)
                example.provenance.append(provenance)
                examples.append(example)
                seen[key] = example
            elif provenance not in seen[key].provenance:
                seen[key].provenance.append(provenance)
    for record in writing_records:
        prompt = record["english"]
        answer = record["nuer"]
        key = (prompt.casefold(), answer.casefold())
        provenance = {"source": "community writing", "id": record["id"], "reviewer": record["reviewer"], "kind": record["kind"]}
        if key not in seen:
            example = _record(prompt, answer, f"community writing {record['id']}", "Contributor permission for training", f"writing_{record['kind']}")
            examples.append(example)
            seen[key] = example
        if provenance not in seen[key].provenance:
            seen[key].provenance.append(provenance)
    return examples


def split_name(example: TrainingExample, validation_percent: int) -> str:
    """Stable split by content, so reruns never move an example between splits."""
    if not 0 < validation_percent < 100:
        raise ValueError("validation_percent must be between 1 and 99")
    answer = example.messages[-1]["content"]
    digest = hashlib.sha256(f"{SPLIT_SEED}\0{answer}".encode("utf-8")).digest()[0]
    return "validation" if digest % 100 < validation_percent else "train"


def grouped_split_names(examples: list[TrainingExample], validation_percent: int) -> list[str]:
    """Group examples sharing English, Nuer, or source story IDs across splits."""
    if not 0 < validation_percent < 100:
        raise ValueError("validation_percent must be between 1 and 99")
    parent: dict[str, str] = {}

    def root(key: str) -> str:
        parent.setdefault(key, key)
        while parent[key] != key:
            parent[key] = parent[parent[key]]
            key = parent[key]
        return key

    pairs = []
    for example in examples:
        user = example.messages[1]["content"]
        input_text = user.split(": ", 1)[-1]
        english = example.messages[2]["content"] if example.kind == "translation_nuer_to_english" else input_text
        nuer = input_text if example.kind == "translation_nuer_to_english" else example.messages[2]["content"]
        left = "en:" + clean_text(english).casefold()
        right = "nuer:" + clean_text(nuer).casefold()
        left_root, right_root = root(left), root(right)
        if left_root != right_root:
            parent[max(left_root, right_root)] = min(left_root, right_root)
        for provenance in example.provenance:
            book_id = provenance.get("book_id")
            if book_id:
                story = "story:" + str(book_id)
                left_root, story_root = root(left), root(story)
                if left_root != story_root:
                    parent[max(left_root, story_root)] = min(left_root, story_root)
        pairs.append(left)
    result = []
    for left in pairs:
        digest = hashlib.sha256(f"{SPLIT_SEED}\0{root(left)}".encode("utf-8")).digest()
        result.append("validation" if int.from_bytes(digest[:8], "big") % 100 < validation_percent else "train")
    return result


def write_jsonl(
    examples: Iterable[TrainingExample], target_dir: Path, validation_percent: int = 5, raw_data_dir: Path = RAW_DATA_DIR,
    course_csv: Path | None = None,
) -> dict[str, Any]:
    examples = list(examples)
    assignments = grouped_split_names(examples, validation_percent)
    target_dir.mkdir(parents=True, exist_ok=True)
    handles = {
        "train": (target_dir / "train.jsonl").open("w", encoding="utf-8"),
        "validation": (target_dir / "validation.jsonl").open("w", encoding="utf-8"),
    }
    counts: Counter[str] = Counter()
    sources: Counter[str] = Counter()
    try:
        for example, split in zip(examples, assignments):
            handles[split].write(json.dumps(example.to_dict(), ensure_ascii=False) + "\n")
            counts[split] += 1
            sources[example.source] += 1
    finally:
        for handle in handles.values():
            handle.close()
    manifest = {
        "format": "chat JSONL: messages / source / license / kind",
        "counts": dict(counts),
        "sources": dict(sources),
        "validation_percent": validation_percent,
        "split_policy": "Connected components of exact normalized English, Nuer or story ID",
        "normalization": "Unicode NFC; control characters removed; whitespace collapsed",
        "raw_data_dir": str(raw_data_dir),
        "input_files": [path.name for path in sorted(raw_data_dir.iterdir()) if path.is_file()],
        "reference_documents": ["system_prompt.md", "THOK_NATH_GRAMMAR_RULES.md"],
    }
    if course_csv is not None:
        from .course import summarize_course

        with course_csv.open("rb") as handle:
            digest = hashlib.file_digest(handle, "sha256").hexdigest()
        manifest["course_csv"] = {"path": str(course_csv), "sha256": digest, **summarize_course(course_csv)}
    (target_dir / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return manifest
