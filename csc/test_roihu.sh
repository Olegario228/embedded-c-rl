#!/bin/bash
# Smoke test on one GH200 (gputest, max 15 min). Submit from the repo root:
#   sbatch --account=project_2022968 csc/test_roihu.sh
# vLLM variant (after ECENV_VLLM=1 setup):
#   ECENV_VLLM=1 sbatch --account=project_2022968 csc/test_roihu.sh
#SBATCH --job-name=ecenv-test
#SBATCH --partition=gputest
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=72
#SBATCH --gres=gpu:gh200:1
#SBATCH --time=00:15:00
#SBATCH --output=logs/%x-%j.out
set -eo pipefail
source csc/env_roihu.sh
export HF_HUB_OFFLINE=1
MODEL=${MODEL:-Qwen/Qwen2.5-Coder-1.5B-Instruct}

uname -m; gcc --version | head -1; nvidia-smi --query-gpu=name,memory.total --format=csv

echo "=== 1. environment self-test (refs score 1.0, hacks score 0) on ARM gcc"
srun python3 -m pytest -q

echo "=== 2. training loop with a tiny random model"
srun python3 scripts/make_tiny_model.py "$TMPDIR/tiny"
srun python3 scripts/train_grpo.py --model "$TMPDIR/tiny" --max-steps 2 --num-generations 4 \
    --prompts-per-step 1 --max-completion-length 32 --workers 16 --output-dir "$TMPDIR/tiny_run"

echo "=== 3. five real GRPO steps with $MODEL ${VLLM_FLAG:-(no vLLM)} (watch the seconds per step)"
srun python3 scripts/train_grpo.py --model "$MODEL" --max-steps 5 --num-generations 8 \
    --prompts-per-step 2 --max-completion-length 512 --workers 32 --save-steps 1000 \
    --output-dir "$TMPDIR/real_run" $VLLM_FLAG
echo "=== all checks passed"
