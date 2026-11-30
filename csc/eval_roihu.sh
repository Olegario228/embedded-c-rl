#!/bin/bash
# Evaluation only (no training) on one GH200. Submit from the repo root:
#   MODEL=Qwen/Qwen2.5-Coder-3B-Instruct NAME=roihu-p2-base-3b sbatch --account=project_2022968 csc/eval_roihu.sh
#   MODEL=... ADAPTER=outputs/grpo-3b/final NAME=roihu-p2-after-3b sbatch --account=project_2022968 csc/eval_roihu.sh
# Optional: SPLIT (default all), SAMPLES (4), MAX_TOKENS (768), EXTRA (more eval.py flags, e.g. "--no-thinking").
# Uses the same HF transformers sampler and settings as the evals in train_roihu.sh, so results are comparable.
#SBATCH --job-name=ecenv-eval
#SBATCH --partition=gpumedium
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=72
#SBATCH --gres=gpu:gh200:1
#SBATCH --time=02:00:00
#SBATCH --output=logs/%x-%j.out
set -eo pipefail
source csc/env_roihu.sh
export HF_HUB_OFFLINE=1

MODEL=${MODEL:?set MODEL, e.g. MODEL=Qwen/Qwen2.5-Coder-3B-Instruct}
NAME=${NAME:?set NAME, e.g. NAME=roihu-p2-base-3b}
ADAPTER_ARGS=()
if [ -n "$ADAPTER" ]; then
    [ -d "$ADAPTER" ] || { echo "adapter not found: $ADAPTER" >&2; exit 1; }
    ADAPTER_ARGS=(--adapter "$ADAPTER")
fi

PV=$(python3 -c "from ecenv.prompts import PROMPT_VERSION as v; print(v)")
echo "job $SLURM_JOB_ID | eval $NAME | model $MODEL | adapter ${ADAPTER:-none} | prompt v$PV | commit $(git rev-parse --short HEAD)"

srun python3 scripts/eval.py --backend hf --model "$MODEL" "${ADAPTER_ARGS[@]}" \
    --split "${SPLIT:-all}" --samples "${SAMPLES:-4}" --max-tokens "${MAX_TOKENS:-768}" \
    --sandbox subprocess --workers 32 --name "$NAME" $EXTRA
python3 scripts/report.py "runs/$NAME.jsonl" --out "runs/$NAME.md"
echo "=== done: runs/$NAME.md"
