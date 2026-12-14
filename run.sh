#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
usage() {
  echo 'Usage: bash run.sh [all|warg_758k|warg_1m|warg_3m37|lunarloc] [options]'
  echo '  --threads N        CPU threads (default 4)'
  echo '  --pairs N          WARG pairs (default 2, up to 10 for warg_758k alone)'
  echo '  --examples N       LunarLoc examples (default 5)'
  echo '  --iters N          LunarLoc timed calls per example (default 5)'
  echo '  --smoke            One input per model, one cached LunarLoc call'
}
model=all
if [[ $# -gt 0 ]]; then model=$1; shift; fi
case "$model" in
  all) models=(warg_758k warg_1m warg_3m37 lunarloc) ;;
  warg_758k|warg_1m|warg_3m37|lunarloc) models=("$model") ;;
  --help|-h) usage; exit 0 ;;
  *) usage >&2; exit 2 ;;
esac
if [[ ! -x .venv/bin/python ]]; then echo 'Run bash setup.sh first.' >&2; exit 1; fi
if [[ $# -gt 0 && "$1" == --smoke ]]; then
  shift
  case "$model" in
    all) set -- --pairs 1 --examples 1 --iters 1 "$@" ;;
    lunarloc) set -- --examples 1 --iters 1 "$@" ;;
    *) set -- --pairs 1 "$@" ;;
  esac
fi
args=(--threads 4)
while [[ $# -gt 0 ]]; do
  option=$1
  case "$option" in
    --threads|--pairs|--examples|--iters) ;;
    *) usage >&2; exit 2 ;;
  esac
  if [[ $# -lt 2 || ! "$2" =~ ^[1-9][0-9]*$ ]]; then
    echo "$option requires a positive integer." >&2; exit 2
  fi
  if [[ $option == --pairs && $model != warg_758k && $2 -gt 2 ]]; then
    echo 'For more than two pairs run warg_758k alone.' >&2; exit 2
  fi
  if [[ $option == --pairs && $model == lunarloc ]] ||
     [[ ( $option == --examples || $option == --iters ) && $model == warg_* ]]; then
    echo "$option does not apply to $model." >&2; exit 2
  fi
  args+=("$option" "$2")
  shift 2
done
export MPLBACKEND=Agg OPENBLAS_NUM_THREADS=1
mkdir -p runs
out=$(mktemp -d "runs/$(date -u +%Y%m%dT%H%M%SZ)-XXXXXX")
echo "Writing to $out/"
for name in "${models[@]}"; do
  .venv/bin/python -u scripts/benchmark.py "$name" --out "$out/$name" "${args[@]}"
done
echo "Completed $out/"
