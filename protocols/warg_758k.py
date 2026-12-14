"""Benchmark an exported TinyMoon model on Linux with PyTorch (CPU), using preprocessed LuSNAR Moon_8 image pairs."""

import argparse
import json
from pathlib import Path
from platform import machine
from statistics import median
from time import perf_counter

import torch


def decode(tensor):
    """The data file stores images as uint8 and depth as float16 (exact); the model takes float32."""
    if tensor.dtype == torch.uint8:
        return tensor.float() / 255
    return tensor.float() if tensor.dtype == torch.float16 else tensor


def benchmark(folder, threads, max_pairs=None):
    torch.set_num_threads(threads)
    device_tree = Path('/proc/device-tree/model')
    board = device_tree.read_text().strip('\x00\n') if device_tree.is_file() else machine()
    available_ram = next(int(line.split()[1]) * 1024
                         for line in Path('/proc/meminfo').read_text().splitlines()
                         if line.startswith('MemAvailable:'))
    start = perf_counter()
    model = torch.jit.load(str(folder / 'tinymoon.pt'), map_location='cpu').eval()
    load_time = perf_counter() - start
    # Keys in the data file: 'entree' (input), 'pose_attendue' (pose computed on the laptop),
    # and optionally 'pose_verite' (LuSNAR ground-truth position).
    pairs = torch.load(folder / 'paires.pt', map_location='cpu', weights_only=True)
    pairs = pairs[:max_pairs]
    latencies, errors, truth_errors = [], [], []
    with torch.inference_mode():
        for pair in pairs:
            inputs = {key: decode(value) for key, value in pair['entree'].items()}
            start = perf_counter()
            pose = model(inputs)
            latencies.append((perf_counter() - start) * 1000)
            errors.append(float((pose - pair['pose_attendue']).norm()))
            if 'pose_verite' in pair:  # ground truth, only in the 758k package
                truth_errors.append(float((pose - pair['pose_verite']).norm()))
    peak_ram = next(int(line.split()[1]) * 1024
                    for line in Path('/proc/self/status').read_text().splitlines()
                    if line.startswith('VmHWM:'))
    result = dict(machine=board, cpu_architecture=machine(), pytorch=str(torch.__version__),
                  threads=threads, pairs=len(pairs), format='TorchScript FP32, preprocessed inputs',
                  image_px=1024, grid=256, block=2048, available_ram_bytes=available_ram,
                  peak_ram_bytes=peak_ram, load_s=load_time,
                  first_ms=latencies[0], p50_ms=median(latencies[1:]),
                  max_pose_difference_m=max(errors), latencies_ms=latencies)
    if truth_errors:
        result.update(error_vs_ground_truth_m=truth_errors, median_error_vs_ground_truth_m=median(truth_errors))
    return result


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--threads', type=int, default=4)
    parser.add_argument('--pairs', type=int, default=None, help='use only the first N pairs (at least 2)')
    parser.add_argument('--folder', type=Path, default=Path(__file__).resolve().parent)
    args = parser.parse_args()
    if args.threads < 1:
        parser.error('At least one thread is required.')
    if args.pairs is not None and args.pairs < 2:
        parser.error('At least two pairs are required.')
    print(json.dumps(benchmark(args.folder, args.threads, args.pairs), indent=2))
