"""Create a compatible Python environment without overwriting an existing one."""

from __future__ import annotations

import argparse
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def main() -> None:
    parser = argparse.ArgumentParser(description="Create a Python 3.12 environment for Gɔdɛŋ using uv.")
    parser.add_argument("--path", type=Path, default=ROOT / ".venv312", help="New virtual environment path")
    args = parser.parse_args()
    target = args.path.resolve()
    if target.exists():
        raise SystemExit(f"Environment path already exists: {target}. Choose another --path; nothing was overwritten.")
    uv = shutil.which("uv")
    if uv is None:
        raise SystemExit("uv was not found. Install it first with: python -m pip install --user uv")
    try:
        subprocess.run([uv, "python", "install", "3.12"], check=True)
        subprocess.run([uv, "venv", "--python", "3.12", "--seed", str(target)], check=True)
    except subprocess.CalledProcessError as error:
        raise SystemExit(f"Environment setup failed (exit {error.returncode}). Check network access and try again.") from error
    print(f"Created Python 3.12 environment: {target}")
    if sys.platform == "win32":
        print(f'Git Bash: source "{target.as_posix()}/Scripts/activate"')
    else:
        print(f'Activate: source "{target.as_posix()}/bin/activate"')
    print("Then install: python -m pip install -e .")


if __name__ == "__main__":
    main()
