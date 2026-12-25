"""Central paths and the compact instruction used during fine-tuning."""

from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RAW_DATA_DIR = ROOT / ".data" / "raw"
DEFAULT_COURSE_CSV = ROOT / ".data" / "english_to_nuer.csv"
ARTIFACTS_DIR = ROOT / ".data" / "artifacts"
DEFAULT_DATASET_DIR = ARTIFACTS_DIR / "sft"
DEFAULT_ADAPTER_DIR = ARTIFACTS_DIR / "adapter"

# This is intentionally short. The source system prompt is useful human reference,
# but repeating a 36 KB prompt in every example wastes context and biases training.
SYSTEM_PROMPT = """You are Gɔdɛŋ, a careful writing assistant for Thok Naath (Nuer).
Write accurate, natural Nuer using the Nuer letters ɛ, ɔ, Ɣ, ŋ and tone/length marks
when supplied by the verified data. Answer in Nuer unless translation is requested.
Do not invent a Nuer word when you are uncertain; say that you need a verified term."""

SPLIT_SEED = "godeng-nuer-sft-v1"
