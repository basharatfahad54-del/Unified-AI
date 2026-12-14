"""
Fine-tuning script for a seq2seq humanizer model (e.g., T5/FLAN-T5/BART).

This script is intentionally explicit and runnable when dependencies + data are available.
It does NOT claim to have completed training automatically; run it with a prepared dataset.
"""

from __future__ import annotations

import argparse
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from app.core.config import get_settings


@dataclass
class TrainConfig:
    base_model: str
    train_file: str
    eval_file: str
    output_dir: str
    max_source_length: int = 512
    max_target_length: int = 512
    batch_size: int = 4
    learning_rate: float = 5e-5
    num_epochs: int = 3
    weight_decay: float = 0.01
    logging_steps: int = 10
    save_total_limit: int = 2
    seed: int = 42


def _load_dataset(train_file: str, eval_file: str):
    try:
        from datasets import load_dataset  # type: ignore
    except Exception as e:
        raise RuntimeError(
            "Missing dependency 'datasets'. Install ML deps: pip install transformers datasets torch accelerate sentencepiece"
        ) from e

    data_files = {"train": train_file}
    if eval_file and Path(eval_file).exists():
        data_files["validation"] = eval_file
    return load_dataset("json", data_files=data_files)


def train(cfg: TrainConfig) -> dict[str, Any]:
    try:
        from transformers import (  # type: ignore
            AutoModelForSeq2SeqLM,
            AutoTokenizer,
            DataCollatorForSeq2Seq,
            Seq2SeqTrainer,
            Seq2SeqTrainingArguments,
            set_seed,
        )
    except Exception as e:
        raise RuntimeError(
            "Missing dependency 'transformers'. Install ML deps: pip install transformers datasets torch accelerate sentencepiece"
        ) from e

    set_seed(cfg.seed)
    dataset = _load_dataset(cfg.train_file, cfg.eval_file)
    tokenizer = AutoTokenizer.from_pretrained(cfg.base_model)
    model = AutoModelForSeq2SeqLM.from_pretrained(cfg.base_model)

    def preprocess(batch: dict[str, list[str]]):
        inputs = ["humanize: " + x for x in batch["input_text"]]
        model_inputs = tokenizer(
            inputs,
            max_length=cfg.max_source_length,
            truncation=True,
        )
        labels = tokenizer(
            text_target=batch["target_text"],
            max_length=cfg.max_target_length,
            truncation=True,
        )
        model_inputs["labels"] = labels["input_ids"]
        return model_inputs

    remove_cols = dataset["train"].column_names
    tokenized = dataset.map(preprocess, batched=True, remove_columns=remove_cols)

    args = Seq2SeqTrainingArguments(
        output_dir=cfg.output_dir,
        evaluation_strategy="epoch" if "validation" in tokenized else "no",
        learning_rate=cfg.learning_rate,
        per_device_train_batch_size=cfg.batch_size,
        per_device_eval_batch_size=cfg.batch_size,
        weight_decay=cfg.weight_decay,
        save_total_limit=cfg.save_total_limit,
        num_train_epochs=cfg.num_epochs,
        predict_with_generate=True,
        logging_steps=cfg.logging_steps,
        save_strategy="epoch",
        report_to=[],
        fp16=False,
    )

    data_collator = DataCollatorForSeq2Seq(tokenizer=tokenizer, model=cfg.base_model)
    # DataCollatorForSeq2Seq expects model object in newer versions; handle both
    try:
        data_collator = DataCollatorForSeq2Seq(tokenizer=tokenizer, model=model)
    except Exception:
        pass

    trainer = Seq2SeqTrainer(
        model=model,
        args=args,
        train_dataset=tokenized["train"],
        eval_dataset=tokenized.get("validation"),
        tokenizer=tokenizer,
        data_collator=data_collator,
    )

    train_result = trainer.train()
    trainer.save_model(cfg.output_dir)
    tokenizer.save_pretrained(cfg.output_dir)

    metrics = train_result.metrics
    trainer.log_metrics("train", metrics)
    trainer.save_metrics("train", metrics)
    trainer.save_state()

    return {"status": "completed", "output_dir": cfg.output_dir, "metrics": metrics}


def build_arg_parser() -> argparse.ArgumentParser:
    settings = get_settings()
    p = argparse.ArgumentParser(description="Fine-tune a seq2seq model for AI humanization.")
    p.add_argument("--base-model", default=settings.training_base_model)
    p.add_argument("--train-file", default=settings.training_dataset_path)
    p.add_argument("--eval-file", default=settings.training_eval_dataset_path)
    p.add_argument("--output-dir", default=settings.training_output_dir)
    p.add_argument("--max-source-length", type=int, default=512)
    p.add_argument("--max-target-length", type=int, default=512)
    p.add_argument("--batch-size", type=int, default=4)
    p.add_argument("--learning-rate", type=float, default=5e-5)
    p.add_argument("--num-epochs", type=int, default=3)
    p.add_argument("--weight-decay", type=float, default=0.01)
    p.add_argument("--logging-steps", type=int, default=10)
    p.add_argument("--save-total-limit", type=int, default=2)
    p.add_argument("--seed", type=int, default=42)
    return p


def main() -> None:
    parser = build_arg_parser()
    args = parser.parse_args()
    cfg = TrainConfig(
        base_model=args.base_model,
        train_file=args.train_file,
        eval_file=args.eval_file,
        output_dir=args.output_dir,
        max_source_length=args.max_source_length,
        max_target_length=args.max_target_length,
        batch_size=args.batch_size,
        learning_rate=args.learning_rate,
        num_epochs=args.num_epochs,
        weight_decay=args.weight_decay,
        logging_steps=args.logging_steps,
        save_total_limit=args.save_total_limit,
        seed=args.seed,
    )
    result = train(cfg)
    print(result)


if __name__ == "__main__":
    main()
