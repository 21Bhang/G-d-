"""Read the supplied Ethio Language Box English–Nuer course export."""

from __future__ import annotations

import csv
import argparse
import json
from collections import Counter
from pathlib import Path
from typing import Iterator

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
