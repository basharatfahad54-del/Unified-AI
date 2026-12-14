"""
Simple evaluation script for a fine-tuned seq2seq humanizer model.

Computes basic metrics on a JSONL eval set:
- exact match rate (rarely useful but simple)
- average length ratio
- ROUGE-L (if rouge-score installed)

Usage:
  python scripts/evaluate.py --model ./app/training/artifacts --eval-file ./datasets/processed/eval.jsonl
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))


def read_jsonl(path: str | Path):
    rows = []
    with open(path, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                rows.append(json.loads(line))
    return rows


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--model", required=True, help="Model path or HuggingFace model name.")
    parser.add_argument("--eval-file", required=True)
    parser.add_argument("--max-samples", type=int, default=100)
    parser.add_argument("--max-length", type=int, default=512)
    args = parser.parse_args()

    try:
        from transformers import pipeline  # type: ignore
    except Exception as e:
        raise SystemExit(
            "transformers is required for evaluation. Install with: pip install transformers torch sentencepiece"
        ) from e

    rows = read_jsonl(args.eval_file)[: args.max_samples]
    if not rows:
        raise SystemExit("No eval rows found.")

    gen = pipeline("text2text-generation", model=args.model, tokenizer=args.model, device=-1)

    preds = []
    refs = []
    for row in rows:
        inp = row.get("input_text") or row.get("input") or ""
        ref = row.get("target_text") or row.get("target") or ""
        if not inp or not ref:
            continue
        out = gen("humanize: " + inp, max_length=args.max_length, num_return_sequences=1)[0]["generated_text"]
        preds.append(out.strip())
        refs.append(ref.strip())

    if not preds:
        raise SystemExit("No valid eval pairs found.")

    exact = sum(1 for p, r in zip(preds, refs) if p == r) / len(preds)
    avg_len_ratio = sum(len(p.split()) / max(len(r.split()), 1) for p, r in zip(preds, refs)) / len(preds)

    metrics = {
        "samples": len(preds),
        "exact_match_rate": round(exact, 4),
        "avg_length_ratio_pred_to_ref": round(avg_len_ratio, 4),
    }

    # Optional ROUGE-L
    try:
        from rouge_score import rouge_scorer  # type: ignore

        scorer = rouge_scorer.RougeScorer(["rougeL"], use_stemmer=True)
        scores = [scorer.score(r, p)["rougeL"].fmeasure for p, r in zip(preds, refs)]
        metrics["rougeL_f1"] = round(sum(scores) / len(scores), 4)
    except Exception:
        metrics["rougeL_f1"] = None
        metrics["rouge_note"] = "Install rouge-score for ROUGE-L metric."

    print(json.dumps(metrics, indent=2))


if __name__ == "__main__":
    main()
