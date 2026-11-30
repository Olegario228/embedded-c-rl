# Shared environment for Roihu-GPU (GH200, aarch64). Sourced by the setup and job scripts.
# Needs PROJECT (e.g. project_2001234); inside a Slurm job it defaults to the job's account.
PROJECT=${PROJECT:-$SLURM_JOB_ACCOUNT}
if [ -z "$PROJECT" ]; then
    echo "PROJECT is not set (expected e.g. project_2001234)" >&2
    return 1 2>/dev/null || exit 1
fi

module purge
# ECENV_VLLM=1 -> CSC's vLLM module (includes its own PyTorch) and a separate venv, for TRL's --use-vllm.
# TRL supports vLLM 0.22-0.32; python-vllm/0.29.0 is inside that range.
if [ "${ECENV_VLLM:-0}" = "1" ]; then
    module load python-vllm/0.29.0
    export VENV=/projappl/$PROJECT/$USER/venvs/ecenv-vllm
    export VLLM_FLAG=--use-vllm
    # TRL's colocate mode needs a (single-process) torch.distributed environment
    export RANK=0 LOCAL_RANK=0 WORLD_SIZE=1 MASTER_ADDR=localhost MASTER_PORT=${MASTER_PORT:-29513}
else
    module load python-pytorch/2.13
    export VENV=/projappl/$PROJECT/$USER/venvs/ecenv
    export VLLM_FLAG=
fi
export HF_HOME=/scratch/$PROJECT/$USER/hf          # model downloads (large, re-downloadable)
export PIP_CACHE_DIR=/scratch/$PROJECT/$USER/pip-cache  # keep pip's cache out of $HOME
export TOKENIZERS_PARALLELISM=false

if [ -f "$VENV/bin/activate" ]; then
    source "$VENV/bin/activate"
fi
