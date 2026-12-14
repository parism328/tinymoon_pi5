# Reading the benchmark records

The four files in [pi/](pi/) hold the recorded measurements used in the hardware section of the report. The source JSON and available thermal readings are in [original/pi/](original/pi/). The three [laptop tables](laptop/) are the x86 reference measurements supplied with the WARG packages. They used the CPU even though the laptop had a CUDA build of PyTorch. The laptop 758K file contains ten pairs, while the Pi ran two twice.

## WARG

Each row is one timed forward pass. Pair order starts at 1 within a run. The 758K CSV keeps both runs in order and gives the zero-based Moon_8 indices from the package. The 1M and 3.37M records have no ground truth. Empty cells mean unavailable. Only the 758K package supplied a mapping to test indices.

| Field | Meaning |
| --- | --- |
| `run`, `pair_order`, `moon8_pair_index` | Run, position in the package and optional test-set index |
| `latency_ms` | Elapsed time for this forward pass in milliseconds |
| `ground_truth_error_m` | Euclidean distance from the predicted pose to the known position, in meters |
| `run_max_reference_delta_m` | Largest distance to the package's expected laptop output across this run, in meters |
| `run_load_s` | Time to load the TorchScript model, in seconds |
| `run_peak_rss_bytes` | Process peak resident set size from Linux VmHWM, in bytes |
| `run_available_ram_bytes` | System memory available before loading the model, in bytes |
| `threads`, `torch`, `machine` | Inference thread count, PyTorch build and system |

Fields beginning with `run_` repeat for every pair of that run. Count those fields once per run. Divide bytes by 1,073,741,824 to get GiB. The archived JSON's `p50_ms` excludes the first call, so for two pairs it is just the second latency. A zero reference difference shows numerical agreement with the laptop. It is not a zero localization error.

## LunarLoc v2 small (CCVPE-Eq)

The [original CSV](pi/lunarloc_small.csv) contains five selected image pairs in example order. East and north are meters from the tile center. Headings are degrees counterclockwise from north. The `pred_` fields are predictions and `gt_` fields are the corresponding labels. Position error is Euclidean distance. Heading error is the absolute shortest angular difference.

For each example, `map_encode_ms` times one map encoding and `localize_ms` is the mean of five timed calls after a warm-up. The 25 individual call lengths were never stored separately. Peak RSS, temperature, throttle flags and the checkpoint digest are in [the run JSON](original/pi/lunarloc_small.json). The peak is in MiB. Divide by 1,024 for GiB.

## Rebuild or verify

From the repository root, `python3 scripts/export_csv.py --check` compares all seven CSVs with the original JSON without changing files. Running the same command without `--check` regenerates the CSVs. The LunarLoc CSV reproduces the original byte for byte. No timing values are imputed.
