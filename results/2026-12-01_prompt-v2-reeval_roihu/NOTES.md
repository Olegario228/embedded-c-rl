# Prompt v2 re-evaluation (Roihu, 2026-12-01)

Same models and adapters as the 2026-11-30 runs (trained with prompt v1), evaluated again with prompt v2
(`csc/reeval_prompt_v2.sh`). v2 states that functions declared in task.h must NOT be static.
Same eval settings: HF transformers, 4 samples/task, temperature 0.7, 768 tokens.

| model | | prompt | test pass@1 | test_ood pass@1 | overall pass@1 | compile rate | API made `static` |
|---|---|---|---|---|---|---|---|
| 1.5B | base | v1 | 0.062 | 0.000 | 0.114 | 0.38 | 51 |
| 1.5B | base | v2 | 0.083 | 0.000 | 0.158 | 0.47 | 7 |
| 1.5B | trained (v1 adapter) | v1 | 0.521 | 0.000 | 0.575 | 0.93 | 0 |
| 1.5B | trained (v1 adapter) | v2 | 0.646 | 0.000 | 0.605 | 0.95 | 0 |
| 3B | base | v1 | 0.146 | 0.000 | 0.114 | 0.20 | 138 |
| 3B | base | v2 | 0.146 | 0.200 | 0.219 | 0.42 | 53 |
| 3B | trained (v1 adapter) | v1 | 0.604 | 0.200 | 0.658 | 0.94 | 0 |
| 3B | trained (v1 adapter) | v2 | 0.604 | 0.100 | 0.671 | 0.94 | 0 |

"API made static" = compile errors where a required task.h function was declared static (out of 228 answers).

## Findings

- The fix roughly doubles the 3B baseline (overall pass@1 0.11 → 0.22, compile rate 0.20 → 0.42) and helps 1.5B less (0.11 → 0.16).
- It does not remove the problem: 53/228 3B answers still make the API static despite the explicit rule,
  and 70 copy the struct typedef from task.h (debounce, lpf, movavg, ringbuf) although the prompt says not to.
  Part of that rise from v1 (38) is answers that used to fail on `static` first. Both are now genuine
  instruction-following failures, so v2 is kept as the fair benchmark version.
- The trained adapters are robust to the prompt change (same or slightly better), so the training gain is not
  an artefact of the ambiguous prompt: against the fairer v2 baseline it is still +0.45 overall pass@1 for both sizes.
- Small samples: test = 48 answers, test_ood = 20; differences under ~0.1 there are within noise.
- Next: retrain both sizes with v2 (TAG=1.5b-p2 / 3b-p2) for the clean before/after.
