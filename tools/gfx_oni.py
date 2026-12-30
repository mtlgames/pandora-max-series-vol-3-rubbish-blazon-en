"""ONI Zero trailer captions (ONIDATA.GRP): big serif pieces shown in sequence, series history, flash and flip cards.

    python -X utf8 tools/gfx_oni.py     rebuilds gfx/out/oni/
"""
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

from gfx import OUT, ROOT, original, png

PCK = "ONIDATA.GRP/ONI.PCK/"
SERIF, ROUND = "LiberationSerif-Bold", "LilitaOne-Regular"
WHITE, BLACK, GREY = (255, 255, 255, 255), (16, 16, 16, 255), (132, 132, 132, 255)

# 4年間の沈黙を破り、ゲーム業界を震撼させた / あの伝説のシリーズが、ここに復活!!  (ONE02_19 is "!!" and stays)
PIECES = ["After", "four", "years of", "total", "silence,",
          "the one", "that shook", "the game", "industry", "to its", "core,",
          "That", "legendary", "series", "returns", "at long", "last,", "fully", "REVIVED"]

HISTORY = {
    "03": ("1990", "ONI: Demon Ninja Chronicle"),
    "04": ("1992", "ONI II: Hidden Ninja Legend"),
    "05": ("1993", "ONI III: The Black Destroyer"),
    "06": ("1994", "ONI IV: Blood of the Demon God"),
    "07": ("1995", "ONI V: Heir of the Hidden Ninja"),
    "08": ("1994", "ONI: Advent of the Demon God"),
    "09": ("1996", "ONI: Advent in the Bakumatsu"),
}


def font(name, size):
    return ImageFont.truetype(str(ROOT / f"fonts/{name}.ttf"), size)


def word(text, name, size, fill, line=None, stroke=0):
    """The text cropped to its ink."""
    f = font(name, size)
    l, t, r, b = f.getbbox(text, stroke_width=stroke)
    im = Image.new("RGBA", (r - l, b - t))
    ImageDraw.Draw(im).text((-l, -t), text, font=f, fill=fill, stroke_width=stroke, stroke_fill=line)
    return im


def hard(im):
    im.putalpha(im.getchannel("A").point(lambda a: 255 if a >= 120 else 0))
    return im


def save(name, im):
    im.save(OUT / "oni" / png(name))


def blank(name):
    return Image.new("RGBA", original(name).size)


def big_news():
    for n, text in (("00", "BIG"), ("01", "NEWS")):
        name = f"{PCK}ONE{n}.DIV"
        # a yellow face over an olive drop to the lower right, as the brushed kanji have
        face = word(text, "Anton-Regular", 110, (255, 239, 0, 255), (16, 16, 0, 255), 3).resize((110, 92), Image.LANCZOS)
        side = Image.new("RGBA", face.size, (99, 90, 0, 255))
        side.putalpha(face.getchannel("A"))
        im = blank(name)
        for d in (5, 4, 3, 2, 1):
            im.alpha_composite(side, (3 + d, 34 + d))
        im.alpha_composite(face, (3, 34))
        save(name, hard(im))


def sentence():
    size, stretch, pad = 84, 1.3, 4
    f = font(SERIF, size)
    ascent, descent = f.getmetrics()
    for i, text in enumerate(PIECES):
        name = f"{PCK}ONE02_{i:02d}.DIV"
        line = Image.new("RGBA", (int(f.getlength(text)) + 2 * pad, ascent + descent + 2 * pad))
        ImageDraw.Draw(line).text((pad, pad), text, font=f, fill=WHITE, stroke_width=2, stroke_fill=BLACK)
        # pieces 10 is the end of the first sentence: left half only, like the original
        room = 124 if i == 10 else 244
        width = min(line.width, room)
        line = line.resize((width, round(line.height * stretch)), Image.LANCZOS)
        im = blank(name)
        base = 108  # one baseline for every piece
        x = (128 if i == 10 else 256) // 2 - width // 2
        im.alpha_composite(line, (x, base - round((pad + ascent) * stretch)))
        save(name, hard(im))


def history():
    for n, (year, title) in HISTORY.items():
        name = f"{PCK}ONE{n}.DIV"
        y = word(year, SERIF, 14, WHITE, GREY, 1)
        y = y.transform((y.width + 3, y.height), Image.AFFINE, (1, 0.22, -3, 0, 1, 0), Image.BICUBIC)
        t = word(title, SERIF, 19, WHITE, GREY, 2)
        width = min(t.width, 254 - y.width - 5)
        t = t.resize((width, t.height), Image.LANCZOS)
        im = blank(name)
        x = (256 - y.width - 5 - t.width) // 2
        base = 27
        im.alpha_composite(y, (x, base - y.height + 1))
        f = font(SERIF, 19)
        top = f.getbbox(title, stroke_width=2, anchor="ls")[1]
        im.alpha_composite(t, (x + y.width + 5, base + top))
        save(name, hard(im))


def centred(name, art, cx=None, cy=None):
    im = blank(name)
    cx, cy = cx or im.width // 2, cy or im.height // 2
    im.alpha_composite(art, (cx - art.width // 2, cy - art.height // 2))
    save(name, hard(im))


def fit(art, width, height=None):
    if art.width <= width and not height:
        return art
    return art.resize((min(art.width, width), height or art.height), Image.LANCZOS)


def sales():
    centred(PCK + "ONE10.DIV", fit(word("Series total", SERIF, 22, WHITE, GREY, 2), 118), cy=17)
    centred(PCK + "ONE11.DIV", fit(word("700,000", SERIF, 62, (255, 57, 0, 255), (74, 74, 74, 255), 3), 226, 56), cy=33)
    centred(PCK + "ONE12.DIV", fit(word("sold!!", SERIF, 27, WHITE, GREY, 2), 88), cy=16)
    centred(PCK + "ONE13.DIV", fit(word("Pandora Box presents!", SERIF, 21, WHITE, GREY, 2), 204), cy=24)
    centred(PCK + "ONE14.DIV", fit(word("A true Japanese-style RPG!!", SERIF, 27, WHITE, GREY, 2), 298, 36), cy=40)


def flips():
    """制作 決定 turn over into 今冬 降臨: each frame is our word squeezed as much as the original's is."""
    shadow = (16, 16, 16, 255)
    for card, before, after in (("16", "NOW IN", "COMING"), ("17", "THE WORKS", "THIS WINTER")):
        for frames, text, full in (((0, 1, 2), before, 0), ((4, 5, 6, 7), after, 7)):
            face = word(text, "Anton-Regular", 40, WHITE)
            face = face.resize((min(82, face.width * 24 // face.height), 24), Image.LANCZOS)
            art = Image.new("RGBA", (face.width + 3, face.height + 3))
            solid = Image.new("RGBA", face.size, shadow)
            solid.putalpha(face.getchannel("A"))
            for d in ((0, 1), (1, 0), (2, 1), (1, 2), (2, 2), (3, 3)):
                art.alpha_composite(solid, d)
            art.alpha_composite(face, (1, 1))
            fl, ft, fr, fb = original(f"{PCK}ONE{card}_{full:02d}.DIV").getbbox()
            for k in frames:
                name = f"{PCK}ONE{card}_{k:02d}.DIV"
                l, t, r, b = original(name).getbbox()
                w = max(1, round(art.width * (r - l) / (fr - fl)))
                h = max(1, round(art.height * (b - t) / (fb - ft)))
                im = blank(name)
                x = min(max((l + r - w) // 2, 0), im.width - w)
                im.alpha_composite(art.resize((w, h), Image.LANCZOS), (x, max(0, (t + b - h) // 2)))
                save(name, hard(im))


def flash_glow():
    """dummy.DIV: white letters that burn into a black halo (16-bit, so the halo can be smooth)."""
    name = PCK + "dummy.DIV"
    face = word("700,000", ROUND, 60, WHITE).resize((206, 46), Image.LANCZOS)
    mask = Image.new("L", original(name).size)
    mask.paste(face.getchannel("A"), ((mask.width - face.width) // 2, (mask.height - face.height) // 2))
    halo = mask.filter(ImageFilter.MaxFilter(13))
    light = mask.filter(ImageFilter.GaussianBlur(2.2)).point(lambda v: min(255, int(v * 1.25)))
    light = ImageChops.lighter(light, mask.point(lambda v: 255 if v > 200 else 0))
    alpha = halo.filter(ImageFilter.GaussianBlur(0.8)).point(lambda a: 255 if a >= 100 else 0)
    save(name, Image.merge("RGBA", (light, light, light, alpha)))


def flash_white():
    """ONE18: the same figure being swallowed by the white burst."""
    name = "ONIDATA.GRP/ONE18.DIV"
    im = original(name).copy()
    px = im.load()
    cx, cy, box = 154.5, 120, (44, 80, 276, 160)  # the burst's middle sits left of the screen's

    def inside(x, y):
        return box[0] <= x < box[2] and box[1] <= y < box[3]

    # the burst is round: repaint the old letters with the colour found at the same distance outside them
    rings = {}
    for y in range(240):
        for x in range(320):
            if not inside(x, y):
                rings.setdefault(round(((x - cx) ** 2 + (y - cy) ** 2) ** 0.5), []).append(px[x, y])
    colour = {r: sorted(v, key=sum)[len(v) // 2] for r, v in rings.items()}
    for y in range(box[1], box[3]):
        for x in range(box[0], box[2]):
            r = round(((x - cx) ** 2 + (y - cy) ** 2) ** 0.5)
            px[x, y] = colour[min(colour, key=lambda k: abs(k - r))] if r >= min(colour) else WHITE

    face = word("700,000", ROUND, 60, WHITE).resize((204, 48), Image.LANCZOS)
    mask = Image.new("L", im.size)
    mask.paste(face.getchannel("A"), (158 - face.width // 2, cy - face.height // 2))
    edge = ImageChops.subtract(mask.filter(ImageFilter.MaxFilter(5)), mask)
    fade = Image.new("L", im.size)
    fade.putdata([int(255 * min(1, max(0, (((x - cx) ** 2 + (y - cy) ** 2) ** 0.5 - 28) / 62)))
                  for y in range(240) for x in range(320)])
    im.paste(Image.new("RGBA", im.size, WHITE), (0, 0), mask)
    im.paste(Image.new("RGBA", im.size, (90, 90, 96, 255)), (0, 0), ImageChops.multiply(edge, fade))
    save(name, im)


def main():
    (OUT / "oni").mkdir(parents=True, exist_ok=True)
    big_news()
    sentence()
    history()
    sales()
    flips()
    flash_glow()
    flash_white()


if __name__ == "__main__":
    main()
