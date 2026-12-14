"""Rebuild the tables from recorded JSON, or compare with the committed CSV files."""
import argparse
import csv
import io
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1] / "data"
MOON8 = (0, 149, 299, 448, 598, 747, 897, 1046, 1196, 1345)


def read(path):
    return json.loads((ROOT / "original" / path).read_text(encoding="utf-8"))


def warg_rows(device, model):
    names = [model]
    if device == "pi" and model == "warg_758k":
        names.append(model + "_repeat")
    for run, name in enumerate(names, 1):
        d = read(f"{device}/{name}.json")
        times = d["latencies_ms"]
        errors = d.get("error_vs_ground_truth_m", [None] * len(times))
        if len(errors) != len(times) or len(times) != d["pairs"]:
            raise ValueError(f"Inconsistent source lengths for {device}/{name}")
        for i, (ms, error) in enumerate(zip(times, errors)):
            yield dict(run=run, pair_order=i + 1,
                       moon8_pair_index=MOON8[i] if model == "warg_758k" else None,
                       latency_ms=ms, ground_truth_error_m=error,
                       run_max_reference_delta_m=d["max_pose_difference_m"],
                       run_load_s=d["load_s"], run_peak_rss_bytes=d["peak_ram_bytes"],
                       run_available_ram_bytes=d["available_ram_bytes"],
                       threads=d["threads"], torch=d["pytorch"], machine=d["machine"])


def tables():
    for device in ["pi", "laptop"]:
        for model in ["warg_758k", "warg_1m", "warg_3m37"]:
            yield ROOT / device / f"{model}.csv", list(warg_rows(device, model))
    yield ROOT / "pi/lunarloc_small.csv", read("pi/lunarloc_small.json")["rows"]


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--check", action="store_true", help="read only, fail on differences")
    args = p.parse_args()
    for path, rows in tables():
        f = io.StringIO(newline="")
        w = csv.DictWriter(f, fieldnames=rows[0])
        w.writeheader()
        w.writerows(rows)
        data = f.getvalue().encode("utf-8")
        if args.check:
            if not path.is_file() or path.read_bytes() != data:
                raise SystemExit(f"Missing or changed: {path}")
        else:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(data)
        print(f"{path.relative_to(ROOT.parent)}  {len(rows)} rows")


if __name__ == "__main__":
    main()
