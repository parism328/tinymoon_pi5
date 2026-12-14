# Example output from the Mac verification run

These files come from a separate test of the public repository on an Apple silicon Mac. They show the output format of `bash launchers/Run-All.command local`. Use [the original Raspberry Pi files](../../data/pi/) for the paper's hardware measurements.

We cloned the public repository over HTTPS, created an empty environment with `bash setup.sh` and ran all four models sequentially on CPU with four threads. Each directory below holds the predictions in `results.csv` and the run settings, checksums and peak memory in `summary.json`.

| Model | Examples | Recorded check | Output |
| --- | ---: | --- | --- |
| WARG 758K | 2 | Both matched the packaged laptop predictions | [CSV](warg_758k/results.csv) · [JSON](warg_758k/summary.json) |
| WARG 1M | 2 | Both matched the packaged laptop predictions | [CSV](warg_1m/results.csv) · [JSON](warg_1m/summary.json) |
| WARG 3.37M | 2 | Both matched the packaged laptop predictions | [CSV](warg_3m37/results.csv) · [JSON](warg_3m37/summary.json) |
| LunarLoc v2 small | 5 | Same positions as on the Pi, largest heading difference below 0.00002° | [CSV](lunarloc/results.csv) · [JSON](lunarloc/summary.json) · [Individual calls](lunarloc/calls.csv) |

The LunarLoc calls file contains 25 timed calls and five warm-ups. Process memory uses macOS `ru_maxrss` in bytes. Fields for Pi-only instrumentation are empty. Timing and memory will vary on a different machine.
