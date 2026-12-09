#!/usr/bin/env bash
set -euo pipefail
cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.."
test -x .venv-wsl/bin/python || { echo 'Önce Scripts/setup_wsl.sh dosyasını çalıştırın.'; exit 1; }
export VIRTUALFIT_DEVICE=rocm
if [[ "${1:-}" == -m ]]; then
  exec .venv-wsl/bin/python "$@"
fi
exec .venv-wsl/bin/python -m Backend.server "$@"
