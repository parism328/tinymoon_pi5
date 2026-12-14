#!/usr/bin/env bash
# Transfer the requested package over SSH and return new measurements to this computer.
set -euo pipefail
cd "$(dirname "$0")"
usage() {
  echo 'Usage: bash run-on-pi.sh user@hostname [all|warg_758k|warg_1m|warg_3m37|lunarloc] [--smoke]'
  echo 'The remote board needs 64-bit ARM Linux, Python 3.11–3.13, python3-venv and SSH.'
}
if [[ $# -eq 0 || "$1" == --help || "$1" == -h ]]; then usage; exit 0; fi
target=$1
shift
model=${1:-all}
if [[ $# -gt 0 ]]; then shift; fi
if [[ ! "$target" =~ ^[a-zA-Z0-9_][a-zA-Z0-9_.-]*@[a-zA-Z0-9][a-zA-Z0-9_.-]*$ ]]; then
  echo 'Supply your Pi username and address, for example student@raspberrypi.local.' >&2
  exit 2
fi
case "$model" in all|warg_758k|warg_1m|warg_3m37|lunarloc) ;; *) usage >&2; exit 2 ;; esac
mode=full
if [[ $# -eq 1 && $1 == --smoke ]]; then mode=smoke
elif [[ $# -gt 0 ]]; then usage >&2; exit 2
fi
for cmd in ssh scp python3; do
  command -v "$cmd" >/dev/null || { echo "Install $cmd first." >&2; exit 1; }
done
python3 -c 'import sys; sys.exit(0 if sys.version_info >= (3, 9) else "Python 3.9+ is needed to package the transfer.")'
python3 scripts/verify_assets.py "$model"
umask 077
work=$(mktemp -d /tmp/tinymoon.XXXXXXXX)
sock="$work/ssh"
opts=(-o "ControlPath=$sock" -o ConnectTimeout=15 -o ServerAliveInterval=30 -o ServerAliveCountMax=4)
cleanup() {
  if [[ -S "$sock" ]]; then ssh "${opts[@]}" -O exit "$target" >/dev/null 2>&1 || true; fi
  rmdir "$work" 2>/dev/null || true
}
trap cleanup EXIT
stamp="$(date -u +%Y%m%dT%H%M%SZ)-${work##*.}"
dest="tinymoon-pi5-runs/$stamp"
local_out="runs/pi-$stamp"
echo "Connecting to $target. Verify the Pi host fingerprint on the first connection."
ssh "${opts[@]}" -o StrictHostKeyChecking=ask -M -N -f "$target"
ssh "${opts[@]}" "$target" bash -s -- "$dest" <<'REMOTE'
set -euo pipefail
umask 077
[[ $(uname -m) == aarch64 && $(uname -s) == Linux ]] || { echo "Use a 64-bit Linux Pi." >&2; exit 1; }
python3 -c 'import venv,sys; sys.exit(0 if (3,11)<=sys.version_info[:2]<=(3,13) else "Use Python 3.11–3.13 on the Pi.")'
mkdir -p "$HOME/tinymoon-pi5-runs"
mkdir "$HOME/$1"
REMOTE
echo "Sending $model to ~/$dest"
python3 scripts/pack_for_pi.py "$model" | ssh "${opts[@]}" "$target" "cd ~/$dest && tar -xzf -"
status=0
ssh "${opts[@]}" "$target" bash -s -- "$dest" "$model" "$mode" <<'REMOTE' || status=$?
set -euo pipefail
umask 077
cd "$HOME/$1"
python3 scripts/verify_assets.py "$2"
tag=$(cat requirements.txt setup.sh | python3 -c 'import hashlib, sys; print(hashlib.sha256(sys.stdin.buffer.read()).hexdigest()[:16])')
version=$(python3 -c 'import sys; print("%d.%d"%sys.version_info[:2])')
env="$HOME/.cache/tinymoon-pi5/$version-$tag"
if [[ ! -x "$env/bin/python" ]]; then
  mkdir -p "$HOME/.cache/tinymoon-pi5"
  python3 -m venv "$env"
fi
ln -s "$env" .venv
if [[ ! -f "$env/ready" ]]; then
  bash setup.sh
  touch "$env/ready"
fi
if [[ "$3" == smoke ]]; then bash run.sh "$2" --smoke; else bash run.sh "$2"; fi
REMOTE
mkdir -p runs
if ssh "${opts[@]}" "$target" "test -d ~/$dest/runs"; then
  scp "${opts[@]}" -r "$target:$dest/runs" "$local_out"
  echo "Local results: $PWD/$local_out"
elif [[ "$status" == 0 ]]; then
  echo "No results found on the Pi." >&2
  status=1
fi
echo "The Pi retains this run at ~/$dest."
exit "$status"
