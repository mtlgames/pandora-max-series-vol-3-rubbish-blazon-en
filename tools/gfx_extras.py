"""Extras menu, information corner, trailer posters, fan-art titles and the Catch! screenshots.

    python -X utf8 tools/gfx_extras.py    -> gfx/out/extras/

Every picture: find the Japanese pixels, rebuild the art under them, letter the English on top.
"""
import random
from collections import Counter

from PIL import Image, ImageDraw, ImageFont

from gfx import OUT, ROOT, lettering, original, png, rows

AROUND = [(-1, -1), (0, -1), (1, -1), (-1, 0), (1, 0), (-1, 1), (0, 1), (1, 1)]
TOGETHER = {}


def lum(c):
    return (c[0]*3 + c[1]*6 + c[2]) // 10


def inside(box):
    x, y, w, h = box
    return [(i, j) for j in range(y, y+h) for i in range(x, x+w)]


def grow(mask, box, n=1):
    x, y, w, h = box
    for _ in range(n):
        mask = mask | {(i+a, j+b) for i, j in mask for a, b in AROUND if x <= i+a < x+w and y <= j+b < y+h}
    return mask


def pick(im, box, test):
    p = im.load()
    return {q for q in inside(box) if test(p[q])}


def inpaint(im, mask, mode=False):
    """Fill the mask from its rim inwards: the mean of the known neighbours, or (mode) the commonest one."""
    p = im.load()
    left = set(mask)
    while left:
        done = {}
        for i, j in left:
            near = [p[i+a, j+b] for a, b in AROUND
                    if 0 <= i+a < im.width and 0 <= j+b < im.height and (i+a, j+b) not in left]
            if not near:
                continue
            if mode:
                done[i, j] = Counter(near).most_common(1)[0][0]
            else:
                done[i, j] = tuple(sum(c[k] for c in near) // len(near) for k in range(4))
        if not done:
            break
        for q, c in done.items():
            p[q] = c
        left -= done.keys()


def streaks(im, mask, box, reach=14):
    """Fill from unmasked pixels of the same row: keeps brushed and grained textures."""
    p = im.load()
    x, y, w, h = box
    rnd = random.Random(1)
    src = im.copy().load()
    for i, j in sorted(mask, key=lambda q: (q[1], q[0])):
        span = reach
        while True:
            good = [k for k in range(max(x, i-span), min(x+w, i+span+1)) if (k, j) not in mask]
            if len(good) >= 3 or span > w:
                break
            span *= 2
        p[i, j] = src[rnd.choice(good), j] if good else src[x, j]


def grain(im, mask, box):
    """Fill speckled paper: the local shade of the clean pixels plus the speckle of a random clean pixel."""
    src = im.copy().load()
    p = im.load()
    clean = [q for q in inside(box) if q not in mask]

    def shade(i, j):
        reach = 8
        while True:
            near = [src[a, b] for a, b in inside((i-reach, j-3, 2*reach+1, 7))
                    if 0 <= a < im.width and 0 <= b < im.height and (a, b) in ok]
            if len(near) >= 8 or reach > im.width:
                return [sum(c[k] for c in near) / max(1, len(near)) for k in range(3)]
            reach *= 2

    ok = set(clean)
    rnd = random.Random(1)
    speck = []
    for q in rnd.sample(clean, min(400, len(clean))):
        base = shade(*q)
        speck.append([src[q][k] - base[k] for k in range(3)])
    for q in sorted(mask):
        base, s = shade(*q), rnd.choice(speck)
        p[q] = (*(max(0, min(255, round(base[k] + s[k]))) for k in range(3)), 255)


def words(im, box, text, font, size, fill, line=None, stroke=0, align="center", gap=0):
    """Lines split on |, each in an equal band of the box."""
    x, y, w, h = box
    lines = text.split("|")
    each = (h - gap*(len(lines)-1)) // len(lines)
    for n, t in enumerate(lines):
        art = lettering(t, font, size, (w, each), fill, line, stroke)
        dx = {"left": 0, "right": w-art.width}.get(align, (w-art.width)//2)
        im.alpha_composite(art, (x+dx, y + n*(each+gap) + (each-art.height)//2))


def turned(im, box, text, font, size, fill, line=None, stroke=0):
    """One line reading top to bottom."""
    x, y, w, h = box
    art = lettering(text, font, size, (h, w), fill, line, stroke).transpose(Image.ROTATE_270)
    im.alpha_composite(art, (x + (w-art.width)//2, y + (h-art.height)//2))


# -------------------------------------------------------------- information corner

PINK = ["LBSO.BIN/INFOICON.SFL#2", "LBSO.BIN/INFOICON.SFL#3", "LBSO.BIN/INFOICON.SFL#4", "LBSO.BIN/INFOICON.SFL#5",
        "LBSO.BIN/INFOICON.SFL#6", "LBSO.BIN/RIN004.TIM"]
INK = (33, 16, 8, 255)


def header_font(text):
    return 15 if len(text) > 30 else 17


def pink_header(name, text):
    if "pink" not in TOGETHER:
        ims = [original(n) for n in PINK]
        clean = ims[0].copy()
        q = [i.load() for i in ims]
        for at in inside((0, 0, *clean.size)):
            best = sorted((s[at] for s in q), key=lum)[-3:]
            clean.putpixel(at, best[1])
        p, dark = clean.load(), set()
        for i, j in inside((4, 4, 248, 24)):  # what most captions share stays grey: darker than its surroundings
            near = sorted(lum(p[a, j]) for a in range(max(4, i-20), min(252, i+21)))
            if lum(p[i, j]) < near[len(near)//2] - 14:
                dark.add((i, j))
        inpaint(clean, grow(dark, (4, 4, 248, 24)))
        TOGETHER["pink"] = clean
    im = original(name)
    im.paste(TOGETHER["pink"].crop((4, 4, 252, 28)), (4, 4))
    words(im, (6, 6, 244, 20), text, "LiberationSans-Bold", 17, INK)
    return im


def wide_header(name, text):
    im = original(name)
    box = (3, 4, 314, 24)
    p = im.load()
    mask = set()
    for i in range(box[0], box[0]+box[2]):
        near = [lum(p[a, b]) for a in range(max(3, i-24), min(317, i+25)) for b in range(5, 27)]
        base = sorted(near)[len(near)*2//3]
        mask |= {(i, j) for j in range(4, 28) if lum(p[i, j]) < base-42}
    grain(im, grow(mask, box), box)
    words(im, (8, 6, 304, 20), text, "LiberationSans-Bold", 17, INK)
    return im


def button(name, text):
    im = original(name)
    face = (9, 9, 61, 61)
    p = im.load()
    mask, inks = set(), []
    for j in range(9, 70):
        edge = [p[i, j] for i in (9, 10, 11, 68, 69)]
        base = sorted(map(lum, edge))[2]
        for i in range(9, 70):
            v = lum(p[i, j])
            if v < base-24 or v > base+24:
                mask.add((i, j))
                inks.append(p[i, j])
    ink = sorted(inks, key=lum)[len(inks)//12]
    streaks(im, grow(mask, face), face, 24)
    lines = text.split("|")
    size = 14 if len(lines) == 4 else 16
    high = {2: 36, 3: 50, 4: 58}[len(lines)]
    top = 39 - high//2
    words(im, (10, top-1, 58, high), text, "LilitaOne-Regular", size, (255, 255, 255, 190))
    words(im, (11, top, 58, high), text, "LilitaOne-Regular", size, ink)
    return im


# -------------------------------------------------------------- extras menu icons

def gocha(name, text):
    im = original(name)
    title, sub = text.split("|")
    im.paste((0, 0, 0, 0), (0, 20, 128, 96))
    pen = ImageDraw.Draw(im)
    red, pink, navy, green = (222, 49, 0), (189, 0, 165), (33, 0, 123), (0, 132, 16)
    for (x, y), colour in zip(((119, 61), (11, 66), (24, 70), (53, 69), (37, 72), (78, 68), (67, 72), (93, 70),
                               (111, 72)), (navy, red, pink, navy, red, pink, green, red, pink)):
        for a, b in ((0, -5), (5, -1), (3, 4), (-3, 4), (-5, -1)):
            pen.ellipse((x+a-5, y+b-5, x+a+5, y+b+5), fill=colour+(255,))
        pen.ellipse((x-3, y-3, x+3, y+3), fill=(222, 222, 0, 255))
    art = lettering(title, "LilitaOne-Regular", 27, (118, 36), (255, 132, 0), (255, 255, 247), 3)
    edge = Image.new("RGBA", (art.width+2, art.height+2))
    solid = art.getchannel("A").point(lambda a: 255 if a > 100 else 0)
    for a, b in AROUND:
        edge.paste((189, 0, 0, 255), (1+a, 1+b), solid)
    edge.alpha_composite(art, (1, 1))
    im.alpha_composite(edge, ((128-edge.width)//2, 34))
    words(im, (2, 78, 124, 15), sub, "LiberationSans-Bold", 13, (255, 255, 255), (0, 24, 123), 2)
    return im


def side_story(name, text):
    im = original(name)
    box = (24, 42, 84, 40)
    mask = pick(im, box, lambda c: min(c[:3]) > 140 and abs(c[0]-c[2]) < 45 or (c[0] < 60 and c[0]-c[1] < 14))
    mask = grow(mask, box, 1)
    p, src = im.load(), im.copy().load()
    for i, j in mask:  # the book lies at a slant: copy along its spine, from whichever side is nearer
        for k, way in ((k, way) for k in range(1, 70) for way in (-1, 1)):
            a, b = round(i + way*k*0.49), round(j + way*k*0.87)
            if 0 <= a < 128 and 0 <= b < 128 and (a, b) not in mask:
                p[i, j] = src[a, b]
                break
    words(im, (20, 36, 90, 52), text, "LiberationSerif-Bold", 28, (8, 8, 8), (255, 255, 255), 2)
    return im


def concept_icon(name, text):
    """The pencil lies at a slant: whatever the old letters hid is copied along its own axis."""
    im = original(name)
    box = (0, 0, 108, 74)
    red = pick(im, box, lambda c: c[3] and c[0] > 100 and c[0] > c[1]+35 and c[2] >= c[1]-8 and c[1] < 200)
    near = grow(red, box, 4)
    p = im.load()
    pale = {q for q in near if p[q][3] and min(p[q][:3]) > 170 and abs(p[q][0]-p[q][2]) < 60}
    mask = grow(red | pale, box, 1)
    src = im.copy().load()
    for i, j in mask:
        for k in range(8, 90):
            a, b = round(i - k*0.737), round(j + k*0.676)
            if not (0 <= a < 128 and 0 <= b < 128):
                p[i, j] = (0, 0, 0, 0)
                break
            if (a, b) not in mask:
                p[i, j] = src[a, b]
                break
    words(im, (3, 4, 96, 62), text, "LiberationSans-Bold", 29, (123, 0, 24), (255, 255, 255), 2)
    return im


def dictionary(name, text):
    im = original(name)
    p = im.load()
    for i in range(15, 114):  # the pages shade across, not down: each column runs from clean row to clean row
        top, bottom = p[i, 34], p[i, 86]
        if not top[3] or lum(top) < 110:  # the notch above the spine
            top = bottom
        for j in range(35, 86):
            t = (j-34) / 52
            p[i, j] = tuple(round(a + (b-a)*t) for a, b in zip(top, bottom))
    words(im, (17, 44, 96, 30), text, "LilitaOne-Regular", 27, (115, 90, 57), (255, 255, 247), 1)
    return im


def roundtable(name, text):
    im = original(name)
    title, tea = text.split("|")
    box = (5, 5, 45, 118)  # repaint the gradient, then the three discs behind the word
    mask = pick(im, box, lambda c: c[1] < 195 or c[2] > 225)
    inpaint(im, grow(mask, box, 1))
    pen = ImageDraw.Draw(im)
    for y in (24, 64, 104):
        pen.ellipse((8, y-18, 44, y+18), fill=(198, 123, 132, 255))
    cup = (68, 82, 28, 30)
    mask = pick(im, cup, lambda c: lum(c) < 62)
    inpaint(im, grow(mask, cup, 1))
    words(im, (69, 89, 27, 16), tea, "LiberationSerif-Bold", 14, (115, 156, 74))
    words(im, (68, 88, 27, 16), tea, "LiberationSerif-Bold", 14, (8, 16, 0))
    turned(im, (8, 7, 37, 114), title, "LilitaOne-Regular", 30, (66, 0, 41), (255, 255, 255), 2)
    return im


# -------------------------------------------------------------- trailer posters

def news(name, text):
    im = original(name)
    head, count = text.rsplit("|", 1)
    p = im.load()
    ground = [c for c, _ in Counter(p[i, j] for i, j in inside((2, 2, 56, 33))
                                    if 60 < lum(p[i, j])).most_common()]
    ink = min((p[i, j] for i, j in inside((5, 8, 50, 28))), key=lum)
    letter = p[0, 0]
    faces = [c for c in ground if (name[-1] in "567" and c[0] > 200 and c[2] > 40 and c[1] < 150)]
    box = (2, 5, 56, 33)
    seen = Counter(p[i, j] for i, j in inside((2, 2, 56, 6)) if lum(p[i, j]) > 60)
    back = [c for c, _ in seen.most_common(2)]
    mask = pick(im, box, lambda c: min(sum(abs(a-b) for a, b in zip(c[:3], k[:3])) for k in back) > 24)
    inpaint(im, grow(mask, box, 1), mode=True)
    if name[-1] in "567" and not name.endswith(("13", "14", "15")):
        letter = faces[0] if faces else (255, 82, 82, 255)
    else:
        letter = (181, 181, 181, 255)
    words(im, (3, 5, 54, 34), head, "LilitaOne-Regular", 19, letter, ink, 2)
    ImageDraw.Draw(im).rounded_rectangle((14, 37, 45, 47), radius=4, fill=(255, 255, 255, 255), outline=ink)
    words(im, (15, 37, 30, 11), count, "LiberationSans-Bold", 11, ink)
    return im


# -------------------------------------------------------------- Catch! screenshots

def glyphs(im, box, level):
    """White pixel letters with their black rim."""
    mask = pick(im, box, lambda c: min(c[:3]) >= level)
    return grow(mask, box, 2)


def pixel_text(im, xy, text, size=12, step=16):
    pen = ImageDraw.Draw(im)
    pen.fontmode = "1"
    font = ImageFont.truetype(str(ROOT / "fonts/LiberationSans-Bold.ttf"), size)
    x, y = xy
    for n, t in enumerate(text):
        pen.text((x, y + n*step), t, font=font, fill=(255, 255, 255, 255), stroke_width=1,
                 stroke_fill=(0, 0, 0, 255))


def shot(plate, body):
    def draw(name, text):
        im = original(name)
        who, *said = text.split("|")
        for box, level in ((plate, 244), (body, 205)):
            inpaint(im, glyphs(im, box, level))
        pixel_text(im, (plate[0]+5, plate[1]+1), [who], 12)
        pixel_text(im, (body[0]+4, body[1]+2), said, 12, 17)
        return im
    return draw


def kimo(name, text):
    date, rest = text.split("|", 1)
    im = original(name)
    p = im.load()
    box = (6, 11, 119, 16)
    mask = pick(im, box, lambda c: min(c[:3]) > 150 and c[0] + 12 >= c[2] - 60)
    inpaint(im, grow(mask, box, 1))
    art = lettering(date, "LiberationSerif-Bold", 13, (104, 13), (255, 255, 255), (16, 33, 66), 1)
    art = art.transform((art.width+4, art.height), Image.AFFINE, (1, 0.25, -3, 0, 1, 0), Image.BICUBIC)
    im.alpha_composite(art, (9, 12))
    who, said = rest.split("|", 1)
    for b, level in (((8, 139, 50, 14), 244), ((9, 157, 290, 17), 205)):
        inpaint(im, glyphs(im, b, level))
    pixel_text(im, (13, 139), [who])
    pixel_text(im, (12, 158), said.split("|"), 12, 17)
    return im


# -------------------------------------------------------------- menu title sheet, fan art

def estfont(name, text):
    im = original(name)
    # the third title is widened past the Japanese (x 85..170) to stay readable
    boxes = [(58, 1, 150, 27), (40, 35, 183, 16), (62, 54, 132, 16), (53, 74, 158, 18)]
    for (x, y, w, h), t, size in zip(boxes, text.split("|"), (26, 17, 16, 18)):
        im.paste((0, 0, 0, 0), (x, y, x+w, y+h))
        words(im, (x, y, w, h), t, "LiberationSans-Bold" if w > 100 else "LiberationSansNarrow-Bold", size,
              (189, 90, 99), (255, 255, 255), 1)
    return im


def art_daik(name, text):
    im = original(name)
    title, cheer = text.rsplit("|", 1)
    box = (32, 97, 63, 37)
    mask = pick(im, box, lambda c: c[2] > c[1]+18 and c[2] >= c[0]-10 and lum(c) < 165)
    inpaint(im, grow(mask, box, 1))
    words(im, (33, 98, 61, 36), title, "PermanentMarker-Regular", 13, (90, 41, 140), (255, 255, 255), 1)
    box = (7, 66, 14, 62)
    mask = pick(im, box, lambda c: lum(c) < 135 and c[0] < 190)
    inpaint(im, grow(mask, box, 1))
    turned(im, box, cheer, "PermanentMarker-Regular", 12, (16, 8, 8), (255, 214, 222), 1)
    return im


def art_red(name, text):
    im = original(name)
    box = (2, 1, 68, 35)
    mask = pick(im, box, lambda c: c[0] > 120 and c[1] < c[0]-55 and c[2] < c[0]-35)
    inpaint(im, grow(mask, box, 1))
    words(im, (3, 3, 66, 28), text, "PermanentMarker-Regular", 14, (189, 33, 24), (255, 247, 239), 1)
    return im


def art_dear(name, text):
    im = original(name)
    box = (0, 1, 142, 13)
    mask = pick(im, box, lambda c: c[1] > c[0]+12 and lum(c) < 225)
    inpaint(im, grow(mask, box, 1))
    words(im, (2, 1, 138, 14), text, "PatrickHand-Regular", 14, (16, 123, 49), (255, 255, 255), 1)
    return im


DRAW = {
    "LBSO.BIN/INFOICON.SFL#1": wide_header, "LBSO.BIN/INFOMAIN.TIM": wide_header,
    **{n: pink_header for n in PINK},
    **{f"LBSO.BIN/INFOICON.SFL#{n}": button for n in (8, 9, 10, 11, 12, 14, 15, 16)},
    "LBSO.BIN/APSERIES.SFL#1": gocha, "LBSO.BIN/APSERIES.SFL#10": side_story,
    "LBSO.BIN/APSERIES.SFL#6": concept_icon, "LBSO.BIN/APSERIES.SFL#7": dictionary,
    "LBSO.BIN/APSERIES.SFL#8": roundtable,
    **{f"LBSO.BIN/YOKOKUP.FUS#{n}": news for n in (5, 6, 7, 13, 14, 15)},
    "LBSM.BIN/CA.TIM": shot((14, 127, 80, 16), (13, 149, 294, 40)),
    **{f"LBSM.BIN/{n}.TIM": shot((14, 149, 80, 16), (13, 171, 294, 56))
       for n in ("CA2", "CK01", "CK02", "CK04", "CK05")},
    "LBSM.BIN/KIMO.TIM": kimo,
    "LBSS.BIN/ESTFONT.TIM": estfont,
    "LBSO.BIN/ILLUST.FUS#1": art_daik, "LBSO.BIN/ILLUST.FUS#10": art_red, "LBSO.BIN/ILLUST.FUS#6": art_dear,
}


def main():
    (OUT / "extras").mkdir(parents=True, exist_ok=True)
    done = 0
    for row in rows("extras"):
        if row["note"].startswith("keep"):
            continue
        name = row["image"]
        im = DRAW[name](name, row["en"])
        before = original(name)
        if before.getchannel("A").getextrema()[0] < 255:
            im.putalpha(im.getchannel("A").point(lambda a: 255 if a >= 110 else 0))
        im.save(OUT / "extras" / png(name))
        done += 1
    print(done, "pictures")


if __name__ == "__main__":
    main()
