# Qwen2.5-Coder-1.5B-Instruct, GRPO 200 steps (Roihu, 2026-11-30)

- Code: commit `fc8085f`, Slurm job 3588276 on CSC Roihu (1× GH200), `ECENV_VLLM=1 csc/train_roihu.sh`
- Training: LoRA r16, lr 1e-5, 8 generations × 2 prompts/step, max 512 tokens, temperature 1.0, beta 0, vLLM colocate (~2.7 s/step)
- Evals: HF transformers backend, 4 samples/task, temperature 0.7, max 768 tokens, subprocess sandbox (aarch64 gcc)
- Adapter: on Roihu at `outputs/grpo-1.5b/final` (not in git)

## Result

| split | pass@1 before → after | compile rate before → after |
|---|---|---|
| train (40 tasks) | 0.144 → 0.662 | 0.42 → 0.98 |
| test (12, held-out parameters) | 0.062 → 0.521 | 0.33 → 1.00 |
| test_ood (5, unseen families) | 0.000 → 0.000 | 0.15 → 0.40 |

Violations 9% → 0%. No reward hacking found in the training rollouts or the after-eval.

## Findings

- Most of the gain is learning the C contract: implement exactly the API in `task.h`, no redefined types,
  no `static` on API functions, no `main`/I/O. Answers became shorter (671 → 418 chars) and mostly code only.
- `test` gains are real skill on new parameters (e.g. crc16 with an unseen polynomial passes 4/4).
- Side effect: the model learned to drop `#include` lines (answers with any include: 162/228 → 22/228).
  Training families never need anything beyond `task.h`, so includes only ever cost reward.
  11 of the 15 remaining compile errors are missing standard headers (`fmaxf`, `strlen`, `strchr`, `INT_MAX`);
  all `pid` and `nmea` (test_ood) failures are compile errors from this.
- `gray_code` (test_ood) got worse: some answers reuse the bit-reversal pattern from the `bit_reverse` training family.
- Weak families after training: `field_access`, `map_range`, `movavg` (mostly partial credit), `endian` (bimodal: 0 or 25/25).
