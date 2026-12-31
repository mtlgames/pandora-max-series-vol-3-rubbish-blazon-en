"""patches.py: every changed disc file, for tools/build.py: text (insert.py), fonts (latin.py) and pictures (gfx/).

A picture is found by its original bytes, so the preload copies in the .PCK bundles change with it."""
import hashlib
from multiprocessing import Pool
from pathlib import Path

import archives
import gfx
import insert
import latin
import pandora_lz
import subs
from text_sources import EXE, ROOT, require, u32

TREE = ROOT/"work/disc/tree"
CACHE = ROOT/"work/cache/lz"
PACKED, TIMS = {"SFL", "Z32"}, {"TIM", "FUS"}


def cached(kind, function, data):
    """LZ results by content; the streams are the slow part of a build."""
    path = CACHE/f"{kind}_{hashlib.sha1(data).hexdigest()}"
    if not path.exists():
        CACHE.mkdir(parents=True, exist_ok=True)
        path.write_bytes(function(data))
    return path.read_bytes()


def unpack(data):
    return cached("d", lambda d: pandora_lz.decompress(d)[0], data)


def pack(data):
    return cached("c", pandora_lz.compress, data)


def english(job):
    image, png = job
    old = gfx.source(image)
    return image, old, gfx.Picture(old).encode(gfx.Image.open(png))


def pictures():
    """{original picture bytes: (English bytes, name)}. tbl/gfx_copies.tsv: same pixels in another file format."""
    pngs = {row["image"]: gfx.OUT/path.stem/gfx.png(row["image"]) for path in sorted((ROOT/"gfx").glob("*.tsv"))
            for row in gfx.rows(path.stem) if not row["note"].startswith("keep")}
    for line in (ROOT/"tbl/gfx_copies.tsv").read_text(encoding="utf-8").splitlines()[1:]:
        image, of = line.split("\t")
        pngs[image] = pngs[of]
    new = {}
    with Pool(gfx.WORKERS) as pool:
        for image, old, data in pool.imap(english, pngs.items(), 4):
            require(old not in new or new[old][0] == data, f"{image} and {new.get(old, '')[1:]} differ in English")
            new[old] = data, image
    return new


def redraw(data, new, used):
    """The file with every known picture in it replaced, or None."""
    if data in new:
        used.add(data)
        return new[data][0]
    out, pos = bytearray(data), 0
    while pos+8 <= len(data) and u32(data, pos) == 0x10:
        try:
            end = pos+gfx.Picture(data[pos:]).end
        except (ValueError, KeyError, IndexError):
            break
        if (old := data[pos:end]) in new:
            used.add(old)
            require(len(new[old][0]) == end-pos, new[old][1])
            out[pos:end] = new[old][0]
        pos = end+-end % 4
    return bytes(out) if out != data else None


def redraw_parts(data, parts, put, new, used):
    """The same for the frames of an .ANI or the blocks of a battle .BIN."""
    found = {i: new[p][0] for i, p in enumerate(parts) if p in new}
    used.update(p for p in parts if p in new)
    return put(data, found) if found else None


def executable(rows):
    exe = (TREE/EXE).read_bytes()
    raw, used = pandora_lz.decompress(exe[2048:])
    body, left = insert.convert(EXE, raw[8:], rows)
    require(not left, left)
    raw = raw[:8]+subs.patch_exe(latin.patch(body))
    packed = cached("b", lambda d: pandora_lz.compress(d, pandora_lz.cheapest(d)), raw)
    require(pandora_lz.decompress(packed)[0] == raw, "EXE does not unpack to itself")
    print(f"EXE: {len(packed)} of {used} packed bytes")
    require(len(packed) <= used, f"compressed EXE exceeds its stub's room by {len(packed)-used}")
    return exe[:2048]+packed.ljust(used, b"\0")+exe[2048+used:]


def files():
    rows = insert.script_rows()
    locations = {}
    for line in (ROOT/"docs/re/text-copies.tsv").read_text(encoding="utf-8").splitlines()[1:]:
        key, path, indices = line.split("\t")
        if key != EXE:
            locations[path.split("/")[0], tuple(map(int, indices.split("/")))] = key
    changes = {EXE: executable(rows[EXE])}
    new, used, texts, fonts = pictures(), set(), {}, 0
    sub_files = subs.overlay_files(pack)
    # only the .ANI files that have a redrawn frame are unpacked
    animations = {gfx.source(name.partition("#")[0]) for _, name in new.values() if ".ANI#" in name.upper()}

    def member(name, m, data, pos):
        nonlocal fonts
        if name == "OVERLAY.GRP" and m.name.upper() in sub_files:
            locations.pop((name, pos), None)
            return sub_files.pop(m.name.upper())
        if key := locations.pop((name, pos), None):
            if key not in texts:
                raw = unpack(data) if key.endswith(".LZ") else data
                value, left = insert.convert(key, raw, rows[key])
                require(not left, (key, left))
                texts[key] = pack(value) if key.endswith(".LZ") else value
            return texts[key]
        kind = gfx.part_of(m.name)
        if data.startswith(archives.MAGIC):
            return rebuild(name, data, pos)
        if kind == "BIN" and Path(m.name).stem in latin.FONTS:
            fonts += 1
            return latin.extend(data)
        if kind in PACKED:
            value = redraw(unpack(data), new, used)
            return value and pack(value)
        if kind == "ANI" and data in animations:
            return redraw_parts(data, gfx.ani_tims(data), gfx.ani_put, new, used)
        if name == "BDAT.GRP" and m.name == "BW.BIN":
            return redraw_parts(data, gfx.blocks(data), gfx.blocks_put, new, used)
        if kind in TIMS or kind == "DIV":
            return redraw(data, new, used)
        return None

    def rebuild(name, data, parent=()):
        a = archives.Archive(data)
        found = {i: member(name, m, a.read(i), parent+(i,)) for i, m in enumerate(a.members)}
        found = {i: v for i, v in found.items() if v is not None and v != a.read(i)}
        return a.repack(found) if found else data

    for path in sorted((TREE/"RUBBISH").iterdir()):
        if path.suffix in (".GRP", ".BIN") and path.name != "ROTENTRY.BIN":
            old = path.read_bytes()
            if (value := rebuild(path.name, old)) != old:
                changes["RUBBISH/"+path.name] = value
    require(not locations and not sub_files and fonts == 21, (locations, sub_files, fonts))
    require(used == new.keys(), [new[k][1] for k in new.keys()-used])
    print(f"{len(texts)+1} text files, {len(new)} pictures, {fonts} fonts in {len(changes)} disc files")
    return changes
