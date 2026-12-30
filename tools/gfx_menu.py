"""English pictures for the menu group (title logo and planks, menu plaques, options, loading, shop windows).

    python -X utf8 tools/gfx_menu.py        rebuild every picture into gfx/out/menu/
"""
import random

import cv2
import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

from gfx import OUT, ROOT, original, png

SANS, NARROW, HEAVY = "LiberationSans-Bold", "LiberationSansNarrow-Bold", "Anton-Regular"
TITLE = "LBST.BIN/TITLESET.SFL#1"
STRIP = "LBSM.BIN/STA.SFL#1"


def font(name, size):
    return ImageFont.truetype(str(ROOT / f"fonts/{name}.ttf"), size)


def save(name, im):
    (OUT / "menu").mkdir(parents=True, exist_ok=True)
    im.save(OUT / "menu" / png(name))


def mask(text, face, size, width=None, mono=False, level=False):
    """The letters as a tight L mask, condensed to `width` if wider. level: the mask starts at the height of
    a capital whatever the letters are, so that labels in a column share one baseline."""
    f = font(face, size)
    l, t, r, b = f.getbbox(text)
    top = min(t, f.getbbox("H")[1]) if level else t
    m = Image.new("L", (r - l + 4, b - top + 4))
    d = ImageDraw.Draw(m)
    if mono:
        d.fontmode = "1"
    d.text((2 - l, 2 - top), text, font=f, fill=255)
    box = m.getbbox()
    m = m.crop((box[0], 2 if level else box[1], box[2], box[3]))
    if width and m.width > width:
        m = m.resize((width, m.height), Image.LANCZOS)
        if mono:
            m = m.point(lambda v: 255 if v >= 110 else 0)
    return m


def stamp(im, m, xy, colour):
    im.paste(colour, (xy[0], xy[1]), m)


def rgb(h):
    return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16), 255)


def lum(a):
    return a[..., :3].astype(int) @ np.array([299, 587, 114]) // 1000


def grow(m, n=3):
    return cv2.dilate(m.astype(np.uint8), np.ones((n, n), np.uint8)) > 0


# ---- title logo -------------------------------------------------------------

S = 8  # supersampling for the logo letters


def logo_layer(size, box, look, weight):
    """`RUBBISH BLAZON` as slanted chrome capitals filling box (x0, y0, x1, y1), outline included.

    look: (edge, rim, top, middle, low, shine, shade); weight: outline width in picture pixels."""
    edge, rim, top, middle, low, shine, shade = look
    x0, y0, x1, y1 = box
    w, h = (x1 - x0) * S, (y1 - y0) * S
    pad = round(weight * S)
    f = font(HEAVY, 200)
    track, gap = 8, 52
    words = "RUBBISH BLAZON".split()
    total = sum(sum(f.getlength(c) + track for c in word) for word in words) + gap
    flat = Image.new("L", (round(total), 260))
    d = ImageDraw.Draw(flat)
    pen = 0
    for word in words:
        for c in word:
            d.text((pen, 220), c, font=f, fill=255, anchor="ls")
            pen += f.getlength(c) + track
        pen += gap
    flat = flat.crop(flat.getbbox())
    lean = 0.24
    inner_w, inner_h = w - 2 * pad - S, h - 2 * pad - S
    body_w = inner_w - round(lean * inner_h)
    flat = flat.resize((body_w, inner_h), Image.LANCZOS)
    slanted = flat.transform((inner_w, inner_h), Image.AFFINE, (1, lean, -lean * inner_h, 0, 1, 0),
                             Image.BICUBIC)
    face = Image.new("L", (w, h))
    face.paste(slanted, (pad, pad))
    face = face.point(lambda v: 255 if v >= 128 else 0)
    a = np.array(face) > 0

    def spread(m, r):
        k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * r + 1, 2 * r + 1))
        return cv2.dilate(m.astype(np.uint8), k) > 0

    outline = spread(a, pad)
    inner = spread(a, max(1, pad * 2 // 5))
    drop = np.roll(np.roll(outline, S, 0), S, 1)

    out = np.zeros((h, w, 4), float)
    out[drop | outline] = (*edge, 255)
    out[inner] = (*rim, 255)
    ramp = np.zeros((h, 3))
    for y in range(h):
        t = min(1.0, max(0.0, (y - pad) / inner_h))
        if t < 0.45:
            ramp[y] = np.array(top) + (np.array(middle) - top) * (t / 0.45)
        else:
            ramp[y] = np.array(low) + (np.array(middle) - low) * max(0.0, 1 - (t - 0.45) / 0.4)
    colours = np.repeat(ramp[:, None, :], w, 1)
    bevel = S
    lit = a & ~np.roll(np.roll(a, bevel, 0), bevel, 1)
    dark = a & ~np.roll(np.roll(a, -bevel, 0), -bevel, 1)
    colours[dark] = shade
    colours[lit] = shine
    out[a, :3] = colours[a]
    out[a, 3] = 255
    layer = Image.fromarray(out.astype(np.uint8))
    layer = layer.resize((x1 - x0, y1 - y0), Image.BOX)
    full = Image.new("RGBA", size)
    full.paste(layer, (x0, y0))
    return full


CHROME = ((14, 28, 34), (32, 76, 94), (222, 246, 255), (156, 220, 246), (122, 196, 232), (255, 255, 255),
          (86, 128, 156))
TEAL = ((4, 18, 24), (20, 58, 68), (190, 214, 218), (150, 186, 192), (134, 170, 178), (232, 244, 246),
        (74, 112, 120))


def rewood(a, box, band, donor, keep=None):
    """Replace the old lettering in box with wood taken from the clean rows `band` and columns `donor`."""
    x0, y0, x1, y1 = box
    out = a.copy()
    n = band[1] - band[0]
    span = donor[1] - donor[0]
    for y in range(y0, y1):
        t = (y - y0) % (2 * n)
        sy = band[0] + (t if t < n else 2 * n - 1 - t)
        for x in range(x0, x1):
            if keep is None or not keep[y, x]:
                out[y, x, :3] = a[sy, donor[0] + (x - x0) * span // (x1 - x0), :3]
    return out


def cord_mask(a, box):
    """The brown cord and its shadow, where it runs across the old lettering."""
    x0, y0, x1, y1 = box
    c = a[..., :3].astype(int)
    brown = (c[..., 0] - c[..., 2] > 25) & (c[..., 0] - c[..., 1] > 12) & (lum(a) < 100)
    keep = np.zeros(brown.shape, bool)
    keep[y0:y1, x0:x1] = brown[y0:y1, x0:x1]
    return keep


def rim_mask(a, x0, x, y, slope):
    """The oval's lower right rim: right of x0 and under the line through (x, y)."""
    yy, xx = np.mgrid[0:a.shape[0], 0:a.shape[1]]
    return (xx >= x0) & (yy >= y - slope * (xx - x))


def title_logo():
    a = np.array(original(TITLE))
    keep = cord_mask(a, (175, 48, 245, 55)) | rim_mask(a, 227, 230, 73, 0.62)
    a = rewood(a, (27, 49, 237, 77), (78, 86), (62, 196), keep)
    im = Image.fromarray(a)
    im.alpha_composite(logo_layer(im.size, (27, 49, 232, 78), CHROME, 2.4))
    b = np.array(im)
    b[..., 3] = np.array(original(TITLE))[..., 3]
    save(TITLE, Image.fromarray(b))


def logo_sheen():
    """The shine that runs over the title logo: ten frames cut from the logo at (28, 48), then the plain logo."""
    logo = Image.open(OUT / "menu" / png(TITLE)).convert("RGBA").crop((28, 48, 232, 76))
    a = np.array(logo).astype(float)
    letters = lum(a) > 110
    letters &= a[..., 2] > a[..., 0]  # blue chrome, not wood
    yy, xx = np.mgrid[0:28, 0:204]
    for n in range(11):
        out = a.copy()
        if n < 10:
            near = np.clip(1.4 - np.abs(xx + 0.24 * (yy - 14) - (14 + 19.5 * n)) / 11, 0, 1) * 0.85 * letters
            out[..., :3] += (255 - out[..., :3]) * near[..., None]
        save(f"LBST.BIN/NE087.ANI#{n}", Image.fromarray(out.astype(np.uint8)))


def wall_logo():
    name = "LBSM.BIN/WALLP.TIM"
    a = np.array(original(name))
    a = rewood(a, (34, 122, 291, 154), (155, 163), (80, 240), rim_mask(a, 280, 283, 152, 0.55))
    im = Image.fromarray(a)
    im.alpha_composite(logo_layer(im.size, (34, 122, 285, 156), TEAL, 3.0))
    save(name, im)


def banner_logo():
    name = "LBSM.BIN/BANAR.TIM"
    a = np.array(original(name))
    a = rewood(a, (13, 20, 116, 30), (31, 35), (35, 95))
    im = Image.fromarray(a)
    im.alpha_composite(logo_layer(im.size, (13, 19, 116, 31), CHROME, 1.0))
    save(name, im)


def thumb_logo():
    """64x32 logo, and below it the same logo cut in two halves that the game swaps (right half first)."""
    name = "LBSM.BIN/TW.TIM"
    a = np.array(original(name))
    a = rewood(a, (7, 15, 58, 22), (22, 25), (20, 45))
    a = rewood(a, (39, 48, 64, 55), (55, 58), (44, 60))
    a = rewood(a, (0, 48, 26, 55), (55, 58), (4, 20))
    im = Image.fromarray(a)
    top = logo_layer((64, 32), (7, 14, 58, 23), CHROME, 0.6)
    im.alpha_composite(top)
    low = Image.new("RGBA", (64, 32))
    low.paste(top.crop((0, 0, 32, 32)), (32, 0))
    low.paste(top.crop((32, 0, 64, 32)), (0, 0))
    im.alpha_composite(low, (0, 32))
    b = np.array(im)
    b[..., 3] = np.array(original(name))[..., 3]
    save(name, Image.fromarray(b))


# ---- title menu planks ------------------------------------------------------

def title_planks():
    name = "LBST.BIN/TITLESET.SFL#4"
    a = np.array(original(name))
    clean = a.copy()
    rng = random.Random(4)
    for row in range(5):
        y0 = row * 16
        region = np.zeros(a.shape[:2], bool)
        region[y0 + 2:y0 + 14, 14:82] = True
        ink = grow((lum(a) < 122) & region) & region
        for y in range(y0 + 2, y0 + 14):
            pool = [x for x in range(13, 83) if not ink[y, x]]
            for x in np.where(ink[y])[0]:
                near = sorted(pool, key=lambda p: abs(p - x))[:8]
                clean[y, x] = a[y, rng.choice(near)]
    im = Image.fromarray(clean)
    for row, text in enumerate(("New Game", "Continue", "Load Game", "Extras", "Options")):
        m = mask(text, SANS, 12, 68, level=True)
        x, y = (96 - m.width) // 2, row * 16 + 2
        stamp(im, m, (x + 1, y + 1), rgb("efc684"))
        stamp(im, m, (x, y), rgb("391800"))
    save(name, im)


# ---- menu plaques -----------------------------------------------------------

def scrub(a, x0, y0, x1, y1):
    """Ornate plate: replace dark letters and their highlights with clean pixels of the same row."""
    region = np.zeros(a.shape[:2], bool)
    region[y0:y1, x0:x1] = True
    ink = grow(((lum(a) < 112) | (lum(a) > 205)) & region, 5)
    out = a.copy()
    rng = random.Random(7)
    for y in range(y0, y1):
        # the whole row is relaid, so that no half-tone of the old strokes is left between the new letters
        pool = [x for x in range(x0 - 2, x1 + 2) if not ink[y, x]]
        pool = pool or [x0 - 2, x1 + 1]
        middle = np.median(lum(a)[y, pool])
        pool = [x for x in pool if abs(lum(a)[y, x] - middle) <= 22] or pool
        for x in range(x0, x1):
            out[y, x] = a[y, rng.choice(pool)]
    return out


def plaque_text(im, text, row, width, size=13, centre=40):
    m = mask(text, NARROW, size, width, level=True)
    x, y = centre - m.width // 2, row * 16 + 2
    stamp(im, m, (x + 1, y + 1), rgb("f7d684"))
    stamp(im, m, (x, y), rgb("080808"))


def plank_base(a, rows, x0=9, x1=71, donor=STRIP):
    """Blank the lettering of the plain planks with the empty plank at the foot of a strip."""
    blank = np.array(original(donor))[240:256, x0:x1]
    for row in rows:
        part = a[row * 16:row * 16 + 16, x0:x1]
        solid = (part[..., 3] > 0) & (blank[..., 3] > 0)
        solid[15] = False  # the plank's own lower edge: the empty one has a shorter shadow
        part[solid] = blank[solid]
    return a


def strips():
    common = ["Items", "Magic", "Equipment", "Status", "Options", "Skills", "Arts"]
    for name, low in ((STRIP, ["Mystery", "Encyclopedia", "?"]), ("LBSM.BIN/STA3.FUS#1", ["Mystery", "?"])):
        a = np.array(original(name))
        a = scrub(a, 13, 2, 68, 14)
        lower = list(enumerate(low, 9))
        plank_base(a, range(1, 8), donor=name)
        plank_base(a, [r for r, text in lower if text != "?"], donor=name)
        im = Image.fromarray(a)
        plaque_text(im, "Menu", 0, 52)
        for row, text in enumerate(common, 1):
            plaque_text(im, text, row, 62)
        for row, text in lower:
            if text != "?":
                plaque_text(im, text, row, 62)
        save(name, im)


def plaques():
    name = "SYSG.GRP/AP50.DIV"
    im = Image.fromarray(scrub(np.array(original(name)), 13, 2, 68, 14))
    plaque_text(im, "Menu", 0, 52)
    save(name, im)
    for piece, text, width in (("AP51", "Status", 62), ("AP52", "Skills", 62), ("AP53", "Arts", 62),
                               ("AP54", "Magic", 62), ("AP55", "Items", 62), ("AP56", "Equipment", 62),
                               ("AP67", "Contents", 60), ("AP68", "Bestiary", 62), ("AP69", "Girl List", 62),
                               ("AP70", "Options", 62)):
        name = f"SYSG.GRP/{piece}.DIV"
        # the long Japanese of these three runs nearly to the rivets
        x0, x1 = (5, 76) if piece in ("AP68", "AP69", "AP70") else (9, 71)
        im = Image.fromarray(plank_base(np.array(original(name)), [0], x0, x1))
        plaque_text(im, text, 0, width)
        save(name, im)


# ---- options screen ---------------------------------------------------------

def rows_of_labels(name, labels, size, face=NARROW):
    w, h = original(name).size
    im = Image.new("RGBA", (w, h))
    for i, text in enumerate(labels):
        m = mask(text, face, size, w - 2, level=True)
        hard = m.point(lambda v: 255 if v >= 90 else 0)
        x, y = (w - m.width) // 2, i * 16 + 2
        stamp(im, hard, (x + 1, y + 1), rgb("5a5a5a"))
        body = Image.composite(Image.new("RGBA", m.size, rgb("ffffff")), Image.new("RGBA", m.size, rgb("8c8c8c")),
                               m.point(lambda v: min(255, max(0, (v - 90) * 2))))
        im.paste(body, (x, y), hard)
    save(name, im)


def options():
    rows_of_labels("LBSM.BIN/OPTION.SFL#1",
                   ["Sound", "Vibration", "Volume", "Message Speed", "Window", "OK"], 14)
    rows_of_labels("LBSM.BIN/OPTION.SFL#5", ["Normal", "Clear"], 14)
    name = "LBSM.BIN/OPTION.SFL#8"
    im = original(name)
    im.paste((0, 0, 0, 0), (0, 0, 96, 16))
    m = mask("Choice Color", SANS, 13, 94, mono=True)
    stamp(im, m, ((96 - m.width) // 2, (16 - m.height) // 2), rgb("ffffff"))
    save(name, im)


# ---- luck plaques -----------------------------------------------------------

GLYPHS = {
    "G": ".##.|#..#|#...|#...|#.##|#..#|#..#|.###",
    "R": "###.|#..#|#..#|###.|##..|#.#.|#..#|#..#",
    "E": "####|#...|#...|###.|#...|#...|#...|####",
    "A": ".##.|#..#|#..#|#..#|####|#..#|#..#|#..#",
    "T": "###|.#.|.#.|.#.|.#.|.#.|.#.|.#.",
    "O": ".##.|#..#|#..#|#..#|#..#|#..#|#..#|.##.",
    "D": "###.|#..#|#..#|#..#|#..#|#..#|#..#|###.",
    "F": "####|#...|#...|###.|#...|#...|#...|#...",
    "I": "#|#|#|#|#|#|#|#",
    "B": "###.|#..#|#..#|###.|#..#|#..#|#..#|###.",
    "L": "#...|#...|#...|#...|#...|#...|#...|####",
    "U": "#..#|#..#|#..#|#..#|#..#|#..#|#..#|.##.",
    "C": ".##.|#..#|#...|#...|#...|#...|#..#|.##.",
    "K": "#..#|#..#|#.#.|##..|##..|#.#.|#..#|#..#",
    "M": "#...#|##.##|##.##|#.#.#|#.#.#|#...#|#...#|#...#",
    "N": "#..#|##.#|##.#|#.##|#.##|#..#|#..#|#..#",
}
SLIM = {  # for the one long word
    "T": "###|.#.|.#.|.#.|.#.|.#.|.#.|.#.",
    "E": "###|#..|#..|##.|#..|#..|#..|###",
    "R": "##.|#.#|#.#|##.|##.|#.#|#.#|#.#",
    "I": "#|#|#|#|#|#|#|#",
    "B": "##.|#.#|#.#|##.|#.#|#.#|#.#|##.",
    "L": "#.|#.|#.|#.|#.|#.|#.|##",
}


def pixel_word(word, glyphs):
    rows = [glyphs[c].split("|") for c in word]
    m = Image.new("L", (sum(len(g[0]) + 1 for g in rows) - 1, 8))
    x = 0
    for g in rows:
        for y, line in enumerate(g):
            for dx, v in enumerate(line):
                if v == "#":
                    m.putpixel((x + dx, y), 255)
        x += len(g[0]) + 1
    return m


def luck():
    for n, text, ink in ((6, "LUCK", "e7d6de"), (7, "GREAT", "210800"), (8, "GOOD", "392100"),
                         (9, "FAIR", "211800"), (10, "BAD", "000000"), (11, "TERRIBLE", "000000")):
        name = f"LBSM.BIN/STA.SFL#{n}"
        a = np.array(original(name))
        out = a.copy()
        for y in range(3, 13):
            row = [tuple(p) for p in a[y, 3:29]]
            if n == 6:
                row = [p for p in row if lum(np.array(p)) < 70] or row
            else:
                row = [p for p in row if lum(np.array(p)) > lum(np.array(a[y, 3:29])).mean() - 8] or row
            out[y, 3:29] = max(set(row), key=row.count)
        im = Image.fromarray(out)
        m = pixel_word(text, SLIM if text == "TERRIBLE" else GLYPHS)
        stamp(im, m, ((32 - m.width) // 2, 4), rgb(ink))
        save(name, im)


def battle_commands():
    """The names beside the command icons, white in each command's colour."""
    name = "BDAT.GRP/BW.BIN#6"
    im = Image.new("RGBA", original(name).size)
    for row, (text, line) in enumerate((("ATTACK", "4a0800"), ("MAGIC", "005a31"), ("DEFEND", "001884"),
                                        ("ITEM", "523908"), ("RUN", "312963"), ("COMBO", "00526b"))):
        m = pixel_word(text, GLYPHS)
        x, y = (32 - m.width) // 2, row * 16 + 4
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                stamp(im, m, (x + dx, y + dy), rgb(line))
        stamp(im, m, (x, y), rgb("f7f7f7"))
    save(name, im)


# ---- help tags, stamp, loading ---------------------------------------------

def tags():
    # both tags are the same shaded plate; the save tag has a stretch of it with no lettering
    clean = np.array(original("SYSG.GRP/SBHELP.DIV"))[:, 10:19]
    for name, text, x0, x1 in (("LBSM.BIN/STA.SFL#12", "Equipment details", 15, 99),
                               ("SYSG.GRP/SBHELP.DIV", "Passed a Save Point", 18, 87)):
        out = np.array(original(name))
        rng = random.Random(3)
        for y in range(0, 11):
            for x in range(x0, x1):
                out[y, x] = clean[y, rng.randrange(clean.shape[1])]
        im = Image.fromarray(out)
        left, right = (17, 101) if x0 == 15 else (3, 101)
        m = mask(text, NARROW, 11, right - left)
        x, y = (left + right - m.width) // 2, (12 - m.height) // 2
        stamp(im, m, (x + 1, y + 1), rgb("ad9494"))
        stamp(im, m, (x, y), rgb("181010"))
        save(name, im)


def complete():
    name = "SYSG.GRP/COMPLETE.DIV"
    im = original(name)
    im.paste((0, 0, 0, 0), (8, 2, 55, 10))
    m = mask("PERFECT", SANS, 10, 45, mono=True)
    stamp(im, m, (8 + (47 - m.width) // 2, (12 - m.height) // 2), rgb("840000"))
    save(name, im)


def banded(name, lines, size, fill, shadow):
    """Clear the yellow lines between the two red loading banners and letter them again."""
    w, _ = original(name).size
    im = original(name)
    im.paste((0, 0, 0, 0), (0, 19, w, 45))
    top = 32 - len(lines) * 11 // 2
    for i, text in enumerate(lines):
        m = mask(text, SANS, size, w - 2, mono=True)
        x, y = (w - m.width) // 2, top + i * 11
        stamp(im, m, (x + 1, y + 1), rgb(shadow))
        stamp(im, m, (x, y), rgb(fill))
    save(name, im)


def loading():
    banded("SYSG.GRP/AP91.DIV", ["Checking slot 1", "Do not remove the Memory Card"], 10, "efe77b", "422921")
    banded("SYSG.GRP/AP91_00.DIV", ["Loading is complete."], 12, "efe77b", "422921")
    banded("SYSG.GRP/AP91_02.DIV", ["The data could not be loaded."], 11, "efe77b", "422921")
    name = "SYSG.GRP/NOWLOAD.TIM"
    im = original(name)
    im.paste((0, 0, 0, 255), (0, 17, 128, 32))
    m = mask("Please wait", SANS, 13, 120)
    stamp(im, m, ((128 - m.width) // 2, 18), rgb("f70000"))
    save(name, im)


# ---- shop windows -----------------------------------------------------------

def window(number, clear, words):
    name = f"SYSD.GRP/SHOP.PCK/Window{number}.DIV"
    a = np.array(original(name))
    h, w = a.shape[:2]
    region = np.zeros((h, w), bool)
    for x0, y0, x1, y1 in clear:
        region[y0:y1, x0:x1] = True
    letters = (lum(a) > 70) & region
    ink = letters | (grow(letters) & region)
    ink[1:, 1:] |= letters[:-1, :-1]
    ink[2:, 2:] |= letters[:-2, :-2]
    ink &= region
    out = a.copy()
    rng = random.Random(number)
    for y, x in np.argwhere(ink):
        for r in (4, 8, 16, 32):
            pool = [(j, i) for j in range(max(4, y - r), min(h - 4, y + r))
                    for i in range(max(4, x - r), min(w - 4, x + r)) if not ink[j, i]]
            if len(pool) > 20:
                break
        out[y, x] = a[rng.choice(pool)]
    im = Image.fromarray(out)
    for text, x, y, size, width, align in words:
        m = mask(text, SANS, size, width)
        x -= m.width if align == "right" else 0
        stamp(im, m, (x + 1, y + 1), (0, 0, 0, 255))
        stamp(im, m, (x, y), (255, 255, 255, 255))
    save(name, im)


def windows():
    for number, question in (("04", "How many to buy?"), ("07", "How many to sell?")):
        window(number, [(4, 4, 140, 22), (4, 40, 60, 60), (88, 40, 130, 60), (60, 58, 125, 79)],
               [(question, 8, 6, 14, 180, "left"), ("Owned", 8, 44, 13, 48, "left"),
                ("Total", 93, 44, 13, 34, "left"), ("Money", 115, 64, 13, 50, "right")])
    window("05", [(4, 4, 148, 24), (30, 24, 100, 61)],
           [("Is this all right?", 8, 8, 14, 136, "left"), ("Yes", 37, 27, 13, 40, "left"),
            ("No", 37, 44, 13, 40, "left")])


if __name__ == "__main__":
    title_logo()
    logo_sheen()
    wall_logo()
    banner_logo()
    thumb_logo()
    title_planks()
    strips()
    plaques()
    options()
    luck()
    battle_commands()
    tags()
    complete()
    loading()
    windows()
