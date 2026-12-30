"""Sound effects lettered into the .ANI animations of TGRAPH.GRP, frame by frame.

    python -X utf8 tools/gfx_sounds.py     rebuilds gfx/out/sounds/ and gfx/sounds.tsv
"""
from collections import Counter

from PIL import Image, ImageChops, ImageDraw, ImageFilter

from gfx import COLUMNS, OUT, ROOT, original, png
from gfx_teasers import HAND, NARROW, WHITE, blank, kept, mask_where, sfx

ROWS = []


def frame(anim, i):
    return f"TGRAPH.GRP/{anim}_0.ANI#{i}"


def done(name, im, jp, en, note="-", rects="all"):
    im.save(OUT / "sounds" / png(name))
    ROWS.append([name, jp, en, rects, "", "", "", "", "", note])


def splash_sound():
    """ざっ, then ざっぽ: the splash and the trailing dots are the original's."""
    for anim in ("KT001", "KK004"):
        for i, (jp, en) in enumerate((("ざっ", "KER"), ("ざっぽ", "KER-SPLOOSH"), ("ざっぽ・・・", "KER-SPLOOSH..."))):
            name = frame(anim, i)
            was = original(name)
            letter = mask_where(was, (0, 0, *was.size),
                                lambda p: p[3] and (p[:3] == (181, 0, 140) or p[:3] == (57, 255, 0)))
            if i == 2:
                ImageDraw.Draw(letter).rectangle((133, 36, 159, 72), fill=0)
            im = was.copy()
            im.paste((0, 0, 0, 0), (0, 0), letter)
            edge = [("39ff00", 2.5)]
            sfx(im, [("KER-" if i else "KER", 26 if i else 24, 27 + 2, 46 if i else 40, 36, 8)], "b5008c", edge)
            if i:
                sfx(im, [("SPLOOSH", 93, 26, 80, 36, -3)], "b5008c", edge)
            done(name, im, jp, en, "splash and dots kept")


def hop_up():
    name = frame("KK001", 0)
    im = Image.open(OUT / "reused" / png("TGRAPH.GRP/KK001_0.DIV")).convert("RGBA")
    done(name, im, "すく", "Hop|Up!", "same picture as KK001_0.DIV")


def smooches():
    """ちう pairs appear three, then six, then ten; each becomes one smooch along the same slant."""
    spots = {"a": (87, 54, -66), "b": (35, 97, -36), "c": (143, 91, -108), "d": (56, 32, -68), "e": (67, 77, -30),
             "f": (136, 45, -78), "g": (21, 48, -50), "h": (106, 25, -68), "i": (174, 34, -100), "j": (118, 77, -105)}
    for i, shown in enumerate(("abc", "abcdef", "abcdefghij")):
        im = blank(frame("KK002", i))
        for key in shown:
            x, y, turn = spots[key]
            sfx(im, [("smooch", x, y, 45, 14, turn)], "ff0000", [("ffd600", 1.8)], weight=0.1, track=0.1)
        done(frame("KK002", i), im, "ちう" * len(shown), " ".join(["smooch"] * len(shown)))


def unletter(was):
    """The splash without its blue letters and their white rims: each hole takes the commonest colour around it."""
    blue = mask_where(was, (0, 0, *was.size), lambda p: p[3] and p[2] > 180 and p[1] < 90)
    hole = blue.filter(ImageFilter.MaxFilter(9))
    im = was.copy()
    px = im.load()
    w, h = im.size
    todo = {(x, y) for y in range(h) for x in range(w) if hole.getpixel((x, y))}
    filled = set(todo)
    while todo:
        step = {}
        for x, y in todo:
            near = [px[a, b] for a in (x - 1, x, x + 1) for b in (y - 1, y, y + 1)
                    if 0 <= a < w and 0 <= b < h and (a, b) not in todo]
            if near:
                step[x, y] = Counter(near).most_common(1)[0][0]
        for at, colour in step.items():
            px[at] = colour if colour[3] else (0, 0, 0, 0)
        todo -= step.keys()
    # close the splash's white rim where a letter had covered it
    clear = im.getchannel("A").point(lambda a: 0 if a else 255).filter(ImageFilter.MaxFilter(5)).load()
    for x, y in filled:
        if px[x, y][3] and clear[x, y]:
            px[x, y] = WHITE
    return im


def big_splash():
    words = (("Ker-", 68, 32, 66, 42, 12), ("SPLA", 119, 69, 92, 44, -6), ("SHHH!", 168, 126, 110, 48, -12))
    for i, (jp, en) in enumerate((("ど", "Ker-"), ("どばっ", "Ker-|SPLA"), ("どばっしゃあ", "Ker-|SPLA|SHHH!"))):
        name = frame("KK003", i)
        im = unletter(original(name))
        for word in words[:i + 1]:
            sfx(im, [word], "0000ff", [("ffffff", 3)])
        done(name, im, jp, en, "builds up over three frames; splash restored under the letters")


def slap():
    for i, (x, y) in enumerate(((108, 41), (24, 55))):
        name = frame("KK011", i)
        im = sfx(blank(name), [("Thwap!", x, y, 76, 22, -70)], "ff5a00", [("00085a", 2.6)])
        done(name, im, "ぺしく", "Thwap!")


def boing():
    name = frame("KK017", 0)
    im = kept(name, [(151, 26, 170, 79)])
    sfx(im, [("BOING", 193.5, 54, 92, 30, -80)], "ffbd29", [("00395a", 3)])
    done(name, im, "びょん", "BOING", "motion strokes kept")
    name = frame("KK017", 1)
    im = kept(name, [(49, 26, 76, 96), (151, 26, 170, 79)])
    sfx(im, [("BOING", 26, 55, 94, 30, -99)], "ffbd29", [("00395a", 3)])
    sfx(im, [("BOING", 193.5, 54, 92, 30, -80)], "ffbd29", [("00395a", 3)])
    done(name, im, "びょん びょん", "BOING BOING", "motion strokes kept")


def yay():
    for i in range(2):
        name = frame("KK024", i)
        im = sfx(blank(name), [("Yay", 25, 21, 44, 29, -8)], "ffffff", [("f74a5a", 3)])
        if i:
            sfx(im, [("Yay", 99, 34, 56, 28, -48)], "ffffff", [("f74a5a", 3)])
        done(name, im, "うき うき" if i else "うき", "Yay Yay" if i else "Yay", "same word as Vol. 5")


def crunch_gulp():
    for i in range(2):
        name = frame("KK041", i)
        im = sfx(blank(name), [("CRUNCH", 9, 18, 35, 17, -90)], "0000ff", [("ffffff", 1)], NARROW, 0, 0.1)
        if not i:
            sfx(im, [("GULP", 53, 17, 32, 16, -84)], "0000ff", [("ffffff", 1)], NARROW, 0, 0.1)
        done(name, im, "ざく" if i else "ざく ごく", "CRUNCH" if i else "CRUNCH GULP")


def bwoing():
    edge = [("ffffff", 2.6)]
    name = frame("KK048", 0)
    im = kept(name, [(0, 85, 128, 96)])
    sfx(im, [("Bwoing", 15, 63, 44, 20, -100)], "7b528c", edge)
    sfx(im, [("Bwoing", 111, 63, 44, 20, -76)], "7b528c", edge)
    done(name, im, "ぽよん ぽよん", "Bwoing Bwoing", "curls kept")
    name = frame("KK048", 1)
    im = kept(name, [(26, 27, 42, 74), (80, 27, 94, 74)])
    sfx(im, [("Bwoing", 13, 36, 68, 21, -94)], "7b528c", edge)
    sfx(im, [("Bwoing", 112, 36, 68, 21, -81)], "7b528c", edge)
    done(name, im, "ぽよん ぽよん", "Bwoing Bwoing", "motion strokes kept")


def drag():
    for i in range(2):
        name = frame("KK058", i)
        im = sfx(blank(name), [("Drag", 28, 26, 52, 28, -28)], "f75a10", [("00ff00", 3)])
        if i:
            sfx(im, [("Drag", 62, 68, 52, 28, -20)], "f75a10", [("00ff00", 3)])
        done(name, im, "ズリ ズリ" if i else "ズリ", "Drag Drag" if i else "Drag")


def disco_badge():
    for i, (x, y) in enumerate(((39, 35), (38, 37))):
        name = frame("BU042", i)
        was = original(name)
        box = (x - 18, y - 9, x + 18, y + 10)
        blue = (99, 148, 181, 255)
        # pale pixels are the old letters and their soft edges
        letters = mask_where(was, box, lambda p: p[0] > 112 and p[2] > 160 and p[1] > 155)
        im = was.copy()
        im.paste(blue, (0, 0), letters)
        sfx(im, [("DISCO", x, y, 32, 12, -3)], "ffffff", name=NARROW, weight=0.1, track=0.08)
        done(name, im, "デスコ", "DISCO", "badge", f"{box[0]},{box[1]},36,19")


def disco_sign():
    for i in range(2):
        name = frame("LO004", i)
        was = original(name)
        im = was.copy()
        box = (119, 22, 209, 51)
        yellow = (255, 255, 0, 255)
        # the letters are olive and grey-green on the yellow board
        old = mask_where(was, box, lambda p: p[2] > 20 or p[1] < 235)
        im.paste(yellow, (0, 0), old)
        shade = Image.new("RGBA", im.size)
        sfx(shade, [("DISCO", 166, 38, 84, 25, 0)], "949452", track=0.08)
        im.alpha_composite(shade)
        sfx(im, [("DISCO", 164.5, 36.5, 84, 25, 0)], "bdbd39", track=0.08)
        done(name, im, "デスコ", "DISCO", "sign over the door", "119,22,90,29")


def stare_bubble():
    for i in range(2):
        name = frame("MI013", i)
        was = original(name)
        white = mask_where(was, (36, 0, 79, 23), lambda p: p[3] and min(p[:3]) > 230)
        inside = white.filter(ImageFilter.MaxFilter(7)).filter(ImageFilter.MinFilter(7))
        ink = ImageChops.subtract(inside, white)
        im = was.copy()
        im.paste(WHITE, (0, 0), ink)
        sfx(im, [("Stare~", 56.5, 10.5, 31, 13, 0)], "080873", name=NARROW, weight=0, track=0.12)
        done(name, im, "じ～～", "Stare~","speech bubble; same sound as KK090", "36,0,43,23")


def swing():
    for i, (x, y, turn, box) in ((0, (21, 22, -52, "0,0,52,52")), (2, (124, 23, 50, "96,0,48,52"))):
        name = frame("NO004", i)
        was = original(name)
        # the lettering: pieces that do not touch the bear, and its green and white where it does
        solid = was.getchannel("A").point(lambda a: 255 if a else 0)
        ImageDraw.floodfill(solid, (73, 70), 128)
        x0, y0, w, h = map(int, box.split(","))
        old = ImageChops.lighter(solid.point(lambda a: 255 if a == 255 else 0),
                                 mask_where(was, (x0, y0, x0 + w, y0 + h),
                                            lambda p: p[3] and (p[1] > p[0] + 25 or min(p[:3]) > 215)))
        im = was.copy()
        im.paste((0, 0, 0, 0), (0, 0), old)
        art = sfx(Image.new("RGBA", im.size), [("Swing!", x, y, 46, 17, turn)], "088c42", [("ffffff", 2)])
        art.alpha_composite(im)  # the bear stays in front
        done(name, art, "ぶんっ", "Swing!", "-", box)


def frog_bubbles():
    for anim in ("KE011", "KE012", "KE015", "KE016"):
        for i, y in enumerate((23, 23) if anim in ("KE011", "KE012") else (28, 28)):
            name = frame(anim, i)
            was = original(name)
            top = y - 11
            white = mask_where(was, (3, top, 55, y + 13), lambda p: p[3] and min(p[:3]) > 248)
            inside = white.filter(ImageFilter.MaxFilter(7)).filter(ImageFilter.MinFilter(7))
            # any grey is a soft edge of the old letters; the frog itself has little blue or less green
            ink = ImageChops.multiply(ImageChops.subtract(inside, white), mask_where(
                was, (6, top, 50, y + 11), lambda p: p[1] < 250 and not (p[1] > 140 and p[2] < 80)))
            im = was.copy()
            im.paste(WHITE, (0, 0), ink)
            sfx(im, [("Mmrph", 28, y, 38, 12, -9)], "101010", name=HAND, weight=0.15)
            done(name, im, "んもももも", "Mmrph", "speech bubble; same word as KK036", f"3,{top},52,24")


def main():
    (OUT / "sounds").mkdir(parents=True, exist_ok=True)
    splash_sound()
    hop_up()
    smooches()
    big_splash()
    slap()
    boing()
    yay()
    crunch_gulp()
    bwoing()
    drag()
    disco_badge()
    disco_sign()
    stare_bubble()
    swing()
    frog_bubbles()
    out = ["\t".join(COLUMNS)] + ["\t".join(r) for r in ROWS]
    (ROOT / "gfx/sounds.tsv").write_text("\n".join(out) + "\n", encoding="utf-8", newline="\n")
    print(len(ROWS), "rows")


if __name__ == "__main__":
    main()
