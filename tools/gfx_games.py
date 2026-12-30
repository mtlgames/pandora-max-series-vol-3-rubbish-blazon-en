"""Group `games`: minigame menu, 15-puzzle pictures, gallery key help, world-map banners and callout bubbles.

    python -X utf8 tools/gfx_games.py    rebuilds every picture of gfx/games.tsv into gfx/out/games/
"""
import math
import random

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from gfx import OUT, ROOT, original, png, rects, rows

# ---------------------------------------------------------------- helpers

# Hand-made tiny font for places where no outline font stays readable. 6 rows of capitals, row 7 for descenders.
TINY = {
    "1": ".#.|##.|.#.|.#.|.#.|###", "2": "##.|..#|..#|.#.|#..|###",
    "A": ".#.|#.#|#.#|###|#.#|#.#", "C": ".##|#..|#..|#..|#..|.##", "D": "##.|#.#|#.#|#.#|#.#|##.",
    "H": "#.#|#.#|###|#.#|#.#|#.#", "I": "#|#|#|#|#|#", "M": "#...#|##.##|#.#.#|#...#|#...#|#...#",
    "P": "##.|#.#|#.#|##.|#..|#..", "R": "##.|#.#|#.#|##.|#.#|#.#", "S": ".##|#..|.#.|..#|..#|##.",
    "T": "###|.#.|.#.|.#.|.#.|.#.", "U": "#.#|#.#|#.#|#.#|#.#|###", "W": "#...#|#...#|#...#|#.#.#|##.##|#...#",
    "Z": "###|..#|.#.|.#.|#..|###",
    "a": "...|...|##.|.##|#.#|###", "c": "...|...|.##|#..|#..|.##", "e": "...|...|.#.|###|#..|.##",
    "h": "#..|#..|##.|#.#|#.#|#.#", "i": "#|.|#|#|#|#", "k": "#..|#..|#.#|##.|##.|#.#",
    "n": "...|...|##.|#.#|#.#|#.#", "o": "...|...|.#.|#.#|#.#|.#.", "p": "...|...|##.|#.#|#.#|##.|#..",
    "r": "..|..|##|#.|#.|#.", "s": "...|...|.##|##.|..#|##.", "t": ".#.|.#.|###|.#.|.#.|.##",
    "u": "...|...|#.#|#.#|#.#|.##", "v": "...|...|#.#|#.#|#.#|.#.",
}


def tiny(text, colour, gap=1, space=3):
    """The text in the tiny font as an RGBA picture 7 rows high."""
    glyphs = [None if c == " " else TINY[c].split("|") for c in text]
    width = sum(space if g is None else len(g[0]) + gap for g in glyphs) - gap
    im = Image.new("RGBA", (width, 7))
    x = 0
    for g in glyphs:
        if g is None:
            x += space
            continue
        for y, line in enumerate(g):
            for i, bit in enumerate(line):
                if bit == "#":
                    im.putpixel((x + i, y), colour)
        x += len(g[0]) + gap
    return im


def outlined(art, colour, r=1):
    """art with a solid r-pixel outline, on a canvas r larger on each side."""
    base = Image.new("RGBA", (art.width + 2 * r, art.height + 2 * r))
    alpha = Image.new("L", base.size)
    alpha.paste(art.getchannel("A"), (r, r))
    a = np.asarray(alpha) > 110
    grown = a.copy()
    for dy in range(-r, r + 1):
        for dx in range(-r, r + 1):
            if dx * dx + dy * dy <= r * r + 1:
                grown |= np.roll(np.roll(a, dy, 0), dx, 1)
    base.paste(colour, (0, 0), Image.fromarray((grown * 255).astype("uint8")))
    base.alpha_composite(art, (r, r))
    return base


def word(text, font, size, colour, maxw=None, stroke=0, line=None):
    f = ImageFont.truetype(str(ROOT / f"fonts/{font}.ttf"), size)
    l, t, r, b = f.getbbox(text, stroke_width=stroke)
    im = Image.new("RGBA", (r - l, b - t))
    ImageDraw.Draw(im).text((-l, -t), text, font=f, fill=colour, stroke_width=stroke, stroke_fill=line)
    if maxw and im.width > maxw:
        im = im.resize((maxw, im.height), Image.LANCZOS)
    return im


def centre(im, art, box):
    x0, y0, x1, y1 = box
    im.alpha_composite(art, (x0 + (x1 - x0 - art.width) // 2, y0 + (y1 - y0 - art.height) // 2))


def hard(art, cut=110):
    """No soft edges: for letters on a transparent ground."""
    art.putalpha(art.getchannel("A").point(lambda a: 255 if a >= cut else 0))
    return art


def radial(im, box, c, rx, ry, good, pad=8, step=0.03):
    """Repaint box from the background's own colour at each elliptical radius around c."""
    a = np.asarray(im).astype(int)
    x0, y0, x1, y1 = box
    yy, xx = np.mgrid[0:im.height, 0:im.width]
    r = np.hypot((xx - c[0]) / rx, (yy - c[1]) / ry)
    near = np.zeros(r.shape, bool)
    near[max(0, y0 - pad):y1 + pad, max(0, x0 - pad):x1 + pad] = True
    ok = near & good(a)
    bins = (r / step).astype(int)
    known = sorted(set(bins[ok]))
    table = np.array([np.median(a[ok & (bins == k)], axis=0) for k in known])
    out = a.copy()
    want = r[y0:y1, x0:x1] / step
    for ch in range(3):
        out[y0:y1, x0:x1, ch] = np.interp(want, np.array(known) + 0.5, table[:, ch])
    return Image.fromarray(out.astype("uint8"))


def lum(a):
    return a[..., :3].mean(-1)


# ---------------------------------------------------------------- the Rubbish Blazon badge on the puzzle pictures

# where the katakana line was measured (top left of the matched window) and its box relative to that
BADGE_SMALL = {"01": (90, 170), "02": (98, 177), "03": (101, 169), "04": (71, 160), "05": (92, 169)}
BADGE_LARGE = {"06": (77, 166), "07": (22, 161), "08": (81, 174), "09": (21, 173), "10": (25, 171),
               "11": (50, 173), "12": (79, 173), "14": (78, 170), "15": (50, 29), "16": (50, 171),
               "18": (25, 172), "27": (77, 172)}


def badge(im, number):
    large = number in BADGE_LARGE
    ox, oy = (BADGE_LARGE if large else BADGE_SMALL)[number]
    x0, y0, x1, y1 = (ox + 1, oy + 2, ox + 106, oy + 16) if large else (ox + 2, oy + 1, ox + 91, oy + 13)
    a = np.asarray(im).astype(int)

    def is_wood(p):
        r, g, b = int(p[0]), int(p[1]), int(p[2])
        return r > 130 and r - b > 60 and 40 < g < r - 15

    rng = random.Random(int(number))
    out = a.copy()
    for y in range(y0, y1):
        # wood of the same row, taken from the text's surroundings; rows with none borrow the row below the text
        pool = []
        for yy in (y, y1 + 1, y1):
            pool = [a[yy, x] for x in range(x0 - 8, x1 + 8) if is_wood(a[yy, x])]
            if len(pool) >= 12:
                break
        run, value = 0, pool[0]
        for x in range(x0, x1):
            if run == 0:
                run, value = rng.randint(2, 6), pool[rng.randrange(len(pool))]
            out[y, x] = value
            run -= 1
    im = Image.fromarray(out.astype("uint8"))

    w, h = x1 - x0 - 3, (y1 - y0) - 1
    s = 4
    art = word("RUBBISH BLAZON", "LiberationSansNarrow-Bold", 80, (255, 255, 255, 255))
    art = art.resize((w * s - 10, (h - 2) * s), Image.LANCZOS)
    slant = 0.22
    art = art.transform((art.width + int(art.height * slant), art.height), Image.AFFINE,
                        (1, slant, -slant * art.height, 0, 1, 0), Image.BICUBIC)
    art = art.resize((w, h - 2), Image.LANCZOS)
    mask = art.getchannel("A")
    fill = Image.new("RGBA", art.size)
    d = ImageDraw.Draw(fill)
    for y in range(art.height):
        t = y / max(1, art.height - 1)
        d.line((0, y, art.width, y), fill=(int(240 - 120 * t), int(250 - 40 * t), 255, 255))
    fill.putalpha(mask.point(lambda v: 255 if v >= 100 else 0))
    navy = (16, 24, 56, 255)
    edge = outlined(fill, navy)
    px, py = x0 + (x1 - x0 - edge.width) // 2, y0
    shadow = Image.new("RGBA", edge.size, navy)
    shadow.putalpha(edge.getchannel("A"))
    im.alpha_composite(shadow, (px + 1, py + 1))
    im.alpha_composite(edge, (px, py))
    return im


# ---------------------------------------------------------------- the other puzzle pictures

LAYOFF = {  # the striped band: top left, top right, bottom right, bottom left
    "19": [(60, 175), (198, 151), (201, 180), (65, 204)],
    "20": [(36, 175), (175, 151), (178, 180), (42, 204)],
    "21": [(65, 178), (202, 154), (203, 183), (68, 206)],
}


def layoff(im, number):
    quad = LAYOFF[number]
    mask = Image.new("L", im.size)
    ImageDraw.Draw(mask).polygon(quad, fill=255)
    band = Image.new("RGBA", im.size, (150, 150, 150, 255))
    d = ImageDraw.Draw(band)
    cx = sum(p[0] for p in quad) // 4
    cy = sum(p[1] for p in quad) // 4
    for i, r in enumerate(range(8, 100, 7)):
        d.ellipse((cx - r, cy - r, cx + r, cy + r), outline=(208, 208, 208, 255) if i % 3 else (232, 232, 232, 255),
                  width=2)
    d.line((quad[0], quad[1]), fill=(224, 224, 224, 255))
    d.line((quad[3], quad[2]), fill=(112, 112, 112, 255))
    # the frame stays on top of the band
    ImageDraw.Draw(mask).rectangle((200, 0, 207, 207), fill=0)
    ImageDraw.Draw(mask).rectangle((0, 200, 207, 207), fill=0)
    im.paste(band, (0, 0), mask)
    big = word("LAYOFF MORNING", "Anton-Regular", 76, (255, 255, 255, 255))
    big = big.resize((124 * 4, 17 * 4), Image.LANCZOS)
    slant = 0.2
    big = big.transform((big.width + int(big.height * slant), big.height), Image.AFFINE,
                        (1, slant, -slant * big.height, 0, 1, 0), Image.BICUBIC)
    text = outlined(hard(big.resize((big.width // 4, 17), Image.LANCZOS)), (40, 40, 40, 255))
    text = hard(text.rotate(10, Image.BICUBIC, expand=True))
    clip = Image.new("RGBA", im.size)
    clip.alpha_composite(text, (cx - text.width // 2, cy - text.height // 2 - 1))
    im.paste(clip, (0, 0), Image.composite(clip.getchannel("A"), Image.new("L", im.size), mask))
    return im


SHISHA = {"24": (94, 150, 191, 196), "25": (101, 143, 199, 190), "26": (107, 151, 193, 192)}


def shisha(im, number):
    x0, y0, x1, y1 = SHISHA[number]
    w, h = x1 - x0, y1 - y0
    rng = random.Random(int(number))
    shape = [(0, .16), (.14, 0), (.74, .02), (.80, .22), (1, .26), (1, .95), (.84, 1), (.26, 1), (.22, .72), (0, .66)]
    points = []
    for i, (ax, ay) in enumerate(shape):
        bx, by = shape[(i + 1) % len(shape)]
        for k in range(5):
            t = k / 5
            points.append((x0 + (ax + (bx - ax) * t) * w + rng.randint(-2, 2),
                           y0 + (ay + (by - ay) * t) * h + rng.randint(-2, 2)))
    d = ImageDraw.Draw(im)
    d.polygon(points, fill=(8, 0, 0, 255))
    red = (176, 8, 8, 255)
    top = hard(word("Shisha no", "PermanentMarker-Regular", 19, red, maxw=int(w * .76)))
    bottom = hard(word("Yobu Yakata", "PermanentMarker-Regular", 19, red, maxw=w - 8))
    im.alpha_composite(top, (x0 + 4, y0 + 3))
    im.alpha_composite(bottom, (x1 - bottom.width - 3, y1 - bottom.height - 3))
    return im


GOCHA = {"22": (94, 23, 197, 66), "23": (105, 30, 199, 69)}


def gocha(im, number):
    x0, y0, x1, y1 = GOCHA[number]
    sky = im.getpixel((150, 16))
    d = ImageDraw.Draw(im)
    d.rectangle((x0, y0, x1, y1), fill=sky)
    if number == "23":  # the white cloud behind the end of the title
        white = (255, 255, 255, 255)
        d.ellipse((178, 56, 199, 72), fill=white)
        d.ellipse((186, 50, 199, 66), fill=white)
        d.ellipse((170, 60, 188, 73), fill=white)
    colours = [(224, 48, 8), (192, 0, 160), (32, 0, 128), (0, 128, 24), (192, 0, 160), (224, 48, 8), (192, 0, 160)]
    step = (x1 - x0 - 14) / (len(colours) - 1)
    for i, colour in enumerate(colours):
        fx, fy = x0 + 7 + int(i * step), y1 - 10 + (i % 2) * 2
        for k in range(5):
            ang = math.pi * 2 * k / 5 - math.pi / 2
            px, py = fx + 4 * math.cos(ang), fy + 4 * math.sin(ang)
            d.ellipse((px - 3, py - 3, px + 3, py + 3), fill=colour + (255,))
        d.ellipse((fx - 2, fy - 2, fx + 2, fy + 2), fill=(248, 232, 0, 255))
    art = word("Gocha Chill","LilitaOne-Regular", 22, (248, 104, 0, 255), maxw=x1 - x0 - 6)
    art = outlined(outlined(hard(art), (255, 255, 255, 255), 2), (232, 64, 40, 255))
    im.alpha_composite(art, (x0 + (x1 - x0 - art.width) // 2, y0 + 4))
    return im


def dance(im):
    a = np.asarray(im).astype(int)
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    yy, xx = np.mgrid[0:im.height, 0:im.width]
    zone = ((xx >= 14) & (xx < 196) & (yy >= 8) & (yy < 46)) | ((xx >= 92) & (xx < 134) & (yy >= 46) & (yy < 83))
    orange = (r > 180) & (r - g > 45) & (b < 190) & (g > 30)
    pale = (r > 185) & (r >= g + 5) & (g >= 120) & (b >= 120)
    # the long slash runs down between the two heads, darker than the rest
    dark = ((xx >= 96) & (xx < 134) & (yy >= 20) & (yy < 83)) | ((xx >= 14) & (xx < 196) & (yy >= 8) & (yy < 24))
    slash = dark & (r > 80) & (r - g > 40) & (r - b > 40)
    letters = (zone & (orange | pale)) | slash
    sky = (b > 200) & (g > 180) & (r > 120) & (r < 235) & (xx >= 8) & (xx < 200) & (yy >= 8) & (yy < 80)
    pool = a[sky]
    rng = np.random.default_rng(17)
    out = a.copy()
    out[letters] = pool[rng.integers(0, len(pool), letters.sum())]
    im = Image.fromarray(out.astype("uint8"))
    art = hard(word("Love-Love Dance", "PermanentMarker-Regular", 24, (240, 96, 16, 255), maxw=176))
    art = hard(art.rotate(3, Image.BICUBIC, expand=True))
    holes = np.asarray(art).copy()
    holes[..., 3][rng.random(holes.shape[:2]) < 0.07] = 0
    art = outlined(Image.fromarray(holes), (248, 232, 224, 255))
    im.alpha_composite(art, (104 - art.width // 2, 9))
    return im


# ---------------------------------------------------------------- shirt name tag

def name_tag(im):
    d = ImageDraw.Draw(im)
    white, pink, ink = (232, 232, 240, 255), (208, 160, 160, 255), (40, 24, 24, 255)
    d.rectangle((40, 99, 69, 110), fill=white)
    d.rectangle((40, 111, 69, 116), fill=pink)
    for text, y in (("IWA", 100), ("SHIMIZU", 108)):
        art = tiny(text, ink)
        im.alpha_composite(art, (55 - art.width // 2, y))
    return im


# ---------------------------------------------------------------- 15-puzzle / shuffle interface

def cursor(im):
    ImageDraw.Draw(im).rectangle((0, 0, 63, 28), fill=(0, 0, 0, 0))
    art = hard(word("Cursor", "LiberationSans-Bold", 14, (80, 176, 176, 255), maxw=60))
    centre(im, outlined(art, (24, 64, 64, 255)), (0, 6, 64, 24))
    return im


def complete(im):
    a = np.asarray(im)
    ramp = []
    for y in range(im.height):
        row = a[y][a[y][:, 3] > 0]
        ramp.append(tuple(int(v) for v in np.median(row, axis=0)) if len(row) else None)
    used = [y for y, c in enumerate(ramp) if c]
    art = hard(word("Complete!!", "LiberationSans-Bold", 52, (255, 255, 255, 255)))
    art = hard(art.resize((188, 52), Image.LANCZOS))
    out = Image.new("RGBA", im.size)
    x, y = (im.width - art.width) // 2, (im.height - art.height) // 2
    for row in range(art.height):
        k = used[0] + row * (len(used) - 1) // (art.height - 1)
        while not ramp[k]:
            k += 1
        line = Image.new("RGBA", (art.width, 1), ramp[k])
        out.paste(line, (x, y + row), art.getchannel("A").crop((0, row, art.width, row + 1)))
    return out


def icons(im):
    for top, text in ((35, "1 CARD"), (51, "2 CARDS")):
        for x in range(2, 30):
            colour = im.getpixel((x, top))
            ImageDraw.Draw(im).line((x, top + 1, x, top + 9), fill=colour)
        art = tiny(text, (255, 255, 255, 255), space=2)
        shade = tiny(text, (40, 0, 0, 255), space=2)
        px = (32 - art.width) // 2
        im.alpha_composite(shade, (px + 1, top + 3))
        im.alpha_composite(art, (px, top + 2))
    return im


def skip_line(im):
    out = Image.new("RGBA", im.size)
    art = outlined(tiny("Press START to skip the instructions", (255, 255, 255, 255)), (0, 0, 0, 255))
    centre(out, art, (0, 0, *im.size))
    return out


def stop(im):
    ImageDraw.Draw(im).rectangle((0, 0, 255, 65), fill=(0, 0, 0, 0))
    art = hard(word("That's It!", "LiberationSans-Bold", 38, (248, 232, 0, 255)))
    a = np.asarray(art).copy()
    rng = np.random.default_rng(5)
    speck = (a[..., 3] > 0) & (rng.random(a.shape[:2]) < 0.18)
    a[speck] = (248, 168, 0, 255)
    art = outlined(Image.fromarray(a), (0, 56, 80, 255), 3)
    centre(im, art, (0, 8, 256, 58))
    return im


def window(im):
    a = np.asarray(im).copy()
    inner = a[5:59, 4:146]
    pool = inner[inner[..., :3].max(-1) < 75]
    rng = np.random.default_rng(3)
    inner[:] = pool[rng.integers(0, len(pool), inner.shape[:2])]
    im = Image.fromarray(a)
    for text, x, y in (("Is this okay?", 8, 8), ("Yes", 36, 26), ("No", 36, 43)):
        art = word(text, "LiberationSans-Bold", 15, (240, 240, 240, 255))
        shade = word(text, "LiberationSans-Bold", 15, (0, 8, 16, 255))
        im.alpha_composite(shade, (x + 1, y + 1))
        im.alpha_composite(art, (x, y))
    return im


# ---------------------------------------------------------------- minigame menu

def plank():
    """A small plaque with nothing on it: the grain of the Escape plaque's left end repeated over its letters."""
    src = original("LBSC.BIN/MGMENU.FUS#3")
    clean = src.copy()
    for x in range(17, 78):
        k = (x - 17) % 22
        k = k if k < 11 else 21 - k  # mirrored, so no seam
        clean.paste(src.crop((6 + k, 0, 7 + k, src.height)), (x, 0))
    return clean


def plaque(im, text):
    if im.width == 92:
        im.paste(plank().crop((6, 3, 86, 23)), (6, 3))
        box, size = (6, 4, 86, 22), 15
    else:
        src = im.copy()
        for x in range(19, 100):
            k = (x - 19) % 24
            sx = 7 + (k if k < 12 else 23 - k)
            im.paste(src.crop((sx, 4, sx + 1, 35)), (x, 4))
        # the Stage plaque is the same board with its right half free of letters
        im.paste(original("LBSC.BIN/MGMENU.FUS#15").crop((100, 4, 150, 35)), (100, 4))
        box, size = (8, 7, 156, 33), 19
    light = word(text, "LiberationSans-Bold", size, (255, 240, 168, 255), maxw=box[2] - box[0] - 2)
    dark = word(text, "LiberationSans-Bold", size, (32, 24, 16, 255), maxw=box[2] - box[0] - 2)
    x = box[0] + (box[2] - box[0] - dark.width) // 2
    y = box[1] + (box[3] - box[1] - dark.height) // 2
    im.alpha_composite(hard(light), (x + 1, y + 1))
    im.alpha_composite(dark, (x, y))
    return im


def added(im):
    im = radial(im, (10, 10, 88, 28), (48, 19), 43, 15, lambda a: (lum(a) > 205) & (a[..., 3] > 0), step=0.06)
    art = word("New puzzle!", "LiberationSans-Bold", 14, (40, 40, 80, 255), maxw=76)
    centre(im, art, (10, 10, 88, 29))
    return im


# ---------------------------------------------------------------- gallery key help

def keys(im):
    boxes = [(222, 12, 312, 40), (98, 48, 306, 84), (98, 114, 306, 150), (98, 165, 306, 198), (98, 198, 306, 230)]
    for box in boxes:
        im = radial(im, box, (160, 118), 1, 1, lambda a: a[..., 0] < 45, pad=40, step=3)
    white = (248, 248, 248, 255)
    head = word("Controls", "LiberationSerif-Bold", 18, white, maxw=76)
    d = ImageDraw.Draw(im)
    d.rectangle((226, 15, 309, 36), outline=white)
    centre(im, head, (227, 16, 309, 36))
    lines = [("Next picture", 57), ("Previous picture", 123), ("Leave the gallery", 173), ("Enter the gallery", 205)]
    for text, y in lines:
        art = word(text, "LiberationSerif-Bold", 21, white, maxw=196)
        im.alpha_composite(art, (102, y + 2))
    return im


# ---------------------------------------------------------------- world map

PLACES = ["Ifuree Village", "Cave of Delusion", "Forest of Carase", "Pass of Kanwoo", "Tarta", "Cursed Waterway",
          "Setima", "Mt. Blama", "Overhanging Cliff", "Count's Villa", "Count's Mansion"]


def banner(im, number):
    blank = original("RUWGRAPH.GRP/WMWIN.DIV")
    im.paste(blank.crop((16, 3, 128, 25)), (16, 3))
    art = word(PLACES[number], "LiberationSerif-Bold", 15, (80, 24, 0, 255), maxw=110)
    f = ImageFont.truetype(str(ROOT / "fonts/LiberationSerif-Bold.ttf"), 15)
    # one baseline for all banners, whether or not a name has descenders
    top = f.getbbox(PLACES[number])[1] - f.getbbox("H")[1]
    im.alpha_composite(art, (16 + (112 - art.width) // 2, 8 + top))
    return im


def save_plate(im):
    for y in range(1, 11):
        ImageDraw.Draw(im).line((8, y, 96, y), fill=im.getpixel((7, y)))
    art = tiny("Press START to Save", (32, 16, 16, 255))
    centre(im, art, (0, 3, 104, 10))
    return im


BUBBLES = [  # text box, centre of the bubble's gradient, lines
    ((19, 21, 106, 48), (63, 33), ["All right!!"]),
    ((5, 78, 123, 122), (64, 96), ["Where are you", "off to~?"]),
    ((8, 143, 122, 180), (64, 160), ["Heading out,", "are we?"]),
    ((16, 212, 108, 245), (63, 225), ["Where are", "you going!"]),
]


def voice(im):
    a = np.asarray(im).astype(int)
    out = a.copy()
    yy, xx = np.mgrid[0:im.height, 0:im.width]
    for (x0, y0, x1, y1), c, _ in BUBBLES:
        box = (xx >= x0) & (xx < x1) & (yy >= y0) & (yy < y1)
        letters = box & (lum(a) < 120) & (a[..., 3] > 0) & (a[..., 2] - a[..., 0] < 30)  # grey, not the blue rim
        # edges of the outermost letters take a blue tint over the darker part of the gradient
        letters |= box & (np.hypot((xx - c[0]) / 64, (yy - c[1]) / 32) < 0.93) & (lum(a) < 85) & (a[..., 3] > 0)
        for _ in range(3):  # their soft edges too
            letters = box & (letters | np.roll(letters, 1, 0) | np.roll(letters, -1, 0)
                             | np.roll(letters, 1, 1) | np.roll(letters, -1, 1))
        # smooth fill from the bubble's own gradient around the letters, starting from white
        smooth = out[..., :3].astype(float)
        smooth[letters] = 235
        solid = (a[..., 3] > 0)[..., None] * 1.0  # the transparent surround has no colour to lend
        for _ in range(600):
            total = sum(np.roll(smooth * solid, s, ax) for s in (1, -1) for ax in (0, 1))
            count = sum(np.roll(solid, s, ax) for s in (1, -1) for ax in (0, 1))
            smooth[letters] = (total / np.maximum(count, 1))[letters]
        out[..., :3][letters] = smooth[letters].round().astype(int)
    out = Image.fromarray(out.astype("uint8"))
    for box, c, lines in BUBBLES:
        size = 17 if len(lines) == 1 else 15
        arts = [word(t, "LiberationSans-Bold", size, (8, 8, 8, 255), maxw=box[2] - box[0] - 2) for t in lines]
        step = 15
        y = c[1] - (step * len(lines)) // 2
        for art in arts:
            out.alpha_composite(art, (c[0] - art.width // 2, y + (step - art.height) // 2))
            y += step
    return out


# ---------------------------------------------------------------- dispatch

PLAQUES = {"1": "15 Puzzle", "2": "Shuffle Game", "3": "Escape!", "19": "Minigame Collection"}
SINGLE = {"KINGM.BIN/CURVIEW.TIM": cursor, "KINGM.BIN/KAN.TIM": complete, "KINGM.BIN/KMICON.TIM": icons,
          "KINGM.BIN/STB.TIM": skip_line, "KINGM.BIN/STOP.TIM": stop, "LBSC.BIN/WINDOW05.TIM": window,
          "LBSG.BIN/KEYS.SFL#0": keys, "LBSG.BIN/DCH.TIM": name_tag, "LBSE.BIN/VOICE.TIM": voice,
          "RUWGRAPH.GRP/WMISTART.DIV": save_plate}


def picture(name):
    im = original(name)
    if name in SINGLE:
        return SINGLE[name](im)
    if name.upper().endswith("/WMISTART.DIV"):
        return save_plate(im)
    for ap, n in (("AP79", "1"), ("AP80", "2"), ("AP81", "3")):  # copies of the plaques
        if name == f"LBSC.BIN/{ap}.TIM":
            return plaque(im, PLAQUES[n])
    if "/15GRA" in name:
        n = name.split("15GRA")[1][:2]
        if n in BADGE_SMALL or n in BADGE_LARGE:
            return badge(im, n)
        if n in LAYOFF:
            return layoff(im, n)
        if n in SHISHA:
            return shisha(im, n)
        if n in GOCHA:
            return gocha(im, n)
        if n == "17":
            return dance(im)
    if "/MGMENU." in name:
        n = name.split("#")[1]
        return added(im) if n == "20" else plaque(im, PLAQUES[n])
    if "/WMWIN" in name.upper():
        return banner(im, int(name.upper().split("WMWIN")[1][:2]))
    raise ValueError(f"no drawing for {name}")


def main():
    (OUT / "games").mkdir(parents=True, exist_ok=True)
    for row in rows("games"):
        if row["note"].startswith("keep"):
            continue
        name = row["image"]
        before, after = original(name), picture(name)
        out = before.copy()
        for x, y, w, h in rects(row, before.size):
            out.paste(after.crop((x, y, x + w, y + h)), (x, y))
        out.save(OUT / "games" / png(name))


if __name__ == "__main__":
    main()
