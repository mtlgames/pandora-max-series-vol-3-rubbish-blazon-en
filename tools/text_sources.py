"""Read the original Mode 2 Form 1 files directly, including all preload copies."""
import struct
from collections import defaultdict
from pathlib import Path

import archives
import pandora_lz
from tbl import Table

ROOT = Path(__file__).resolve().parents[1]
EXE = "SLPS_026.37"


def u32(b, i=0):
    return struct.unpack_from("<I", b, i)[0]


def require(condition, detail):
    if not condition:
        raise ValueError(detail)


def codec():
    """CP932, preferring canonical codes. Table escapes aliases and unknown bytes."""
    lines = (ROOT / "tbl/controls.tbl").read_text(encoding="utf8").splitlines()
    for n in range(32, 127):
        lines.append(f"{n:02X}={chr(n)}")
    for hi in (*range(0x81, 0xa0), *range(0xe0, 0xfd)):
        for lo in range(0x40, 0xfd):
            code = bytes((hi, lo))
            try:
                char = code.decode("cp932")
            except UnicodeDecodeError:
                continue
            if char.encode("cp932") == code:
                lines.append(f"{code.hex()}={char}")
    return Table(lines)


JP = codec()


def sectors(disc, lba, size):
    disc.seek(lba * 2352)
    block = disc.read(((size + 2047) // 2048) * 2352)
    payload = b"".join(block[i+24:i+2072] for i in range(0, len(block), 2352))
    require(len(payload) >= size, f"short read at LBA {lba}")
    return payload[:size]


def directory(disc, record):
    data = sectors(disc, u32(record, 2), u32(record, 10))
    i = 0
    while i < len(data):
        n = data[i]
        if not n:
            i += 2048 - i % 2048
            continue
        name = data[i+33:i+33+data[i+32]].split(b";")[0].decode("ascii")
        yield name, data[i:i+n]
        i += n


def is_script(b):
    return (len(b) >= 20 and 16 <= u32(b) <= len(b)-4
            and (len(b)-4-u32(b)) % 32 == 0 and b[-4:] == bytes(4))


def sources(dump, inspect=None):
    """Group only identical payloads. Each path records zero-based archive indices."""
    copies = defaultdict(list)
    counts = [0, 0, 0]

    def visit(key, data, indices=()):
        arc = archives.Archive(data)
        counts[bool(indices)] += 1
        for i, member in enumerate(arc.members):
            b = arc.read(i)
            name = member.name.upper()
            path = f"{key}/{name}"
            slots = indices + (i,)
            if b.startswith(archives.MAGIC):
                visit(path, b, slots)
                continue
            counts[2] += 1
            if (key == "OVERLAY.GRP" or name == "LBSM_O.LZ"
                    or name.endswith(".TXT") or name in ("SL_NAME2.BIN", "SUKI2.BIN", "ED.BIN")
                    or name.endswith(".DAT") and (key in ("LBSO.BIN", "LBSS.BIN") or is_script(b))):
                copies[b].append((path, slots))
            elif inspect:
                inspect(path, b)

    with dump.open("rb") as disc:
        pvd = sectors(disc, 16, 2048)
        require(pvd[:6] == b"\x01CD001", "bad primary volume descriptor")
        root = dict(directory(disc, pvd[156:]))
        exe = root[EXE]
        packed = sectors(disc, u32(exe, 2), u32(exe, 10))
        raw, used = pandora_lz.decompress(packed[2048:])
        require(used == 0x33de4 and len(raw) == 0x76808, "bad EXE")
        yield EXE, raw[8:], [(EXE, ())]
        for name, entry in directory(disc, root["RUBBISH"]):
            if name.endswith((".BIN", ".GRP")) and name != "ROTENTRY.BIN":
                visit(name, sectors(disc, u32(entry, 2), u32(entry, 10)))
    require(counts == [34, 208, 17154], f"archive coverage {counts}")
    for b, locations in copies.items():
        locations.sort(key=lambda e: (len(e[1]), e[0]))
        key = locations[0][0]
        if key.endswith(".LZ"):
            b, used = pandora_lz.decompress(b)
            require(len(b) == 0x163a8, key)
        yield key, b, locations
