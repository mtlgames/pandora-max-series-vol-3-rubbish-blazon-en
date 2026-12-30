"""The picture codec: an unchanged picture re-encodes to the same pixels, and a changed one shows the change."""
from pathlib import Path
import sys

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import gfx

pytestmark = pytest.mark.skipif(not gfx.TREE.exists(), reason="needs the unpacked disc")

NAMES = {
    "4-bit or 8-bit packed DIV": "RUWGRAPH.GRP/WMWIN00.DIV",
    "16-bit raw DIV": "RUGRAPH.GRP/LC07.DIV",
    "16-bit packed DIV": "RUDGRAPH.GRP/NE055.DIV",
    "16-bit packed DIV in two tiles": "ONIDATA.GRP/ONI00.DIV",
    "TIM": "RUTALK.GRP/ZAHELP.TIM",
}


@pytest.mark.parametrize("name", NAMES.values(), ids=NAMES.keys())
def test_roundtrip(name):
    p = gfx.Picture(gfx.source(name))
    im = p.image()
    assert gfx.Picture(p.encode(im)).pixels == p.pixels
    x, y = next((x, y) for y in range(im.height) for x in range(im.width) if im.getpixel((x, y))[3])
    other = next(c for c in im.getdata() if c[3] and c != im.getpixel((x, y)))
    im.putpixel((x, y), other)
    assert gfx.Picture(p.encode(im)).image().getpixel((x, y)) == other
