"""Check or download the base-model cache required by a local adapter."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from .config import DEFAULT_ADAPTER_DIR


def cache_base(adapter_dir: Path, download: bool = False) -> str:
    from huggingface_hub import snapshot_download

    path = adapter_dir / "training_config.json"
    if not path.is_file():
        raise ValueError(f"No trained adapter configuration at {path}")
    config = json.loads(path.read_text(encoding="utf-8"))
    model = config.get("base_model")
    if not isinstance(model, str) or not model.strip():
        raise ValueError(f"Missing base_model in {path}")
    if not (adapter_dir / "adapter_config.json").is_file() or not any((adapter_dir / x).is_file() for x in ("adapter_model.safetensors", "adapter_model.bin")):
        raise ValueError(f"Adapter configuration or weights missing from {adapter_dir}")
    return snapshot_download(repo_id=model, local_files_only=not download)


def main() -> None:
    parser = argparse.ArgumentParser(description="Check or download the base-model cache.")
    parser.add_argument("--adapter-dir", type=Path, default=DEFAULT_ADAPTER_DIR)
    parser.add_argument("--download", action="store_true", help="Download the base model; without this flag check the local cache only")
    args = parser.parse_args()
    try:
        print(f"Base model cache: {cache_base(args.adapter_dir, args.download)}")
    except Exception as error:
        raise SystemExit(f"Offline model check failed: {error}") from error


if __name__ == "__main__":
    main()
