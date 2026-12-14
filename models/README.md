# Models, examples and attribution

These are the inference packages we used for the TinyMoon Raspberry Pi experiments. The [manifest](SHA256SUMS) covers all four checkpoints, the three tensor packages, the ten example images and their labels. Run `python3 scripts/verify_assets.py` from the repository root. Each benchmark also checks the selected files before loading them.

## TinyMoon WARG students

The 3.37M and 1M models come from our team's `raspberry-pi-v1` packages. The 758K model comes from the `mcu-warg-758k-v1` package. The students were distilled from WARG with a DINOv3-based teacher. All three run from their exported CPU TorchScript graphs. The teacher and its separately licensed DINOv3 weights are unnecessary for student inference and are not distributed here.

| Folder | Model | Inputs |
| --- | --- | --- |
| [warg_758k](warg_758k/) | 758K student | 10 prepared pairs with labels. The Pi used the first two. |
| [warg_1m](warg_1m/) | 1M student | Two prepared pairs with expected laptop positions |
| [warg_3m37](warg_3m37/) | 3.37M student | Same inputs as 1M, with its own expected laptop positions |

Each `tinymoon.pt` contains the inference graph and weights. We removed one debugging record containing workstation paths from each export. All other internal records are byte-identical. Each original `paires.pt` holds a list of dictionaries. `entree` contains the input tensors, `pose_attendue` is the laptop prediction, and optional `pose_verite` and `indice` identify ground truth and test index. Do not exchange the input files between models, even when the image tensors match.

The inputs include camera intrinsics, rotations, depth, a rover image, an orbital tile, an initial position and search bounds. The 758K package stores images as uint8 and depth as float16. The runner decodes them to FP32 before starting the timer. These models need the complete prepared geometry. A single RGB image is insufficient.

- Mao Chen et al., [Globally Localizing Lunar Rover in Pixels via Graph Alignment](https://arxiv.org/abs/2606.10602). [WARG source](https://github.com/maochen-casia/warg) and [MIT notice](LICENSE-WARG).
- Jiayi Liu et al., [LuSNAR](https://doi.org/10.1109/TGRS.2026.3720373), Moon_8. The packaged tensors are prepared examples from this simulated dataset. See the [authors' data and terms](https://github.com/zqyu9/LuSNAR-dataset#-license) and the [dataset distribution](https://huggingface.co/datasets/xuboluo2001/LuSNAR).
- Oriane Siméoni et al., [DINOv3](https://arxiv.org/abs/2508.10104).

## LunarLoc v2 small (CCVPE-Eq)

[run_pi.py](lunarloc_pi_v2/run_pi.py) loads the quarter-width decoder at 320 × 1280 panorama resolution. The [model source](lunarloc_pi_v2/lunarloc/lunarloc/models/ccvpe_eq.py) uses shared map features across four rotations. The entry point resolves the bundled imports and loads the weights on CPU without downloading pretrained parameters. We kept the 833 state tensors and inference settings, removing the training configuration with machine-specific paths. This changes the file digest from the historical one in the Pi log. The benchmark uses the same network and weights.

- Hong Minh Nguyen, Marcus Märtens and Pietro Fanti, [Lunar X-view dataset v1.0](https://doi.org/10.5281/zenodo.23657140), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The five selected panoramas, corresponding map crops and labels are prepared examples. See [ground_truth.csv](lunarloc_pi_v2/examples/ground_truth.csv) for the X-view image IDs. The map tiles are resampled and the heading labels refer to the center column of the supplied panoramas.
- Zimin Xia, Olaf Booij and Julian F. P. Kooij, [Convolutional Cross-View Pose Estimation](https://arxiv.org/abs/2303.05915). [Upstream CCVPE](https://github.com/tudelft-iv/CCVPE). The bundled LunarLoc and CCVPE code retain their respective [LunarLoc](lunarloc_pi_v2/lunarloc/LICENSE) and [CCVPE](lunarloc_pi_v2/lunarloc/third_party/CCVPE/LICENSE) GPLv3 notices.
- CCVPE uses an adaptation of [EfficientNet-PyTorch](https://github.com/lukemelas/EfficientNet-PyTorch) with horizontal circular padding. [Apache 2.0 license](lunarloc_pi_v2/lunarloc/third_party/CCVPE/efficientnet_pytorch/LICENSE).

The scope of this release is inference, timing and evaluation of the four deployed models. It does not include full training datasets or a reproduction of training. The later 973K WARG model and the full-width CCVPE variant were outside these Pi runs.
