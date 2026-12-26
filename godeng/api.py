"""Local HTTP service for an already trained Gɔdɛŋ adapter."""

from __future__ import annotations

import argparse
import json
import os
import re
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Literal

from fastapi import FastAPI, HTTPException
from fastapi.responses import HTMLResponse
from pydantic import BaseModel, Field

from .config import DEFAULT_ADAPTER_DIR, SYSTEM_PROMPT
from .retrieval import VerifiedGlossary, grammar_reference, source_system_prompt

LOOKUP_REQUEST = re.compile(r"^(?:what is|how do you say|translate)\s+(.+?)(?:\s+(?:in|into)\s+(?:nuer|thok naath))?[?.!]*$", re.IGNORECASE)


class ChatMessage(BaseModel):
    role: Literal["user", "assistant"]
    content: str = Field(min_length=1, max_length=4_000)


class GenerationRequest(BaseModel):
    prompt: str = Field(min_length=1, max_length=4_000, description="English or Nuer writing request")
    content_type: Literal["article", "post", "comment", "reply", "translation", "general"] = "general"
    max_new_tokens: int = Field(default=300, ge=16, le=1_024)
    temperature: float = Field(default=0.35, ge=0, le=1.5)
    history: list[ChatMessage] = Field(default_factory=list, max_length=20, description="Previous messages, oldest first")
    target_language: Literal["nuer", "english"] = "nuer"


def validate_context_length(input_tokens: int, output_tokens: int, model_limit: int | None, tokenizer_limit: int | None) -> None:
    limits = [value for value in (model_limit, tokenizer_limit) if isinstance(value, int) and 0 < value < 1_000_000]
    if not limits:
        raise ValueError("The model context limit is unknown; cannot safely generate.")
    limit = min(limits)
    if input_tokens + output_tokens > limit:
        raise ValueError(f"Request needs {input_tokens + output_tokens} tokens but the model context limit is {limit}. Shorten the prompt or reduce max_new_tokens.")


class LocalGenerator:
    def __init__(self, adapter_dir: Path) -> None:
        config_path = adapter_dir / "training_config.json"
        if not config_path.is_file():
            raise RuntimeError(f"No trained adapter found at {adapter_dir}. Train one with godeng-train or specify --adapter-dir.")
        try:
            config = json.loads(config_path.read_text(encoding="utf-8"))
            base_model = config["base_model"]
            if not isinstance(base_model, str) or not base_model.strip():
                raise ValueError("base_model must be a non-empty string")
        except (OSError, ValueError, KeyError, TypeError) as error:
            raise RuntimeError(f"Invalid adapter training configuration {config_path}: {error}") from error
        if not (adapter_dir / "adapter_config.json").is_file():
            raise RuntimeError(f"Adapter configuration is missing in {adapter_dir}. Check the training output or select a complete adapter.")
        if not any((adapter_dir / name).is_file() for name in ("adapter_model.safetensors", "adapter_model.bin")):
            raise RuntimeError(f"Adapter weights are missing in {adapter_dir}. Check the training output or select a complete adapter.")
        try:
            import torch
            from peft import PeftModel
            from transformers import AutoModelForCausalLM, AutoTokenizer
        except ImportError as error:  # pragma: no cover - installation dependent
            raise RuntimeError("Install runtime dependencies with python -m pip install -e .") from error
        try:
            self.tokenizer = AutoTokenizer.from_pretrained(adapter_dir, use_fast=True)
        except (OSError, ValueError) as error:
            raise RuntimeError(f"Could not load tokenizer from adapter {adapter_dir}: {error}") from error
        if self.tokenizer.pad_token is None:
            self.tokenizer.pad_token = self.tokenizer.eos_token
        dtype = torch.bfloat16 if torch.cuda.is_available() else torch.float32
        try:
            base = AutoModelForCausalLM.from_pretrained(base_model, torch_dtype=dtype, device_map="auto" if torch.cuda.is_available() else None)
        except (OSError, ValueError) as error:
            raise RuntimeError(f"Could not load base model {base_model!r}; check the model name, network, or local cache: {error}") from error
        self.model = PeftModel.from_pretrained(base, adapter_dir).eval()
        self.device = self.model.device
        self.torch = torch

    def generate(self, request: GenerationRequest, references: str) -> str:
        language = "English" if request.target_language == "english" else "Nuer"
        task = f"Create a {request.content_type} in {language}." if request.content_type != "general" else f"Answer the request in {language}."
        user = f"{task}\nRequest: {request.prompt}\n\nVerified terminology (use only when it fits):\n{references}"
        messages = [{"role": "system", "content": SYSTEM_PROMPT}]
        messages.extend(message.model_dump() for message in request.history)
        messages.append({"role": "user", "content": user})
        inputs = self.tokenizer.apply_chat_template(messages, tokenize=True, add_generation_prompt=True, return_tensors="pt").to(self.device)
        validate_context_length(inputs.shape[-1], request.max_new_tokens,
                                getattr(self.model.config, "max_position_embeddings", None),
                                getattr(self.tokenizer, "model_max_length", None))
        with self.torch.inference_mode():
            generated = self.model.generate(
                inputs,
                max_new_tokens=request.max_new_tokens,
                do_sample=request.temperature > 0,
                temperature=max(request.temperature, 1e-5),
                top_p=0.9,
                pad_token_id=self.tokenizer.eos_token_id,
                eos_token_id=self.tokenizer.eos_token_id,
            )
        return self.tokenizer.decode(generated[0][inputs.shape[-1] :], skip_special_tokens=True).strip()


def create_app(adapter_dir: Path = DEFAULT_ADAPTER_DIR) -> FastAPI:
    state: dict[str, object] = {}

    @asynccontextmanager
    async def lifespan(_: FastAPI):
        state["glossary"] = VerifiedGlossary()
        try:
            state["generator"] = LocalGenerator(adapter_dir)
        except RuntimeError as error:
            state["generator"] = None
            state["model_error"] = str(error)
        yield

    app = FastAPI(title="Gɔdɛŋ", description="A local Nuer writing assistant", version="0.1.0", lifespan=lifespan)

    @app.get("/health")
    def health() -> dict[str, str]:
        return {"status": "ready", "name": "Gɔdɛŋ", "mode": "model" if state.get("generator") else "corpus"}

    @app.get("/", response_class=HTMLResponse)
    def home() -> str:
        return (Path(__file__).parent / "web" / "index.html").read_text(encoding="utf-8")

    @app.get("/v1/glossary")
    def glossary(query: str) -> dict[str, object]:
        finder = state.get("glossary")
        if not isinstance(finder, VerifiedGlossary):
            raise HTTPException(503, "Model is starting")
        return {"matches": [item.__dict__ for item in finder.search(query)]}

    @app.get("/v1/grammar-reference")
    def reference() -> dict[str, str]:
        return {"content": grammar_reference()}

    @app.get("/v1/source-system-prompt")
    def source_prompt() -> dict[str, str]:
        return {"content": source_system_prompt()}

    @app.post("/v1/generate")
    def generate(request: GenerationRequest) -> dict[str, str]:
        generator, finder = state.get("generator"), state.get("glossary")
        if not isinstance(generator, LocalGenerator) or not isinstance(finder, VerifiedGlossary):
            raise HTTPException(503, "Model is starting")
        try:
            answer = generator.generate(request, finder.context(request.prompt))
        except ValueError as error:
            raise HTTPException(422, str(error)) from error
        if not answer:
            raise HTTPException(502, "The local model returned no text")
        return {"text": answer, "language": request.target_language, "model": "Gɔdɛŋ"}

    @app.post("/v1/chat")
    def chat(request: GenerationRequest) -> dict[str, str]:
        generator, finder = state.get("generator"), state.get("glossary")
        if generator is not None and isinstance(finder, VerifiedGlossary):
            try:
                answer = generator.generate(request, finder.context(request.prompt))
            except ValueError as error:
                raise HTTPException(422, str(error)) from error
            if not answer:
                raise HTTPException(502, "The model returned no text")
            return {"text": answer, "mode": "model", "source": "Gɔdɛŋ model"}
        from .config import DEFAULT_COURSE_CSV
        from .translate import Translator

        try:
            translator = state.get("translator")
            if translator is None:
                translator = Translator(adapter_dir=adapter_dir, course_csv=DEFAULT_COURSE_CSV if DEFAULT_COURSE_CSV.is_file() else None, use_model=False)
                state["translator"] = translator
            direction = "nuer-en" if request.target_language == "english" else "en-nuer"
            matches, status = translator.translate(request.prompt, direction)
            if not matches and direction == "en-nuer":
                lookup = LOOKUP_REQUEST.fullmatch(request.prompt.strip())
                if lookup and len(lookup.group(1).split()) <= 3:
                    matches, status = translator.translate(lookup.group(1), direction)
        except (OSError, ValueError) as error:
            raise HTTPException(503, f"The local language data could not be loaded: {error}") from error
        if not matches:
            return {"text": "I couldn’t find an exact match in the local Nuer data. The writing model has not been trained yet, so I can’t reliably generate a new translation or response.", "mode": "corpus", "source": "No corpus match"}
        answer = "\n".join(value for value, _ in matches[:5])
        sources = ", ".join(dict.fromkeys(source for _, source in matches[:5]))
        return {"text": answer, "mode": "corpus", "source": f"{status} · {sources}"}

    return app


def main() -> None:
    parser = argparse.ArgumentParser(description="Serve Gɔdɛŋ locally.")
    parser.add_argument("--adapter-dir", type=Path, default=Path(os.environ.get("GODENG_ADAPTER_DIR", DEFAULT_ADAPTER_DIR)))
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8000)
    args = parser.parse_args()
    import uvicorn

    uvicorn.run(create_app(args.adapter_dir), host=args.host, port=args.port)


if __name__ == "__main__":
    main()
