#!/usr/bin/env bash
# Create the local environment without changing the system Python.
set -euo pipefail
cd "$(dirname "$0")"
export MPLBACKEND=Agg PIP_DISABLE_PIP_VERSION_CHECK=1
base=${PYTHON:-python3}
if [[ -x .venv/bin/python ]]; then base=.venv/bin/python; fi
"$base" - <<'PY'
import platform, struct, sys
if not (3, 11) <= sys.version_info[:2] <= (3, 13) or struct.calcsize("P") != 8:
    sys.exit("Use 64-bit Python 3.11–3.13. Try PYTHON=python3.13 bash setup.sh")
if (platform.system(), platform.machine()) not in {
    ("Linux", "aarch64"), ("Linux", "x86_64"), ("Darwin", "arm64")}:
    sys.exit("Use 64-bit Raspberry Pi OS, Linux x86_64 or native Apple silicon macOS.")
print("Installing for", platform.system(), platform.machine(), platform.python_version())
PY
if [[ ! -x .venv/bin/python ]]; then
    "$base" -m venv .venv || { echo "On Debian, install python3-venv and retry." >&2; exit 1; }
fi
py=.venv/bin/python
"$py" -m pip install --upgrade pip
if [[ $(uname -s) == Linux ]]; then
    "$py" -m pip install --only-binary=:all: --index-url https://download.pytorch.org/whl/cpu torch==2.8.0 torchvision==0.23.0
fi
"$py" -m pip install --only-binary=:all: -r requirements.txt
"$py" -m pip check
"$py" - <<'PY'
import torch, torchvision, numpy, PIL, matplotlib
print("Ready. PyTorch", torch.__version__, "/ torchvision", torchvision.__version__)
print("Run: bash run.sh all")
PY
