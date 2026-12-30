"""Exercise the archive and LZ writers before the unpatched disc is mastered."""
import struct
from pathlib import Path

import archives
import pandora_lz

SAMPLES = {"TITLESET.SFL", "AC00.Z32", "SBHELP.DIV", "ONI00.DIV"}


def rebuild_files(tree: Path, all_lz: bool = False) -> dict[str, bytes]:
    """Rebuild every directory, the executable, both menu overlays and sample graphics.

    all_lz also recompresses every SFL, Z32 and type-2 DIV. Identical preload
    copies share a compression result within this build.
    """
    streams = {}
    bundles = 0
    copies = 0

    def recompress(name, block):
        nonlocal copies
        if block not in streams:
            raw, used = pandora_lz.decompress(block)
            packed = pandora_lz.compress(raw)
            if used != len(block) or packed != block:
                raise ValueError(f"{name}: LZ roundtrip failed (used {used} of {len(block)}, wrote {len(packed)})")
            streams[block] = packed
        copies += 1
        return streams[block]

    def rebuild_div(key, payload):
        # Each tile has its own LZ stream. The palette follows the final tile.
        count, = struct.unpack_from("<H", payload, 4)
        end, = struct.unpack_from("<I", payload, 8)
        offsets = [struct.unpack_from("<I", payload, 24 + i * 16)[0] for i in range(count)]
        offsets.append(end)
        out = bytearray(payload[:offsets[0]])
        for i, (start, stop) in enumerate(zip(offsets, offsets[1:])):
            out.extend(recompress(f"{key} tile {i}", payload[start:stop]))
        out.extend(payload[end:])
        return bytes(out)

    def rebuild_archive(path, data):
        nonlocal bundles
        archive = archives.Archive(data)
        changes = {}
        for i, member in enumerate(archive.members):
            name = member.name.upper()
            key = f"{path}/{name}"
            payload = archive.read(i)
            if payload.startswith(archives.MAGIC):
                bundles += 1
                changes[i] = rebuild_archive(key, payload)
            elif name.endswith(".LZ"):
                changes[i] = recompress(key, payload)
            elif all_lz or name in SAMPLES:
                if name.endswith((".SFL", ".Z32")):
                    changes[i] = recompress(key, payload)
                elif name.endswith(".DIV") and payload[15] == 2:
                    changes[i] = rebuild_div(key, payload)
        rebuilt = archive.repack(changes)
        if rebuilt != data:
            raise ValueError(f"{path}: archive roundtrip failed")
        return rebuilt

    files = {}
    for path in sorted((tree / "RUBBISH").iterdir()):
        if path.suffix in (".GRP", ".BIN") and path.name != "ROTENTRY.BIN":
            key = path.relative_to(tree).as_posix()
            files[key] = rebuild_archive(key, path.read_bytes())
    print(f"Identity: {len(files)} archives, {bundles} DATALINKER bundles")
    if (len(files), bundles) != (34, 208):
        raise ValueError("incomplete archive coverage for SLPS-02637")
    exe = "SLPS_026.37"
    data = (tree / exe).read_bytes()
    files[exe] = data[:0x800] + recompress(exe, data[0x800:0x345E4]) + data[0x345E4:]
    print(f"Identity: {copies} LZ streams ({len(streams)} distinct)")
    if copies != (2703 if all_lz else 8):
        raise ValueError("incomplete LZ coverage for SLPS-02637")
    return files
