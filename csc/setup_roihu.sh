#!/bin/bash
# One-time setup. Run on the Roihu GPU login node (roihu-gpu.csc.fi), from the repo root:
#   bash csc/setup_roihu.sh project_2001234
set -eo pipefail
export PROJECT=${1:?usage: bash csc/setup_roihu.sh project_XXXXXXX}
source csc/env_roihu.sh

mkdir -p "$(dirname "$VENV")" "$HF_HOME" "$PIP_CACHE_DIR" logs

# venv on top of CSC's PyTorch module: torch/CUDA come from the module, only missing packages are added
if [ ! -f "$VENV/bin/activate" ]; then
    python3 -m venv --system-site-packages "$VENV"
fi
source "$VENV/bin/activate"
pip install -e ".[dev,eval,train]" matplotlib

echo "--- versions"
python3 -c "import torch, transformers, trl, peft; print('torch', torch.__version__, '| transformers', transformers.__version__, '| trl', trl.__version__, '| peft', peft.__version__)"
gcc --version | head -1
uname -m

# Compute nodes may not have internet access: download models here, jobs run with HF_HUB_OFFLINE=1
for m in Qwen/Qwen2.5-Coder-1.5B-Instruct ${EXTRA_MODELS}; do
    echo "--- downloading $m"
    python3 -c "from huggingface_hub import snapshot_download as d; print(d('$m'))"
done
echo "setup done. Next: sbatch --account=$PROJECT csc/test_roihu.sh"
