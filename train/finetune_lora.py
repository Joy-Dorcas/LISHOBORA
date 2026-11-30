"""LoRA fine-tune of Gemma 3 1B IT on data/train.jsonl (loss on the answer only).

NOT RUN IN THE SANDBOX where this was written (no GPU, no model hub access). Run it on
Colab or Kaggle (a T4 is enough for 1B with 4-bit or bf16 and these small data).

  pip install -r train/requirements-train.txt
  huggingface-cli login            (accept the Gemma licence on the model page first)
  python train/finetune_lora.py --out train/adapter

Records use the prompt/completion conversational format, so trl computes the loss on the
completion only. Keep the same prompt builder (app/prompt.py) at inference.
"""
import argparse
import json
import os

from datasets import Dataset
from peft import LoraConfig
from trl import SFTConfig, SFTTrainer

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")


def load(name):
    rows = [json.loads(l) for l in open(os.path.join(ROOT, "data", name), encoding="utf-8")]
    return Dataset.from_list([{"prompt": r["prompt"], "completion": r["completion"]} for r in rows])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", default="google/gemma-3-1b-it")
    ap.add_argument("--out", default=os.path.join(ROOT, "train", "adapter"))
    ap.add_argument("--epochs", type=float, default=3)
    ap.add_argument("--lr", type=float, default=2e-4)
    ap.add_argument("--seed", type=int, default=42)
    args = ap.parse_args()

    lora = LoraConfig(r=16, lora_alpha=32, lora_dropout=0.05, target_modules="all-linear", task_type="CAUSAL_LM")
    cfg = SFTConfig(output_dir=args.out, num_train_epochs=args.epochs, learning_rate=args.lr,
                    per_device_train_batch_size=4, gradient_accumulation_steps=4, per_device_eval_batch_size=4,
                    eval_strategy="epoch", save_strategy="epoch", logging_steps=10, max_length=1024,
                    bf16=True, seed=args.seed, report_to="none", lr_scheduler_type="cosine", warmup_ratio=0.05,
                    completion_only_loss=True)
    trainer = SFTTrainer(model=args.model, args=cfg, train_dataset=load("train.jsonl"),
                         eval_dataset=load("val.jsonl"), peft_config=lora)
    trainer.train()
    trainer.save_model(args.out)
    print("adapter saved to", args.out)


if __name__ == "__main__":
    main()
