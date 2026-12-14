# TinyMoon on Raspberry Pi 5

**Efficient cross-view localization for lunar rovers** · MIT 6.5940 · Group 3 · Fall 2026<br>
Qingyuan (Andy) Li · Gautier Bardi de Fourtou · Paris Myers

[Quick start](#quick-start) · [Run from a laptop](#run-from-a-laptop-over-ssh) · [Mac launchers](#mac-launchers) · [Pi measurements](#recorded-raspberry-pi-measurements) · [Raw CSVs](data/pi/) · [Troubleshooting](#troubleshooting)

We tested how much time and memory a lunar rover would need to localize itself on a small computer. **LunarLoc v2 small (CCVPE-Eq)** estimates position and heading from a panorama and an orbital map. The **758K, 1M and 3.37M WARG students** refine an initial position using a rover image, depth, camera geometry and a map. We tested the two approaches independently.

This repository contains the **four Pi inference packages**, prepared inputs, CPU runners and original measurements. A single clone includes the actual model files. No GitHub sign-in, Git LFS, API keys, separate model downloads or training datasets are needed. The [model guide](models/README.md) describes the code, data sources and licenses.

## Quick start

Open Terminal on the **machine that will run inference**. To control a Pi from another computer instead, follow [Run from a laptop over SSH](#run-from-a-laptop-over-ssh).

### 1. Prepare the machine

**On a Raspberry Pi 5**, use a 64-bit OS and Python 3.11, 3.12 or 3.13. We used the 8 GB board. We recommend at least 4 GB of RAM and a few GB of free disk space. On a fresh Raspberry Pi OS installation, run the following commands.

```bash
uname -m
python3 --version
free -h
df -h "$HOME"
sudo apt update
sudo apt install -y git python3 python3-venv
```

The architecture should read `aarch64`. On a headless Pi, you can enter the same commands after signing in with SSH.

**On an Apple silicon Mac or x86-64 Linux computer**, use native 64-bit Python 3.11–3.13, Git and Bash. Check `python3 --version` and `git --version`. On a Mac, `uname -m` should say `arm64`. For Windows, use a Linux environment such as Ubuntu under WSL2. The launchers use Bash.

### 2. Get the code and install once

```bash
git clone --depth 1 https://github.com/parism328/tinymoon_pi5.git
cd tinymoon_pi5
bash setup.sh
```

The first download is about 147 MB. You can also use **Code → Download ZIP**, extract the entire folder and run `bash setup.sh` from inside it. Keep the folders together.

[setup.sh](setup.sh) creates a project-local `.venv` and installs PyTorch 2.8.0, torchvision 0.23.0 and the [pinned inference dependencies](requirements.txt). On Linux it selects the PyTorch CPU package index. The launchers use this environment directly, so activation is optional. If your default Python is newer, choose an installed compatible version before the first setup, for example `PYTHON=python3.13 bash setup.sh`.

### 3. Run the experiments

Run these from the repository root. Start with the short check if you want to verify the installation, then use the full command for the same sample counts as the report.

```bash
bash run.sh all --smoke
bash run.sh all
```

The short check processes one input per model and one timed LunarLoc call. A complete run uses **two pairs per WARG student** and **five LunarLoc examples**, with one warm-up and five timed calls per example. It starts a new Python process for each model so the memory peaks are independent. Allow several minutes on the Pi. Each WARG pair took about 30–42 seconds in our tests.

To run a single experiment, choose one of these commands.

| Experiment | Terminal command | What runs |
| --- | --- | --- |
| LunarLoc v2 small / CCVPE-Eq | `bash run.sh lunarloc` | Five panoramas with map tiles and heading labels |
| WARG 758K | `bash run.sh warg_758k` | Moon_8 indices 0 and 149 with ground truth |
| WARG 1M | `bash run.sh warg_1m` | Two pairs with laptop reference poses |
| WARG 3.37M | `bash run.sh warg_3m37` | The same prepared inputs as 1M, with its own reference poses |

For the second 758K run in the report, execute `bash run.sh warg_758k` again. Each invocation creates a new results directory.

<details>
<summary>Change the sample count, repeats or CPU threads</summary>

```bash
# All ten examples included with the 758K package
bash run.sh warg_758k --pairs 10 --threads 4

# Only the first LunarLoc example, with five cached calls
bash run.sh lunarloc --examples 1 --iters 5 --threads 4

# Check all four models with two CPU threads
bash run.sh all --smoke --threads 2
```

The 1M and 3.37M packages each include two pairs. The 758K package includes ten. Only the first two were used for the original Pi comparison. Additional tests are separate experiments.

</details>

## Run from a laptop over SSH

Use this route when your Pi is on the network and you want the results copied back to your computer. The computer doing the transfer needs Bash, Python 3.9 or newer, `ssh` and `scp`. It does not need PyTorch. The Pi needs 64-bit Linux, Python 3.11–3.13, `python3-venv` and a working SSH login. The first setup needs internet access on the Pi.

1. Clone the repository on your laptop and enter its folder. Skip the laptop setup if you only plan to run on the Pi.
2. Replace `student@raspberrypi.local` with your own Pi username and hostname or IP address. Verify the host fingerprint on the first connection. Enter your password only at the SSH prompt.
3. Check the board and install the system packages once. Type `exit` to return to the laptop.

```bash
ssh student@raspberrypi.local
uname -m
python3 --version
sudo apt update
sudo apt install -y python3 python3-venv
exit
```

4. From the project folder **on the laptop**, choose a command. If you run `all`, you do not need to run the other lines.

```bash
PI=student@raspberrypi.local
bash run-on-pi.sh "$PI" all
```

```bash
bash run-on-pi.sh "$PI" lunarloc
bash run-on-pi.sh "$PI" warg_758k
bash run-on-pi.sh "$PI" warg_1m
bash run-on-pi.sh "$PI" warg_3m37
```

Append `--smoke` for a shorter check. [run-on-pi.sh](run-on-pi.sh) sends just the requested inference packages and supporting files, verifies their checksums on the Pi, creates or reuses an isolated environment, runs the models and copies the output back. Preview a transfer with `python3 scripts/pack_for_pi.py lunarloc --list`.

- **On the laptop**, look under `runs/pi-<transfer-id>/<run-id>/<model>/`.
- **On the Pi**, the copy remains under `~/tinymoon-pi5-runs/<transfer-id>/runs/`. The environment is reused under `~/.cache/tinymoon-pi5/`. Each transfer has its own model copies. For repeated trials with limited storage, clone once on the Pi and use `bash run.sh` there.

## Mac launchers

Open [launchers/](launchers/) in Finder and double-click **Run-All.command** or a single model. Type `local` to run on the Mac or supply `username@hostname` to use the Pi. The files also work directly in Terminal. For example, to use the same LunarLoc launcher for either machine, choose one line.

```bash
bash launchers/Run-LunarLoc-v2.command local
bash launchers/Run-LunarLoc-v2.command student@raspberrypi.local
```

The other launchers are [Run-WARG-758K](launchers/Run-WARG-758K.command), [Run-WARG-1M](launchers/Run-WARG-1M.command), [Run-WARG-3M37](launchers/Run-WARG-3M37.command) and [Run-All](launchers/Run-All.command). Each accepts the same destination. If Finder cannot open an extracted launcher, use the `bash` command from the project folder.

## Recorded Raspberry Pi measurements

Our Pi 5 Model B Rev 1.1 had 8 GB of RAM and ran 64-bit Debian 13.8 with Python 3.13.5 and PyTorch 2.8.0+cpu. Although the [Pi 5](https://www.raspberrypi.com/products/raspberry-pi-5/) has a VideoCore VII GPU, our PyTorch build could not run these models on it. WARG loaded the TorchScript models and input tensors on the CPU. LunarLoc constructed its network and loaded its checkpoint there too. We used **four CPU threads, FP32 and inference mode** on the four Cortex-A76 cores. The results below come from the original board runs.

### WARG

| Model | First pair | Second pair | Peak process RSS | Raw data |
| --- | ---: | ---: | ---: | --- |
| 3.37M | 41.94 s | 35.30 s | 1.59 GiB | [CSV](data/pi/warg_3m37.csv) |
| 1M | 34.67 s | 31.20 s | 1.13 GiB | [CSV](data/pi/warg_1m.csv) |
| 758K | 34.16 s | 30.05 s | 1.43 GiB | [CSV, run 1](data/pi/warg_758k.csv) |
| 758K repeat | 33.48 s | 30.25 s | 1.40 GiB | [CSV, run 2](data/pi/warg_758k.csv) |

Each time covers one forward pass after loading the model and preparing the input. The first call includes first-use overhead. All three students matched their laptop reference positions on both pairs. Only the 758K package supplied ground truth. Its errors were **0.364 m and 0.133 m** on indices 0 and 149. A zero deviation from the laptop means both machines predicted the same position.

### LunarLoc v2 small (CCVPE-Eq)

[Five-example CSV](data/pi/lunarloc_small.csv) · [Full Pi metadata and predictions](data/original/pi/lunarloc_small.json)

| Measurement | Pi result |
| --- | ---: |
| Mean time to encode a map tile | 2.504 s |
| Mean localization time with a cached tile | 1.399 s |
| Sum for the first panorama on a new tile | 3.903 s |
| Median position error | 10.604 m |
| Median heading error | 2.292° |
| Peak process RSS | 0.90 GiB |
| CPU temperature at start and finish | 49.4°C → 71.9°C |
| Throttling flags at start and finish | 0x0 → 0x0 |

We encoded each map once and reused those features for one warm-up and five timed calls. The timed block excludes peak selection and heading readout. The original file stores one mean per example. We retained those five values. The new runner also saves every individual call.

The five examples were selected to check that the installation worked. They do not represent the full Lunar X-view test set. WARG and LunarLoc use different inputs and timing boundaries, so their latencies answer different questions. The 973K WARG student and the full-width CCVPE model were outside these four Pi experiments.

## What a run produces

The terminal prints the new folder name. Local runs use `runs/<UTC-timestamp>-<id>/<model>/`. Reruns leave the original [Pi CSVs](data/pi/) untouched.

| File | Contents |
| --- | --- |
| `results.csv` | One row per pair or example, predictions, timings, reference values and available labels |
| `summary.json` | CPU settings, software versions, input hashes, memory, optional Pi thermal readings, aggregate metrics and reference checks |
| `calls.csv` | LunarLoc only. Warm-up labeled separately from the five timed calls per example |

See [complete example outputs from a Mac](examples/mac_check/README.md) for all four models, including individual LunarLoc calls. These files are separate from the Pi measurements.

A successful default run prints `Reference check passed.` for each model. WARG checks the distance from the packaged laptop prediction. LunarLoc checks the distance and wrapped heading difference from the recorded Pi predictions. Our checks use 1 mm for position and 0.1° for heading. Timings depend on the machine and are not pass criteria. See the [data guide](data/README.md) for field definitions, [x86 references](data/laptop/) and [original Linux protocols](protocols/README.md).

### Check the submission without running inference

These commands use the Python standard library. They verify the 18 model and input files and check that all seven historical Pi and laptop CSVs reproduce the archived JSON data.

```bash
python3 scripts/verify_assets.py
python3 scripts/export_csv.py --check
```

### Try another panorama and map

Use the included example first. Then substitute a full 360° equirectangular panorama and a north-up orbital tile covering 1,280 × 1,280 m. The runner resizes the panorama to 320 × 1,280 pixels and the map to 512 × 512 pixels. The model was trained with the camera within roughly 320 m of the tile center along each axis.

```bash
D=models/lunarloc_pi_v2
MPLBACKEND=Agg .venv/bin/python "$D/run_pi.py" --threads 4 --iters 5 \
  --pano "$D/examples/0_pano.png" --map "$D/examples/0_map.png"
```

| Rover panorama | Orbital tile |
| --- | --- |
| <img src="models/lunarloc_pi_v2/examples/0_pano.png" alt="Example 0 rover panorama with a cratered horizon" width="460"> | <img src="models/lunarloc_pi_v2/examples/0_map.png" alt="Example 0 north-up orbital map" width="150"> |

The example output should be near **266.25 m west, 53.75 m south, heading 315.12°**. East and north are positive relative to the tile center. Heading is measured counterclockwise from north for the center column. Images are prepared examples from the [Lunar X-view dataset](https://doi.org/10.5281/zenodo.23657140) by Hong Minh Nguyen, Marcus Märtens and Pietro Fanti, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).

The WARG exports require camera calibration, depth, pose and other tensors in addition to the images. See the [input schema](models/README.md) before replacing a WARG input.

## Troubleshooting

| Symptom | What to check |
| --- | --- |
| No matching PyTorch wheel | Confirm `uname -m` and `python3 --version`. Use a 64-bit OS and a supported Python. On Mac, use native arm64 Terminal. |
| Python cannot create the environment | On the Pi install `python3-venv`. If setup stopped during an install, rerun `bash setup.sh`. |
| SSH cannot find the board | Check the username, network and host address. Try `ssh user@ip-address` directly. Use the Pi's IP if `.local` resolution fails. |
| The terminal stays on “Pair 1” | A full WARG forward pass can take over 40 seconds. For a short check, run `bash run.sh all --smoke`. |
| The process is killed | Check `free -h`, close other high-memory programs and run one model at a time. |
| A checksum or reference fails | Check that the complete folder was copied. Verify the assets and PyTorch versions, keep each student with its own inputs and inspect the saved predictions. |
| No temperature or throttle reading | The runner leaves unavailable readings empty. The Pi uses `vcgencmd` when present. |

For the full model and dataset citations, see [sources and notices](models/README.md). This release reproduces inference on the supplied examples. It does not require training or access to a separate team repository.
