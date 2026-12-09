#!/usr/bin/env bash
set -euo pipefail
cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.."
test -c /dev/dxg || { echo 'Ubuntu WSL2 AMD GPU aygıtına erişemiyor (/dev/dxg).'; exit 1; }
python3.12 -m venv --copies .venv-wsl
python=.venv-wsl/bin/python
index=https://repo.radeon.com/rocm/manylinux/rocm-rel-7.2.1
"$python" -m pip install --index-url https://pypi.org/simple \
  "$index/torch-2.9.1%2Brocm7.2.1.lw.gitff65f5bc-cp312-cp312-linux_x86_64.whl" \
  "$index/torchvision-0.24.0%2Brocm7.2.1.gitb919bd0c-cp312-cp312-linux_x86_64.whl" \
  "$index/triton-3.5.1%2Brocm7.2.1.gita272dfa8-cp312-cp312-linux_x86_64.whl"
"$python" -m pip install -r Backend/requirements.txt -r AI/requirements.txt
"$python" -m pip check
"$python" -m Scripts.test_gpu
"$python" -m AI.download_models
