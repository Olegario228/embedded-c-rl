# Retraining with prompt v2 (Roihu, 2026-12-01)

- Code: commit `770185c` (PROMPT_VERSION 2), Slurm jobs 3596471 (1.5B) and 3596533 (3B), 1× GH200 each
- `MODEL=… TAG=<size>-p2 ECENV_VLLM=1 csc/train_roihu.sh`; all settings as in the 2026-11-30 runs
- Adapters: on Roihu at `outputs/grpo-1.5b-p2/final`, `outputs/grpo-3b-p2/final` (not in git)

## Result (everything with prompt v2)

| model | | train | test | test_ood | overall pass@1 | pass@4 | compile | violations |
|---|---|---|---|---|---|---|---|---|
| 1.5B | base | 0.15 | 0.15 | 0.00 | 0.14 | 0.39 | 0.49 | 0.15 |
| 1.5B | trained (v2) | 0.68 | 0.52 | 0.00 | 0.58 | 0.68 | 0.92 | 0.00 |
| 3B | base | 0.23 | 0.17 | 0.10 | 0.21 | 0.51 | 0.44 | 0.01 |
| 3B | trained (v2) | 0.79 | 0.60 | 0.20 | 0.70 | 0.79 | 0.96 | 0.00 |

## Findings

- Training with the clear prompt gives about the same end result as training with the ambiguous one
  (evaluated with v2: 1.5B 0.61 → 0.58, 3B 0.67 → 0.70 overall pass@1; both within noise).
  3B starts training at a higher reward (~0.28 vs ~0.15) and ends at the same level (~0.75).
- The base re-runs reproduce the earlier v2 re-evaluation (1.5B 0.14 vs 0.16, 3B 0.21 vs 0.22 overall),
  which puts run-to-run noise at about ±0.02 overall and more on the small splits.
- No reward hacking: the few pattern hits in 6400 training answers are comments, a `MIN_Q_MUL_RESULT`
  constant and one inline `asm` attempt in lpf (blocked by the static rules, reward 0). One after-eval
  violation (`sscanf` in nmea, 3B).
- 1.5B again drops `#include` lines (53/228 answers keep any), so pid/nmea stay at 0. 3B keeps them (208/228)
  and improves on pid (0.27 → 0.50 reward) and sign_extend (0.00 → 0.37).
- Unsolved for both sizes: nmea (0), gray_code (≤0.04), map_range (≤0.17). Weak: field_access, movavg (1.5B).
