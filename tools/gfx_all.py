"""Every distinct picture on the disc, for the graphics-text sweep.

    python -X utf8 tools/gfx_all.py             work/gfx/all.tsv: picture, size, bits, pixel hash, first place, copies;
                                                PNGs in work/gfx/all/
"""
import hashlib
import sys
from concurrent.futures import ProcessPoolExecutor

import archives
import gfx

OUT = gfx.ROOT / "work/gfx"


def files(top, data, path=""):
    for name, body in gfx.members(data):
        if body[:len(archives.MAGIC)] == archives.MAGIC:
            yield from files(top, body, f"{path}{name}/")
        else:
            yield f"{top}/{path}{name}", body


def pictures(name, data):
    kind = gfx.part_of(name)
    if kind in ("SFL", "Z32"):
        data = gfx.decompress(data)
    if kind == "DIV":
        yield name, data
    elif kind in ("TIM", "FUS", "SFL", "Z32") and data[:4] == b"\x10\0\0\0":
        found = gfx.tims(data)
        yield from ((name if kind == "TIM" and len(found) == 1 else f"{name}#{i}", d) for i, d in enumerate(found))


def scan(top):
    out, bad = {}, []
    for name, data in files(top, (gfx.TREE / top).read_bytes()):
        try:
            for spot, one in pictures(name, data):
                p = gfx.Picture(one)
                im = p.image()
                key = hashlib.sha1(repr(im.size).encode()+im.tobytes()).hexdigest()[:16]
                if key in out:
                    out[key][3].append(spot)
                    continue
                path = OUT / f"all/{key}.png"
                if not path.exists():
                    im.save(path)
                out[key] = [f"{p.w}x{p.h}", p.bpp, key, [spot]]
        except Exception as e:  # a file of another format with a picture's extension: listed, not hidden
            bad.append(f"{name}\t{e!r}")
    return out, bad


def main():
    (OUT / "all").mkdir(parents=True, exist_ok=True)
    tops = sorted(p.name for p in gfx.TREE.iterdir() if p.suffix in (".GRP", ".BIN") and p.name != "ROTENTRY.BIN")
    merged, bad = {}, []
    with ProcessPoolExecutor(6) as pool:
        for found, failed in pool.map(scan, tops):
            bad += failed
            for key, row in found.items():
                merged.setdefault(key, [*row[:3], []])[3].extend(row[3])
    lines = ["size\tbits\tkey\tplaces"] + [f"{s}\t{b}\t{k}\t{' '.join(p)}" for s, b, k, p in merged.values()]
    (OUT / "all.tsv").write_text("\n".join(lines)+"\n", encoding="utf-8", newline="\n")
    (OUT / "all_bad.txt").write_text("\n".join(bad)+"\n", encoding="utf-8", newline="\n")
    print(len(merged), "distinct pictures,", len(bad), "unreadable")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
