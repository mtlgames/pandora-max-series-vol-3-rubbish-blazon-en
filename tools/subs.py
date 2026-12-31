"""FMV subtitle overlays for RBOP.STR, DKG.STR and RISUTORA.STR (D9).

Cue bitmaps (2bpp: 0 clear, 1 shadow, 2 outline, 3 letter) are LZ-compressed into the three unused
4-byte placeholder overlays in OVERLAY.GRP (MSTATUS.BIN, MAGIC.BIN, OPTION.BIN); tools/subs.asm is
assembled into vacated item-text space inside SLPS_026.37 and hooks play_str + the MDEC pipeline."""
from pathlib import Path
from struct import pack, unpack_from
import tempfile

from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

import build
import pandora_lz
from text_sources import ROOT, require

FONT = ROOT / "fonts/LiberationSansNarrow-Bold.ttf"
WIDTH, HEIGHT, LINE = 320, 240, 17
# Unused 4-byte placeholder overlays in OVERLAY.GRP -> cue TSV
MOVIES = {
    "MSTATUS.BIN": ("rbop", ROOT / "tbl/rbop_subs.tsv"),
    "MAGIC.BIN": ("dkg", ROOT / "tbl/dkg_subs.tsv"),
    "OPTION.BIN": ("risutora", ROOT / "tbl/risutora_subs.tsv"),
}
# Call sites in the decompressed EXE -> (entry label in subs.asm, expected original jal target)
HOOKS = {
    0x80013428: ("start", 0x80018F38),   # DKG.str & RISUTORA.str
    0x80013CD8: ("start", 0x80018F38),   # rbop.str
    0x8001947C: ("frame", 0x8006942C),   # DecDCTvlc
    0x800191F4: ("decode", 0x80068ED0),  # DecDCTin
    0x800193BC: ("blend", 0x8004D104),   # LoadImage
}
# Vacated zero space in the patched EXE's relocated item-text pool (0x15A95..0x15DD4 -> 820 bytes at 0x15AA0)
CODE_OFF = 0x15AA0
CODE_MAX = 0x330


def cue_picture(text):
    """2-bit levels: 0 clear, 1 soft shadow, 2 outline, 3 letter. `|` breaks the line."""
    lines = text.split("|")
    size = (WIDTH, LINE * len(lines) + 6)
    font = ImageFont.truetype(str(FONT), 16, layout_engine=ImageFont.Layout.BASIC)
    ink = Image.new("L", size)
    draw = ImageDraw.Draw(ink)
    for i, line in enumerate(lines):
        require(draw.textlength(line, font=font) <= WIDTH - 8, f"cue too wide: {line!r}")
        draw.text((WIDTH // 2, 2 + LINE * i), line, font=font, fill=255, anchor="ma")
    letter = ink.point(lambda v: 255 if v >= 128 else 0)
    outline = letter.filter(ImageFilter.MaxFilter(5))  # 2 px on every side
    shadow = ImageChops.offset(outline, 2, 2)
    out = Image.new("L", size)
    out.paste(1, mask=shadow)
    out.paste(2, mask=outline)
    out.paste(3, mask=letter)
    return out


def top_for(movie, y, height, source):
    """Keep English subtitles clear of the burnt-in Japanese text (Vol. 1 fmv.md design)."""
    if movie == "rbop":
        return 200 if source == "logo" else 170
    if movie == "dkg":
        if y >= 150:
            return 6
        if y == 56:
            return HEIGHT - 6 - height
        if y < 56:
            return 122
        return HEIGHT - 6 - height
    # risutora
    if y == 198:
        return HEIGHT - 6 - height
    if y >= 150:
        return 6
    if y < 70:
        return y
    return HEIGHT - 6 - height


def cue_file(movie, tsv_path):
    """Uncompressed cue table + 2bpp bitmaps for one movie."""
    rows = [r.split("\t") for r in tsv_path.read_text(encoding="utf-8").splitlines()[1:] if r.strip()]
    table, bitmaps = bytearray(pack("<I", len(rows))), bytearray()
    start = 4 + 12 * len(rows)
    prev_last = -1
    for first, last, y, _, en, src in rows:
        a, z, yv = int(first), int(last), int(y)
        require(0 <= a <= z and a > prev_last, f"{movie}: bad frame range {a}..{z}")
        prev_last = z
        picture = cue_picture(en)
        top = top_for(movie, yv, picture.height, src)
        require(0 <= top and top + picture.height <= HEIGHT, f"{movie}: cue off-screen {top}+{picture.height}")
        px = picture.tobytes()
        table += pack("<HHHHI", a, z, top, picture.height, start + len(bitmaps))
        bitmaps += bytes(px[i] | px[i+1] << 2 | px[i+2] << 4 | px[i+3] << 6 for i in range(0, len(px), 4))
    return bytes(table + bitmaps)


def overlay_files(pack_fn=pandora_lz.compress):
    """{OVERLAY.GRP member name: LZ-compressed cue bytes}."""
    return {member: pack_fn(cue_file(movie, path)) for member, (movie, path) in MOVIES.items()}


def assemble(address=0x80010000 + CODE_OFF):
    """Assemble tools/subs.asm at `address` and return (bytes, {label: ram_addr})."""
    (ROOT / "work").mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(dir=ROOT / "work") as tmp:
        sym = Path(tmp) / "subs.sym"
        build.run(ROOT / "tools/armips/armips.exe", ROOT / "tools/subs.asm", "-erroronwarning",
                  "-equ", "CODE", f"0x{address:x}", "-sym", sym, cwd=tmp)
        labels = {name.split(",")[0].lower(): int(at, 16) for at, name in
                  (line.split()[:2] for line in sym.read_text().splitlines() if line.startswith("8"))}
        blob = (Path(tmp) / "subs.bin").read_bytes()
        require(len(blob) <= CODE_MAX, f"subs.bin too large: {len(blob)} > {CODE_MAX}")
        return blob, labels


def patch_exe(body):
    """Write subs.bin into vacated zero space and point the 5 EXE call sites at it."""
    out = bytearray(body)
    blob, labels = assemble()
    require(bytes(out[CODE_OFF:CODE_OFF+len(blob)]) == bytes(len(blob)),
            f"subs target {CODE_OFF:#x}..{CODE_OFF+len(blob):#x} is not zero")
    out[CODE_OFF:CODE_OFF+len(blob)] = blob
    for site, (label, target) in HOOKS.items():
        at = site - 0x80010000
        require(unpack_from("<I", out, at)[0] == (0x0C000000 | ((target & 0x3FFFFFF) >> 2)),
                f"unexpected call at {site:#x}")
        out[at:at+4] = pack("<I", 0x0C000000 | ((labels[label] & 0x3FFFFFF) >> 2))
    return bytes(out)
