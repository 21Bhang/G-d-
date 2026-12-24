"""LoRA fine-tuning entrypoint. Imports heavy ML packages only when training starts."""

from __future__ import annotations

import argparse
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from .config import DEFAULT_ADAPTER_DIR, DEFAULT_DATASET_DIR
from .prepare import main as prepare_main


def dataset_fingerprints(dataset_dir: Path) -> dict[str, str]:
    fingerprints = {}
    for name in ("train.jsonl", "validation.jsonl", "manifest.json"):
        path = dataset_dir / name
        if path.is_file():
            digest = hashlib.sha256()
            with path.open("rb") as handle:
                for chunk in iter(lambda: handle.read(1024 * 1024), b""):
                    digest.update(chunk)
            fingerprints[name] = digest.hexdigest()
    return fingerprints


def _tokenize_chat(example: dict[str, Any], tokenizer: Any, max_length: int) -> dict[str, list[int]]:
    """Mask system/user tokens so gradient is applied only to the Nuer answer."""
    messages = example["messages"]
    prompt = tokenizer.apply_chat_template(messages[:2], tokenize=False, add_generation_prompt=True)
    answer = messages[2]["content"] + tokenizer.eos_token
    prompt_ids = tokenizer(prompt, add_special_tokens=False)["input_ids"]
    answer_ids = tokenizer(answer, add_special_tokens=False)["input_ids"]
    # Never discard the target merely to retain a long prompt.
    answer_ids = answer_ids[: max(1, max_length - 1)]
    prompt_ids = prompt_ids[-(max_length - len(answer_ids)) :]
    ids = prompt_ids + answer_ids
    return {"input_ids": ids, "attention_mask": [1] * len(ids), "labels": [-100] * len(prompt_ids) + answer_ids}


def main() -> None:
    parser = argparse.ArgumentParser(description="Fine-tune Gɔdɛŋ with a local LoRA adapter.")
    parser.add_argument("--base-model", default="Qwen/Qwen2.5-3B-Instruct", help="An instruct model with a chat template.")
    parser.add_argument("--dataset-dir", type=Path, default=DEFAULT_DATASET_DIR)
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_ADAPTER_DIR)
    parser.add_argument("--epochs", type=float, default=3)
    parser.add_argument("--learning-rate", type=float, default=2e-4)
    parser.add_argument("--batch-size", type=int, default=1)
    parser.add_argument("--grad-accumulation", type=int, default=16)
    parser.add_argument("--max-length", type=int, default=768)
    parser.add_argument("--max-steps", type=int, default=-1, help="Limit optimizer steps for a smoke test; -1 uses epochs.")
    parser.add_argument("--load-in-4bit", action="store_true", help="Requires bitsandbytes and an NVIDIA CUDA GPU.")
    args = parser.parse_args()

    if not (args.dataset_dir / "train.jsonl").exists():
        # Use the same code as the public preparation command, but preserve CLI defaults.
        import sys

        old_argv, sys.argv = sys.argv, ["godeng-prepare", "--output-dir", str(args.dataset_dir)]
        try:
            prepare_main()
        finally:
            sys.argv = old_argv

    try:
        import torch
        from datasets import load_dataset
        from peft import LoraConfig, get_peft_model, prepare_model_for_kbit_training
        from transformers import (
            AutoModelForCausalLM,
            AutoTokenizer,
            BitsAndBytesConfig,
            DataCollatorForSeq2Seq,
            Trainer,
            TrainingArguments,
        )
    except ImportError as error:  # pragma: no cover - depends on a GPU environment
        raise SystemExit("Install training dependencies first: python -m pip install -e '.[train-gpu]'") from error

    if args.load_in_4bit and not torch.cuda.is_available():
        raise SystemExit("--load-in-4bit requires an NVIDIA CUDA GPU and CUDA-enabled PyTorch; none is available in this environment.")
    tokenizer = AutoTokenizer.from_pretrained(args.base_model, use_fast=True)
    if tokenizer.pad_token is None:
        tokenizer.pad_token = tokenizer.eos_token
    model_kwargs: dict[str, Any] = {"torch_dtype": torch.bfloat16 if torch.cuda.is_available() else torch.float32}
    if args.load_in_4bit:
        model_kwargs.update({"device_map": "auto", "quantization_config": BitsAndBytesConfig(load_in_4bit=True)})
    model = AutoModelForCausalLM.from_pretrained(args.base_model, **model_kwargs)
    if args.load_in_4bit:
        model = prepare_model_for_kbit_training(model)
    model.config.use_cache = False
    model = get_peft_model(model, LoraConfig(r=16, lora_alpha=32, lora_dropout=0.05, target_modules="all-linear", task_type="CAUSAL_LM"))

    data = load_dataset("json", data_files={"train": str(args.dataset_dir / "train.jsonl"), "validation": str(args.dataset_dir / "validation.jsonl")})
    tokenized = data.map(
        lambda row: _tokenize_chat(row, tokenizer, args.max_length),
        remove_columns=data["train"].column_names,
        desc="Tokenizing chat examples",
    )
    training_args = TrainingArguments(
        output_dir=str(args.output_dir / "checkpoints"),
        num_train_epochs=args.epochs,
        max_steps=args.max_steps,
        learning_rate=args.learning_rate,
        per_device_train_batch_size=args.batch_size,
        per_device_eval_batch_size=args.batch_size,
        gradient_accumulation_steps=args.grad_accumulation,
        eval_strategy="epoch",
        save_strategy="epoch",
        logging_steps=10,
        bf16=torch.cuda.is_available() and torch.cuda.is_bf16_supported(),
        fp16=torch.cuda.is_available() and not torch.cuda.is_bf16_supported(),
        report_to="none",
        load_best_model_at_end=True,
        metric_for_best_model="eval_loss",
    )
    trainer = Trainer(
        model=model,
        args=training_args,
        train_dataset=tokenized["train"],
        eval_dataset=tokenized["validation"],
        data_collator=DataCollatorForSeq2Seq(tokenizer=tokenizer, label_pad_token_id=-100, pad_to_multiple_of=8 if torch.cuda.is_available() else None),
    )
    result = trainer.train()
    evaluation = trainer.evaluate()
    args.output_dir.mkdir(parents=True, exist_ok=True)
    trainer.save_model(str(args.output_dir))
    tokenizer.save_pretrained(args.output_dir)
    (args.output_dir / "training_config.json").write_text(
        json.dumps({"base_model": args.base_model, "max_length": args.max_length, "dataset_dir": str(args.dataset_dir)}, indent=2) + "\n",
        encoding="utf-8",
    )
    manifest_path = args.dataset_dir / "manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8")) if manifest_path.is_file() else None
    experiment = {
        "completed_at": datetime.now(timezone.utc).isoformat(),
        "base_model": args.base_model,
        "base_model_revision": getattr(model.config, "_commit_hash", None),
        "settings": {key: str(value) if isinstance(value, Path) else value for key, value in vars(args).items()},
        "dataset_sha256": dataset_fingerprints(args.dataset_dir),
        "dataset_manifest": manifest,
        "training_metrics": result.metrics,
        "evaluation_metrics": evaluation,
        "torch_version": str(torch.__version__),
    }
    (args.output_dir / "experiment.json").write_text(json.dumps(experiment, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Saved Gɔdɛŋ adapter to {args.output_dir}")


if __name__ == "__main__":
    main()
