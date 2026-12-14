# TinyMoon on Raspberry Pi 5

We ran four lunar rover localization models on a Raspberry Pi 5. WARG refines a rover position using an image, depth and an orbital tile. LunarLoc v2 small (CCVPE-Eq) estimates position and heading from a panorama and a map. This repository covers the hardware experiments for **TinyMoon · MIT 6.5940 · Fall 2026**.

## Run the models

The [models and examples](models/README.md) are included in this repository. Use 64-bit Raspberry Pi OS, Linux x86-64 or an Apple silicon Mac with Python 3.11–3.13. On a Pi with a fresh OS, install Git and venv first with `sudo apt update && sudo apt install -y git python3-venv`. Then run these commands in Terminal on the machine doing the inference.

```bash
git clone --depth 1 https://github.com/parism328/tinymoon_pi5.git
cd tinymoon_pi5
bash setup.sh
bash run.sh all
```

Each model runs in a separate process with four CPU threads. New output goes to `runs/<UTC-timestamp>-<id>/<model>/`. For a quick check, use `bash run.sh all --smoke`. To run one experiment, choose one line below.

```bash
bash run.sh warg_758k
bash run.sh warg_1m
bash run.sh warg_3m37
bash run.sh lunarloc
```

## Recorded Raspberry Pi measurements

| Model | First pair | Second pair | Peak process memory | Raw data |
| --- | ---: | ---: | ---: | --- |
| WARG 3.37M | 41.94 s | 35.30 s | 1.59 GiB | [CSV](data/pi/warg_3m37.csv) |
| WARG 1M | 34.67 s | 31.20 s | 1.13 GiB | [CSV](data/pi/warg_1m.csv) |
| WARG 758K | 34.16 s | 30.05 s | 1.43 GiB | [CSV including repeat](data/pi/warg_758k.csv) |
| WARG 758K repeat | 33.48 s | 30.25 s | 1.40 GiB | [CSV, run 2](data/pi/warg_758k.csv) |

**[LunarLoc v2 small CSV](data/pi/lunarloc_small.csv)** · 2.504 s to encode a new tile, 1.399 s per panorama with cached map features, 0.90 GiB peak process memory. Median position and heading errors were 10.604 m and 2.292° on five selected examples.

The Pi 5 has a VideoCore VII GPU. We used CPU inference because the installed PyTorch build was CPU-only and our scripts loaded the models and tensors on the CPU. We ran FP32 inference with four threads on the four Cortex-A76 cores. The board was a Raspberry Pi 5 Model B Rev 1.1 with 8 GB of RAM, 64-bit Debian 13.8, Python 3.13.5 and PyTorch 2.8.0+cpu.

## Reading the measurements

- WARG times one forward pass per prepared input. The first call includes first-use overhead. All three models matched the corresponding laptop predictions on the two Pi pairs. Only the 758K package included ground truth.
- LunarLoc times map encoding separately, warms up once per example, then times five cached localization calls. The saved CSV holds the mean of those five calls for each example. These examples were chosen to check the installation.
- The tasks and timing boundaries differ. These small runs measure deployment behavior and do not establish full-dataset accuracy.

See the [data guide](data/README.md), [original logs](data/original/pi/), [laptop comparisons](data/laptop/) and [archived benchmark scripts](protocols/). Verify every CSV from the repository root with Python 3, using only its standard library.

```bash
python3 scripts/export_csv.py --check
```
