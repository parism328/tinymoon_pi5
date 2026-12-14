# Original Pi benchmark scripts

These are the historical measurement scripts. The regular [top-level runner](../run.sh) supports both Linux and macOS and writes into a new folder every time. The files in this directory preserve the original Linux-specific interfaces and help explain the reported timings.

## WARG on the original Linux interface

After running `bash setup.sh` on the Pi, run these from the repository root. Each command prints a JSON result.

```bash
.venv/bin/python protocols/warg_1m_and_3m37.py --folder models/warg_1m --threads 4
.venv/bin/python protocols/warg_1m_and_3m37.py --folder models/warg_3m37 --threads 4
.venv/bin/python protocols/warg_758k.py --folder models/warg_758k --threads 4 --pairs 2
```

The 1M and 3.37M packages used identical Python files. Each model must be paired with its own `paires.pt`. The historical WARG scripts use Linux `/proc` to read memory. They expect at least two samples because they report the median after excluding the first call.

## LunarLoc on the original Pi interface

The historical script expects the model directory alongside it. It also reads the Pi device tree and calls `vcgencmd`. The following commands create a fresh output directory and a symlink to the included package so the repository stays clean. Use a Pi with `vcgencmd` available.

```bash
mkdir -p runs
out=$(mktemp -d "runs/historical-lunarloc-XXXXXX")
cp protocols/benchmark_report.py "$out/"
ln -s "$PWD/models/lunarloc_pi_v2" "$out/lunarloc_pi_v2"
MPLBACKEND=Agg OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=4 \
  .venv/bin/python "$out/benchmark_report.py"
echo "$out"
```

This writes `results.csv` and `results.json` inside the new directory. The original version times five cached calls as one block. The current runner adds a per-call timer inside the block and saves both the block mean and the individual call times. Small timing differences are expected.
