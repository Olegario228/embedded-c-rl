#!/bin/bash
# Full experiment on one GH200: baseline eval -> GRPO -> after eval -> reports. Submit from the repo root:
#   sbatch --account=project_2022968 csc/train_roihu.sh
# Faster generation during training with vLLM (after ECENV_VLLM=1 setup and a passing vLLM test job):
#   ECENV_VLLM=1 sbatch --account=project_2022968 csc/train_roihu.sh
# Other model / settings, e.g.:
#   MODEL=Qwen/Qwen2.5-Coder-3B-Instruct TAG=3b STEPS=400 sbatch --account=project_2022968 csc/train_roihu.sh
#SBATCH --job-name=ecenv-train
#SBATCH --partition=gpumedium
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=72
#SBATCH --gres=gpu:gh200:1
#SBATCH --time=06:00:00
#SBATCH --output=logs/%x-%j.out
set -eo pipefail
source csc/env_roihu.sh
export HF_HUB_OFFLINE=1

MODEL=${MODEL:-Qwen/Qwen2.5-Coder-1.5B-Instruct}
TAG=${TAG:-1.5b}
STEPS=${STEPS:-200}
OUT=outputs/grpo-$TAG
EVAL="--backend hf --model $MODEL --split all --samples 4 --max-tokens 768 --sandbox subprocess --workers 32"

echo "job $SLURM_JOB_ID | model $MODEL | steps $STEPS | ${VLLM_FLAG:-no vLLM} | commit $(git rev-parse --short HEAD)"

echo "=== baseline"
srun python3 scripts/eval.py $EVAL --name roihu-base-$TAG

echo "=== GRPO training"
srun python3 scripts/train_grpo.py --model "$MODEL" --max-steps "$STEPS" --num-generations 8 \
    --prompts-per-step 2 --max-completion-length 512 --lr 1e-5 --workers 32 --output-dir "$OUT" $VLLM_FLAG
python3 scripts/plot_training.py "$OUT"

echo "=== after training"
srun python3 scripts/eval.py $EVAL --adapter "$OUT/final" --name roihu-after-$TAG

python3 scripts/report.py runs/roihu-base-$TAG.jsonl runs/roihu-after-$TAG.jsonl --out runs/roihu-before_after-$TAG.md
python3 scripts/report.py "$OUT/train_rollouts.jsonl" --out runs/roihu-training_hacks-$TAG.md
echo "=== done: runs/roihu-before_after-$TAG.md"
