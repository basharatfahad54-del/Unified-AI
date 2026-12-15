# Unified AI Humanizer Backend

A backend-only, modular AI humanization service that combines the strongest ideas from the two source projects in this workspace:

- **Humanizer Main** (skill/prompt-based editor): AI-writing pattern taxonomy, voice/meaning-preservation rules, and rewrite guidance.
- **Turnitout-Humanizer** (product/docs): deterministic humanization pipeline concepts (AI-tell scrubbing, phrase rewrites, syntax variation, n-gram disruption, API-oriented workflow).

This project exposes a FastAPI backend for text analysis and humanization. No frontend is included.

For Vercel deployment settings and environment variables, see
[`docs/VERCEL_DEPLOYMENT.md`](../docs/VERCEL_DEPLOYMENT.md).

## What Was Integrated

### From Humanizer Main
- AI-writing pattern awareness (chatbot residue, staged openings, inflated significance, filler transitions, vague attribution, etc.).
- Rewrite philosophy: preserve meaning/facts, remove AI tells, vary rhythm, keep tone appropriate to context.
- Humanization prompt/system instructions used by the LLM rewriting mode.
- Style-aware editing guidance (academic/professional/casual/technical/neutral).

Source files inspected: `SKILL.md`, `README.md`, `AGENTS.md`, pattern lists and editing rules.

### From Turnitout-Humanizer
- Deterministic, modular text-processing pipeline design.
- Rule-based stages inspired by documented engine: phrase replacement / AI-tell scrubber, discourse marker rotation, sentence variation, contraction/style handling, synonym substitution, n-gram audit/disruption.
- API-first backend shape (humanize/analyze/config endpoints, batch processing, telemetry, warnings).
- Enterprise-style options concept (intensity, style, protected terms, seed, stage toggles).

Source files inspected: `README.md`, `docs/ENTERPRISE_API.md`, `docs/architecture.md`, `docs/script.js` (demo simulator logic), docs/site structure.

### New/Unified Additions
- Single FastAPI backend with clean modular structure.
- Four processing modes:
  - `rule`: deterministic rule-based pipeline (works offline, no API key).
  - `llm`: OpenAI-compatible LLM rewrite using Humanizer-style system prompt.
  - `local_model`: local HuggingFace seq2seq model inference (optional).
  - `hybrid`: rule-based pass + optional LLM/local-model refinement; falls back safely to rule output.
- Text analysis endpoint (`/v1/analyze`) that returns heuristic AI-tell score and signals.
- Chunking support for long inputs.
- Protected-term preservation.
- Seeded deterministic behavior for rule pipeline.
- Fine-tuning dataset prep + training + evaluation scripts for seq2seq models.

## Project Structure

```text
unified-ai-humanizer/
  app/
    api/
      routes.py
    core/
      config.py
      logging.py
    models/
      schemas.py
    processing/
      analyzer.py
      ai_tell_scrubber.py
      ngram_auditor.py
      pipeline.py
      synonym_substituter.py
      syntax_transforms.py
      text_utils.py
    services/
      humanizer_service.py
      llm_rewriter.py
      model_manager.py
    training/
      dataset_prep.py
      train_seq2seq.py
    main.py
  scripts/
    prepare_data.py
    train.py
    evaluate.py
  tests/
    test_api.py
    test_analyzer.py
    test_pipeline.py
  datasets/
    raw/
    processed/
  configs/
  .env.example
  .gitignore
  main.py
  pytest.ini
  requirements.txt
  README.md
```

## Requirements

- Python 3.10+ (tested with Python 3.13 in this workspace)
- Runtime dependencies from `requirements.txt`
- Test dependencies from `requirements-dev.txt`

Optional ML dependencies (for local model inference/fine-tuning):

```bash
pip install transformers torch datasets accelerate sentencepiece rouge-score
```

## Setup

```bash
cd unified-ai-humanizer
python -m venv .venv
# Windows:
.venv\Scripts\activate
# Linux/macOS:
# source .venv/bin/activate

pip install -r requirements-dev.txt
copy .env.example .env   # Windows
# cp .env.example .env   # Linux/macOS
```

## Run the Backend

```bash
cd unified-ai-humanizer
python main.py
```

Or with uvicorn directly:

```bash
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

API docs:
- Swagger UI: `http://localhost:8000/docs`
- ReDoc: `http://localhost:8000/redoc`
- Health: `http://localhost:8000/health`

## API Endpoints

### `GET /health`
Service health.

### `GET /v1/config`
Returns defaults, configured modes, and whether LLM/local model is configured.

### `POST /v1/analyze`
Heuristic AI-writing analysis.

```json
{
  "text": "Moreover, this robust solution is a game changer."
}
```

### `POST /v1/humanize`
Humanize text.

```json
{
  "text": "Great question! In conclusion, it is important to delve into this robust framework.",
  "options": {
    "mode": "rule",
    "intensity": 75,
    "style": "professional",
    "preserve_meaning": true,
    "preserve_formatting": true,
    "protected_terms": ["ResNet-50"],
    "seed": 42
  }
}
```

Modes:
- `rule` (default-safe, offline)
- `llm` (requires `LLM_API_KEY`)
- `local_model` (requires `LOCAL_MODEL_NAME` and transformers/torch installed)
- `hybrid` (rule + optional refinement; falls back to rule-only with warning)

### `POST /v1/humanize/batch`
Humanize multiple items in one request.

## Model / Fine-Tuning

### Current model status
- **Rule engine:** implemented and working (deterministic, offline).
- **LLM integration:** implemented (OpenAI-compatible API) but requires user-provided API key/config.
- **Local transformer model integration:** implemented (HuggingFace `text2text-generation`) but requires user-selected model and ML dependencies.
- **Fine-tuning:** training pipeline is implemented, but **actual fine-tuning was NOT completed in this workspace** because no training dataset/GPU-run was provided/executed here.

### Dataset format (JSONL)
Create a JSONL file with pairs:

```json
{"input_text":"AI-like input...","target_text":"Humanized target...","style":"academic"}
```

### Prepare dataset
```bash
python scripts/prepare_data.py --input ./datasets/raw/pairs.jsonl --train-out ./datasets/processed/train.jsonl --eval-out ./datasets/processed/eval.jsonl
```

### Train (fine-tune)
```bash
python scripts/train.py --base-model t5-small --train-file ./datasets/processed/train.jsonl --eval-file ./datasets/processed/eval.jsonl --output-dir ./app/training/artifacts/humanizer-t5
```

### Evaluate
```bash
python scripts/evaluate.py --model ./app/training/artifacts/humanizer-t5 --eval-file ./datasets/processed/eval.jsonl
```

### Use a fine-tuned local model
Set in `.env`:

```env
LOCAL_MODEL_NAME=./app/training/artifacts/humanizer-t5
LOCAL_MODEL_DEVICE=cpu
```

Then call `/v1/humanize` with `"mode": "local_model"` or `"mode": "hybrid"`.

## Testing

Run tests:

```bash
cd unified-ai-humanizer
python -m pytest -q
```

The test suite covers:
- rule pipeline behavior (scrubbing, protected terms)
- analyzer scoring/signals
- API endpoints (health/config/analyze/humanize/batch/validation)

## Notes / Limitations

- Rule-based humanization is heuristic and safe by default, but not a guarantee against all AI detectors.
- Synonym substitution uses a curated builtin map and (optionally) WordNet when available; it is intentionally conservative.
- LLM/local-model modes depend on external model availability/configuration.
- No frontend/UI is included by design.
- The original Turnitout-Humanizer repository copy in this workspace contained docs/site assets and API documentation but not the full proprietary backend engine source; its documented architecture and pipeline concepts were used to design the unified backend.
- The original Humanizer Main project was a writing-skill/prompt package (not a traditional API backend); its patterns and editing rules were integrated into the backend's rule/LLM guidance.
