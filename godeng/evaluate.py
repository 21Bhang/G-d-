"""Export held-out examples for human evaluation of Nuer generation."""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

from .config import DEFAULT_DATASET_DIR


def export_review_set(validation: Path, output: Path, limit: int = 100) -> int:
    if limit < 1:
        raise ValueError("limit must be at least 1")
    if output.exists():
        raise FileExistsError(f"Refusing to overwrite existing evaluation file: {output}")
    rows = []
    seen: set[tuple[str, str]] = set()
    with validation.open(encoding="utf-8") as handle:
        for line in handle:
            record = json.loads(line)
            if record.get("kind") not in {"translation", "writing"}:
                continue
            messages = record["messages"]
            key = (messages[1]["content"].split(": ", 1)[-1], messages[2]["content"])
            if key in seen:
                continue
            seen.add(key)
            rows.append({"english": key[0], "reference_nuer": key[1], "source": record.get("source"),
                         "provenance": record.get("provenance", []), "generated_nuer": "", "reviewer": "",
                         "accuracy": None, "fluency": None, "suitability": None, "notes": ""})
    rows.sort(key=lambda row: hashlib.sha256((row["english"] + "\0" + row["reference_nuer"]).encode("utf-8")).digest())
    chosen = rows[:limit]
    if not chosen:
        raise ValueError("No eligible held-out examples found")
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open("x", encoding="utf-8") as handle:
        for row in chosen:
            handle.write(json.dumps(row, ensure_ascii=False) + "\n")
    return len(chosen)


def main() -> None:
    parser = argparse.ArgumentParser(description="Export held-out examples for Nuer-speaker review.")
    parser.add_argument("--validation", type=Path, default=DEFAULT_DATASET_DIR / "validation.jsonl")
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--limit", type=int, default=100)
    args = parser.parse_args()
    try:
        count = export_review_set(args.validation, args.output, args.limit)
    except (OSError, ValueError, KeyError) as error:
        raise SystemExit(str(error)) from error
    print(f"Exported {count} held-out review items to {args.output}. No model output or human ratings were generated.")


if __name__ == "__main__":
    main()
