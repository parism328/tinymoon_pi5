"""CPU inference for the lunarloc model.

  python run_pi.py                          # time random inputs
  python run_pi.py --pano P --map M         # predict one example
  python run_pi.py --examples examples      # predict the bundled examples and compare with ground_truth.csv
The included checkpoint is models/small/best.pt. --onnx runs localize with ONNX Runtime (faster on CPU).
"""

# TinyMoon Pi release. Changes made December 2026.
# Resolve the local package without an installation, use weights-only loading,
# validate arguments, and apply --iters consistently to the example mode.
import argparse
import sys
import csv
import time
from pathlib import Path

import numpy as np
import torch
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent / "lunarloc"))

from lunarloc.constants import SAT_PX
from lunarloc.evaluation.evaluate import roll_readout
from lunarloc.models import _ccvpe  # noqa: F401  (puts third_party/CCVPE on sys.path)
from lunarloc.models.ccvpe_eq import CCVPEEq
from efficientnet_pytorch.model import EfficientNet

HERE = Path(__file__).parent
TILE_M = 1280.0  # map tile side in metres

# skip the ImageNet download: every weight is overwritten by the checkpoint
EfficientNet.from_pretrained = classmethod(lambda cls, name, circular, *a, **k: cls.from_name(name, circular))


def load(ckpt):
    """(net, model config); architecture (pano size, decoder width) is read from the checkpoint."""
    sd = torch.load(ckpt, map_location="cpu", weights_only=True)
    mc = sd["config"]["model"]
    net = CCVPEEq("cpu", mc["nbin"], grd_rows=mc["grd_hw"][0] // 32, dec_width=mc.get("dec_width", 1.0))
    net.load_state_dict(sd["model"])
    net.eval()
    net.freeze_kernels()
    return net, mc


def to_tensor(path, hw, norm):
    im = Image.open(path).convert("L").resize(hw[::-1], Image.BILINEAR)
    x = (torch.from_numpy(np.asarray(im, np.float32) / 255.0) - norm[0]) / norm[1]
    return x[None, None].repeat(1, 3, 1, 1)


IN = ["grd", "sd"] + [f"s{i}" for i in range(5)]


class Localize(torch.nn.Module):
    def __init__(self, net):
        super().__init__()
        self.net = net

    def forward(self, grd, sd, *skips):
        out = self.net.localize(grd, sd, list(skips))
        return (out[0], *out[3:])


def export_onnx(net, hw, path):
    with torch.no_grad():
        sd, sk = net.encode_map(torch.zeros(1, 3, SAT_PX, SAT_PX))
        torch.onnx.export(Localize(net), (torch.zeros(1, 3, *hw), sd, *sk), str(path), input_names=IN, opset_version=17)
    print(f"exported {path.name}")


def ort_localize(path, threads):
    """localize() via ONNX Runtime."""
    import onnxruntime as ort
    o = ort.SessionOptions()
    o.intra_op_num_threads = threads
    o.enable_mem_pattern = False
    o.enable_mem_reuse = False  # needed: buffer reuse breaks a ReduceMax shape
    s = ort.InferenceSession(str(path), o, providers=["CPUExecutionProvider"])

    def run(grd, sd, skips):
        out = s.run(None, {n: x.numpy() for n, x in zip(IN, [grd, sd, *skips])})
        return [torch.from_numpy(out[0]), None, None, *map(torch.from_numpy, out[1:])]
    return run


def predict(net, localize, mc, pano, tile, iters=1):
    """(east m, north m, heading deg CCW from north, encode_map ms, localize ms)."""
    hw, norm = tuple(mc["grd_hw"]), mc["norm"]
    grd = to_tensor(pano, hw, norm) if isinstance(pano, (str, Path)) else pano
    sat = to_tensor(tile, (SAT_PX, SAT_PX), norm) if isinstance(tile, (str, Path)) else tile
    with torch.inference_mode():
        t = time.perf_counter()
        sd, skips = net.encode_map(sat)
        t_map = (time.perf_counter() - t) * 1e3
        localize(grd, sd, skips)  # warm-up
        t = time.perf_counter()
        for _ in range(iters):
            out = localize(grd, sd, skips)
        t_loc = (time.perf_counter() - t) * 1e3 / iters
    idx = int(out[0][0].argmax())
    r, c = idx // SAT_PX, idx % SAT_PX
    mpp = TILE_M / SAT_PX
    hd = roll_readout([s[0] for s in out[3:]], r, c, mc["readout_temp"])
    return (c + 0.5 - SAT_PX / 2) * mpp, (SAT_PX / 2 - r - 0.5) * mpp, hd, t_map, t_loc


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--ckpt", default=str(HERE / "models/small/best.pt"))
    p.add_argument("--pano", help="equirectangular pano, heading refers to the centre column")
    p.add_argument("--map", help="north-up map tile, 1280 m square (resampled to 512 px)")
    p.add_argument("--examples", help="folder with ground_truth.csv and its images")
    p.add_argument("--threads", type=int, default=4)
    p.add_argument("--iters", type=int, default=5)
    p.add_argument("--onnx", action="store_true", help="run localize with ONNX Runtime (faster on CPU)")
    a = p.parse_args()
    if a.threads < 1 or a.iters < 1:
        p.error("--threads and --iters must be positive")
    if bool(a.pano) != bool(a.map) or (a.examples and a.pano):
        p.error("provide --pano and --map together, or use --examples")
    torch.set_num_threads(a.threads)
    net, mc = load(a.ckpt)
    onnx = Path(a.ckpt).with_name("localize.onnx")  # one export per model, next to its checkpoint
    if a.onnx and not onnx.exists():
        export_onnx(net, tuple(mc["grd_hw"]), onnx)
        net, mc = load(a.ckpt)  # export leaves the in-memory model altered; reload it
    localize = ort_localize(onnx, a.threads) if a.onnx else net.localize
    if a.examples:
        d = Path(a.examples)
        for row in csv.DictReader(open(d / "ground_truth.csv")):
            e, n, h, _, t = predict(net, localize, mc, d / row["pano"], d / row["map"], a.iters)
            gt = [float(row[k]) for k in ("east_m", "north_m", "heading_deg")]
            herr = abs((h - gt[2] + 180) % 360 - 180)
            print(f"example {row['example']}: pred ({e:+7.1f} E, {n:+7.1f} N, {h:5.1f} deg)  truth ({gt[0]:+7.1f} E, {gt[1]:+7.1f} N, {gt[2]:5.1f} deg)"
                  f"  error {np.hypot(e - gt[0], n - gt[1]):6.1f} m, {herr:5.1f} deg  [{t:.0f} ms]")
        return
    if a.pano and a.map:
        pano, tile = a.pano, a.map
    else:
        print("Synthetic timing only (random inputs)")
        pano, tile = torch.randn(1, 3, *mc["grd_hw"]), torch.randn(1, 3, SAT_PX, SAT_PX)
    e, n, h, t_map, t_loc = predict(net, localize, mc, pano, tile, a.iters)
    print(f"encode_map: {t_map:.0f} ms (once per map tile)\nlocalize: {t_loc:.0f} ms per pano ({a.threads} threads)")
    print(f"position: {e:+.1f} m east, {n:+.1f} m north of tile centre; heading {h:.1f} deg (CCW from north)")


if __name__ == "__main__":
    main()
