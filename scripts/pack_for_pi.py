"""Stream only the selected TinyMoon inference files, excluding personal files and runs."""
import argparse
import sys
import tarfile
from verify_assets import ROOT, verify


def bundle_names(model):
    assets = verify(model)
    files = [
        "requirements.txt", "setup.sh", "run.sh", "scripts/benchmark.py",
        "scripts/verify_assets.py", "models/SHA256SUMS", "models/README.md", "models/LICENSE-WARG",
        *assets,
    ]
    if model in ("all", "lunarloc"):
        files.extend(["models/lunarloc_pi_v2/run_pi.py", "data/pi/lunarloc_small.csv"])
        code = ROOT / "models/lunarloc_pi_v2/lunarloc"
        files.extend(str(p.relative_to(ROOT)) for p in sorted(code.rglob("*"))
                     if p.is_file() and (p.suffix == ".py" or p.name == "LICENSE"))
    return files


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("model", choices=["all", "warg_758k", "warg_1m", "warg_3m37", "lunarloc"])
    p.add_argument("--list", action="store_true", help="show the transfer list without sending files")
    args = p.parse_args()
    files = bundle_names(args.model)
    if args.list:
        print("\n".join(files))
        return
    if sys.stdout.isatty():
        p.error("Pipe the bundle to tar or use --list")
    with tarfile.open(fileobj=sys.stdout.buffer, mode="w|gz") as tf:
        for name in files:
            path = ROOT / name
            if not path.is_file() or path.is_symlink() or not path.resolve().is_relative_to(ROOT):
                raise SystemExit(f"Missing or invalid package file: {name}")
            item = tarfile.TarInfo(name)
            item.size = path.stat().st_size
            item.mode = 0o755 if path.suffix == ".sh" else 0o644
            with path.open("rb") as f:
                tf.addfile(item, f)


if __name__ == "__main__":
    main()
