"""Half-open text pools in the unpacked EXE and overlays. Offsets exclude load headers.

Ranges include the last terminator, but never require that compiler slack is zero.
The pools are walked from their actual start, not filtered by kana or alignment.
"""
from collections import defaultdict
import struct

from text_sources import EXE, require, u32


POOLS = {
    EXE: {
        "jump": [(0x54, 0x67), (0xac, 0xbb), (0x244, 0x24f)],
        "error": [(0x264, 0x275), (0x1110, 0x1133)],
        "names": [(0x324, 0xc95), (0x10a7c, 0x10a81), (0x66745, 0x6674c), (0x7645c, 0x7652b)],
        "convert": [(0x11cc0, 0x11d82), (0x129e8, 0x12ee0)],
        "disc": [(0x5c0a8, 0x5c13f), (0x5c2f4, 0x5c3b6)],
        "save": [(0x5c3e0, 0x5c903), (0x5c979, 0x5c990)],
        "card": [(0x5cef4, 0x5cf35)],
        "stats": [(0x6674c, 0x6679f)],
    },
    "BATTLE": {"battle": [(0x8cd0, 0x90d9), (0x914b, 0x9207), (0x9212, 0x959c),
                          (0xf6d4, 0xf7e8), (0xf7fe, 0xf811)]},
    "DIC": {"dictionary": [(0xd8, 0x358), (0x478, 0x4e5)]},
    "DKGD_O": {"dkg": [(0x60, 0x1cf), (0x260, 0x2f6), (0x500, 0x647), (0x920, 0x99e),
                       (0x9c8, 0xa71), (0xa9c, 0xb13), (0xb3c, 0xc09), (0xc34, 0xcdf),
                       (0xd08, 0xd93), (0xebc, 0xf13)]},
    "KNGM_0": {"king": [(0x234, 0x303), (0x638, 0x68d), (0x73c, 0xced)]},
    "LBSD_O": {"dictionary": [(0x164, 0x19d), (0x24c, 0x265)]},
    "LBSE_O": {"map": [(0x38c, 0x51c), (0x6ac, 0x7bb)]},
    "LBSG_O": {"gallery": [(0x4bc, 0x4e3), (0x6e0, 0x1170), (0x3810, 0x3827),
                           (0x3928, 0x3944), (0x3ca4, 0x3d65)]},
    "LBSM_O": {
        "trace": [(4, 0x13)],
        "menu": [(0x1f8, 0x439), (0x4a0, 0x5e9), (0x604, 0x62f), (0x634, 0x71f),
                 (0x724, 0x7cb)],
        "names": [(0x1142c, 0x11565), (0x118e0, 0x11a19)],
    },
    "LBSO_O": {"extras": [(0x1f0, 0xc41), (0xc9c, 0x2ba7), (0x2c50, 0x4fe1),
                          (0x5014, 0x55ed), (0x5f44, 0x601b)]},
    "NAME": {"grid": [(0xd9c, 0xec9)], "entry": [(0xec9, 0xfe4)], "names": [(0x1014, 0x1019)]},
    "MOVE2D": {"error": [(0x1c, 0x55)]},
    "RECALL": {"error": [(0x44c, 0x48d)]},
}

# Number rendering tables are not literal prompts. The marker build must leave them alone.
DIGITS = {EXE: (0x14e8, 0x5a990), "LBST_O": (0x1970, 0x1988),
          "LBSE_O": (0x4f18, 0x4f30), "LBSG_O": (0xc5e8, 0xc600),
          "LBSM_O": (0x115cc, 0x115e4), "LBSO_O": (0xc864, 0xc87c),
          "DKGD_O": (0x9b60, 0x9b78, 0x9b90), "KNGM_0": (0x58f8, 0x5910)}


def references(b, base):
    """Direct pointers and likely LUI + ADDIU/ORI references. Hints, not relocation authority."""
    refs = defaultdict(list)
    words = [x for x, in struct.iter_unpack("<I", b)]
    for i, w in enumerate(words):
        if base <= w < base+len(b):
            refs[w-base].append(f"ptr:{4*i:X}")
        if w >> 26 != 15:
            continue
        for j in range(i+1, min(i+9, len(words))):
            lo = words[j]
            # A later LUI or completed address replaces the upper half.
            if lo >> 26 == 15 and (lo >> 16 & 31) == (w >> 16 & 31):
                break
            if lo >> 26 in (9, 13) and (lo >> 21 & 31) == (w >> 16 & 31):
                imm = lo & 65535
                if lo >> 26 == 9 and imm >= 32768:
                    imm -= 65536
                target = ((w & 65535) << 16) + imm - base
                if 0 <= target < len(b):
                    refs[target].append(f"hi:{4*i:X}+{4*j:X}")
                if (lo >> 16 & 31) == (w >> 16 & 31):
                    break
    return refs


def tables(b):
    """Two RAM directories and a standalone table. Each offset includes a missing 16-byte header."""
    for directory, count, stop in [(0x12fb8, 10, 0x1ae28), (0x1ae28, 11, 0x1c764),
                                   (None, 1, 0x1ccbc)]:
        if directory is None:
            bases = [0x1c764]
        else:
            bases = [u32(b, directory+4*i)-0x80010000 for i in range(count)]
            require(bases[0] == directory+4*(count+1) and not u32(b, bases[0]-4), "directory")
        for base, limit in zip(bases, bases[1:]+[stop]):
            ptr = base
            targets = {}
            while u32(b, ptr):
                dest = base-16+u32(b, ptr)
                require(ptr < dest < limit and dest not in targets, f"table at {base:X}")
                targets[dest] = ptr
                ptr += 4
            require(next(iter(targets), limit) == ptr+4, f"pool at {base:X}")
            yield targets, limit
