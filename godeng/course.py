"""Read the supplied Ethio Language Box English–Nuer course export."""

from __future__ import annotations

import csv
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
