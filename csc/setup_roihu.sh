#!/bin/bash
# One-time setup. Run on the Roihu GPU login node (roihu-gpu.csc.fi), from the repo root:
#   bash csc/setup_roihu.sh project_2022968
# vLLM variant (separate venv on CSC's python-vllm module):
#   ECENV_VLLM=1 bash csc/setup_roihu.sh project_2022968
set -eo pipefail
export PROJECT=${1:?usage: bash csc/setup_roihu.sh project_2022968}
source csc/env_roihu.sh

mkdir -p "$(dirname "$VENV")" "$HF_HOME" "$PIP_CACHE_DIR" logs

# venv on top of CSC's module: torch/CUDA (and vLLM) come from the module, only missing packages are added
if [ ! -f "$VENV/bin/activate" ]; then
    python3 -m venv --system-site-packages "$VENV"
fi
source "$VENV/bin/activate"

# Pin whatever the module already provides, so pip can't swap out its CUDA builds of torch/vLLM
CONSTRAINTS="$(dirname "$VENV")/constraints-$(basename "$VENV").txt"
python3 - > "$CONSTRAINTS" <<'EOF'
from importlib.metadata import version, PackageNotFoundError
for pkg in ("torch", "vllm", "triton", "xformers", "flashinfer-python"):
    try:
        print(f"{pkg}=={version(pkg)}")
    except PackageNotFoundError:
        pass
EOF
echo "--- pinned from module:"; cat "$CONSTRAINTS"
pip install -c "$CONSTRAINTS" -e ".[dev,eval,train]" matplotlib

echo "--- versions"
python3 -c "import torch, transformers, trl, peft; print('torch', torch.__version__, '| transformers', transformers.__version__, '| trl', trl.__version__, '| peft', peft.__version__)"
if [ "${ECENV_VLLM:-0}" = "1" ]; then
    python3 -c "import vllm; print('vllm', vllm.__version__)"
fi
gcc --version | head -1
uname -m

# Compute nodes may not have internet access: download models here, jobs run with HF_HUB_OFFLINE=1
for m in Qwen/Qwen2.5-Coder-1.5B-Instruct ${EXTRA_MODELS}; do
    echo "--- downloading $m"
    python3 -c "from huggingface_hub import snapshot_download as d; print(d('$m'))"
done
if [ "${ECENV_VLLM:-0}" = "1" ]; then
    echo "setup done. Next: ECENV_VLLM=1 sbatch --account=$PROJECT csc/test_roihu.sh"
else
    echo "setup done. Next: sbatch --account=$PROJECT csc/test_roihu.sh"
fi
