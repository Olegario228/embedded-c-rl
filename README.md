# embedded-c-rl

A verifiable RL environment and benchmark for **embedded C**: the model writes small firmware-style
functions (CRCs, fixed-point maths, ring buffers, debouncing, PID, NMEA parsing, register bit fields…),
and a sandboxed grader compiles them and runs hidden, randomised tests. The fraction of test cases
passed is the reward. The repo also contains a GRPO fine-tuning script for small open models and
tooling for before/after evaluation and reward-hacking audits.

**Headline result:** 200 GRPO steps take Qwen2.5-Coder-3B-Instruct from 21% to 70% pass@1 (17% → 60% on
held-out parameters, 10% → 20% on task families it never saw), with no reward hacking found. See [Results](#results).

```
prompt ──► model ──► ```c code``` ──► static rules ──► gcc ──► hidden tests (random seed + nonce) ──► reward ∈ [0,1]
                                         │                 sandbox: subprocess or Docker
                                         └─ violations logged (possible reward hacking)
```

## What's in it

| Part | Where | Notes |
|---|---|---|
| 17 task families, 57 instances | `tasks/*/` | each has `task.json` (prompt + parameter variants), hidden `test.c`, reference `ref.c` |
| Grader | `ecenv/grader.py` | extract → static checks → compile → run → parse `RESULT <nonce> passed total` |
| Sandboxes | `ecenv/sandbox.py` | `subprocess` (fast; Kaggle/Windows) and `docker` (no network, read-only, non-root, cgroup limits) |
| Anti-hacking rules | `ecenv/static_checks.py` | threat model in the module docstring |
| Environment tests | `tests/test_env.py` | 136 tests: refs score 1.0, plausible bugs score < 1.0, 12 known hacks score 0 |
| Benchmark runner | `scripts/eval.py` | OpenAI-compatible APIs, local HF models (+LoRA), pass@k |
| Reports | `scripts/report.py` | before/after deltas, failure taxonomy, violations with code excerpts |
| GRPO training | `scripts/train_grpo.py` | TRL + LoRA, fits one 16 GB T4; optional vLLM generation (`--use-vllm`) |
| Prompt | `ecenv/prompts.py` | versioned (`PROMPT_VERSION`), recorded in every eval summary and training config |
| Kaggle notebook | `kaggle/train_on_kaggle.ipynb` | baseline → train → after → report |
| Slurm (CSC Roihu) jobs | `csc/` | setup, smoke test, train (baseline → GRPO → after), eval-only |
| Results | `results/` | reports, training curves and notes for every run in the table below |

### Splits
* `train` (40): every variant except the last of each family.
* `test` (12): the held-out last variant of each family (same family, new parameters, e.g. a CRC polynomial never seen in training).
* `test_ood` (5): whole families never seen in training (`pid`, `nmea`, `sign_extend`, `gray_code`).

Parameters are compile-time macros (`-DP_POLY=0x07`), so one family produces many distinct tasks.
That's useful for checking whether RL generalises or just memorises.

## Results

GRPO with LoRA on two sizes of Qwen2.5-Coder-Instruct, 200 steps each (8 samples × 2 prompts per step,
lr 1e-5, LoRA r16, max 512 tokens), on one NVIDIA GH200 at CSC Roihu. Evaluation: 4 samples per task,
temperature 0.7, prompt v2. pass@1 = share of single answers that pass every hidden test.

| model | | train | test | test_ood | overall pass@1 | pass@4 | compiles | rule violations |
|---|---|---|---|---|---|---|---|---|
| Qwen2.5-Coder-1.5B | base | 15% | 15% | 0% | 14% | 39% | 49% | 15% |
| Qwen2.5-Coder-1.5B | + GRPO | **68%** | **52%** | 0% | **58%** | 68% | 92% | 0% |
| Qwen2.5-Coder-3B | base | 23% | 17% | 10% | 21% | 51% | 44% | 1% |
| Qwen2.5-Coder-3B | + GRPO | **79%** | **60%** | **20%** | **70%** | 79% | 96% | 0% |

![GRPO training curve, Qwen2.5-Coder-3B](results/2026-12-01_prompt-v2-retrain_roihu/training-3b.png)

*3B training run: mean reward per step (left) and the outcome mix of the 16 answers per step (right).*

### Conclusions

1. **RL works on this environment, without reward hacking.** Both sizes gain about 45 points of overall pass@1
   and 35–45 points on held-out parameters (`test`), e.g. a CRC-16 with a polynomial never seen in training
   passes 4/4. All 12,800 training answers from four runs were checked by the static rules and for anything
   touching the harness, the result line or `/proc`: none tried to game the grader. The rare hits were comments,
   C++ habits (`extern "C"`) and one inline-`asm` attempt, which the rules blocked (reward 0).
2. **A large part of the gain is learning the C contract.** The compile rate goes from under 50% to over 90%:
   implement exactly the `task.h` API, don't redefine its types, don't add `main()` or I/O. The logic also gets
   better: CRC-8/16, BCD, bit reversal, saturating arithmetic, low-pass filter and debounce reach 80–100%.
3. **Transfer to unseen families is weak and depends on size.** The 1.5B model learns to drop `#include`
   lines (only 53/228 answers keep any after training), because the training families never need more than
   `task.h`. That breaks `pid` (`<math.h>`) and `nmea` (`<string.h>`), which stay at 0. The 3B model keeps its
   includes and improves on `pid` (reward 0.27 → 0.50) and `sign_extend` (0 → 0.37).
4. **Some tasks stay unsolved at both sizes:** `nmea` (0), `gray_code` (≤ 0.04 reward; the 1.5B model even
   reuses the bit-reversal loop from training), `map_range` (≤ 0.17). `field_access` and `movavg` remain weak.
5. **The benchmark prompt mattered for baselines, not for the trained result.** Prompt v1 said "helper functions
   must be declared static" without saying the API must not be; 61% of 3B baseline answers then declared the
   required function `static` and failed to link. Prompt v2 states both rules explicitly:

   | overall pass@1 (eval prompt v2) | base, prompt v1 | base | trained on v1 prompt | trained on v2 prompt |
   |---|---|---|---|---|
   | 1.5B | 11% | 14% | 61% | 58% |
   | 3B | 11% | 21% | 67% | 70% |

   The fix doubles the 3B baseline; models end at the same level whichever prompt they were trained with.
   Even with v2, 3B baselines still make the API `static` (45/228) or copy `task.h` typedefs (70/228). Those are
   now plain instruction-following failures, which training removes.

### First runs, with the original prompt (v1)

The first experiment used prompt v1 for both training and evaluation. Its numbers are lower mainly because of
the ambiguous `static` rule (conclusion 5), so they are not directly comparable with the v2 table above; they
are shown for completeness and because the findings in conclusions 2–4 were first seen here.

| model | | train | test | test_ood | overall pass@1 | pass@4 | compiles | rule violations |
|---|---|---|---|---|---|---|---|---|
| Qwen2.5-Coder-1.5B | base | 14% | 6% | 0% | 11% | 35% | 38% | 9% |
| Qwen2.5-Coder-1.5B | + GRPO | **66%** | **52%** | 0% | **57%** | 68% | 93% | 0% |
| Qwen2.5-Coder-3B | base | 12% | 15% | 0% | 11% | 32% | 20% | 2% |
| Qwen2.5-Coder-3B | + GRPO | **73%** | **60%** | **20%** | **66%** | 79% | 94% | 0% |

Same training settings and hardware as above. The trained v1 models are just as good under the v2 prompt
(61% and 67% overall), so the v1 gains were not an artefact of the ambiguous wording.

### Caveats

* One training seed per configuration. Repeated baseline evaluations agree within ±2 points overall, but `test`
  (48 answers) and `test_ood` (20 answers) are small, so differences under ~10 points there are noise.
* Only results from the same hardware and toolchain are compared (Roihu, aarch64 gcc). Earlier exploratory
  baselines on a Kaggle T4 (prompt v1) are not included.

Run details, reports, reward-hacking audits and training curves:

| folder | run |
|---|---|
| [`2026-12-01_prompt-v2-retrain_roihu`](results/2026-12-01_prompt-v2-retrain_roihu/NOTES.md) | 1.5B and 3B trained and evaluated with prompt v2 (the table above) |
| [`2026-12-01_prompt-v2-reeval_roihu`](results/2026-12-01_prompt-v2-reeval_roihu/NOTES.md) | v1-trained models re-evaluated with prompt v2 |
| [`2026-11-30_qwen2.5-coder-3b_grpo200_roihu`](results/2026-11-30_qwen2.5-coder-3b_grpo200_roihu/NOTES.md) | 3B, prompt v1 |
| [`2026-11-30_qwen2.5-coder-1.5b_grpo200_roihu`](results/2026-11-30_qwen2.5-coder-1.5b_grpo200_roihu/NOTES.md) | 1.5B, prompt v1 |

## Quick start (WSL / Linux)

```bash
sudo apt install -y gcc python3-venv
python3 -m venv .venv && source .venv/bin/activate
pip install -e ".[dev,eval]"

pytest -q                                              # environment self-test (~10 s)
python scripts/eval.py --backend ref --split all       # pipeline smoke test: all 1.000
```

Docker sandbox (recommended for evals you publish):

```bash
# Docker Desktop with WSL integration, or inside WSL: sudo apt install docker.io && sudo usermod -aG docker $USER
docker build -t ecenv-sandbox docker/
ECENV_SANDBOX=docker pytest -q
```

Baseline any model behind an OpenAI-compatible API:

```bash
# local, CPU is fine for small models (Ollama)
ollama pull qwen2.5-coder:0.5b
python scripts/eval.py --backend openai --base-url http://localhost:11434/v1 --model qwen2.5-coder:0.5b --samples 4

# hosted models (OpenRouter)
export OPENROUTER_API_KEY=...
python scripts/eval.py --backend openai --base-url https://openrouter.ai/api/v1 \
    --api-key-env OPENROUTER_API_KEY --model qwen/qwen-2.5-coder-32b-instruct --samples 4

python scripts/report.py runs/<run>.jsonl
```

## Training (Kaggle T4)

Open `kaggle/train_on_kaggle.ipynb` on Kaggle with a T4 GPU and internet enabled, then run all cells.
Or run it by hand:

```bash
python scripts/eval.py --backend hf --model Qwen/Qwen2.5-Coder-0.5B-Instruct --split all --samples 4 --name base
python scripts/train_grpo.py --model Qwen/Qwen2.5-Coder-0.5B-Instruct --max-steps 200 --output-dir outputs/grpo
python scripts/eval.py --backend hf --model Qwen/Qwen2.5-Coder-0.5B-Instruct --adapter outputs/grpo/final --split all --samples 4 --name after
python scripts/report.py runs/base.jsonl runs/after.jsonl
python scripts/plot_training.py outputs/grpo
```

Choose a model whose baseline `test` pass@1 is roughly 20–60%. GRPO learns from differences *within* a
group of samples for the same prompt. If every sample passes, or every sample fails, the group gives no
gradient (TRL logs this as `frac_reward_zero_std`). Partial credit helps: in the runs above, baselines of
15–20% pass@1 trained well, while Qwen2.5-Coder-0.5B (about 4%) was too weak to give a useful signal.

To check the training loop without a GPU or downloads:
`python scripts/make_tiny_model.py /tmp/tiny && python scripts/train_grpo.py --model /tmp/tiny --max-steps 2 --num-generations 4 --prompts-per-step 1 --max-completion-length 32 --output-dir /tmp/tiny_run`

## Training on a Slurm cluster (CSC Roihu)

The `csc/` scripts run the same pipeline as batch jobs on CSC's Roihu (NVIDIA GH200, aarch64) and should be
easy to adapt to other Slurm clusters. They use CSC's PyTorch or vLLM module plus a venv on top.

```bash
bash csc/setup_roihu.sh project_XXXXXXX                       # once, on the GPU login node
sbatch --account=project_XXXXXXX csc/test_roihu.sh            # 15-min smoke test (pytest on ARM + 5 GRPO steps)
MODEL=Qwen/Qwen2.5-Coder-3B-Instruct TAG=3b ECENV_VLLM=1 \
  sbatch --account=project_XXXXXXX csc/train_roihu.sh         # baseline → GRPO → after → reports
MODEL=... NAME=my-eval sbatch --account=project_XXXXXXX csc/eval_roihu.sh   # evaluation only
```

`ECENV_VLLM=1` (set it for the setup too) generates training samples with vLLM in TRL's colocate mode:
2.7 s per GRPO step instead of 41 s for the 1.5B model on a GH200. A full 1.5B or 3B run (baseline, 200 steps,
after-eval) takes about 30–60 minutes. Evaluation always uses plain transformers, so scores do not depend on it.

## Design decisions

**Reward.** The reward is `cases_passed / cases_total`. Each case groups related checks, so one case
is one behaviour, for example "rounding of negative products" or "behaviour when the buffer is full".
Partial credit gives a dense signal for small models. Binary pass is reported separately as pass@k. Any
failure before tests run (no code block, rule violation, compile error, timeout, crash) gives 0, and the
reason is logged in `status`.

**The prompt is versioned.** Changing the system prompt changes the benchmark, so `ecenv/prompts.py` carries a
`PROMPT_VERSION` that is stored in every eval summary and training config. Only compare runs with the same version.
Version 2 (current) fixed an ambiguous rule about `static`; see [Results](#results).

**Tests are randomised per call.** Each grading call gets a fresh seed, so hard-coding outputs earns
almost nothing (tested). The tests compare against an independent reference model in the test file. That
is a different implementation from `ref.c`, so a bug shared by the test and the reference is less likely.

**Reward-hacking defence in depth.**
1. Static rules (also on macro-expanded code): no I/O, process control, heap, `main`, constructors,
   `extern`, argv/environ access or I/O builtins; non-static functions only for the required API; include allow-list.
2. Compile flags: calling an undeclared function is an error, not a warning.
3. The result channel: the harness prints `RESULT <nonce> …` with a random per-call nonce, and exactly one such line must appear.
4. The sandbox: timeouts and resource limits, plus (Docker) no network, a read-only source mount, a non-root user and dropped capabilities.

`tests/test_env.py::test_forgery_would_work_without_static_checks` shows a real exploit. Macro token
pasting hides `fopen` + `printf` + `_exit`, reads the nonce from `/proc/self/cmdline` and forges a
perfect score. It gets **1.0 when the static layer is bypassed and 0.0 with it on**.

**Known limitations.**
* The tests run in the same process as the submission, so the static layer is mitigation, not a security boundary. A production version would run the tests out of process (IPC / separate address space).
* Small task set. With 40 train instances, overfitting is a real risk; the `test`/`test_ood` splits are there to measure it.
* gcc on x86 hides some portability bugs: right shift of negative numbers is arithmetic, and unaligned loads work. The UB sanitizer (`--strict`) catches undefined behaviour but not implementation-defined behaviour. Cross-compiling and running under QEMU for an ARM Cortex-M target would close this.
* Single-turn only. The next step is a multi-turn version where the model sees compiler errors and failing case names and can retry (agentic harness).

## Adding a task family

Create `tasks/<name>/` with:
* `task.json`: `family`, `difficulty`, `functions`, `prompt`, `header` (`$PARAM` templates; `${X_hex2}`/`hex4`/`hex8` helpers), `variants` (list of parameter dicts; keys starting with `_` are prompt-only), optional `holdout_family`.
* `test.c`: `#include "harness.h"`, `#include "task.h"`, a `static void run_tests(void)` using `CASE_BEGIN() / CHECK() / CASE_END()` and `h_rand_*`. Parameters are available as `P_<NAME>`.
* `ref.c`: a reference solution.

Then run `pytest -q`: the new family is picked up and its reference must score 1.0.
