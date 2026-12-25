"""Read the supplied Ethio Language Box English–Nuer course export."""

from __future__ import annotations

import csv
import argparse
import json
from collections import Counter
from pathlib import Path
from typing import Iterator
from urllib.parse import urlencode

COURSE_COLUMNS = ("topic_id", "category", "lesson_title", "item_number", "english", "nuer")


def read_course(path: Path) -> Iterator[dict[str, str]]:
    """Read UTF-8 with or without BOM, preserving untranslated exercise rows."""
    with path.open(encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle)
        if reader.fieldnames is None or any(name not in reader.fieldnames for name in COURSE_COLUMNS):
            raise ValueError(f"{path}: expected columns {', '.join(COURSE_COLUMNS)}")
        for line, row in enumerate(reader, 2):
            if None in row or any(row.get(name) is None for name in COURSE_COLUMNS):
                raise ValueError(f"{path}: malformed CSV row {line}")
            if not row["topic_id"].strip() or not row["english"].strip():
                raise ValueError(f"{path}: row {line} needs a topic ID and English text")
            yield {name: row[name] for name in COURSE_COLUMNS}


def summarize_course(path: Path) -> dict:
    rows = list(read_course(path))
    return {
        "rows": len(rows),
        "lessons": len({row["topic_id"].strip() for row in rows}),
        "unanswered": sum(not row["nuer"].strip() for row in rows),
        "categories": dict(Counter(row["category"].strip() for row in rows)),
    }


def course_pairs(path: Path) -> Iterator[tuple]:
    """Yield answered bilingual rows with source metadata for dataset preparation."""
    from .data import clean_text

    for row in read_course(path):
        english, nuer = clean_text(row["english"]), clean_text(row["nuer"])
        if not nuer:
            continue
        source = "Ethio Language Box course CSV"
        license_name = "Not verified; review source permissions"
        url = "https://ethiolanguagebox.com/learn?" + urlencode({"from": "English", "language": "Nuer", "topic": row["topic_id"].strip()})
        provenance = {"file": path.name, "source": source, "license": license_name, "url": url,
                      "topic_id": row["topic_id"].strip(), "category": row["category"].strip(),
                      "lesson_title": row["lesson_title"].strip(), "item_number": row["item_number"].strip()}
        yield english, nuer, source, license_name, provenance


def main() -> None:
    parser = argparse.ArgumentParser(description="Inspect an English–Nuer course CSV.")
    parser.add_argument("csv", type=Path)
    args = parser.parse_args()
    try:
        print(json.dumps(summarize_course(args.csv), ensure_ascii=True, indent=2))
    except (OSError, UnicodeError, ValueError, csv.Error) as error:
        raise SystemExit(str(error)) from error


if __name__ == "__main__":
    main()
