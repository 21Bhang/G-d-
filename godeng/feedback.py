"""Collect and approve community-provided translation corrections locally."""

from __future__ import annotations

import argparse
import json
import sys
import uuid
from datetime import datetime, timezone
from pathlib import Path

from .config import ARTIFACTS_DIR
from .data import clean_text

DEFAULT_FEEDBACK = ARTIFACTS_DIR / "feedback" / "corrections.jsonl"


def append_event(path: Path, event: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(event, ensure_ascii=False) + "\n")


def read_corrections(path: Path) -> dict[str, dict]:
    if not path.exists():
        return {}
    records: dict[str, dict] = {}
    with path.open(encoding="utf-8") as handle:
        for line_number, line in enumerate(handle, 1):
            try:
                event = json.loads(line)
                if event["event"] == "submission":
                    records[event["id"]] = {**event, "status": "pending"}
                elif event["event"] == "approval" and event["id"] in records:
                    records[event["id"]].update(status="approved", reviewer=event["reviewer"])
            except (ValueError, KeyError, TypeError) as error:
                raise ValueError(f"Invalid feedback record at {path}:{line_number}") from error
    return records


def submit(path: Path, english: str, nuer: str, permission: bool, kind: str = "translation") -> str:
    if kind not in {"translation", "article", "post", "comment"}:
        raise ValueError("Unsupported example kind.")
    english, nuer = clean_text(english), clean_text(nuer)
    if not english or not nuer:
        raise ValueError("Both English and Nuer text are required.")
    if not permission:
        raise ValueError("Permission to use this translation for training is required.")
    record_id = uuid.uuid4().hex
    append_event(path, {"event": "submission", "id": record_id, "english": english, "nuer": nuer,
                        "kind": kind, "training_permission": True, "created_at": datetime.now(timezone.utc).isoformat()})
    return record_id


def approve(path: Path, record_id: str, reviewer: str) -> None:
    reviewer = clean_text(reviewer)
    records = read_corrections(path)
    if record_id not in records:
        raise ValueError(f"Correction not found: {record_id}")
    if not reviewer:
        raise ValueError("Reviewer name is required.")
    if records[record_id]["status"] == "approved":
        raise ValueError("Correction is already approved.")
    append_event(path, {"event": "approval", "id": record_id, "reviewer": reviewer,
                        "created_at": datetime.now(timezone.utc).isoformat()})


def main() -> None:
    parser = argparse.ArgumentParser(description="Collect and review Nuer translation corrections.")
    parser.add_argument("--file", type=Path, default=DEFAULT_FEEDBACK)
    commands = parser.add_subparsers(dest="command", required=True)
    add = commands.add_parser("submit", help="Save a correction for review")
    add.add_argument("--english", required=True)
    add.add_argument("--nuer", required=True)
    add.add_argument("--permission", action="store_true", help="Confirm permission for model training")
    add.add_argument("--kind", choices=("translation", "article", "post", "comment"), default="translation", help="For writing, --english is the writing request")
    commands.add_parser("list", help="List corrections and review status")
    review = commands.add_parser("approve", help="Approve a correction after review")
    review.add_argument("id")
    review.add_argument("--reviewer", required=True)
    args = parser.parse_args()
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    try:
        if args.command == "submit":
            print(f"Saved pending correction: {submit(args.file, args.english, args.nuer, args.permission, args.kind)}")
        elif args.command == "approve":
            approve(args.file, args.id, args.reviewer)
            print(f"Approved correction: {args.id}")
        else:
            records = read_corrections(args.file)
            if not records:
                print("No corrections saved.")
            for record in records.values():
                print(f"{record['id']} [{record['status']}] {record['english']} → {record['nuer']}")
    except (OSError, ValueError) as error:
        raise SystemExit(str(error)) from error


if __name__ == "__main__":
    main()
