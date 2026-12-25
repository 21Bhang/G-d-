"""Command-line dataset preparation for Gɔdɛŋ."""

from __future__ import annotations

import argparse
from pathlib import Path

from .config import DEFAULT_COURSE_CSV, DEFAULT_DATASET_DIR, RAW_DATA_DIR
from .data import build_examples, validate_raw_files, write_jsonl
from .feedback import DEFAULT_FEEDBACK


def main() -> None:
    parser = argparse.ArgumentParser(description="Build the audited Nuer SFT dataset.")
    parser.add_argument("--raw-dir", type=Path, default=RAW_DATA_DIR)
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_DATASET_DIR)
    parser.add_argument("--validation-percent", type=int, default=5)
    parser.add_argument("--feedback-file", type=Path, default=DEFAULT_FEEDBACK)
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--course-csv", type=Path, help="Path to the English–Nuer course CSV")
    group.add_argument("--no-course", action="store_true", help="Exclude the default course CSV")
    args = parser.parse_args()
    try:
        validate_raw_files(args.raw_dir)
    except (OSError, ValueError) as error:
        raise SystemExit(str(error)) from error
    course = None if args.no_course else (args.course_csv or (DEFAULT_COURSE_CSV if DEFAULT_COURSE_CSV.is_file() else None))
    try:
        examples = build_examples(args.raw_dir, args.feedback_file, course)
        manifest = write_jsonl(examples, args.output_dir, args.validation_percent, args.raw_dir, course)
    except (OSError, ValueError, UnicodeError) as error:
        raise SystemExit(f"Unable to prepare dataset: {error}") from error
    print(f"Prepared {sum(manifest['counts'].values()):,} examples in {args.output_dir}")
    print(f"Train: {manifest['counts'].get('train', 0):,}; validation: {manifest['counts'].get('validation', 0):,}")


if __name__ == "__main__":
    main()
