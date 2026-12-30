"""Archive relocation and LZ checks independent of the disc and mastering tools."""
import struct
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from archives import Archive, MAGIC  # noqa: E402
import pandora_lz  # noqa: E402


def test_sector_growth_and_duplicate_names():
    header = struct.pack("<II", 36, 2)
    header += struct.pack("<HHII", 32, 123, 2, 2048)
    header += struct.pack("<HHII", 34, 456, 3, 4096) + b"A\0A\0"
    original = header.ljust(2048, b"!") + b"ab".ljust(2048, b"?") + b"xyz".ljust(2048, b".")
    archive = Archive(original)
    assert archive.repack({}) == original
    grown = Archive(archive.repack({0: b"z" * 2049}))
    assert grown.members[1].offset == 6144
    assert grown.read(0) == b"z" * 2049
    assert grown.read(1) == b"xyz"
    assert grown.data[-2048:] == original[-2048:]
    assert struct.unpack_from("<H", grown.data, 22) == (456,)
    with pytest.raises(KeyError):
        archive.repack({2: b"unknown"})


def test_bundle_empty_member_and_unaligned_growth():
    directory = struct.pack("<I", 2) + struct.pack("<III", 44, 0, 48) + struct.pack("<III", 46, 1, 48)
    original = MAGIC + directory + b"a\0b\0X"
    archive = Archive(original)
    assert archive.repack({}) == original
    changed = Archive(archive.repack({0: b"abc"}))
    assert changed.members[1].offset == 51
    assert changed.read(1) == b"X"
    assert changed.repack({0: b""}) == original


@pytest.mark.parametrize("raw", [
    b"", b"a", b"abcabc", b"ab" * 4, b"x" * 17000,
    bytes(range(256)) * 3, bytes(range(31)) + b"xyz" * 21,
    b"0123456789" + b"." * 8182 + b"0123456789",
])
def test_lz_roundtrip(raw):
    packed = pandora_lz.compress(raw)
    assert len(packed) % 4 == 0
    assert pandora_lz.decompress(b"head" + packed + b"tail", 4) == (raw, len(packed))


def test_short_window_boundary():
    for gap in (255, 256, 8192, 8193):
        raw = b"abc" + b"." * (gap - 3) + b"abc"
        assert pandora_lz._match(raw, gap) == ((gap, 3) if gap <= 8192 else (0, 1))
        assert pandora_lz._match(raw[:-1], gap) == ((gap, 2) if gap < 256 else (0, 1))


def test_broken_lz():
    with pytest.raises(ValueError, match="truncated"):
        pandora_lz.decompress(pandora_lz.compress(b"abcdef")[:-1])
    with pytest.raises(ValueError, match="invalid LZ match"):
        pandora_lz.decompress(struct.pack("<III", 2, 0x80000000, 255))
