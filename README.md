# embedded-c-rl

A verifiable RL environment and benchmark for **embedded C**: the model writes small firmware-style
functions (CRCs, fixed-point maths, ring buffers, debouncing, PID, NMEA parsing, register bit fields…),
and a sandboxed grader compiles them and runs hidden, randomised tests. The fraction of test cases
passed is the reward. The repo also contains a GRPO fine-tuning script for small open models and
tooling for before/after evaluation and reward-hacking audits.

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
| GRPO training | `scripts/train_grpo.py` | TRL + LoRA, fits one 16 GB T4 |
| Kaggle notebook | `kaggle/train_on_kaggle.ipynb` | baseline → train → after → report |

### Splits
* `train` (40): every variant except the last of each family.
* `test` (12): the held-out last variant of each family (same family, new parameters, e.g. a CRC polynomial never seen in training).
* `test_ood` (5): whole families never seen in training (`pid`, `nmea`, `sign_extend`, `gray_code`).

Parameters are compile-time macros (`-DP_POLY=0x07`), so one family produces many distinct tasks.
That's useful for checking whether RL generalises or just memorises.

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
gradient (TRL logs this as `frac_reward_zero_std`).

To check the training loop without a GPU or downloads:
`python scripts/make_tiny_model.py /tmp/tiny && python scripts/train_grpo.py --model /tmp/tiny --max-steps 2 --num-generations 4 --prompts-per-step 1 --max-completion-length 32 --output-dir /tmp/tiny_run`

## Design decisions

**Reward.** The reward is `cases_passed / cases_total`. Each case groups related checks, so one case
is one behaviour, for example "rounding of negative products" or "behaviour when the buffer is full".
Partial credit gives a dense signal for small models. Binary pass is reported separately as pass@k. Any
failure before tests run (no code block, rule violation, compile error, timeout, crash) gives 0, and the
reason is logged in `status`.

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
