"""Text drawn as graphics: decode the originals, draw simple labels, turn English PNGs back into the game's format.

    python -X utf8 tools/gfx.py export GROUP ..   gfx/GROUP.tsv rows -> work/gfx/jp/IMAGE.png (originals)
    python -X utf8 tools/gfx.py draw GROUP ..     draw the rows that have a font, into gfx/out/GROUP/IMAGE.png
    python -X utf8 tools/gfx.py check [GROUP ..]  every row has an English PNG that encodes in the original's palette,
                                                  differs from the original, and leaves the pixels outside its rects alone
    python -X utf8 tools/gfx.py sheet GROUP       work/gfx/GROUP_sheet.png, original beside English, for a look

gfx/GROUP.tsv columns: image, jp, en, rects, font, size, fill, line, align, note
  image  ARCHIVE/MEMBER, #n for the n-th TIM of a .FUS or .SFL, frame of an .ANI or block of a battle .BIN:
         LBST.BIN/TITLESET.SFL#4, SYSD.GRP/SHOP.PCK/WINDOW05.DIV;
         NAME@i when an archive holds the name more than once (i = its directory position)
  en     what the picture says in English, | between lines
  rects  x,y,w,h of the area(s) to clear and draw in, ; between them; "all" for the whole picture. With several rects
         the lines of `en` go one to each; an empty line only clears its rect. x,y,w,h,1 also draws a thin frame round it
  font   a file under fonts/ without .ttf; empty when tools/gfx_GROUP.py or a hand-made PNG supplies the picture
  size   largest pixel size, one for all lines or one a line with ; between them (the last one goes on); the text is
         condensed, then shrunk, until it fits its rect
  fill   RRGGBB of the letters; line: RRGGBB of a 1 px outline (RRGGBB:2 for 2 px), empty for none
  align  left, center, right
A row with `keep` in note stays Japanese or was already English; say why there.
"""
from multiprocessing import Pool
from pathlib import Path
from struct import pack, unpack_from
import sys

from PIL import Image, ImageChops, ImageDraw, ImageFont

import archives
import pandora_lz
from text_sources import u32

ROOT = Path(__file__).resolve().parents[1]
TREE = ROOT / "work/disc/tree/RUBBISH"
JP, OUT = ROOT / "work/gfx/jp", ROOT / "gfx/out"
COLUMNS = "image jp en rects font size fill line align note".split()
ARCHIVES = {}
WORKERS = 6  # other projects use this machine too


def decompress(data):
    return pandora_lz.decompress(data)[0]


def compress(data):
    return pandora_lz.compress(data)


def members(data):
    """(name, bytes) of an archive or .PCK; a repeated name gets @position."""
    a = archives.Archive(data)
    names = [m.name for m in a.members]
    for i, name in enumerate(names):
        yield (name if names.count(name) == 1 else f"{name}@{i}"), a.read(i)


def rgba(v):
    """PS1 15-bit colour; 0000 is transparent, 8000 opaque black."""
    r, g, b = (v & 31, v >> 5 & 31, v >> 10 & 31)
    return (r << 3 | r >> 2, g << 3 | g >> 2, b << 3 | b >> 2, 255 if v else 0)


def halves(data, pos, n):
    return list(unpack_from(f"<{n}H", data, pos))


class Picture:
    """One image: size, 4/8/16 bits a pixel, palette, and the byte spans its pixels came from."""

    def __init__(self, data):
        self.data = data
        self.div = u32(data, 0) != 0x10
        self.read_div() if self.div else self.read_tim()

    def read_tim(self):
        d = self.data
        flags, pos = u32(d, 4), 8
        self.bpp = {0: 4, 1: 8, 2: 16}[flags & 7]
        self.palette = []
        if flags & 8:
            size, _, _, w, h = unpack_from("<IHHHH", d, pos)
            self.palette = halves(d, pos+12, min(w*h, 1 << self.bpp))
            pos += size
        size, _, _, w, h = unpack_from("<IHHHH", d, pos)
        self.w, self.h = w*16//self.bpp, h
        self.parts = [(0, 0, self.w, h, pos+12, w*2*h, False)]
        self.end = pos+size
        self.pixels = self.unpack(d[pos+12:pos+12+w*2*h])

    def read_div(self):
        d = self.data
        self.w, self.h, count = unpack_from("<HHH", d)
        kind = d[7]
        if d[15] == 1:
            raise ValueError("MDEC .DIV")
        self.bpp = (4, 8, 16)[kind]
        self.palette = halves(d, u32(d, 8), 1 << self.bpp) if self.bpp < 16 else []
        packed = d[15] == 2
        self.parts, self.pixels = [], [0]*(self.w*self.h)
        for i in range(count):
            w, h, x, y, at = unpack_from("<HHHHI", d, 16+16*i)
            raw = decompress(d[at:]) if packed else d[at:at+w*h*self.bpp//8]
            self.parts.append((x, y, w, h, at, len(raw), packed))
            px = self.unpack(raw)
            for row in range(h):
                self.pixels[(y+row)*self.w+x:(y+row)*self.w+x+w] = px[row*w:(row+1)*w]
        self.end = len(d)

    def unpack(self, raw):
        if self.bpp == 4:
            return [n for b in raw for n in (b & 15, b >> 4)]
        return list(raw) if self.bpp == 8 else halves(raw, 0, len(raw)//2)

    def pack(self, px):
        if self.bpp == 4:
            return bytes(a | b << 4 for a, b in zip(px[::2], px[1::2]))
        return bytes(px) if self.bpp == 8 else b"".join(p.to_bytes(2, "little") for p in px)

    def image(self):
        im = Image.new("RGBA", (self.w, self.h))
        im.putdata([rgba(p if self.bpp == 16 else self.palette[p]) for p in self.pixels])
        return im

    def encode(self, im):
        """The file with the picture's pixels replaced. An unchanged pixel keeps its original palette index."""
        im = im.convert("RGBA")
        if im.size != (self.w, self.h):
            raise ValueError(f"size {im.size}, original {(self.w, self.h)}")
        old = list(self.image().getdata())
        near = {}

        def index(c):
            if c[3] < 128:
                if self.bpp == 16:
                    return 0
                if 0 not in self.palette:
                    raise ValueError("transparent pixel, but the palette has no transparent colour")
                return self.palette.index(0)
            if self.bpp == 16:
                return (c[0] >> 3 | c[1] >> 3 << 5 | c[2] >> 3 << 10) or 0x8000
            return min((sum((a-b)**2 for a, b in zip(rgba(v), c[:3])), i) for i, v in enumerate(self.palette) if v)[1]

        new = []
        for was, c, p in zip(old, im.getdata(), self.pixels):
            if c != was and (c[3] >= 128 or was[3]):
                if c not in near:
                    near[c] = index(c)
                p = near[c]
            new.append(p)
        out = bytearray(self.data)
        if len(self.parts) == 1:
            x, y, w, h, at, size, packed = self.parts[0]
            raw = self.pack(new)
            if not packed:
                out[at:at+size] = raw
                return bytes(out)
            # palette follows the stream, so it moves with the new length
            stream = compress(raw)
            clut = u32(self.data, 8)
            stream = stream.ljust(max(len(stream), clut-at), b"\0")
            out[at:clut] = stream
            out[8:12] = (at+len(stream)).to_bytes(4, "little")
            return bytes(out)
        raws = [self.pack([p for r in range(y, y+h) for p in new[r*self.w+x:r*self.w+x+w]])
                for x, y, w, h, *_ in self.parts]
        if not self.parts[0][6]:
            for (*_, at, size, _), raw in zip(self.parts, raws):
                out[at:at+size] = raw
            return bytes(out)
        # packed parts lie one after another, then the palette: the header's offsets move with the new lengths
        clut = u32(self.data, 8)
        starts = [p[4] for p in self.parts]
        del out[starts[0]:]
        for i, (raw, at, end) in enumerate(zip(raws, starts, [*starts[1:], clut])):
            stream = self.data[at:end] if decompress(self.data[at:]) == raw else compress(raw)
            out[24+16*i:28+16*i] = len(out).to_bytes(4, "little")
            out += stream + bytes(-len(stream) % 4)
        out[8:12] = len(out).to_bytes(4, "little")
        return bytes(out + self.data[clut:])


def archive(name):
    if name not in ARCHIVES:
        ARCHIVES[name] = dict(members((TREE / name).read_bytes()))
    return ARCHIVES[name]


def tims(data):
    """TIMs packed one after another (.FUS, and .SFL once decompressed)."""
    out, pos = [], 0
    while pos+8 <= len(data) and u32(data, pos) == 0x10:
        end = pos + Picture(data[pos:]).end
        out.append(data[pos:end])
        pos = end + -end % 4
    return out


def tim(bpp, w, h, palette, pixels):
    """A TIM around raw palette and pixel bytes."""
    clut = pack("<IHHHH", 12+len(palette), 0, 0, len(palette)//2, 1)+palette if palette else b""
    return (pack("<II", 0x10, {4: 0, 8: 1, 16: 2}[bpp] | (8 if palette else 0)) + clut
            + pack("<IHHHH", 12+len(pixels), 0, 0, w*bpp//16, h) + pixels)


def ani_frames(data):
    """(offset, stored length, palette bytes, bpp, w, h, raw) of every frame of an .ANI: header of 16 bytes (w, h,
    frames, 1, 0, depth, 0, raw size with 2 on top for LZ), 16 bytes a frame (w, h, x, y, offset, time), then the
    frames, palette first."""
    count, depth, packed = data[4], data[7], data[15] == 2
    bpp = (4, 8, 16)[depth]
    starts = [unpack_from("<HHHHI", data, 16+16*i) for i in range(count)]
    for w, h, _, _, at in starts:
        clut = (32, 512, 0)[depth]
        size = clut+w*h*bpp//8
        raw, used = pandora_lz.decompress(data[at:]) if packed else (data[at:at+size], size)
        yield at, used, clut, bpp, w, h, raw


def ani_tims(data):
    return [tim(bpp, w, h, raw[:clut], raw[clut:]) for _, _, clut, bpp, w, h, raw in ani_frames(data)]


def ani_put(data, new):
    """The .ANI with frames {index: TIM} replaced; later offsets move with a packed frame's length."""
    frames = list(ani_frames(data))
    out, moved = bytearray(data[:min(f[0] for f in frames)]), {}
    for i in sorted(range(len(frames)), key=lambda i: frames[i][0]):
        at, used, clut, *_, raw = frames[i]
        if at not in moved:
            stored = data[at:at+used]
            if i in new:
                body = new[i][20:20+clut]+new[i][-(len(raw)-clut):]
                stored = compress(body) if data[15] == 2 else body
            moved[at] = len(out)
            out += stored+bytes(-len(stored) % 4)
        out[24+16*i:28+16*i] = moved[at].to_bytes(4, "little")
    return bytes(out)


def blocks(data):
    """The LZ streams of a battle .BIN, listed by the offsets at its start."""
    offsets = unpack_from(f"<{u32(data)//4}I", data)
    return [decompress(data[at:]) for at in offsets]


def blocks_put(data, new):
    offsets = [*unpack_from(f"<{u32(data)//4}I", data), len(data)]
    out = bytearray(data[:offsets[0]])
    for i, (at, end) in enumerate(zip(offsets, offsets[1:])):
        out[4*i:4*i+4] = len(out).to_bytes(4, "little")
        stream = compress(new[i]) if i in new else data[at:end]
        out += stream+bytes(-len(stream) % 4)
    return bytes(out)


def source(name):
    """Bytes of the picture a row names."""
    name, _, n = name.partition("#")
    top, *path = name.split("/")
    data = archive(top)[path[0]]
    for part in path[1:]:
        data = dict(members(data))[part]
    kind = part_of(name)
    if kind in ("SFL", "Z32"):
        data = decompress(data)
    return {"ANI": ani_tims, "BIN": blocks}.get(kind, tims)(data)[int(n)] if n else data


def part_of(name):
    return name.partition("@")[0].rsplit(".", 1)[-1].upper()


def png(name):
    return name.replace("/", "__").replace("#", "__") + ".png"


def rows(group):
    lines = (ROOT / f"gfx/{group}.tsv").read_text(encoding="utf-8").splitlines()
    if lines[0].split("\t") != COLUMNS:
        sys.exit(f"gfx/{group}.tsv: header must be {' '.join(COLUMNS)}")
    for line in lines[1:]:
        cells = line.split("\t")
        cells += [""]*(len(COLUMNS)-len(cells))
        yield dict(zip(COLUMNS, cells))


def rects(row, size):
    if row["rects"] in ("all", ""):
        return [(0, 0, *size)]
    return [tuple(map(int, r.split(",")[:4])) for r in row["rects"].split(";")]


def framed(row):
    """Per rect: does it get a frame (a fifth number)."""
    return [r.count(",") == 4 for r in row["rects"].split(";")]


def original(name):
    path = JP / png(name)
    if not path.exists():
        path.parent.mkdir(parents=True, exist_ok=True)
        Picture(source(name)).image().save(path)
    return Image.open(path).convert("RGBA")


def lettering(text, font, size, box, fill, line, stroke):
    """The text as an RGBA picture no larger than box: condensed to 70% first, then smaller."""
    w, h = box
    while size > 6:
        f = ImageFont.truetype(str(ROOT / f"fonts/{font}.ttf"), size)
        l, t, r, b = f.getbbox(text, stroke_width=stroke)
        im = Image.new("RGBA", (max(1, r-l), max(1, b-t)))
        ImageDraw.Draw(im).text((-l, -t), text, font=f, fill=fill, stroke_width=stroke, stroke_fill=line or None)
        if im.height <= h and im.width*0.7 <= w:
            return im if im.width <= w else im.resize((w, im.height), Image.LANCZOS)
        size -= 1
    raise ValueError(f"{text!r} does not fit {w}x{h}")


def draw(row):
    im = original(row["image"])
    areas, lines = rects(row, im.size), row["en"].split("|")
    if len(areas) == 1 and len(lines) > 1:  # one area, several lines: equal bands
        x, y, w, h = areas[0]
        bands = [(x, y+h*i//len(lines), w, h//len(lines)) for i in range(len(lines))]
    else:
        bands = areas
    if len(bands) != len(lines):
        raise ValueError(f"{len(lines)} lines for {len(bands)} rects")
    stroke_color, _, stroke = row["line"].partition(":")
    stroke = int(stroke or 1) if stroke_color else 0
    for x, y, w, h in areas:
        crop = im.crop((x, y, x+w, y+h))
        edge = [crop.getpixel(p) for p in ((0, 0), (w-1, 0), (0, h-1), (w-1, h-1))]
        im.paste(max(edge, key=edge.count), (x, y, x+w, y+h))
    for (x, y, w, h), frame in zip(areas, framed(row)):
        if frame:
            ImageDraw.Draw(im).rectangle((x, y, x+w-1, y+h-1), outline="#"+row["fill"])
    sizes = row["size"].split(";")
    for n, ((x, y, w, h), text) in enumerate(zip(bands, lines)):
        if not text:
            continue
        art = lettering(text, row["font"], int(sizes[min(n, len(sizes)-1)] or h), (w, h), "#"+row["fill"],
                        "#"+stroke_color if stroke else None, stroke)
        dx = {"left": 0, "right": w-art.width}.get(row["align"], (w-art.width)//2)
        im.alpha_composite(art, (x+dx, y+(h-art.height)//2))
    if min(im.getchannel("A").getextrema()) < 255:  # one transparent colour on this hardware: no soft edges on it
        im.putalpha(im.getchannel("A").point(lambda a: 255 if a >= 110 else 0))
    return im


def check_row(job):
    group, row = job
    name = row["image"]
    if row["note"].startswith("keep"):
        return [f"{name}: keep needs a reason"] if len(row["note"]) < 8 else []
    path = OUT / group / png(name)
    if not path.exists():
        return [f"{name}: no English picture"]
    jp, en = original(name), Image.open(path).convert("RGBA")
    try:
        data = Picture(source(name)).encode(en)
        shown = Picture(data).image()
    except ValueError as e:
        return [f"{name}: {e}"]
    bad = []
    outside = ImageChops.difference(jp.convert("RGB"), shown.convert("RGB"))
    if not outside.getbbox():
        bad.append(f"{name}: same as the original")
    for x, y, w, h in rects(row, jp.size):
        outside.paste(0, (x, y, x+w, y+h))
    if outside.getbbox():
        bad.append(f"{name}: pixels changed outside the rects, in {outside.getbbox()}")
    return bad


def check(group):
    with Pool(WORKERS) as pool:
        return sum(pool.imap(check_row, [(group, row) for row in rows(group)], 4), [])


def sheet(group):
    """Original left, English as the game's palette shows it right, on grey so transparency is visible."""
    tiles = []
    for row in rows(group):
        path = OUT / group / png(row["image"])
        jp = original(row["image"])
        en = Picture(Picture(source(row["image"])).encode(Image.open(path))).image() if path.exists() else None
        tiles.append((row["image"], jp, en))
    wide = max(jp.width for _, jp, _ in tiles)
    out = Image.new("RGB", (2*wide+12, sum(jp.height+18 for _, jp, _ in tiles)), "#606070")
    y, pen = 0, ImageDraw.Draw(out)
    for name, jp, en in tiles:
        pen.text((2, y+2), name, fill="white")
        out.paste(jp, (0, y+15), jp)
        if en:
            out.paste(en, (wide+12, y+15), en)
        y += jp.height+18
    path = ROOT / f"work/gfx/{group}_sheet.png"
    out.save(path)
    print(path, out.size)


def main(argv):
    if not argv or argv[0] not in ("export", "draw", "check", "sheet"):
        sys.exit(__doc__)
    groups = argv[1:] or sorted(p.stem for p in (ROOT / "gfx").glob("*.tsv"))
    if not groups:
        sys.exit("no gfx/*.tsv")
    failed = 0
    for group in groups:
        if argv[0] == "export":
            print(group, sum(original(row["image"]).width > 0 for row in rows(group)), "originals in", JP)
        elif argv[0] == "draw":
            (OUT / group).mkdir(parents=True, exist_ok=True)
            for row in rows(group):
                if row["font"] and not row["note"].startswith("keep"):
                    draw(row).save(OUT / group / png(row["image"]))
        elif argv[0] == "sheet":
            sheet(group)
        else:
            bad = check(group)
            failed += len(bad)
            print(f"{group}: " + ("OK" if not bad else f"{len(bad)} problems"))
            print("".join(f"  {b}\n" for b in bad), end="")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main(sys.argv[1:]))
