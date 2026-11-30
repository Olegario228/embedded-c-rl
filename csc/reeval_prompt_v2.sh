#!/bin/bash
# Re-run the benchmark with prompt v2 for both trained models: base and trained adapter, 1.5B and 3B.
# Run on the Roihu GPU login node, from the repo root:
#   bash csc/reeval_prompt_v2.sh project_2022968
# Submits 4 independent eval jobs (they run in parallel when GPUs are free; ~200 BU/GPU-hour each),
# then a small report job that waits for all of them and writes the comparisons:
#   runs/roihu-p2-before_after-<size>.md   prompt v2: base vs trained adapter
#   runs/roihu-p1vsp2-base-<size>.md       base model: old prompt vs new prompt (effect of the fix)
#   runs/roihu-p1vsp2-after-<size>.md      trained adapter: old prompt vs new prompt
set -eo pipefail
PROJECT=${1:?usage: bash csc/reeval_prompt_v2.sh project_XXXXXXX}
cd "$(dirname "$0")/.."
mkdir -p logs
export PROJECT ECENV_VLLM=1
source csc/env_roihu.sh   # same module + venv as the training runs

PV=$(python3 -c "from ecenv.prompts import PROMPT_VERSION as v; print(v)" 2>/dev/null || true)
if [ "$PV" != "2" ]; then
    echo "ecenv/prompts.py is not at PROMPT_VERSION 2 (got '${PV}'). Run 'git pull' first." >&2
    exit 1
fi

declare -A MODELS=([1.5b]=Qwen/Qwen2.5-Coder-1.5B-Instruct [3b]=Qwen/Qwen2.5-Coder-3B-Instruct)
for size in 1.5b 3b; do
    [ -d "outputs/grpo-$size/final" ] || { echo "missing outputs/grpo-$size/final (trained adapter)" >&2; exit 1; }
done

JOBS=()
for size in 1.5b 3b; do
    m=${MODELS[$size]}
    j=$(MODEL=$m NAME=roihu-p2-base-$size ECENV_VLLM=1 \
        sbatch --parsable --account="$PROJECT" --job-name="eval-p2-base-$size" csc/eval_roihu.sh)
    echo "submitted $j  base    $size"
    JOBS+=("$j")
    j=$(MODEL=$m ADAPTER=outputs/grpo-$size/final NAME=roihu-p2-after-$size ECENV_VLLM=1 \
        sbatch --parsable --account="$PROJECT" --job-name="eval-p2-after-$size" csc/eval_roihu.sh)
    echo "submitted $j  trained $size"
    JOBS+=("$j")
done

DEP=$(IFS=:; echo "${JOBS[*]}")
j=$(sbatch --parsable --account="$PROJECT" --dependency="afterok:$DEP" --kill-on-invalid-dep=yes \
    --job-name=reports-p2 --partition=gputest --gres=gpu:gh200:1 --ntasks=1 --cpus-per-task=4 \
    --time=00:05:00 --output=logs/%x-%j.out --wrap='
set -e
export ECENV_VLLM=1; source csc/env_roihu.sh
for s in 1.5b 3b; do
  python3 scripts/report.py runs/roihu-p2-base-$s.jsonl  runs/roihu-p2-after-$s.jsonl --out runs/roihu-p2-before_after-$s.md
  python3 scripts/report.py runs/roihu-base-$s.jsonl     runs/roihu-p2-base-$s.jsonl  --out runs/roihu-p1vsp2-base-$s.md
  python3 scripts/report.py runs/roihu-after-$s.jsonl    runs/roihu-p2-after-$s.jsonl --out runs/roihu-p1vsp2-after-$s.md
done
echo "=== all reports written"')
echo "submitted $j  reports (starts after ${DEP//:/, } succeed)"
echo
echo "Follow with:  squeue --me    and    ls -t logs/ | head"
