"""
Dataset preparation utilities for fine-tuning a seq2seq humanizer model.

Expected input format (JSONL): one JSON object per line with at least:
  {"input_text": "<AI-like text>", "target_text": "<humanized text>"}

Optional fields: style, source, notes.
"""

from __future__ import annotations

import json
import random
from pathlib import Path
from typing import Iterable


def read_jsonl(path: str | Path) -> list[dict]:
    rows: list[dict] = []
    with open(path, "r", encoding="utf-8") as f:
        for line_no, line in enumerate(f, start=1):
            line = line.strip()
            if not line:
                continue
            try:
                obj = json.loads(line)
            except json.JSONDecodeError as e:
                raise ValueError(f"Invalid JSON on line {line_no} in {path}: {e}") from e
            rows.append(obj)
    return rows


def write_jsonl(rows: Iterable[dict], path: str | Path) -> None:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        for row in rows:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")


def normalize_example(row: dict) -> dict | None:
    inp = (row.get("input_text") or row.get("input") or row.get("source") or "").strip()
    tgt = (row.get("target_text") or row.get("target") or row.get("humanized") or "").strip()
    if not inp or not tgt:
        return None
    if inp == tgt:
        return None
    out = {
        "input_text": inp,
        "target_text": tgt,
        "style": (row.get("style") or "neutral").strip().lower(),
    }
    return out


def prepare_dataset(
    input_path: str | Path,
    train_path: str | Path,
    eval_path: str | Path,
    *,
    eval_ratio: float = 0.1,
    seed: int = 42,
    max_examples: int | None = None,
) -> dict:
    rows = read_jsonl(input_path)
    cleaned: list[dict] = []
    seen = set()
    for row in rows:
        ex = normalize_example(row)
        if not ex:
            continue
        key = (ex["input_text"], ex["target_text"])
        if key in seen:
            continue
        seen.add(key)
        cleaned.append(ex)

    rng = random.Random(seed)
    rng.shuffle(cleaned)
    if max_examples is not None:
        cleaned = cleaned[:max_examples]

    if not cleaned:
        raise ValueError("No valid training examples found after cleaning.")

    n_eval = max(1, int(len(cleaned) * eval_ratio)) if len(cleaned) > 1 else 0
    eval_rows = cleaned[:n_eval]
    train_rows = cleaned[n_eval:] if n_eval else cleaned

    # Ensure at least 1 train row
    if not train_rows:
        train_rows = eval_rows
        eval_rows = []

    write_jsonl(train_rows, train_path)
    write_jsonl(eval_rows, eval_path)

    return {
        "input_rows": len(rows),
        "cleaned_rows": len(cleaned),
        "train_rows": len(train_rows),
        "eval_rows": len(eval_rows),
        "train_path": str(train_path),
        "eval_path": str(eval_path),
    }
