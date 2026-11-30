#!/usr/bin/env python3
"""Run the benchmark: sample completions from a model, grade them, write rollouts + a summary.

Backends
  openai  any OpenAI-compatible endpoint: OpenRouter, OpenAI, Ollama (http://localhost:11434/v1),
          llama.cpp server, vLLM.  API key from --api-key-env (default OPENAI_API_KEY).
  hf      local transformers model (+ optional LoRA adapter). Use on Kaggle/Colab for before/after.
  ref     returns the reference solutions. No model needed; smoke-tests the whole pipeline.

Examples
  python scripts/eval.py --backend ref --split all
  python scripts/eval.py --backend openai --base-url https://openrouter.ai/api/v1 \
      --api-key-env OPENROUTER_API_KEY --model qwen/qwen-2.5-coder-32b-instruct --samples 4
  python scripts/eval.py --backend openai --base-url http://localhost:11434/v1 --model qwen2.5-coder:0.5b
  python scripts/eval.py --backend hf --model Qwen/Qwen2.5-Coder-0.5B-Instruct --adapter outputs/final
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from ecenv import build_messages, grade, load_tasks, make_sandbox  # noqa: E402
from ecenv.metrics import format_summary, summarize  # noqa: E402
from ecenv.prompts import PROMPT_VERSION  # noqa: E402


# ----------------------------------------------------------------------------- samplers

def sampler_ref(tasks, n, args):
    out = {}
    for t in tasks:
        code = t.ref_source
        out[t.id] = [f"```c\n{code}```"] * n
    return out


def sampler_openai(tasks, n, args):
    from openai import OpenAI

    client = OpenAI(base_url=args.base_url, api_key=os.environ.get(args.api_key_env, "none"),
                    timeout=args.request_timeout, max_retries=3)

    def one(job):
        t, i = job
        for attempt in range(3):
            try:
                r = client.chat.completions.create(
                    model=args.model, messages=build_messages(t), temperature=args.temperature,
                    top_p=args.top_p, max_tokens=args.max_tokens, seed=args.seed + i,
                )
                return t.id, r.choices[0].message.content or ""
            except Exception as e:  # rate limits, transient network errors
                if attempt == 2:
                    print(f"[warn] {t.id} sample {i}: {e}", file=sys.stderr)
                    return t.id, ""
                time.sleep(2 ** attempt * 3)

    jobs = [(t, i) for t in tasks for i in range(n)]
    out = {t.id: [] for t in tasks}
    with ThreadPoolExecutor(max_workers=args.concurrency) as ex:
        for tid, text in ex.map(one, jobs):
            out[tid].append(text)
    return out


def sampler_hf(tasks, n, args):
    import torch
    from transformers import AutoModelForCausalLM, AutoTokenizer

    tok = AutoTokenizer.from_pretrained(args.model)
    tok.padding_side = "left"
    if tok.pad_token is None:
        tok.pad_token = tok.eos_token
    dtype = torch.bfloat16 if torch.cuda.is_available() and torch.cuda.is_bf16_supported() else torch.float16
    if not torch.cuda.is_available():
        dtype = torch.float32
    model = AutoModelForCausalLM.from_pretrained(args.model, torch_dtype=dtype,
                                                 device_map="auto" if torch.cuda.is_available() else None)
    if args.adapter:
        from peft import PeftModel
        model = PeftModel.from_pretrained(model, args.adapter)
        model = model.merge_and_unload()
    model.eval()
    torch.manual_seed(args.seed)

    out = {}
    for idx, t in enumerate(tasks):
        prompt = tok.apply_chat_template(build_messages(t), tokenize=False, add_generation_prompt=True,
                                         **({"enable_thinking": False} if args.no_thinking else {}))
        enc = tok([prompt], return_tensors="pt").to(model.device)
        texts = []
        for start in range(0, n, args.hf_batch):
            m = min(args.hf_batch, n - start)
            with torch.no_grad():
                gen = model.generate(**enc, do_sample=args.temperature > 0, temperature=max(args.temperature, 1e-5),
                                     top_p=args.top_p, max_new_tokens=args.max_tokens, num_return_sequences=m,
                                     pad_token_id=tok.pad_token_id)
            texts += tok.batch_decode(gen[:, enc["input_ids"].shape[1]:], skip_special_tokens=True)
        out[t.id] = texts
        print(f"  generated {idx + 1}/{len(tasks)}: {t.id}", file=sys.stderr)
    return out


SAMPLERS = {"ref": sampler_ref, "openai": sampler_openai, "hf": sampler_hf}


# ----------------------------------------------------------------------------- main

def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--backend", choices=SAMPLERS, required=True)
    ap.add_argument("--model", default="")
    ap.add_argument("--adapter", default=None, help="LoRA adapter dir (hf backend)")
    ap.add_argument("--base-url", default=None)
    ap.add_argument("--api-key-env", default="OPENAI_API_KEY")
    ap.add_argument("--split", default="test,test_ood", help="comma list of train,test,test_ood or 'all'")
    ap.add_argument("--families", default=None, help="comma list of families to include")
    ap.add_argument("--samples", type=int, default=4, help="samples per task (n for pass@k)")
    ap.add_argument("--temperature", type=float, default=0.7)
    ap.add_argument("--top-p", type=float, default=0.95)
    ap.add_argument("--max-tokens", type=int, default=1024)
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--concurrency", type=int, default=8)
    ap.add_argument("--request-timeout", type=float, default=120)
    ap.add_argument("--hf-batch", type=int, default=4)
    ap.add_argument("--no-thinking", action="store_true", help="pass enable_thinking=False (Qwen3)")
    ap.add_argument("--sandbox", default="auto", choices=["auto", "subprocess", "docker"])
    ap.add_argument("--strict", action="store_true", help="UB sanitizer: undefined behaviour fails tests")
    ap.add_argument("--workers", type=int, default=os.cpu_count() or 4, help="parallel graders")
    ap.add_argument("--name", default=None, help="run name (default: backend+model+time)")
    ap.add_argument("--out-dir", default="runs")
    args = ap.parse_args()

    split = None if args.split == "all" else args.split.split(",")
    fams = args.families.split(",") if args.families else None
    tasks = load_tasks(split=split, families=fams)
    if not tasks:
        sys.exit("no tasks selected")

    sandbox = make_sandbox(args.sandbox, strict=args.strict)
    name = args.name or f"{args.backend}-{(args.model or 'ref').replace('/', '_').replace(':', '_')}-{time.strftime('%Y%m%d-%H%M%S')}"
    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    print(f"[eval] {len(tasks)} tasks x {args.samples} samples | sandbox={type(sandbox).__name__} | run={name}",
          file=sys.stderr)

    t0 = time.time()
    completions = SAMPLERS[args.backend](tasks, args.samples, args)
    t_gen = time.time() - t0

    by_id = {t.id: t for t in tasks}
    pairs = [(by_id[tid], c) for tid, cs in completions.items() for c in cs]
    with ThreadPoolExecutor(max_workers=args.workers) as ex:
        results = list(ex.map(lambda p: grade(p[0], p[1], sandbox), pairs))

    rows = []
    counters: dict[str, int] = {}
    for (task, comp), res in zip(pairs, results):
        i = counters.get(task.id, 0)
        counters[task.id] = i + 1
        rows.append({
            "run": name, "model": args.model, "adapter": args.adapter, "task_id": task.id,
            "family": task.family, "split": task.split, "difficulty": task.difficulty, "sample": i,
            "completion": comp, **res.to_dict(),
        })

    rollouts = out_dir / f"{name}.jsonl"
    with rollouts.open("w", encoding="utf-8") as f:
        for r in rows:
            f.write(json.dumps(r) + "\n")
    summary = summarize(rows)
    summary["meta"] = {"name": name, "prompt_version": PROMPT_VERSION,
                       "backend": args.backend, "model": args.model, "adapter": args.adapter,
                       "samples": args.samples, "temperature": args.temperature, "split": args.split,
                       "sandbox": type(sandbox).__name__, "gen_seconds": round(t_gen, 1),
                       "grade_seconds": round(time.time() - t0 - t_gen, 1)}
    (out_dir / f"{name}.summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")

    print(format_summary(summary))
    print(f"\n[eval] rollouts -> {rollouts}\n[eval] summary  -> {out_dir / (name + '.summary.json')}", file=sys.stderr)


if __name__ == "__main__":
    main()
