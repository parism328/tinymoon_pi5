"""Import shim for the unpackaged CCVPE submodule (third_party/CCVPE)."""

import sys
import types
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parents[2] / "third_party/CCVPE"))
sys.modules.setdefault("IPython", types.ModuleType("IPython"))  # unused notebook import in CCVPE/models.py
sys.modules.setdefault("IPython.display", types.SimpleNamespace(Image=None))
sys.modules.setdefault("torch.utils.tensorboard", types.SimpleNamespace(SummaryWriter=None))
from models import CVM_VIGOR, permute_channels  # noqa: E402, F401
