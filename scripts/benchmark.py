"""CPU inference for one TinyMoon deployment package in a fresh process."""
import argparse
import csv
import json
import math
import os
import platform
import resource
import shutil
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path
from statistics import mean, median
from time import perf_counter

from verify_assets import FOLDERS, ROOT, verify

os.environ.setdefault("MPLBACKEND", "Agg")
os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")


def proc_bytes(name, field):
    """Read a Linux memory counter in KiB, converting it to bytes."""
    path = Path(name)
    if path.is_file():
        for line in path.read_text().splitlines():
            if line.startswith(field + ":"):
                return int(line.split()[1]) * 1024
    return None


def peak_rss():
    n = proc_bytes("/proc/self/status", "VmHWM")
    if n is not None:
        return n, "VmHWM"
    n = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    return (n if sys.platform == "darwin" else n * 1024), "ru_maxrss"


def thermal():
    """Record optional Pi diagnostics, leaving missing readings empty."""
    out = {"temperature_c": None, "throttled": None}
    if not shutil.which("vcgencmd"):
        return out
    for command, field in (("measure_temp", "temperature_c"), ("get_throttled", "throttled")):
        try:
            raw = subprocess.check_output(["vcgencmd", command], text=True, timeout=4,
                                          stderr=subprocess.DEVNULL).strip().split("=", 1)[1]
            out[field] = float(raw.split("'")[0]) if field == "temperature_c" else raw
        except (OSError, subprocess.SubprocessError, ValueError, IndexError):
            pass
    return out


def to_csv(path, rows):
    with path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def warg(folder, out, args):
    import torch

    start = perf_counter()
    model = torch.jit.load(str(folder / "tinymoon.pt"), map_location="cpu").eval()
    load_s = perf_counter() - start
    pairs = torch.load(folder / "paires.pt", map_location="cpu", weights_only=True)
    selected = pairs[:args.pairs]
    rows = []
    with torch.inference_mode():
        for i, pair in enumerate(selected, start=1):
            inputs = {}
            for key, x in pair["entree"].items():
                if x.dtype == torch.uint8:
                    x = x.float() / 255
                elif x.dtype == torch.float16:
                    x = x.float()
                inputs[key] = x
            print(f"  Pair {i}/{len(selected)} ...", flush=True)
            start = perf_counter()
            pose = model(inputs)
            latency = (perf_counter() - start) * 1000
            ref = pair["pose_attendue"]
            truth = pair.get("pose_verite")
            delta = float((pose - ref).norm())
            error = float((pose - truth).norm()) if truth is not None else None
            if not torch.isfinite(pose).all():
                raise RuntimeError("Non-finite WARG position")
            row = dict(pair_order=i, moon8_pair_index=pair.get("indice"),
                       latency_ms=latency, reference_delta_m=delta, ground_truth_error_m=error)
            for label, tensor in [("pred", pose), ("reference", ref), ("gt", truth)]:
                for j, axis in enumerate("xyz"):
                    row[f"{label}_{axis}_m"] = None if tensor is None else float(tensor.flatten()[j])
            rows.append(row)
            to_csv(out / "results.csv", rows)
            gt = f", truth error {error:.4f} m" if error is not None else ""
            print(f"  {latency / 1000:.3f} s, laptop deviation {delta:.6f} m{gt}", flush=True)
    times = [r["latency_ms"] for r in rows]
    errors = [r["ground_truth_error_m"] for r in rows if r["ground_truth_error_m"] is not None]
    max_delta = max(r["reference_delta_m"] for r in rows)
    return dict(load_s=load_s, pairs=len(rows), first_ms=times[0], latencies_ms=times,
                p50_excluding_first_ms=median(times[1:]) if len(times) > 1 else None,
                max_pose_difference_m=max_delta, reference_check_passed=max_delta < 0.001,
                median_ground_truth_error_m=median(errors) if errors else None)


def lunarloc(folder, out, args):
    sys.path.insert(0, str(folder))
    import run_pi

    start = perf_counter()
    net, config = run_pi.load(folder / "models/small/best.pt")
    load_s = perf_counter() - start
    examples = folder / "examples"
    with (examples / "ground_truth.csv").open(newline="", encoding="utf-8") as f:
        sources = list(csv.DictReader(f))[:args.examples]
    with (ROOT / "data/pi/lunarloc_small.csv").open(newline="", encoding="utf-8") as f:
        recorded = {r["example"]: r for r in csv.DictReader(f)}
    rows, calls, offsets, turns = [], [], [], []
    for r in sources:
        idx = r["example"]
        print(f"  Example {idx}, map + warm-up + {args.iters} cached calls ...", flush=True)
        elapsed = []

        def measure(*inputs):
            t0 = perf_counter()
            prediction = net.localize(*inputs)
            elapsed.append((perf_counter() - t0) * 1000)
            return prediction

        e, n, h, encode, cached = run_pi.predict(
            net, measure, config, examples / r["pano"], examples / r["map"], iters=args.iters)
        if len(elapsed) != args.iters + 1:
            raise RuntimeError("Unexpected number of localization calls")
        if not all(map(math.isfinite, (e, n, h))):
            raise RuntimeError("Non-finite LunarLoc pose")
        ge, gn, gh = (float(r[k]) for k in ("east_m", "north_m", "heading_deg"))
        pos_error = math.hypot(e - ge, n - gn)
        angle_error = abs((h - gh + 180) % 360 - 180)
        ref = recorded[idx]
        offsets.append(math.hypot(e - float(ref["pred_east_m"]), n - float(ref["pred_north_m"])))
        turns.append(abs((h - float(ref["pred_heading_deg"]) + 180) % 360 - 180))
        rows.append(dict(example=int(idx), pred_east_m=e, pred_north_m=n, pred_heading_deg=h,
                         gt_east_m=ge, gt_north_m=gn, gt_heading_deg=gh,
                         position_error_m=pos_error, heading_error_deg=angle_error,
                         map_encode_ms=encode, localize_ms=cached))
        # Index 0 is the warm-up. The outer loop mean follows the original Pi protocol.
        for j, ms in enumerate(elapsed):
            calls.append(dict(example=int(idx), phase="timed" if j else "warmup",
                              call=j, elapsed_ms=ms))
        to_csv(out / "results.csv", rows)
        to_csv(out / "calls.csv", calls)
        print(f"  {encode/1000:.3f} s map, {cached/1000:.3f} s cached, "
              f"error {pos_error:.3f} m / {angle_error:.3f} degrees", flush=True)
    return dict(load_s=load_s, examples=len(rows), repeats_per_example=args.iters,
                map_encode_mean_ms=mean(r["map_encode_ms"] for r in rows),
                localize_mean_ms=mean(r["localize_ms"] for r in rows),
                median_position_error_m=median(r["position_error_m"] for r in rows),
                median_heading_error_deg=median(r["heading_error_deg"] for r in rows),
                max_position_delta_vs_pi_m=max(offsets), max_heading_delta_vs_pi_deg=max(turns),
                reference_check_passed=max(offsets) < 0.001 and max(turns) < 0.1)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("model", choices=list(FOLDERS))
    parser.add_argument("--out", type=Path, required=True, help="new output directory")
    parser.add_argument("--threads", type=int, default=4)
    parser.add_argument("--pairs", type=int, default=2, help="WARG, up to 10 on the 758K model")
    parser.add_argument("--examples", type=int, choices=range(1, 6), default=5)
    parser.add_argument("--iters", type=int, default=5, help="LunarLoc timed calls per example")
    args = parser.parse_args()
    if args.threads < 1 or args.iters < 1:
        parser.error("threads and iters must be positive")
    limit = 10 if args.model == "warg_758k" else 2
    if not 1 <= args.pairs <= limit:
        parser.error(f"choose between 1 and {limit} pairs for {args.model}")
    folder = ROOT / "models" / FOLDERS[args.model]
    print(f"\n{args.model} | CPU | {args.threads} thread(s)", flush=True)
    digests = verify(args.model)
    os.environ["OMP_NUM_THREADS"] = str(args.threads)
    import torch
    torch.set_num_threads(args.threads)
    board = Path("/proc/device-tree/model")
    out = args.out
    out.mkdir(parents=True, exist_ok=False)
    meta = dict(model=args.model, started_utc=datetime.now(timezone.utc).isoformat(),
                board=board.read_text().strip("\0\n") if board.is_file() else None,
                architecture=platform.machine(), system=platform.system(), kernel=platform.release(),
                python=platform.python_version(), torch=str(torch.__version__),
                device="cpu", dtype="float32", threads=torch.get_num_threads(),
                available_ram_bytes=proc_bytes("/proc/meminfo", "MemAvailable"),
                before=thermal(), sha256=digests)
    runner = lunarloc if args.model == "lunarloc" else warg
    meta.update(runner(folder, out, args))
    meta["peak_rss_bytes"], meta["rss_source"] = peak_rss()
    meta["after"] = thermal()
    meta["finished_utc"] = datetime.now(timezone.utc).isoformat()
    (out / "summary.json").write_text(json.dumps(meta, indent=2, allow_nan=False) + "\n")
    print(f"  Peak RSS {meta['peak_rss_bytes'] / 2**30:.3f} GiB | {out}", flush=True)
    if not meta["reference_check_passed"]:
        raise SystemExit("Reference check failed. Inspect results.csv and summary.json.")
    print("  Reference check passed.", flush=True)


if __name__ == "__main__":
    main()
