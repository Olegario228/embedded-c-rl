# Shared environment for Roihu-GPU (GH200, aarch64). Sourced by the setup and job scripts.
# Needs PROJECT (e.g. project_2001234); inside a Slurm job it defaults to the job's account.
PROJECT=${PROJECT:-$SLURM_JOB_ACCOUNT}
if [ -z "$PROJECT" ]; then
    echo "PROJECT is not set (expected e.g. project_2001234)" >&2
    return 1 2>/dev/null || exit 1
fi

module purge
module load python-pytorch/2.13

export VENV=/projappl/$PROJECT/$USER/venvs/ecenv
export HF_HOME=/scratch/$PROJECT/$USER/hf          # model downloads (large, re-downloadable)
export PIP_CACHE_DIR=/scratch/$PROJECT/$USER/pip-cache  # keep pip's cache out of $HOME
export TOKENIZERS_PARALLELISM=false

if [ -f "$VENV/bin/activate" ]; then
    source "$VENV/bin/activate"
fi
