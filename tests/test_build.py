"""Disc rebuild: no edits gives the dump back; an edit reaches the image and leaves the unpacked tree alone."""
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import build  # noqa: E402

DUMP = ROOT / f"rom/{build.ROM}.bin"
pytestmark = pytest.mark.skipif(not (DUMP.is_file() and build.ISO_TOOLS.is_dir()), reason="no dump or mkpsxiso here")


@pytest.fixture(scope="module", autouse=True)
def disc():
    build.unpack()


def test_identity(tmp_path):
    out = tmp_path / "id.bin"
    files = build.identity.rebuild_files(build.DISC / "tree")
    assert len(files) == 35  # 25 GRPs + 9 BINs + the main executable
    build.pack(files, out)
    assert build.sha1(out) == build.sha1(DUMP)


def test_edit_reaches_image(tmp_path):
    src = build.DISC / "tree/SYSTEM.CNF"
    before = src.read_bytes()
    marker = b"MARKER-7f3a\r\n"
    out = tmp_path / "edit.bin"
    build.pack({"SYSTEM.CNF": before + marker}, out)
    assert marker in out.read_bytes()
    assert src.read_bytes() == before


def test_unknown_file_refused(tmp_path):
    with pytest.raises(SystemExit):
        build.pack({"NOPE.BIN": b""}, tmp_path / "x.bin")
