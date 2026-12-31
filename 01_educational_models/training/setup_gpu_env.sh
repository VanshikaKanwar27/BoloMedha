#!/usr/bin/env bash
# Run manually on an approved Linux GPU host. No cloud provisioning or uploads.
set -euo pipefail
export HF_HUB_DISABLE_TELEMETRY=1
export WANDB_DISABLED=true
script_dir="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
python3 -m venv "$script_dir/.venv-gpu"
"$script_dir/.venv-gpu/bin/python" -m pip install -r "$script_dir/requirements-qlora.txt"
"$script_dir/.venv-gpu/bin/python" -m pip check
"$script_dir/.venv-gpu/bin/python" -m pip freeze > "$script_dir/gpu-environment.lock.txt"
"$script_dir/.venv-gpu/bin/python" "$script_dir/run_gpu_pilot.py" preflight
