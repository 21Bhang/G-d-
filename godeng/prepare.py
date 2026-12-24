"""Command-line dataset preparation for Gɔdɛŋ."""

from __future__ import annotations

import argparse
from pathlib import Path

from .config import DEFAULT_DATASET_DIR, RAW_DATA_DIR
from .data import build_examples, validate_raw_files, write_jsonl
from .feedback import DEFAULT_FEEDBACK


def main() -> None:
    parser = argparse.ArgumentParser(description="Build the audited Nuer SFT dataset.")
    parser.add_argument("--raw-dir", type=Path, default=RAW_DATA_DIR)
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_DATASET_DIR)
    parser.add_argument("--validation-percent", type=int, default=5)
    parser.add_argument("--feedback-file", type=Path, default=DEFAULT_FEEDBACK)
    args = parser.parse_args()
    try:
        validate_raw_files(args.raw_dir)
    except (OSError, ValueError) as error:
        raise SystemExit(str(error)) from error
    manifest = write_jsonl(build_examples(args.raw_dir, args.feedback_file), args.output_dir, args.validation_percent, args.raw_dir)
    print(f"Prepared {sum(manifest['counts'].values()):,} examples in {args.output_dir}")
    print(f"Train: {manifest['counts'].get('train', 0):,}; validation: {manifest['counts'].get('validation', 0):,}")


if __name__ == "__main__":
    main()
