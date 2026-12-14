"""Benchmark an exported TinyMoon model on Linux with PyTorch (CPU), using two LuSNAR image pairs."""

import argparse
import json
from pathlib import Path
from platform import machine
from statistics import median
from time import perf_counter

import torch


def benchmark(folder, threads):
    torch.set_num_threads(threads)
    device_tree = Path('/proc/device-tree/model')
    board = device_tree.read_text().strip('\x00\n') if device_tree.is_file() else machine()
    available_ram = next(int(line.split()[1]) * 1024
                         for line in Path('/proc/meminfo').read_text().splitlines()
                         if line.startswith('MemAvailable:'))
    start = perf_counter()
    model = torch.jit.load(str(folder / 'tinymoon.pt'), map_location='cpu').eval()
    load_time = perf_counter() - start
    # The keys 'entree' (input) and 'pose_attendue' (expected pose) are stored in the data file.
    pairs = torch.load(folder / 'paires.pt', map_location='cpu', weights_only=True)
    latencies, errors = [], []
    with torch.inference_mode():
        for pair in pairs:
            start = perf_counter()
            pose = model(pair['entree'])
            latencies.append((perf_counter() - start) * 1000)
            errors.append(float((pose - pair['pose_attendue']).norm()))
    peak_ram = next(int(line.split()[1]) * 1024
                    for line in Path('/proc/self/status').read_text().splitlines()
                    if line.startswith('VmHWM:'))
    return dict(machine=board, cpu_architecture=machine(), pytorch=str(torch.__version__),
                threads=threads, pairs=len(pairs), format='TorchScript FP32, preprocessed inputs',
                image_px=1024, grid=256, block=2048, available_ram_bytes=available_ram,
                peak_ram_bytes=peak_ram, load_s=load_time,
                first_ms=latencies[0], p50_ms=median(latencies[1:]),
                max_pose_difference_m=max(errors), latencies_ms=latencies)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--threads', type=int, default=4)
    parser.add_argument('--folder', type=Path, default=Path(__file__).resolve().parent)
    args = parser.parse_args()
    if args.threads < 1:
        parser.error('At least one thread is required.')
    print(json.dumps(benchmark(args.folder, args.threads), indent=2))
