"""Inventory licence claims without asserting that rights have been cleared."""

from __future__ import annotations

import argparse
import json
from collections import Counter
from pathlib import Path

from .config import RAW_DATA_DIR
from .data import read_json


def inventory(raw_dir: Path) -> dict:
    result = {}
    for path in sorted(raw_dir.glob("*.json")):
        payload = read_json(path)
        rows = payload.get("entries", payload.get("examples", []))
        if path.name == "english_nuer_indexed.json":
            rows = [row for bucket in payload.get("index", {}).values() if isinstance(bucket, list) for row in bucket]
        if not isinstance(rows, list):
            raise ValueError(f"Invalid entries in {path}")
        labels: Counter[str] = Counter()
        urls: set[str] = set()
        citations: set[str] = set()
        for row in rows:
            if not isinstance(row, dict):
                raise ValueError(f"Invalid entry in {path}")
            labels[str(row.get("license") or "not recorded")] += 1
            for key in ("url", "nuer_book_url", "english_book_url"):
                if isinstance(row.get(key), str) and row[key].strip():
                    urls.add(row[key].strip())
            if isinstance(row.get("citation"), str) and row["citation"].strip():
                citations.add(row["citation"].strip())
        result[path.name] = {"entries": len(rows), "license_labels": dict(labels), "urls": sorted(urls), "citations": sorted(citations)}
    if not result:
        raise ValueError(f"No JSON files found in {raw_dir}")
    return result


def main() -> None:
    parser = argparse.ArgumentParser(description="Inventory raw data licence claims for human review.")
    parser.add_argument("--raw-dir", type=Path, default=RAW_DATA_DIR)
    args = parser.parse_args()
    try:
        report = {"note": "Recorded claims only; permissions and licence terms must be verified with rights holders.", "files": inventory(args.raw_dir)}
        print(json.dumps(report, ensure_ascii=True, indent=2))
    except (OSError, ValueError) as error:
        raise SystemExit(str(error)) from error


if __name__ == "__main__":
    main()
