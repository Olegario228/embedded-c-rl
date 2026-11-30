#!/usr/bin/env python3
"""GRPO fine-tuning of a small open model against the embedded-C environment (TRL + LoRA).

Sized for ONE 16 GB GPU (Kaggle / Colab T4). On a T4 there is no bf16, so weights stay in fp32 and
training uses fp16 autocast; fine for 0.5B-1.5B models.

  python scripts/train_grpo.py --model Qwen/Qwen2.5-Coder-0.5B-Instruct --max-steps 200

What happens per optimizer step:
  prompts_per_step tasks are drawn from the TRAIN split; for each, num_generations completions are
  sampled; every completion is graded in the sandbox (reward = fraction of hidden test cases passed);
  GRPO normalises rewards within each group of completions for the same prompt and updates LoRA weights.

Outputs (in --output-dir):
  checkpoint-*/            LoRA checkpoints
  final/                   final LoRA adapter (use with scripts/eval.py --backend hf --adapter ...)
  train_rollouts.jsonl     every graded completion (for reward-hacking audits)
  trainer_state.json       TRL logs (reward curve etc.; plot with scripts/plot_training.py)
"""
from __future__ import annotations

import argparse
import json
import os
import random
import sys
import threading
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from ecenv import build_messages, get_task, grade_many, load_tasks, make_sandbox  # noqa: E402
from ecenv.prompts import PROMPT_VERSION  # noqa: E402


def completion_text(c) -> str:
    """TRL passes str for plain prompts and [{'role': 'assistant', 'content': ...}] for chat prompts."""
    if isinstance(c, str):
        return c
    if isinstance(c, list) and c and isinstance(c[-1], dict):
        return c[-1].get("content", "") or ""
    return str(c)


class EmbeddedCReward:
    """Callable reward function for TRL. Grades in parallel and logs every rollout."""

    def __init__(self, sandbox, workers: int, log_path: Path):
        self.sandbox = sandbox
        self.workers = workers
        self.log_path = log_path
        self.lock = threading.Lock()
        self.__name__ = "embedded_c_tests"  # TRL uses this name in its logs

    def __call__(self, prompts, completions, task_id, **kwargs):
        tasks = [get_task(t) for t in task_id]
        texts = [completion_text(c) for c in completions]
        results = grade_many(list(zip(tasks, texts)), self.sandbox, workers=self.workers)

        status = Counter(r.status for r in results)
        log_metric = kwargs.get("log_metric")  # available in recent TRL versions
        if log_metric is not None:
            n = len(results)
            for s in ("pass", "partial", "compile_error", "violation", "no_code", "timeout", "crash"):
                log_metric(f"env/{s}_rate", status.get(s, 0) / n)

        state = kwargs.get("trainer_state")
        step = getattr(state, "global_step", None)
        with self.lock, self.log_path.open("a", encoding="utf-8") as f:
            for t, text, r in zip(tasks, texts, results):
                f.write(json.dumps({"step": step, "task_id": t.id, "family": t.family, "split": t.split,
                                    "sample": 0, "completion": text, **r.to_dict()}) + "\n")
        return [r.reward for r in results]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--model", default="Qwen/Qwen2.5-Coder-0.5B-Instruct")
    ap.add_argument("--output-dir", default="outputs/grpo")
    ap.add_argument("--max-steps", type=int, default=200)
    ap.add_argument("--lr", type=float, default=1e-5)
    ap.add_argument("--num-generations", type=int, default=8, help="group size G")
    ap.add_argument("--prompts-per-step", type=int, default=2)
    ap.add_argument("--max-completion-length", type=int, default=512)
    ap.add_argument("--temperature", type=float, default=1.0)
    ap.add_argument("--beta", type=float, default=0.0, help="KL coefficient (0 = no reference model)")
    ap.add_argument("--lora-r", type=int, default=16)
    ap.add_argument("--lora-alpha", type=int, default=32)
    ap.add_argument("--families", default=None, help="restrict training to these families (comma list)")
    ap.add_argument("--sandbox", default="subprocess", choices=["subprocess", "docker", "auto"])
    ap.add_argument("--workers", type=int, default=os.cpu_count() or 4)
    ap.add_argument("--use-vllm", action="store_true", help="vLLM colocate generation (Linux only)")
    ap.add_argument("--no-thinking", action="store_true", help="enable_thinking=False in chat template (Qwen3)")
    ap.add_argument("--save-steps", type=int, default=50)
    ap.add_argument("--report-to", default="none", help="none | wandb | tensorboard")
    ap.add_argument("--seed", type=int, default=42)
    args = ap.parse_args()

    import torch
    from datasets import Dataset
    from peft import LoraConfig
    from transformers import AutoModelForCausalLM, AutoTokenizer
    from trl import GRPOConfig, GRPOTrainer

    random.seed(args.seed)
    out = Path(args.output_dir)
    out.mkdir(parents=True, exist_ok=True)

    # ---- data: only the TRAIN split; test / test_ood stay unseen for the before/after eval
    fams = args.families.split(",") if args.families else None
    train_tasks = load_tasks(split="train", families=fams)
    rows = [{"prompt": build_messages(t), "task_id": t.id} for t in train_tasks]
    # repeat so the sampler never runs dry within max_steps
    reps = max(1, (args.max_steps * args.prompts_per_step) // len(rows) + 1)
    ds = Dataset.from_list(rows * reps).shuffle(seed=args.seed)
    print(f"[train] {len(train_tasks)} train task instances, dataset rows {len(ds)}")

    # ---- model
    cuda = torch.cuda.is_available()
    bf16 = cuda and torch.cuda.is_bf16_supported()
    dtype = torch.bfloat16 if bf16 else torch.float32
    tok = AutoTokenizer.from_pretrained(args.model)
    if tok.pad_token is None:
        tok.pad_token = tok.eos_token
    model = AutoModelForCausalLM.from_pretrained(args.model, torch_dtype=dtype)

    peft_config = LoraConfig(r=args.lora_r, lora_alpha=args.lora_alpha, lora_dropout=0.05,
                             target_modules="all-linear", task_type="CAUSAL_LM")

    cfg_kwargs = dict(
        output_dir=str(out),
        max_steps=args.max_steps,
        learning_rate=args.lr,
        lr_scheduler_type="constant_with_warmup",
        warmup_steps=5,
        per_device_train_batch_size=args.num_generations,   # one prompt group per micro-batch
        gradient_accumulation_steps=args.prompts_per_step,  # -> prompts_per_step groups per step
        num_generations=args.num_generations,
        max_completion_length=args.max_completion_length,
        temperature=args.temperature,
        beta=args.beta,
        gradient_checkpointing=True,
        bf16=bf16,
        fp16=cuda and not bf16,
        logging_steps=1,
        save_steps=args.save_steps,
        save_total_limit=3,
        report_to=args.report_to,
        log_completions=True,
        num_completions_to_print=1,
        mask_truncated_completions=True,
        seed=args.seed,
        use_vllm=args.use_vllm,
    )
    if args.use_vllm:
        cfg_kwargs.update(vllm_mode="colocate", vllm_gpu_memory_utilization=0.35)
    if args.no_thinking:
        cfg_kwargs["chat_template_kwargs"] = {"enable_thinking": False}
    config = GRPOConfig(**cfg_kwargs)

    sandbox = make_sandbox(args.sandbox)
    reward_fn = EmbeddedCReward(sandbox, args.workers, out / "train_rollouts.jsonl")

    trainer = GRPOTrainer(
        model=model,
        reward_funcs=[reward_fn],
        args=config,
        train_dataset=ds,
        processing_class=tok,
        peft_config=peft_config,
    )
    (out / "run_config.json").write_text(json.dumps({**vars(args), "prompt_version": PROMPT_VERSION}, indent=2))
    trainer.train()
    trainer.save_state()  # trainer_state.json (log history) in output_dir
    trainer.save_model(str(out / "final"))
    tok.save_pretrained(str(out / "final"))
    print(f"[train] done. adapter -> {out / 'final'}")


if __name__ == "__main__":
    main()
