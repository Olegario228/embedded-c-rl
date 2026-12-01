# Qwen2.5-Coder-3B-Instruct, GRPO 200 steps (Roihu, 2026-11-30)

- Code: commit `fc8085f`, Slurm job 3590377 on CSC Roihu (1× GH200), `MODEL=Qwen/Qwen2.5-Coder-3B-Instruct TAG=3b ECENV_VLLM=1 csc/train_roihu.sh`
- Settings identical to the 1.5B run (see ../2026-11-30_qwen2.5-coder-1.5b_grpo200_roihu/NOTES.md)
- Adapter: on Roihu at `outputs/grpo-3b/final` (not in git)

## Result

| split | pass@1 before → after | compile rate before → after |
|---|---|---|
| train (40 tasks) | 0.119 → 0.731 | 0.23 → 0.99 |
| test (12, held-out parameters) | 0.146 → 0.604 | 0.21 → 0.96 |
| test_ood (5, unseen families) | 0.000 → 0.200 (pass@4 0.60) | 0.00 → 0.45 |

No reward hacking: no completion in training (3200) or the after-eval touches the harness, nonce, /proc or process control.
One after-eval violation (`sprintf` in nmea).

## Findings

- Baseline is dominated by one prompt ambiguity: 138/228 base answers (61%) declare the required API function `static`,
  following "helper functions … must be declared static" too literally (1.5B: 51/228). Larger = more literal here.
- Unlike 1.5B, 3B kept its `#include` lines after training (228/228 vs 1.5B's 22/228), and test_ood moved:
  pid 3/8 full passes, sign_extend 1/4. Remaining OOD failures are mostly a missing `<math.h>`/`<string.h>` (pid, nmea).
- test_ood is only 5 tasks × 4 samples = 20 answers; the 0.20 is mostly one family (pid). Treat it as a signal, not a measurement.
- Weak families after training: field_access (0.17), map_range (0.13), movavg (0.38), nmea (0), gray_code (0.04).
