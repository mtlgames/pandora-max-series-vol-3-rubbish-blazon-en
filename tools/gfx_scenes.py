"""The scenes group: fortune slips, signs, shouts, please-wait cards, narration captions, calligraphy.

    python -X utf8 tools/gfx_scenes.py      rebuild gfx/out/scenes/

The LL_45_00 boast, the wait cards and the LL07 caption follow the sibling game's tools/gfx_rubbish.py.
"""
import math
import random

from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

from gfx import OUT, ROOT, original, png

S = 4                          # supersampling
RU = "RUGRAPH.GRP/"


def font(name, size):
    return ImageFont.truetype(str(ROOT / f"fonts/{name}.ttf"), round(size * S))


def save(name, im):
    (OUT / "scenes").mkdir(parents=True, exist_ok=True)
    im.save(OUT / "scenes" / png(name))


def hard(mask, at=110):
    return mask.point(lambda a: 255 if a >= at else 0)


def word(text, face, box=None, angle=0, stroke=0.0, squeeze=0.6):
    """(ink, ink+outline) masks in picture pixels, condensed or shrunk into box=(w, h) before turning."""
    width = round(stroke * S)
    l, t, r, b = face.getbbox(text, stroke_width=width)
    masks = []
    for w in (0, width):
        m = Image.new("L", (r - l + 2 * S, b - t + 2 * S), 0)
        ImageDraw.Draw(m).text((S - l, S - t), text, font=face, fill=255, stroke_width=w, stroke_fill=255)
        masks.append(m)
    w, h = masks[0].width / S, masks[0].height / S
    if box:
        sx, sy = min(1, box[0] / w), min(1, box[1] / h)
        if sx < squeeze:
            sy = min(sy, sx / squeeze)
        w, h = w * sx, h * sy
    size = (max(1, round(w * S)), max(1, round(h * S)))
    out = []
    for m in masks:
        m = m.resize(size, Image.LANCZOS).rotate(angle, Image.BICUBIC, expand=True)
        out.append(m.resize((max(1, round(m.width / S)), max(1, round(m.height / S))), Image.BOX))
    return out


def stamp(im, masks, centre, fill, line=None, keep=None):
    """Put word() masks on im around centre; keep limits the paint to a mask of the picture."""
    for mask, colour in ((masks[1], line), (masks[0], fill)):
        if colour is None:
            continue
        layer = Image.new("L", im.size, 0)
        layer.paste(mask, (round(centre[0] - mask.width / 2), round(centre[1] - mask.height / 2)))
        if keep:
            layer = ImageChops.multiply(layer, keep)
        if im.getchannel("A").getextrema()[0] == 0:
            layer = hard(layer)
        im.paste(Image.new("RGBA", im.size, colour + (255,)), (0, 0), layer)


def where(im, box, test, grow=0):
    """Mask of the pixels inside box that test(r, g, b) picks, grown by some pixels."""
    mask = Image.new("L", im.size, 0)
    px, m = im.load(), mask.load()
    for y in range(box[1], box[3]):
        for x in range(box[0], box[2]):
            if px[x, y][3] and test(*px[x, y][:3]):
                m[x, y] = 255
    if grow:
        mask = mask.filter(ImageFilter.MaxFilter(2 * grow + 1))
    return mask


def heal(im, mask, seed=1, grain=True):
    """Fill the masked pixels from clean ones nearby: a random close neighbour, so the grain survives."""
    rnd = random.Random(seed)
    px, m = im.load(), mask.load()
    todo = {(x, y) for y in range(im.height) for x in range(im.width) if m[x, y]}
    while todo:
        done = {}
        for x, y in sorted(todo):
            near = [px[i, j] for i in range(x - 2, x + 3) for j in range(y - 2, y + 3)
                    if 0 <= i < im.width and 0 <= j < im.height and (i, j) not in todo and px[i, j][3]]
            if near:
                done[x, y] = rnd.choice(near) if grain else tuple(sum(c) // len(near) for c in zip(*near))
        if not done:
            break
        for p, c in done.items():
            px[p] = c
        todo -= set(done)


# fortune slips

def slips():
    ink = (8, 8, 8)

    name = "RUDGRAPH.GRP/NE077_00.DIV"
    im = original(name)
    gold = lambda r, g, b: r > 120 and g > 90 and b < 130 and r - b > 55 and g - b > 35
    for box in ((31, 18, 68, 50), (41, 82, 57, 92), (33, 85, 68, 115)):
        heal(im, where(im, box, gold, 2), grain=False)
    for text, at, size in (("GREAT", (48, 35), 25), ("LUCK", (50, 101), 27)):
        stamp(im, word(text, font("LilitaOne-Regular", size), (62, 24), stroke=2.2), at, (255, 214, 66), (24, 8, 8))
    save(name, im)

    # slip, box round the old letters, (word, centre, size, box), turn
    for n, boxes, lines, turn in (
            ("01", ((33, 18, 66, 49), (25, 62, 57, 91)), (("GOOD", (50, 36)), ("LUCK", (42, 72))), -11),
            ("02", ((29, 16, 62, 41), (33, 56, 68, 88)), (("FAIR", (44, 32)), ("LUCK", (51, 70))), 6),
            ("03", ((40, 46, 68, 74),), (("BAD", (50, 47)), ("LUCK", (49, 72))), 8)):
        name = f"RUDGRAPH.GRP/NE077_{n}.DIV"
        im = original(name)
        dark = {"01": 150, "02": 135, "03": 115}[n]
        paper = im.getchannel("A").filter(ImageFilter.MinFilter(9))          # not the dark rim of the slip
        for box in boxes:
            old = where(im, box, lambda r, g, b: (r + g + b) / 3 < dark, 1)
            heal(im, ImageChops.multiply(old, paper), grain=False)
        for text, at in lines:
            stamp(im, word(text, font("KaushanScript-Regular", 23), (38 if n != "02" else 27, 22), turn, 0.35), at,
                  ink, ink)
        save(name, im)

    name = "RUDGRAPH.GRP/NE077_04.DIV"
    im = original(name)
    black = lambda r, g, b: max(r, g, b) < 40
    for box in ((32, 12, 62, 41), (34, 82, 64, 105)):
        heal(im, where(im, box, black, 1))
    for text, at, width in (("TERRIBLE", (48, 24), 62), ("LUCK", (49, 96), 44)):
        stamp(im, word(text, font("LiberationSansNarrow-Bold", 20), (width, 20), stroke=1.0, squeeze=0.7), at, ink,
              (214, 181, 115))
    save(name, im)


# signs

def lawn_signs():
    name = "PACK.GRP/MF052.PCK/MF052.div"
    im = original(name)
    for box, centre, angle in (((55, 113, 84, 130), (69.5, 121), 4), ((244, 112, 275, 134), (259.5, 123), -17)):
        white = where(im, box, lambda r, g, b: min(r, g, b) > 150 and max(r, g, b) - min(r, g, b) < 70)
        # letters and their black shadow
        near = white.filter(ImageFilter.MaxFilter(5))
        black = where(im, box, lambda r, g, b: r + g + b < 110)
        heal(im, ImageChops.lighter(white.filter(ImageFilter.MaxFilter(3)), ImageChops.multiply(black, near)))
        a = math.radians(angle)
        for text, off in (("KEEP", -4.5), ("OUT", 4.5)):
            at = (centre[0] + off * math.sin(a), centre[1] + off * math.cos(a))
            stamp(im, word(text, font("LiberationSansNarrow-Bold", 12), (28, 9), angle, 1.0), at,
                  (247, 247, 247), (16, 8, 0))
    save(name, im)


def door_signs():
    for n, second in (("2", "House"), ("3", "Home")):
        name = f"{RU}LO007_{n}.DIV"
        im = original(name)
        board = (132, 93, 184, 115)
        dark = where(im, board, lambda r, g, b: g < 125 or (r + g + b) / 3 < 115)
        # the two nails stay
        pen = ImageDraw.Draw(dark)
        pen.rectangle((133, 92, 137, 96), fill=0)
        pen.rectangle((182, 94, 186, 98), fill=0)
        heal(im, dark.filter(ImageFilter.MaxFilter(3)))
        for text, at in (("Chief's", (158.5, 99)), (second, (158.5, 110))):
            stamp(im, word(text, font("PatrickHand-Regular", 15), (49, 12), -2, 0.35), at, (33, 24, 0), (33, 24, 0))
        save(name, im)


def banner():
    """Arch over the road to Mt. Blama: painted letters on the curved cloth, behind the vine."""
    name = RU + "NE031.DIV"
    im = original(name)
    keep = Image.new("L", im.size, 0)             # the cloth, inside the frame and left of the vine
    ImageDraw.Draw(keep).polygon(
        [(49, 96), (60, 84), (75, 74), (92, 66), (110, 62), (125, 59), (145, 59), (160, 61), (180, 67), (182, 70),
         (182, 85), (174, 96), (180, 104), (178, 110), (160, 106), (140, 103), (120, 103), (100, 106), (85, 111), (70, 117),
         (55, 126), (48, 128), (48, 100)], fill=255)
    paint = where(im, (44, 52, 186, 132),
                  lambda r, g, b: (b - r > 22 and b > 80) or (r - b > 45 and r > 120 and g > 70))
    # smooth cloth colour from the clean cloth around, with the weave put back as noise
    old = ImageChops.multiply(paint.filter(ImageFilter.MaxFilter(5)), keep)
    cloth = where(im, (44, 52, 186, 132), lambda r, g, b: min(r, g, b) > 120 and max(r, g, b) - min(r, g, b) < 55)
    cloth = ImageChops.subtract(ImageChops.multiply(cloth, keep), old).load()
    px, todo, rnd = im.load(), old.load(), random.Random(3)
    new = {}
    for y in range(52, 132):
        for x in range(44, 186):
            if todo[x, y]:
                near = [px[i, j] for i in range(x - 14, x + 15) for j in range(y - 8, y + 9) if cloth[i, j]]
                d = rnd.choice((-14, -7, 0, 0, 7, 14))
                new[x, y] = tuple(sum(c) // len(near) + d for c in list(zip(*near))[:3]) + (255,)
    for at, c in new.items():
        px[at] = c

    def run(text, size, points, fill, line, width):
        """The word centred on x1, bent along the parabola through three points of the cloth."""
        face = font("LilitaOne-Regular", size)
        (x0, y0), (x1, y1), (x2, y2) = points

        def curve(x):
            return (y0 * (x - x1) * (x - x2) / ((x0 - x1) * (x0 - x2)) + y1 * (x - x0) * (x - x2) / ((x1 - x0) * (x1 - x2))
                    + y2 * (x - x0) * (x - x1) / ((x2 - x0) * (x2 - x1)))

        l, t, r, b = face.getbbox(text)
        flat = Image.new("L", (r - l, b - t), 0)
        ImageDraw.Draw(flat).text((-l, -t), text, font=face, fill=255, stroke_width=1, stroke_fill=255)
        wide = min(flat.width, round(width * S))
        flat = flat.resize((wide, flat.height), Image.LANCZOS)
        bent = Image.new("L", (im.width * S, im.height * S), 0)
        left = round(x1 * S - wide / 2)
        for i in range(wide):                     # column by column down the curve
            column = flat.crop((i, 0, i + 1, flat.height))
            bent.paste(column, (left + i, round(curve((left + i) / S) * S - flat.height / 2)))
        layer = hard(ImageChops.multiply(bent.resize(im.size, Image.BOX), keep))
        im.paste(fill + (255,), (0, 0), layer)

    orange, blue = (214, 123, 24), (74, 82, 181)
    run("Welcome to", 16, ((76, 85), (112, 73), (148, 72)), orange, orange, 76)
    run("Mt. Blama", 24, ((66, 108), (114, 91), (162, 94)), blue, blue, 96)
    save(name, im)


# shouts, arrow, handwriting

def scream():
    name = RU + "NE007.DIV"
    size = (256, 170)
    out = Image.new("RGBA", size)
    pink, deep, edge = (189, 82, 115), (74, 49, 49), (49, 41, 33)
    letters = [("G", 76, 28, 90, 17), ("Y", 72, 62, 92, 9), ("A", 76, 98, 80, 7), ("A", 80, 138, 76, -2),
               ("A", 70, 175, 82, -7), ("H", 72, 209, 78, -11), ("!", 88, 239, 70, -14)]
    rnd = random.Random(7)
    for text, pt, cx, cy, turn in letters:
        face = font("LilitaOne-Regular", pt)
        ink = word(text, face, None, turn)[0]
        mask = Image.new("L", size, 0)
        mask.paste(ink, (cx - ink.width // 2, cy - ink.height // 2))
        mask = hard(mask)
        out.paste(edge + (255,), (0, 0), mask.filter(ImageFilter.MaxFilter(7)))
        out.paste(pink + (255,), (0, 0), mask)
        marks = Image.new("L", size, 0)
        pen = ImageDraw.Draw(marks)
        x0, y0, x1, y1 = mask.getbbox()
        for y in range(y0 + 3, y1, 9):
            for x in range(x0 + 2 + (y // 9 % 2) * 5, x1, 11):
                i, j = x + rnd.randint(-2, 2), y + rnd.randint(-2, 2)
                pen.rectangle((i, j, i + 1, j + 1), fill=255)
        for _ in range(7):                        # veins
            x, y = rnd.randint(x0, x1), rnd.randint(y0, y1)
            path = [(x, y)]
            for _ in range(3):
                x, y = x + rnd.randint(-5, 5), y + rnd.randint(2, 6)
                path.append((x, y))
            pen.line(path, fill=255)
            pen.line((path[1], (path[1][0] + rnd.choice((-5, 5)), path[1][1] + 2)), fill=255)
        out.paste(deep + (255,), (0, 0), ImageChops.multiply(marks, mask.filter(ImageFilter.MinFilter(3))))
    save(name, out)


def here():
    name = RU + "NE008.DIV"
    im = original(name)
    px = im.load()
    for y in range(48):                           # everything above and right of the arrow
        for x in range(48):
            if y < 18 + max(0, x - 11) * 0.72 or (x >= 33 and y < 42):
                px[x, y] = (0, 0, 0, 0)
    stamp(im, word("Here.", font("LilitaOne-Regular", 18), (43, 17), -23, 2.0, 0.8), (26.5, 13.5),
          (255, 255, 255), (33, 16, 16))
    save(name, im)


def boast():
    """Pink handwriting along the original's sagging curve; the red hearts stay."""
    name = RU + "LL_45_00.DIV"
    im = original(name)
    im.putdata([(0, 0, 0, 0) if c[:3] != (222, 0, 41) else c for c in im.getdata()])
    face = font("PatrickHand-Regular", 34)
    stroke = round(0.8 * S)
    text = "Girls just love me~!"
    x = (320 - face.getlength(text) / S) / 2

    def curve(x):
        return 93 - 40 * ((x - 150) / 140) ** 2

    mask = Image.new("L", (320 * S, 128 * S), 0)
    for ch in text:
        step = face.getlength(ch) / S
        mid = x + step / 2
        slope = (curve(mid + 1) - curve(mid - 1)) / 2
        tile = Image.new("L", (60 * S, 60 * S), 0)
        ImageDraw.Draw(tile).text((30 * S, 40 * S), ch, font=face, fill=255, anchor="ms",
                                  stroke_width=stroke, stroke_fill=255)
        tile = tile.rotate(-math.degrees(math.atan(slope)), Image.BICUBIC, center=(30 * S, 30 * S))
        mask.paste(255, (round((mid - 30) * S), round((curve(mid) - 30) * S)), tile)
        x += step
    im.paste((255, 140, 222, 255), (0, 0), hard(mask.resize((320, 128), Image.BOX)))
    save(name, im)


def sleepy():
    """White scrawl over the fairy's portrait: the same pose without it is N15_00_0."""
    name = RU + "N15_01_0.DIV"
    im, bare = original(name), original(RU + "N15_00_0.DIV")
    px, bx = im.load(), bare.load()
    for y in range(80, 225):
        for x in range(45, 175):
            r, g, b, a = px[x, y]
            if a and min(r, g, b) > 225 and (not bx[x, y][3] or sum(px[x, y][:3]) - sum(bx[x, y][:3]) > 30):
                for i in range(x - 1, x + 2):
                    for j in range(y - 1, y + 2):
                        px[i, j] = bx[i, j]
    white = (255, 255, 255)
    m = word("Sleepy...", font("PatrickHand-Regular", 46), (150, 46), 48, 0.7)
    stamp(im, (m[1], m[1]), (107, 160), white)
    save(name, im)


# please-wait cards

def wait_cards():
    name = RU + "LO047.DIV"
    im = original(name)
    # the vertical brush column and its soft edge; the blossoms behind are all lighter than this
    ink = where(im, (147, 22, 174, 219), lambda r, g, b: (r * 3 + g * 6 + b) / 10 < 222, 2)
    heal(im, ink, grain=False)
    im = im.convert("RGB")
    face = font("LiberationSerif-Bold", 30)
    mask = Image.new("L", (320 * S, 240 * S), 0)
    pen = ImageDraw.Draw(mask)
    for text, y in (("Please wait", 106), ("a moment.", 142)):
        pen.text((142 * S, y * S), text, font=face, fill=255, anchor="ms")
    im.paste((8, 8, 8), (0, 0), mask.resize((320, 240), Image.LANCZOS))
    save(name, im.convert("RGBA"))

    name = RU + "LO048.DIV"
    im = original(name).convert("RGB")
    teal = im.getpixel((5, 5))
    for box in ((40, 40, 190, 82), (90, 80, 312, 122)):
        im.paste(teal, box)
    mask = Image.new("L", (320 * S, 240 * S), 0)
    pen = ImageDraw.Draw(mask)
    face = font("LilitaOne-Regular", 34)
    for text, x, y in (("Please wait", 54, 75), ("a moment", 138, 113)):
        pen.text((x * S, y * S), text, font=face, fill=255, anchor="ls")
    im.paste((247, 247, 247), (0, 0), mask.resize((320, 240), Image.LANCZOS))
    save(name, im.convert("RGBA"))


# captions and calligraphy

def caption():
    """The testimony heading, set like LL11 and LL12."""
    name = RU + "LL07.DIV"
    face = font("LiberationSerif-Bold", 16)
    text = "~ Chief Thales of Ifuree Village Speaks ~"
    width = face.getlength(text) / S
    wide = max(256, math.ceil(width) + 6)
    masks = []
    for stroke in (0, S):
        m = Image.new("L", (wide * S, 32 * S), 0)
        ImageDraw.Draw(m).text(((wide - width) / 2 * S, 21 * S), text, font=face, fill=255, anchor="ls",
                               stroke_width=stroke, stroke_fill=255)
        masks.append(m.resize((256, 32), Image.BOX))
    art = Image.composite(Image.new("RGB", (256, 32), (255, 255, 255)), Image.new("RGB", (256, 32), (8, 8, 8)),
                          masks[0]).convert("RGBA")
    art.putalpha(hard(masks[1]))
    save(name, art)


def narration():
    """Opening narration: white rounded handwriting in a thick grey rim, one strip per piece."""
    lines = ("In people's everyday lives,", "magic and swords", "live on: a tale of such a world......",
             "Here many kingdoms, free of great strife,", "existed side by side, and",
             "people, spread among towns and villages,", "each went about their own way of life.",
             "Our story begins in one of the small", "villages scattered all across the land.")
    face = font("PatrickHand-Regular", 15)
    for i, text in enumerate(lines):
        name = f"{RU}NE086_{i:02}.DIV"
        w, h = original(name).size
        l, t, r, b = face.getbbox(text)
        ink = Image.new("L", (r - l, h * S), 0)
        ImageDraw.Draw(ink).text((-l, 11.5 * S), text, font=face, fill=255, anchor="ls",
                                 stroke_width=1, stroke_fill=255)
        wide = min(w - 2, round(ink.width / S))
        mask = Image.new("L", (w, h), 0)
        mask.paste(ink.resize((wide, h), Image.BOX), ((w - wide) // 2, 0))
        out = Image.new("RGBA", (w, h))
        out.paste((132, 123, 123, 255), (0, 0), hard(mask, 70).filter(ImageFilter.MaxFilter(3)))
        out.paste((189, 189, 189, 255), (0, 0), hard(mask, 70))
        out.paste((255, 255, 255, 255), (0, 0), hard(mask, 120))
        save(name, out)


def calligraphy():
    navy = (24, 24, 49)
    for n, text in enumerate(("TRUE", "BODY", "BEAUTY")):
        name = f"{RU}NE078_{n}.DIV"
        w, h = original(name).size
        out = Image.new("RGBA", (w, h))
        m = word(text, font("KaushanScript-Regular", 44), (w - 3, 36), 4, 0.8, 0.3)
        stamp(out, (m[1], m[1]), (w / 2, h / 2), navy)
        save(name, out)

    name = RU + "NE078_3.DIV"                      # the signature seal: keep its frame
    im = original(name)
    ImageDraw.Draw(im).rectangle((13, 10, 66, 50), fill=(0, 0, 0, 0))
    orange, dark = (156, 74, 8), (99, 49, 8)
    m = word("Thales", font("KaushanScript-Regular", 28), (54, 36), 8, 0.6)
    stamp(im, (m[1], m[1]), (40, 30), orange)
    save(name, im)


if __name__ == "__main__":
    slips()
    lawn_signs()
    door_signs()
    banner()
    scream()
    here()
    boast()
    sleepy()
    wait_cards()
    caption()
    narration()
    calligraphy()
