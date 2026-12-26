# Gɔdɛŋ — Nuer writing assistant

Gɔdɛŋ is a Python training and local-serving project for Thok Naath (Nuer). The name is the requested **GODENG** rendered with Nuer orthographic letters (`ɔ`, `ɛ`, `ŋ`); it is a project name, not a claimed dictionary translation.

## Start the web chat

In Git Bash, from this folder:

```bash
source .venv312/Scripts/activate
python -m godeng.api
```

Open **http://127.0.0.1:8000**. The interface and API run together in one Python process. If a trained adapter is available, the chat uses it; otherwise the chat clearly labels exact matches from the local corpus and explains when it cannot generate a response. Conversations are stored in your browser on this device, not on the server. The local `.data/raw` files are required for corpus mode.

It replaces the previous hard-coded TypeScript response templates with a reproducible language-model workflow:

1. Builds an auditable Unicode-safe Nuer/English instruction dataset from `.data/raw`.
2. Fine-tunes an instruct base model with LoRA, so only a compact adapter is trained.
3. Serves the resulting assistant locally through a Python FastAPI API.
4. Grounds each request with a transparent lookup over the verified bilingual data.

The raw corpus is valuable but modest in size. It can teach a multilingual instruct model Nuer vocabulary, sentence patterns, and translation behaviour; by itself it cannot train a ChatGPT-scale model from scratch. Gɔdɛŋ therefore fine-tunes a capable base model and keeps the source glossary available at generation time. This is the practical route to articles, posts, comments, and replies while staying grounded in your data.

## Install

Use Python 3.11–3.13. (The installed Python 3.14 is intentionally not listed because stable PyTorch wheels may not be available for it.)

Your virtual environment must itself use a supported Python version. If an existing `.venv` uses Python 3.14, make a separate environment rather than reusing it. If `uv` is installed, run the following in Git Bash on Windows (the script downloads Python 3.12 if needed):

```bash
deactivate  # Only if another environment is active
python setup_environment.py
source .venv312/Scripts/activate
python --version             # Confirm Python 3.12.x
python -m pip install -e .
```

The script refuses to overwrite an existing `.venv312`. To use another location, pass `--path` with a new path. If `uv` is unavailable, install it with `python -m pip install --user uv` and reopen your terminal.

Alternatively, if Python 3.12 is already installed:

```bash
py -0p                       # Check installed Python versions
py -3.12 -m venv .venv312    # Requires Python 3.12 to be installed
source .venv312/Scripts/activate
python --version             # Confirm Python 3.12.x
python -m pip install --upgrade pip
python -m pip install -e '.[train-gpu]'
```

If `py -3.12` is unavailable, install Python 3.12 first and rerun these commands. Use `deactivate` before switching from an existing environment.

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -e ".[train-gpu]"
```

`train-gpu` installs `bitsandbytes`; omit that extra on CPU or non-NVIDIA machines:

```powershell
python -m pip install -e .
```

## Try English-to-Nuer translation in the terminal

With the Python environment activated, run `python -m godeng.translate` and type an English word or sentence. Type `quit` to exit. For a single request:

```bash
python -m godeng.translate "Grandmother brought fruit from the market."
# Reverse direction:
python -m godeng.translate --direction nuer-en
```

The command matches entries from your local bilingual corpus, ignoring capitalization and final punctuation. It also finds simple dictionary headwords such as `Holiday n`, and shows the original entry for context. If there is no match, it uses a trained adapter if available; otherwise it says a trained model is needed. Lookup does not train the model or learn automatically from chats. To incorporate reviewed data into model weights, prepare the data and retrain the adapter. The source corpus and adapter are not included in a fresh clone and must be provided separately. Translations need review by a Nuer speaker.

## Improve translations with reviewed corrections

Use corrections that you have permission to use for model training. Submit a translation, list pending entries, and ask a Nuer speaker to approve it:

```bash
python -m godeng.feedback submit --english "English text" --nuer "Nuer translation" --permission
python -m godeng.feedback list
python -m godeng.feedback approve CORRECTION_ID --reviewer "Reviewer name"
```

Approved corrections are available to the terminal translator immediately. They are also included the next time `godeng-prepare` runs. To incorporate them into model weights, prepare a new dataset and train a new adapter; preparation and training do not happen automatically:

For a community-reviewed writing example, use `submit --kind article` (or `post` or `comment`), put the writing request in `--english`, the Nuer response in `--nuer`, and include `--permission`. After review and approval it is included as a writing instruction, not as a translation. Actual licensed examples and Nuer-speaker review are still needed.

```bash
python -m godeng.prepare --output-dir .data/artifacts/sft-reviewed
python -m godeng.train --dataset-dir .data/artifacts/sft-reviewed --output-dir .data/artifacts/adapter-reviewed
python -m godeng.translate --adapter-dir .data/artifacts/adapter-reviewed
```

The training command still starts from the base model and requires appropriate hardware; this workflow does not claim to update weights continuously. Feedback is stored locally in `.data/artifacts/feedback/corrections.jsonl`. Since this repository has no `.gitignore`, do not accidentally commit private feedback, data, or model files.

## Prepare the clean bilingual dataset

The raw files are not tracked in Git. On a fresh clone, copy the original data into `.data/raw/`, preserving the filenames: `unified_dictionary.json`, `english_nuer_indexed.json`, `examples.json`, `grammar.json`, `asb_corpus.json`, `elb_vocabulary.json`, `elb_conversation.json`, `elb_grammar.json`, `elb_structures.json`, `system_prompt.md`, and `THOK_NATH_GRAMMAR_RULES.md`. Alternatively, supply their directory with `--raw-dir PATH`. Preparation checks for missing files before writing output.

If `.data/english_to_nuer.csv` exists, dataset preparation and the terminal translator include it automatically. To use a different file, pass `--course-csv PATH`; to exclude it, pass `--no-course`. Inspect the CSV without modifying it with `python -m godeng.course .data/english_to_nuer.csv`. The original 47 unanswered exercise rows remain in the CSV and are omitted from bilingual training pairs and lookups. The generated dataset manifest records a SHA-256 fingerprint, row counts, lesson counts and category counts. Course licence and permission claims remain unverified; see `DATA_LICENSE_REVIEW.md` before distributing data or model weights.

```powershell
godeng-prepare
# or: python -m godeng.prepare
```

This creates local files under `.data/artifacts/sft/`:

- `train.jsonl` and `validation.jsonl` — chat records containing a system instruction, English request, and Nuer answer.
- `manifest.json` — example counts and source attribution.

Every record is normalized to Unicode NFC, retains its source and licence field, and is split deterministically. The preparation step uses the bilingual content in `unified_dictionary`, English–Nuer index, ELB vocabulary/conversation/grammar/structures, curated examples, and African Storybook corpus. The grammar and system-prompt Markdown remain available as source references; they are not converted into synthetic Nuer answers.

## Train

First training downloads the selected base model. After that, the adapter and API can run entirely on your own machine.

```powershell
# NVIDIA GPU with enough VRAM for 4-bit Qwen 2.5 3B fine-tuning
godeng-train --load-in-4bit --epochs 3

# Short GPU smoke test; keep its output separate from your main adapter
godeng-train --load-in-4bit --max-steps 2 --output-dir .data/artifacts/adapter-smoke

# A smaller / different chat-template-compatible base model is also possible
godeng-train --base-model Qwen/Qwen2.5-1.5B-Instruct --epochs 3
```

The LoRA adapter, tokenizer, and the exact base-model reference are saved in `.data/artifacts/adapter/`. Do not delete `training_config.json`; the server uses it to load the matching base model.

## Run the local assistant

### Offline setup

With a completed adapter and internet access, run `python -m godeng.offline --adapter-dir PATH --download` to cache its base model. Keep the complete adapter directory, tokenizer and raw data on the machine. Then check the cache without downloading with `python -m godeng.offline --adapter-dir PATH`. In Git Bash, set `export HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1`, disconnect the network, and run `godeng-serve --adapter-dir PATH` followed by `python -m godeng.chat` in another terminal. Cached weights and access to the original model must already be available. This check does not replace an end-to-end offline inference test with your actual adapter.

```powershell
godeng-serve
```

In another terminal, activate the same environment and run `python -m godeng.chat` to send Nuer or English prompts to the running API. Use `/clear` to reset chat history and `quit` to exit. The terminal chat requires a trained adapter; the browser interface can also use corpus lookup.

It listens only on `127.0.0.1:8000`. Test it in another terminal:

```powershell
Invoke-RestMethod http://127.0.0.1:8000/v1/generate `
  -Method Post -ContentType 'application/json' `
  -Body '{"prompt":"Write a warm community post about peace.","content_type":"post"}'
```

Useful local endpoints:

| Endpoint | Purpose |
| --- | --- |
| `GET /health` | Confirms that the local model loaded. |
| `GET /v1/glossary?query=peace` | Shows verified English–Nuer matches used for grounding. |
| `GET /v1/grammar-reference` | Returns the supplied grammar reference unchanged. |
| `GET /v1/source-system-prompt` | Returns the supplied source prompt unchanged for review. |
| `POST /v1/generate` | Generates a Nuer article, post, comment, reply, or translation. |

For a follow-up, send up to 20 previous messages in `history`, oldest first, with `role` set to `user` or `assistant` and a `content` string. The caller holds the history; the server does not save it. The model context limit still applies.

## Data care

To prepare a held-out set for Nuer-speaker evaluation, run `python -m godeng.evaluate --validation .data/artifacts/sft-reviewed/validation.jsonl --output .data/artifacts/review-set.jsonl`. Fill in actual model outputs and have reviewers record accuracy, fluency, suitability, and notes. The export contains reference material and does not itself generate responses or ratings; retain source permissions and protect review data.

- Gɔdɛŋ preserves source and licence information in each prepared record. Review and respect the source licences before publishing a trained adapter.
- Ask Nuer speakers to evaluate generated long-form writing. The model can still make grammatical or cultural mistakes, particularly beyond the supplied data.
- The API supplies matching dictionary entries as context and tells the model not to invent unknown terms. This reduces errors; it does not replace human community review for high-stakes text.

## Verify the preparation code

In Git Bash, activate the Python 3.12 environment and run the dataset tests:

```bash
source .venv312/Scripts/activate
python -m unittest discover -s tests -p 'test_dataset.py' -v
```

To run all tests, use `python -m unittest discover -s tests -v`. The dataset tests require the local `.data/raw` files. Use a module name with `python -m`, not a path such as `tests/test_dataset.py`.

Model preparation, training, retrieval, and serving live in the Python `godeng/` package.
