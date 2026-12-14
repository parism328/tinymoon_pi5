"""Model factory."""

from .ccvpe_eq import CCVPEEq


def from_config(mc):
    """(model, pano size) from a ModelConfig."""
    grd_hw = tuple(mc.grd_hw)
    return CCVPEEq("cuda", mc.nbin, grd_rows=grd_hw[0] // 32, dec_width=mc.dec_width), grd_hw
