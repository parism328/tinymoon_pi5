#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
model=$1
shift
if [[ $# -gt 0 ]]; then
  target=$1
  shift
else
  echo "TinyMoon / $model"
  echo "Enter your Pi login (username@hostname) or type local for this computer."
  read -r -p "Run on: " target
fi
if [[ "$target" == local ]]; then
  if [[ ! -x .venv/bin/python ]]; then bash setup.sh; fi
  bash run.sh "$model" "$@"
else
  bash run-on-pi.sh "$target" "$model" "$@"
fi
