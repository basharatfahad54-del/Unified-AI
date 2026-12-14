import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from app.training.dataset_prep import prepare_dataset


def main() -> None:
    parser = argparse.ArgumentParser(description="Prepare JSONL dataset for humanizer fine-tuning.")
    parser.add_argument("--input", required=True, help="Path to raw JSONL file with input_text/target_text pairs.")
    parser.add_argument("--train-out", default="./datasets/processed/train.jsonl")
    parser.add_argument("--eval-out", default="./datasets/processed/eval.jsonl")
    parser.add_argument("--eval-ratio", type=float, default=0.1)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--max-examples", type=int, default=None)
    args = parser.parse_args()

    result = prepare_dataset(
        args.input,
        args.train_out,
        args.eval_out,
        eval_ratio=args.eval_ratio,
        seed=args.seed,
        max_examples=args.max_examples,
    )
    print(result)


if __name__ == "__main__":
    main()
