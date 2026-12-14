"""Verify the bundled checkpoints and examples with only the standard library."""
import argparse
import hashlib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FOLDERS = {
    "warg_758k": "warg_758k", "warg_1m": "warg_1m",
    "warg_3m37": "warg_3m37", "lunarloc": "lunarloc_pi_v2",
}


def sha256(path):
    h = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def verify(model="all"):
    paths = (ROOT / "models/SHA256SUMS").read_text(encoding="utf-8").splitlines()
    checked = {}
    selected = list(FOLDERS) if model == "all" else [model]
    for key in selected:
        prefix = f"models/{FOLDERS[key]}/"
        items = [s.split("  ", 1) for s in paths if s and s.split("  ", 1)[1].startswith(prefix)]
        if len(items) != (12 if key == "lunarloc" else 2):
            raise SystemExit(f"Unexpected manifest entries for {key}")
        for digest, name in items:
            path = ROOT / name
            if not path.is_file() or sha256(path) != digest:
                raise SystemExit(f"Missing or changed file: {name}. Get a fresh copy before running.")
            checked[name] = digest
    return checked


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("model", choices=["all", *FOLDERS], nargs="?", default="all")
    checked = verify(p.parse_args().model)
    print(f"Verified {len(checked)} model and example files.")
