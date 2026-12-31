"""Catch! and Shisha no Yobu Yakata trailer pieces, the developer roundtable's pictures, and the Gocha Chill
episode "Chill-chan Gets Lost" (title letters and sound effects).

    python -X utf8 tools/gfx_teasers.py     rebuilds gfx/out/teasers/ and gfx/teasers.tsv
"""
import math
from collections import Counter

from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

from gfx import COLUMNS, OUT, ROOT, original, png

ROUND, BRUSH, HAND, SCRIPT = "LilitaOne-Regular", "Knewave-Regular", "PatrickHand-Regular", "KaushanScript-Regular"
NARROW, SERIF = "LiberationSansNarrow-Bold", "LiberationSerif-Bold"
WHITE = (255, 255, 255, 255)
ROWS = []


def done(name, im, jp, en, note="-"):
    im.save(OUT / "teasers" / png(name))
    ROWS.append([name, jp, en, "all", "", "", "", "", "", note])


def keep(name, jp, en, why):
    ROWS.append([name, jp, en, "all", "", "", "", "", "", f"keep: {why}"])


def font(name, size):
    return ImageFont.truetype(str(ROOT / f"fonts/{name}.ttf"), round(size))


def rgb(code):
    return tuple(bytes.fromhex(code))


def rgba(code):
    return rgb(code) + (255,)


def hard(im, at=120):
    im.putalpha(im.getchannel("A").point(lambda a: 255 if a >= at else 0))
    return im


def blank(name):
    return Image.new("RGBA", original(name).size)


def word(text, name, size, fill, line=None, stroke=0):
    """The text cropped to its ink."""
    f = font(name, size)
    l, t, r, b = f.getbbox(text, stroke_width=stroke)
    im = Image.new("RGBA", (r - l, b - t))
    ImageDraw.Draw(im).text((-l, -t), text, font=f, fill=fill, stroke_width=stroke, stroke_fill=line)
    return im


def squeeze(art, width, height=None):
    """No wider than width; a given height stretches."""
    w, h = min(art.width, width), height or art.height
    return art if (w, h) == art.size else art.resize((w, h), Image.LANCZOS)


def put(im, art, cx, cy):
    im.alpha_composite(art, (round(cx - art.width / 2), round(cy - art.height / 2)))


def luma(p):
    return (p[0] * 3 + p[1] * 6 + p[2]) // 10


def inpaint(im, mask):
    """Fills the masked pixels from the ring around them, inwards."""
    px, w, h = im.load(), im.width, im.height
    todo = {(x, y) for y in range(h) for x in range(w) if mask.getpixel((x, y))}
    while todo:
        step = {}
        for x, y in todo:
            near = [px[a, b] for a in (x - 1, x, x + 1) for b in (y - 1, y, y + 1)
                    if 0 <= a < w and 0 <= b < h and (a, b) not in todo]
            if len(near) >= 2:
                step[x, y] = tuple(sum(c) // len(near) for c in zip(*near))
        if not step:
            break
        for k, v in step.items():
            px[k] = v
        todo -= step.keys()
    return im


def mask_where(im, box, test):
    m = Image.new("L", im.size)
    px, mp = im.load(), m.load()
    for y in range(box[1], box[3]):
        for x in range(box[0], box[2]):
            if test(px[x, y]):
                mp[x, y] = 255
    return m


# ---- Catch! ---------------------------------------------------------------------------------------------------------

GIRLS = [("02", "本間あゆり", "Ayuri Honma", "0094e7"), ("03", "瀬戸えりか", "Erika Seto", "00b531"),
         ("04", "岩清水ひなた", "Hinata Iwashimizu", "5a0010"), ("05", "澤しおり", "Shiori Sawa", "c62963"),
         ("06", "日比野まこと", "Makoto Hibino", "ef8400"), ("07", "市松ちづる", "Chizuru Ichimatsu", "424242"),
         ("08", "雪白やよい", "Yayoi Yukishiro", "840031"), ("09", "しずく", "Shizuku", "29ad6b")]


def names():
    """Upright columns of kana become names read from top to bottom, one size for all."""
    size = 26
    while max(word(n, ROUND, size, WHITE, WHITE, 2).width for _, _, n, _ in GIRLS) > 188:
        size -= 1
    for n, jp, en, colour in GIRLS:
        name = f"CATCH_Y.GRP/CY{n}.DIV"
        art = word(en, ROUND, size, rgba(colour), WHITE, 2).transpose(Image.ROTATE_270)
        l, t, r, b = original(name).getbbox()
        im = blank(name)
        put(im, art, (l + r) / 2, min(max((t + b) / 2, art.height / 2 + 1), 191 - art.height / 2))
        done(name, hard(im), jp, en, "read downwards")


def pink_captions():
    for n, jp, en, width in (("00", "魅力的な", "Charming", 110), ("01", "女性キャラクター達", "female characters", 260)):
        name = f"CATCH_Y.GRP/CY{n}.DIV"
        size = original(name).size
        art = squeeze(word(en, ROUND, 34, rgba("ff9cef"), rgba("730000"), 3), width)
        glow = Image.new("L", size)
        glow.paste(art.getchannel("A"), ((size[0] - art.width) // 2, (size[1] - art.height) // 2))
        glow = glow.filter(ImageFilter.MaxFilter(3)).filter(ImageFilter.GaussianBlur(1.6))
        im = Image.new("RGBA", size, WHITE)
        im.paste(Image.new("RGBA", size, rgba("942931")), (0, 0), glow)
        put(im, art, size[0] / 2, size[1] / 2)
        done(name, im, jp, en, "with CY00/CY01: 魅力的な女性キャラクター達")


def school_captions():
    lines = [("0", "なんなんだこの学校は？", "What is up with this school?", "left", 262),
             ("1", "あゆりちゃんとのバラ色の学園生活", "A rosy school life with Ayuri-chan", "center", 304),
             ("2", "どうなっちゃうんだ～!?", "What's gonna happen to me~!?", "right", 280)]
    for n, jp, en, align, width in lines:
        name = f"CATCH_Y.GRP/CYOKC_{n}.DIV"
        l, t, r, b = original(name).getbbox()
        f = font(NARROW, 34)
        line = Image.new("RGBA", (round(f.getlength(en)) + 8, 48))
        pen = ImageDraw.Draw(line)
        x = 4
        parts = [(en, WHITE, "101010")]
        if "Ayuri" in en:
            head = en[:en.index("Ayuri")]
            parts = [(head, WHITE, "101010"), ("Ayuri-chan", rgba("ff0000"), "5a0000")]
        for text, fill, edge in parts:
            pen.text((x, 36), text, font=f, fill=fill, stroke_width=2, stroke_fill=rgba(edge), anchor="ls")
            x += f.getlength(text)
        line = line.crop(line.getbbox())
        line = squeeze(line, width, b - t)
        im = blank(name)
        at = {"left": l, "right": r - line.width, "center": (320 - line.width) // 2}[align]
        im.alpha_composite(line, (max(2, min(at, 318 - line.width)), t))
        done(name, hard(im), jp, en)


def coming_soon():
    """Three frames of one wobbling hand-written line; the heart stays."""
    for k in range(3):
        name = f"CATCH_Y.GRP/CYOKO1_{k}.DIV"
        was = original(name)
        im = blank(name)
        im.alpha_composite(was.crop((97, 0, 112, 24)), (97, 0))
        f = font(HAND, 18)
        text = "Coming Soon"
        x = (97 - f.getlength(text) - len(text)) / 2
        pen = ImageDraw.Draw(im)
        for i, ch in enumerate(text):
            dy = ((i + k) % 3 == 0) - ((i + k) % 3 == 1) if k else 0
            pen.text((x, 18 + dy), ch, font=f, fill=WHITE, stroke_width=2, stroke_fill=rgba("737373"), anchor="ls")
            x += f.getlength(ch) + 1
        done(name, hard(im), "近・日・発・売", "Coming Soon", "wobbles over three frames")


def name_tag():
    name = "CATCH_Y.GRP/CN02.DIV"
    im = original(name).copy()
    m = mask_where(im, (72, 117, 119, 138), lambda p: p[3] and luma(p) < 150)
    inpaint(im, m.filter(ImageFilter.MaxFilter(3)))
    art = squeeze(word("Iwashimizu", HAND, 14, rgba("181018")), 44)
    put(im, art.rotate(-3, Image.BICUBIC, expand=True), 95, 128)
    done(name, im, "岩清水", "Iwashimizu", "name tag on the gym shirt")


# ---- trailer cards ----------------------------------------------------------------------------------------------------

def trailer_cards():
    name = "DKGD.BIN/Y0012.TIM"
    im = blank(name)
    for i, text in enumerate(("A very special terror,", "delivered right to your door...")):
        art = squeeze(word(text, SERIF, 22, rgba("dedede"), rgba("080808"), 2), 250, 25)
        put(im, art, 164, 17 + 27 * i)
    done(name, hard(im), "あなたの元にとっておきの恐怖を…", "A very special terror,|delivered right to your door...")

    name = "SIGRAPHY.GRP/YMOJI12.DIV"
    im = blank(name)
    put(im, squeeze(word("Stew", SCRIPT, 22, rgba("ffffde")), 76, 21), 40, 11.5)
    done(name, hard(im, 100), "シチュー", "Stew")

    name = "SIGRAPHY.GRP/YMOJI23.DIV"
    im = blank(name)
    put(im, squeeze(word("Now on sale!", SCRIPT, 25, WHITE, rgba("292929"), 2), 200), 98, 16)
    done(name, hard(im), "絶賛発売中", "Now on sale!")

    name = "SIGRAPHY.GRP/YMOJI24.DIV"
    im = blank(name)
    for i, text in enumerate(("List", "price")):
        put(im, squeeze(word(text, SCRIPT, 13, WHITE, rgba("101010"), 1), 34), 17 + 2 * i, 8 + 13 * i)
    put(im, squeeze(word("1,980 yen", SCRIPT, 25, WHITE, rgba("101010"), 1), 98, 27), 86, 14.5)
    done(name, hard(im), "標準価格 1,980円", "List price 1,980 yen")


# ---- Vol. 2's title: 死者の呼ぶ館 is "Shisha no Yobu Yakata" -------------------------------------------------------------

TITLE, MEANING = "Shisha no Yobu Yakata", "The Mansion Where the Dead Call"
RED, DEEP, SHADE = (222, 0, 41, 255), (115, 0, 16, 255), (16, 16, 16, 255)


def shadowed(im, art, cx, cy, drop):
    shade = Image.new("RGBA", art.size, SHADE)
    shade.putalpha(art.getchannel("A"))
    put(im, shade, cx + drop, cy + drop)
    put(im, art, cx, cy)


def title_logo():
    """The house behind the title is rebuilt from what shows of it, then the English title goes over it."""
    name = "SIGRAPHY.GRP/SISHALG.DIV"
    was = original(name)
    old = was.load()
    house = Image.new("L", was.size)
    ImageDraw.Draw(house).polygon(
        [(122, 40), (140, 30), (152, 30), (163, 19), (171, 26), (176, 22), (180, 15), (185, 22), (190, 19),
         (194, 19), (194, 23), (204, 25), (204, 66), (194, 82), (132, 82), (122, 66)], fill=255)
    inside = house.load()
    im = Image.new("RGBA", was.size, WHITE)
    px = im.load()
    walls = [(15, 33), (54, 41), (68, 150), (82, 255)]  # dark, fading into the white ground below
    for y in range(15, 83):
        (a, u), (b, v) = next((p, q) for p, q in zip(walls, walls[1:]) if y <= q[0])
        level = round(u + (v - u) * (y - a) / (b - a))
        for x in range(122, 205):
            if inside[x, y]:
                c = old[x, y]
                seen = y < 50 and x > 164 and max(c[:3]) - min(c[:3]) < 12 and c[0] < 250
                px[x, y] = c if seen else (level, level, level, 255)
    for x in range(132, 198, 11):
        for y in range(34, 58):
            if inside[x, y]:
                px[x, y] = px[x + 1, y] = (74, 74, 74, 255)
    for text, y in (("Shisha no", 25), ("Yobu Yakata", 66)):
        art = squeeze(word(text, "PermanentMarker-Regular", 37, RED, DEEP, 2), 250, 39)
        shadowed(im, art, 160, y, 3)
    put(im, squeeze(word(MEANING, SERIF, 16, SHADE), 260), 160, 98)
    done(name, im, "死者の呼ぶ館", f"{TITLE}|{MEANING}", "Vol. 2 title logo")


def title_thumbnails():
    """The two small cards of the same game (colour, and greyed); too narrow for the subtitle."""
    for n, grey in ((1, False), (9, True)):
        name = f"LBSO.BIN/YOKOKUP.FUS#{n}"
        im = original(name).copy()
        px = im.load()
        start = [sorted(px[x, 45][c] for x in range(3, 57))[27] for c in range(3)]
        for y in range(46, 86):
            t = min(1.0, (y - 45) / 24)
            for x in range(2, 58):
                px[x, y] = tuple(round(s + (255 - s) * t) for s in start) + (255,)
        ink, edge = ((52, 46, 40, 255), (16, 14, 12, 255)) if grey else ((198, 0, 24, 255), (24, 0, 0, 255))
        for text, size, y in (("Shisha no", 11, 47), ("Yobu", 12, 57), ("Yakata", 13, 67)):
            put(im, squeeze(word(text, NARROW, size, ink, edge, 1), 53), 30, y)
        done(name, im, "死者の呼ぶ館", TITLE, "Vol. 2 title card")


# ---- developer roundtable------------------------------------------------------------------------------------------------

def placards():
    """Three hand-lettered cards: 座 談 会."""
    name = "RUTALK.GRP/LO073.TIM"
    im = original(name).copy()
    dark = lambda p: luma(p) < 140 and p[0] - p[2] < 26
    ink = mask_where(im, (20, 6, 300, 93), dark)  # the girl's black hair begins below
    ink = ImageChops.lighter(ink, mask_where(im, (36, 93, 52, 99), dark)).filter(ImageFilter.MaxFilter(5))
    # the cards' red-brown rims stay
    edges = Image.new("L", im.size)
    for card in ([(21, 28), (90, 10), (108, 76), (36, 92)], [(128, 8), (200, 15), (193, 84), (124, 78)],
                 [(231, 13), (302, 30), (286, 95), (217, 80)]):
        ImageDraw.Draw(edges).line(card + card[:1], fill=255, width=5)
    rim = mask_where(im, (20, 6, 310, 99), lambda p: p[0] - p[2] >= 30 and luma(p) < 170)
    inpaint(im, ImageChops.subtract(ink, ImageChops.multiply(rim, edges)))
    for text, cx, cy, turn, width in (("ROUND", 65, 51, 14, 72), ("TABLE", 162, 46, -4, 66), ("TALK", 259, 55, -13, 66)):
        art = squeeze(word(text, "PermanentMarker-Regular", 30, rgba("424242")), width, 30)
        put(im, art.rotate(turn, Image.BICUBIC, expand=True), cx, cy)
    done(name, im, "座談会", "ROUND|TABLE|TALK")


def body_beautiful():
    name = "RUTALK.GRP/TG004.TIM"
    im = original(name).copy()
    navy = mask_where(im, (0, 30, 160, 96), lambda p: p[2] > p[0] + 18 and p[2] > 55 and luma(p) < 120)
    inpaint(im, navy.filter(ImageFilter.MaxFilter(3)))
    for text, cx, cy in (("Body", 66, 55), ("Beautiful", 82, 80)):
        art = squeeze(word(text, SCRIPT, 28, rgba("18214a"), rgba("fff7e7"), 1), 130)
        put(im, art.rotate(5, Image.BICUBIC, expand=True), cx, cy)
    done(name, im, "肉体美", "Body|Beautiful", "the artist's red seal stays")


# screenshot: (where each Japanese row ends, speaker, what is said, highlighted words)
BOXES = {
    "002": ([50, 116, 143], "Alfred", "\"If my heart is pounding so, it is because your beautiful eyes have taken me prisoner.\"", ""),
    "003": ([50, 63, 119, 85], "Alfred", "\"WHY, YOUUU!!!! One lousy year and you forget your cute little brother's face!?\"", ""),
    "005_1": ([37, 63, 68], "Thales", "\"I've been waiting for you, Alfred!\"", ""),
    "006_1": ([45, 61], "??? #1", "\"Heh heh heh.\"", ""),
    "010": ([59, 61], "Phorkyas", "\"Ch-Chief...\"", ""),
    "012": ([50, 85], "Alfred", "\"Awww yeah!!\"", ""),
    "012_1": ([116, 83, 76, 116], "", "\"Nobody can stop my passion for the ladies!! Irisha? Ha! I'm not scared of herrr~~~!!\"", ""),
    "014": ([50, 79], "Alfred", "\"S-Stein...?\"", ""),
    "016": ([50, 77], "Alfred", "\"I-I'm gonna dieee!\"", ""),
    "017": ([66], "", "......I'm so lonely.", ""),
    "018": ([26, 120, 136], "Fairy", "\"Look, you. When you ask a lady's name, aren't you supposed to give your own first?\"", ""),
    "019": ([26, 138, 123, 108], "Prill", "\"I'm talking to you through a Dragon Scale, so you can't see me! Never mind that, Chibi is...!!\"", "Dragon Scale"),
    "020": ([47, 117], "Waitress", "\"Please, stay as long as you like.\"", ""),
    "021": ([49, 82, 82], "Alfred", "\"You could've left out the 'cleverer than you' part!\"", ""),
    "022": ([44, 101, 84, 86], "Terrius", "\"Ha ha ha, I'm joking, just joking. Of course I remember you. You're my little brother.........\u25c7\"", ""),
    "024": ([109, 77, 126, 57], "", "Picking a fight with yours truly? You guys have got some nerve. You'll get your fight, any time you want it!!\"", ""),
    "025": ([37, 131, 65], "Thales", "\"All right! Next, off you go to the Cave of Delusion!\"", "Cave of Delusion!"),
    "026": ([82, 141], "", "If we team up here, I get to live with that knockout body....", ""),
    "026_1": ([50, 57], "Alfred", "\"Hmmm...\"", ""),
    "030": ([50, 51], "Alfred", "\"Gwehhh!\"", ""),
    "032": ([38, 103], "Stein", "\"It's fried eggs and toast.\"", ""),
    "034": ([48, 117, 79], "Viktor", "\"Well done, all of you, for making it this far. Allow me to commend you.\"", ""),
    "034_1": ([48, 121, 131], "Viktor", "\"Ha ha ha, and what proof have you to make such a claim?\"", ""),
    "034_2": ([150, 117, 126, 81], "", "What is more, you've come all this way in without my permission, so you're criminals. You couldn't complain if I cut you down here and now.\"", ""),
}
PITCH = 9


def wrap(text, f, width):
    lines = [""]
    for w in text.split(" "):
        trial = (lines[-1] + " " + w).strip()
        indent = 4 if len(lines) > 1 and text.startswith("\"") else 0
        if f.getlength(trial) + indent <= width or not lines[-1]:
            lines[-1] = trial
        else:
            lines.append(w)
    return lines


def gold(p):
    return p[0] > 110 and p[1] > 100 and p[2] < 70


def screenshots():
    for key, (ends, who, said, loud) in BOXES.items():
        name = f"RUTALK.GRP/TG{key}.TIM"
        im = original(name).copy()
        soft = im.convert("L").filter(ImageFilter.MedianFilter(7)).load()
        px = im.load()
        mask = Image.new("L", im.size)
        mp = mask.load()
        for row, end in enumerate(ends):
            for y in range(77 + PITCH * row, 87 + PITCH * row):
                for x in range(8, min(end + 4, 153)):
                    if y < 113 and not gold(px[x, y]) and (luma(px[x, y]) - soft[x, y] > 22 or
                                    (luma(px[x, y]) > 165 and luma(px[x, y]) - soft[x, y] > 8)):
                        mp[x, y] = 255
        # the drop shadow hugs the letters: take every darker pixel beside them as well
        near = mask.filter(ImageFilter.MaxFilter(3)).load()
        grown = mask.copy()
        gp = grown.load()
        for y in range(113):  # the box's gold rim begins below
            for x in range(im.width):
                if near[x, y] and not (y > 108 and gold(px[x, y])) and(mp[x, y] or luma(px[x, y]) < soft[x, y] + 12):
                    gp[x, y] = 255
        icon = None
        if key == "017":
            icon = im.crop((66, 77, 74, 86))
            ImageDraw.Draw(grown).rectangle((66, 77, 73, 85), fill=255)
        inpaint(im, grown)
        if key == "012_1":  # TG012 shows the same box with nothing written low down: take its clean art
            box = (10, 104, 148, 112)
            im.paste(original("RUTALK.GRP/TG012.TIM").crop(box), box[:2])

        size = 10
        while True:
            f = font(NARROW, size)
            lines = wrap(said, f, 141)
            if len(lines) + bool(who) <= 4 or size <= 8:
                break
            size -= 1
        if len(lines) + bool(who) > 4:
            raise ValueError(f"{key}: {lines}")
        lines = ([who] if who else []) + lines
        pen = ImageDraw.Draw(im)
        for row, text in enumerate(lines):
            x = 9 + (4 if said.startswith("\"") and row > bool(who) else 0)
            y = 85 + PITCH * row
            pen.text((x + 1, y + 1), text, font=f, fill=(16, 16, 16, 255), anchor="ls")
            pen.text((x, y), text, font=f, fill=(239, 239, 239, 255), anchor="ls")
            at = text.find(loud) if loud else -1
            if at >= 0:
                pen.text((x + f.getlength(text[:at]), y), loud, font=f, fill=(247, 231, 66, 255), anchor="ls")
        end = x + f.getlength(lines[-1])
        if icon:
            im.paste(icon, (round(end) + 1, 77 + PITCH * (len(lines) - 1)))
        elif end < 147:  # the little "more" mark after the last word
            pen.polygon([(end + 2, y - 4), (end + 6, y - 4), (end + 4, y - 1)], fill=(181, 181, 181, 255))
        done(name, im, "the dialogue box of the screenshot", (who + "|" if who else "") + said,
             "script English of the same line, box redrawn")


def help_panel():
    name = "RUTALK.GRP/ZAHELP.TIM"
    im = original(name).copy()
    soft = im.convert("L").filter(ImageFilter.MedianFilter(7)).load()
    m = Image.new("L", im.size)
    for y in range(2, 22):
        for x in range(4, 116):
            if luma(im.getpixel((x, y))) < soft[x, y] - 16:
                m.putpixel((x, y), 255)
    inpaint(im, m.filter(ImageFilter.MaxFilter(3)))
    pen = ImageDraw.Draw(im)
    f = font(NARROW, 11)
    dark = (16, 8, 8, 255)
    pen.text((60, 10), "START button: Exit", font=f, fill=dark, anchor="ms")
    text = " button: Hide message"
    x = 60 - (f.getlength(text) + 7) / 2
    pen.rectangle((x, 13, x + 6, 19), outline=dark)
    pen.text((x + 7, 20), text, font=f, fill=dark, anchor="ls")
    done(name, im, "STARTボタンで終了|□ボタンでメッセージ消去", "START button: Exit|□ button: Hide message")


# ---- Gocha Chill ------------------------------------------------------------------------------------------------------

def title_pieces():
    """The same cut and lettering as the first game's episode titles (white, thick blue outline, one baseline).
    Places the three phrases across the 5 sprite slots (screen x=38..276) so word spaces fall cleanly on the 1-2px
    hardware seams between M022/M023 (dx=108..109) and M024/M025 (dx=194..196), eliminating all mid-letter slits."""
    scale, size, outline, base = 8, 19, 2.5, 4
    text = "Chill-chan Gets Very Lost!"
    # Exact screen x-offsets relative to M021_0's left edge (x=38 on 320px screen): total span 238px
    pieces = (("021", "チル", 0), ("022", "ちゃん、", 42), ("023", "遭難", 109),
              ("024", "する", 154), ("025", "の巻", 196))
    ref = original("TGRAPH.GRP/M021_0.DIV")
    seen = Counter(c[:3] for c in ref.getdata() if c[3])
    white = max(seen, key=sum)
    blue = max((c for c in seen if c[2] > c[0] + 80), key=seen.get)
    full_w, full_h = 238, 23
    f = font(ROUND, size * scale)
    stroke = round(outline * scale)

    def render_phrase(phrase, max_w):
        left, _, right, _ = f.getbbox(phrase, stroke_width=stroke, anchor="ls")
        pw = right - left
        m_in = Image.new("L", (pw, full_h * scale))
        m_out = Image.new("L", (pw, full_h * scale))
        ImageDraw.Draw(m_in).text((-left, (22 - base) * scale), phrase, font=f, fill=255, anchor="ls", stroke_width=0)
        ImageDraw.Draw(m_out).text((-left, (22 - base) * scale), phrase, font=f, fill=255, anchor="ls",
                                   stroke_width=stroke, stroke_fill=255)
        tw = min(round(pw / scale), max_w)
        return m_in.resize((tw, full_h), Image.BOX), m_out.resize((tw, full_h), Image.BOX)

    inner = Image.new("L", (full_w, full_h))
    outer = Image.new("L", (full_w, full_h))
    # Place each phrase with uniform ~5px word spacing so gaps at dx=108..109 and dx=194..196 sit inside spaces
    p1_in, p1_out = render_phrase("Chill-chan", 92)
    p2_in, p2_out = render_phrase("Gets Very", 80)
    p3_in, p3_out = render_phrase("Lost!", 42)
    for (mi, mo), dx in (((p1_in, p1_out), 107 - p1_in.width),
                         ((p2_in, p2_out), 112),
                         ((p3_in, p3_out), 196)):
        inner.paste(mi, (dx, 0))
        outer.paste(mo, (dx, 0))

    banner = Image.composite(Image.new("RGB", (full_w, full_h), white),
                             Image.new("RGB", (full_w, full_h), blue), inner).convert("RGBA")
    solid = outer.point(lambda a: 255 if a >= 110 else 0)
    outside = Image.new("L", (full_w + 2, full_h + 2))
    outside.paste(solid, (1, 1))
    ImageDraw.floodfill(outside, (0, 0), 128)
    banner.putalpha(outside.crop((1, 1, full_w + 1, full_h + 1)).point(lambda a: 0 if a == 128 else 255))

    for n, jp, dx in pieces:
        name = f"TGRAPH.GRP/M{n}_0.DIV"
        w, h = original(name).size
        piece = banner.crop((dx, 0, dx + w, h))
        done(name, piece, jp, text, "episode title, five pieces: Chill-chan Gets Very Lost!")


S = 4


def grow(mask, radius):
    out = mask.copy()
    for reach in (1.0, 0.66, 0.33):
        for k in range(32):
            a = math.tau * k / 32
            moved = Image.new("L", mask.size)
            moved.paste(mask, (round(radius * S * reach * math.cos(a)), round(radius * S * reach * math.sin(a))))
            out = ImageChops.lighter(out, moved)
    return out


def sfx(im, words, fill, outlines=(), name=ROUND, weight=0.3, track=0.05):
    """words: (text, centre x, centre y, width, height, degrees counter-clockwise); outlines inside out."""
    mask = Image.new("L", (im.width * S, im.height * S))
    face = font(name, 200)
    for text, cx, cy, w, h, turn in words:
        m = Image.new("L", (round(face.getlength(text) + 200 * (track * len(text) + 1)), 400))
        pen, x = ImageDraw.Draw(m), 60
        for ch in text:
            pen.text((x, 80), ch, font=face, fill=255)
            x += face.getlength(ch) + 200 * track
        m = m.crop(m.getbbox()).resize((round((w - 2 * weight) * S), round((h - 2 * weight) * S)), Image.LANCZOS)
        pad = round(weight * S) + 2
        wide = Image.new("L", (m.width + 2 * pad, m.height + 2 * pad))
        wide.paste(m, (pad, pad))
        wide = (grow(wide, weight) if weight else wide).rotate(turn, Image.BICUBIC, expand=True)
        mask.paste(255, (round(cx * S - wide.width / 2), round(cy * S - wide.height / 2)), wide)

    def down(m):
        return m.resize(im.size, Image.BOX).point(lambda a: 255 if a >= 128 else 0)

    total = sum(width for _, width in outlines)
    for colour, width in reversed(outlines):
        im.paste(rgba(colour), (0, 0), down(grow(mask, total)))
        total -= width
    im.paste(rgba(fill), (0, 0), down(mask))
    return im


def kept(name, boxes):
    """Blank picture with the original's pixels inside the boxes (motion lines)."""
    was, im = original(name), blank(name)
    for box in boxes:
        im.paste(was.crop(box), box[:2])
    return im


def effects():
    def t(n):
        return f"TGRAPH.GRP/KK{n}_0.DIV"

    name = t("072")
    im = kept(name, [(0, 28, 19, 80)])
    sfx(im, [("SPROING!", 45, 50, 94, 33, -80)], "ffbd29", [("00315a", 3)])
    done(name, im, "びょーん", "SPROING!", "motion strokes kept")

    name = t("075")
    was = original(name)
    im = blank(name)
    im.paste(WHITE, (0, 0), mask_where(was, (0, 0, 60, 47), lambda p: p[3] and p[:3] == (255, 255, 255)))
    sfx(im, [("Pop!", 29, 23, 50, 19, 14)], "ffe78c", [("946b31", 1.6)])
    done(name, im, "ひょこ", "Pop!", "motion arc kept")

    name = t("085")
    im = sfx(blank(name), [("Fwip!", 48, 24, 82, 29, 9)], "00ad73", [("ffffff", 3)])
    done(name, im, "しゅたっ", "Fwip!")

    name = t("086")
    was = original(name)
    red = mask_where(was, (0, 0, 160, 120), lambda p: p[3] and p[0] > 120 and p[1] < 120).filter(ImageFilter.MaxFilter(9))
    white = mask_where(was, (55, 0, 98, 120), lambda p: p[3] and p[:3] == (255, 255, 255))
    im = blank(name)
    im.paste(WHITE, (0, 0), ImageChops.subtract(white, red))
    sfx(im, [("Sl", 34, 64, 50, 52, 6), ("u", 68, 73, 24, 36, -5), ("m", 101, 70, 34, 37, 5), ("p", 135, 74, 27, 49, -8)],
        "18214a", [("de3939", 3), ("ffffff", 1.2)])
    done(name, im, "かくり", "Slump", "motion arc kept")

    name = t("088")
    im = original(name).copy()
    inside = im.getchannel("A").point(lambda a: 255 if a else 0).filter(ImageFilter.MinFilter(11))
    im.paste(WHITE, (0, 0), inside)
    sfx(im, [("Stomp stomp", 68, 27, 76, 15, 11), ("stomp...", 70, 42, 52, 15, 11)], "181818", name=HAND, weight=0.15)
    done(name, im, "どたどたどたどた‥", "Stomp stomp|stomp...", "speech bubble")

    name = t("089")
    was = original(name)
    im = blank(name)
    # the two slashes: yellow and red pieces that do not touch the kana
    solid = was.getchannel("A").point(lambda a: 255 if a else 0)
    for seed in ((18, 50), (140, 108)):
        part = solid.copy()
        x, y = min(((x, y) for y in range(seed[1] - 14, seed[1] + 15) for x in range(seed[0] - 14, seed[0] + 15)
                    if part.getpixel((x, y))), key=lambda p: (p[0] - seed[0]) ** 2 + (p[1] - seed[1]) ** 2)
        ImageDraw.floodfill(part, (x, y), 128)
        im.paste(was, (0, 0), part.point(lambda a: 255 if a == 128 else 0))
    sfx(im, [("GRR", 78, 45, 80, 46, -14), ("AH!", 96, 90, 62, 42, -16)], "f7f700", [("f70000", 3.5)])
    done(name, im, "うがう", "GRR|AH!", "slashes kept")

    name = t("090")
    im = kept(name, [(46, 0, 147, 40)])
    sfx(im, [("Sta", 24, 21, 40, 30, 4)], "0000ff", [("ffffff", 2.6)])
    sfx(im, [("re", 161, 22, 24, 22, -4)], "0000ff", [("ffffff", 2.6)])
    done(name, im, "じ～～～っ", "Staaare", "the wavy line kept as the long vowel")

    name = t("091")
    was = original(name)
    im = kept(name, [(63, 34, 120, 96)])
    sfx(im, [("Thud!", 32, 48, 84, 40, -74)], "5a00b5", [("f7f700", 4)])
    done(name, im, "ぼて", "Thud!", "slashes kept; same word as KK009")

    name = t("092")
    im = sfx(blank(name), [("sniff", 21, 11, 33, 14, 7), ("sniff", 58, 13, 33, 14, -5)], "7321c6", [("ffffff", 2)])
    done(name, im, "くんくん", "sniff sniff")

    name = t("093")
    was = original(name)
    im = blank(name)
    dash = was.crop((60, 0, 160, 58))
    im.paste(dash, (60, 0), dash)
    sfx(im, [("Hm", 31, 55, 50, 40, 8)], "de5a00", [("ffffff", 3)])
    done(name, im, "んー", "Hm——", "the long dash kept")

    name = t("094")
    im = sfx(blank(name), [("Stir...", 40, 16, 68, 23, 0)], "d6184a", [("ffffff", 2.2)])
    done(name, im, "むく…", "Stir...")

    name = t("095")
    im = original(name).copy()
    inside = im.getchannel("A").point(lambda a: 255 if a else 0).filter(ImageFilter.MinFilter(9))
    im.paste(WHITE, (0, 0), inside)
    sfx(im, [("Itch", 20, 25, 34, 14, -70)], "212121", name=HAND, weight=0.25)
    done(name, im, "むず", "Itch", "speech bubble")

    name = t("096")
    im = sfx(blank(name), [("BOI", 40, 27, 58, 34, 8), ("NG!", 58, 62, 54, 32, -12)], "ef6b00", [("ffffff", 3)])
    done(name, im, "ぼいっ", "BOI|NG!")

    name = t("098")
    im = sfx(blank(name), [("Boi", 37, 23, 58, 35, 12), ("ng", 66, 59, 46, 27, -10)], "ef7300", [("ffffff", 3)])
    done(name, im, "ぼい", "Boi|ng")

    for n in ("003", "004"):
        name = f"TGRAPH.GRP/KE{n}_0.DIV"
        im = original(name).copy()
        # inside the bubble only: the frog's face begins at x 52
        letters = mask_where(im, (9, 14, 50, 32), lambda p: p[3] and p[1] < 200 and not (p[1] > 140 and p[2] < 80))
        im.paste(WHITE, (0, 0), letters.filter(ImageFilter.MaxFilter(3)).point(lambda a: a))
        sfx(im, [("Mmrph", 29, 21, 38, 12, -7)], "181018", name=HAND, weight=0.15)
        done(name, im, "んもももも", "Mmrph", "speech bubble; same word as KK036")


def main():
    (OUT / "teasers").mkdir(parents=True, exist_ok=True)
    names()
    pink_captions()
    school_captions()
    coming_soon()
    name_tag()
    trailer_cards()
    title_logo()
    title_thumbnails()
    placards()
    body_beautiful()
    screenshots()
    help_panel()
    title_pieces()
    effects()
    keep("CATCH_Y.GRP/LO000.DIV", "学園 (school gate plate)", "-", "tiny unreadable texture: plate on the gate, about 40x10 px")
    keep("CATCH_Y.GRP/LO023.DIV", "poster lettering", "-", "tiny unreadable texture: infirmary poster")
    keep("CATCH_Y.GRP/LO025.DIV", "book and magazine titles", "-", "tiny unreadable texture: library shelves")
    out = ["\t".join(COLUMNS)] + ["\t".join(r) for r in ROWS]
    (ROOT / "gfx/teasers.tsv").write_text("\n".join(out) + "\n", encoding="utf-8", newline="\n")
    print(len(ROWS), "rows")


if __name__ == "__main__":
    main()
