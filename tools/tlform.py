"""Translator form of the extracted text, and the compiler from it back to renderer markup.

view(row, group)          Japanese without the noise (kinsoku codes, typing pauses, soft line breaks, outer quotes)
compose(row, en, box)     English in translator form -> control markup for tools/tbl.py, wrapped, paged and paced

`en` in script/*.tsv holds the translator form. Every row goes through compose() on insertion.
Engine facts (docs/re/text-engine.md): {waitline} key then a new line, scrolling when the box is full; {waitpage} key,
then the box is cleared; {wait} key, then the text goes on in the same line. A full box scrolls without a key press,
so no more than the box's line count may pass between two key presses.
Adapted from Vol. 1 (same developer, different code numbers).
"""
import re
from functools import lru_cache

from latin import WIDTHS
from text_sources import ROOT

TOKENS = re.compile(r"\{[^}]*\}")
GLUE = re.compile(r"\{(?:wrap:..|pair|nowrap)\}")
BEAT = re.compile(r"\{speed:0(.)\}(?:\{beat\})+\{speed:7F\}")
# name_table at 80076878, two pointers per person; 0022 is the short name that Irisha uses for the hero
NAMES = {"{name:00}": "[Alfred]", "{surname:00}": "[Surname]", "{name:05}": "[Prill]", "{dynamic:0022}": "[Al]"}
# Rows whose original has a slip: the text to follow instead.
# - The hero's default name although the player can change it. The HP line is substituted into 17C05, and a name inside a
#   substituted string cuts off what comes after it (one return address, 80017EA4), so it carries 17C05's own ending.
# - The hero's thought printed into Phorkyas's open box: 6A2F clears it first.
AMENDED = {"SYSD_RD_0_11_12558": "{dynamic:0022}のＨ{wrap:01}Ｐ－２０{waitpage}{speed:7F}{color:07}",
           "SYSD_SUKI2_004E6": "{clear}{name:00}{nl}「{indent}村長、オレ……{nl}勇者になるよ{nl}勇者になって」{outdent}",
           "SYSD_RD_1_10_06A2F": "{outdent}{clear}ふ{wrap:02}～ん、{speed:01}{wrap:01}やっぱりこの入り口からは{nl}"
                                 "誰も出ることができないらしい{wrap:01}な。{waitpage}",
           "OVERLAY_LBSM_O_0025C": "右手：{xy:0014}左手：{xy:002E}技："}
SPOKEN = {"[Alfred]": "Alfred", "[Prill]": "Prill"}
SHOWN = {"{waitline}": "[page]", "{waitpage}": "[wait]", "{wait}": "[pause]", "{clear}": "[clear]",
         "{style2}": "[em]", "{endstyle2}": "[/em]", "{str}": "[str]", "{color:7F}": "[/c]", **NAMES}
BACK = {v: k for k, v in SHOWN.items()}
NUMBERS = {"num": "num", "zeros": "zer", "auto": "aut", "hex": "hex"}
NUMBERS_BACK = {v: k for k, v in NUMBERS.items()}
VALUE = r"\{(?:str|num|zeros|auto|hex|name|surname|dynamic|argname|argsurname)"
# two-byte glyphs the build keeps: heart, drops, anger mark, puff, note, buttons
SYMBOLS = "＠◇▽；｜＿♪○□×△■●☆♂※〒→←↑↓▲▼★"
FLOW = {"dialogue", "narration", "field", "bonus-talk"}
NAME_PX = 64
# text that needs no translator: symbols, punctuation, fullwidth ASCII
PLAIN = {"、": ",", "。": ".", "・": ".", "…": "...", "「": '"', "」": '"', "『": "'", "』": "'", "　": " ", "”": '"',
         "“": '"', "～": "~", "－": "-", "ー": "-", "〜": "~", "．": ".", "‐": "-", "―": "-"}


@lru_cache(None)
def speakers():
    """JP speaker label -> English, tbl/speakers.tsv."""
    path = ROOT/"tbl/speakers.tsv"
    if not path.exists():
        return {}
    rows = (line.split("\t") for line in path.read_text(encoding="utf-8").splitlines()[1:] if line)
    return {r[0]: r[1] for r in rows}


LABEL = r"((?:[^{}「」（）、。！!\n]|\{name:..\}|\{dynamic:0022\}){1,20}?)"
HEADER = re.compile(LABEL + r"(：?)((?:\{(?:color|speed):..\}|\{beat\})*)\{nl\}(?=((?:\{(?:color|speed|style)[^}]*\})*「)?)")


def header(s):
    """(label, everything up to the text) when s starts with a speaker line."""
    m = HEADER.match(s)
    if not m or not (m[2] or m[4]):
        return None
    if m[1] in NAMES or m[1] in speakers():
        return m
    return None


def label(jp):
    for k, v in NAMES.items():
        jp = jp.replace(k, v[1:-1])
    return jp


@lru_cache(None)
def parts(jp):
    """(head, speaker, name tail, open quote, body, close quote, tail); joined they are the glue-free JP."""
    s = GLUE.sub("", jp)
    head = re.match(rf"(?:(?!{VALUE})\{{[^}}]*\}})*", s)[0]
    s = s[len(head):]
    speaker = name_tail = ""
    if m := header(s):
        speaker, name_tail = m[1], m[0][len(m[1]):]
        s = s[m.end():]
    elif (m := re.search(r"\{color:0[1-6]\}$", head)) and "{color:7F}" in s.rstrip("」"):
        head, s = head[:m.start()], m[0]+s  # a coloured name: the English may put words before it
    tail = ""
    while m := re.search(r"(\{[^}]*\}|　)$", s):
        if re.match(VALUE, m[1]):
            break
        tail, s = m[1]+tail, s[:m.start()]
    opened = closed = ""
    if m := re.match(r"(?:\{(?:style.|speed:..|color:..)\})*「(?:\{(?:indent|speed:..)\})*", s):
        if s.count("「") == 1 and (s.find("」") in (-1, len(s)-1)):
            opened, s = m[0], s[m.end():]
    if s.endswith("」") and "「" not in s:
        m = re.search(r"(?:\{(?:speed:..|beat|outdent)\})*」$", s)
        closed, s = s[m.start():], s[:m.start()]
    return head, speaker, name_tail, opened, s, closed, tail


def source(row):
    return AMENDED.get(row.get("id"), row["jp"])


def view(row, group):
    """(speaker, JP body) as the translator sees them."""
    return shown(source(row), group in FLOW)


@lru_cache(None)
def shown(jp, flow):
    _, speaker, _, _, s, _, _ = parts(jp)
    s = BEAT.sub("", s)
    s = re.sub(r"\{(?:speed:..|beat|indent|outdent|instant)\}", "", s)
    s = re.sub(r"((?:^|\{(?:waitline|waitpage|clear|nl)\}))"+HEADER.pattern,
               lambda m: f"{m[1]}[@{label(m[2])}]" if (m[3] or m[5]) and (m[2] in NAMES or m[2] in speakers()) else m[0], s)
    out = ""
    chunks = s.split("{nl}")
    for i, line in enumerate(chunks):
        out += line
        if i == len(chunks)-1:
            break
        after = re.split(r"\{wait(?:line|page)?\}|\{clear\}|\[@[^\]]*\]", line)[-1]
        plain = TOKENS.sub("", after)
        if flow and plain and (plain[-1] in "。？！…、～" or len(plain) > 10) \
                and not chunks[i+1].startswith(("　", "・", "「", "（")):
            continue
        out += "[n]"
    for k, v in SHOWN.items():
        out = out.replace(k, v)
    out = re.sub(r"\{color:0(.)\}", r"[c\1]", out)
    out = re.sub(r"\{(num|zeros|auto|hex):(..)\}", lambda m: f"[{NUMBERS[m[1]]}{m[2]}]", out)
    return label(speaker), out.strip("　")


def restore(token):
    """[token] of the translator form -> the engine's command."""
    if token == "[n]":
        return "{nl}"
    if token in BACK:
        return BACK[token]
    if m := re.fullmatch(r"\[c(\d)\]", token):
        return f"{{color:0{m[1]}}}"
    if m := re.fullmatch(r"\[(num|zer|aut|hex)(..)\]", token):
        return f"{{{NUMBERS_BACK[m[1]]}:{m[2]}}}"
    return token


def automatic(text):
    """English for text made only of symbols, digits, Latin letters and punctuation, else None."""
    out = ""
    for piece in re.findall(r"\[[^\]]*\]|\{[^}]*\}|.", text):
        if len(piece) > 1 or piece in SYMBOLS or " " <= piece <= "~":
            out += piece
        elif piece in PLAIN and piece != "ー":
            out += PLAIN[piece]
        elif "！" <= piece <= "～":
            out += chr(ord(piece)-0xfee0)
        else:
            return None
    return out


def measure(text, spacing):
    """Pixels of one line of markup: letters, renameable names, numbers and substitutions at their worst case."""
    px = 0
    for t in re.findall(r"\{[^}]*\}|.", text):
        if t in NAMES:
            px += sum(WIDTHS[c]+spacing for c in "Prill") if t == "{name:05}" else NAME_PX
        elif t == "{str}":
            px += 128
        elif m := re.match(r"\{(?:num|zeros|auto|hex):.(.)\}", t):
            px += (10+spacing)*(int(m[1], 16) or 3)
        elif t.startswith("{"):
            continue
        elif t in WIDTHS:
            px += WIDTHS[t]+spacing
        elif t in SYMBOLS:
            px += 16+spacing
        else:
            raise ValueError(f"no glyph for {t!r}")
    return px


def vram_width(text, spacing, style=0):
    """(vx, end_style, used_style): VRAM strip X (s0+0x4e) after drawing one line, matching 0x80017B54..0x80017E2C.
    Inside {style2}/{style3} (0x4c bits 2/3), each glyph rounds VRAM X up to a multiple of 16."""
    vx = 0
    used_style = bool(style & 0x0E)
    for t in re.findall(r"\{[^}]*\}|.", text):
        if t == "{style2}":
            style |= 4
            used_style = True
            continue
        if t == "{endstyle2}":
            style &= ~4
            continue
        if t == "{style3}":
            style |= 8
            used_style = True
            continue
        if t == "{endstyle3}":
            style &= ~8
            continue
        if t in NAMES:
            if style & 0x0E:
                n = 5 if t == "{name:05}" else 8
                for _ in range(n):
                    vx = ((vx + 15) & ~15) + 9 + spacing
            else:
                vx += sum(WIDTHS[c]+spacing for c in "Prill") if t == "{name:05}" else NAME_PX
        elif t == "{str}":
            vx += 128
        elif m := re.match(r"\{(?:num|zeros|auto|hex):.(.)\}", t):
            vx += (10+spacing)*(int(m[1], 16) or 3)
        elif t.startswith("{"):
            continue
        elif t in WIDTHS:
            if style & 0x0E:
                vx = (vx + 15) & ~15
            vx += WIDTHS[t]+spacing
        elif t in SYMBOLS:
            if style & 0x0E:
                vx = (vx + 15) & ~15
            vx += 16+spacing
        else:
            raise ValueError(f"no glyph for {t!r}")
    return vx, style, used_style


def wrap(text, limit, spacing, style=0):
    """Greedy word wrap of one paragraph into markup lines, respecting both screen width and
    PS1 VRAM strip width (296px, 16px-aligned per glyph inside {style2}/{style3})."""
    lines, cur, cur_style = [], "", style
    for word in text.split(" "):
        trial = f"{cur} {word}" if cur else word
        vx, _, used_style = vram_width(trial, spacing, cur_style)
        if cur.strip() and (measure(trial, spacing) > limit or (used_style and vx > 280)):
            _, cur_style, _ = vram_width(cur, spacing, cur_style)
            lines.append(cur)
            cur = word
        else:
            cur = trial
    return lines+[cur]


def beats(text, jp):
    """Typing pauses after punctuation inside a string, as the original's own style places them."""
    found = BEAT.findall(jp)
    if found:
        if "4" in found:
            stop = comma = "{speed:04}{beat}{speed:7F}"
        else:
            stop, comma = "{speed:05}{beat}{speed:7F}", "{speed:03}{beat}{speed:7F}"
    elif "{speed:01}" in jp and "{speed:7F}" not in jp:
        stop = comma = "{speed:01}"
    else:
        return text
    text = re.sub(r"""([.!?]['"]?)(?= |\{nl\})""", rf"\1{stop}", text)
    return re.sub(r"(,)(?= |\{nl\})", rf"\1{comma}", text)


def name_mark(jp):
    return jp if jp in NAMES else speakers()[jp]


def tokens(en):
    """Translator form with every [token] turned back; [@X] labels stay."""
    return re.sub(r"\[[^\]]*\]", lambda m: m[0] if m[0].startswith("[@") else restore(m[0]), en)


def compose(row, en, group, box):
    """(markup, problems). box = (px, spacing, lines) from tbl/limits.tsv."""
    px, spacing, most = box
    jp_text = source(row)
    head, speaker, name_tail, opened, jp_body, closed, tail = parts(jp_text)
    problems = []
    body = tokens(en)
    tail = tail.replace("　", "")
    out = head + ("　" if group == "status-tab" and jp_body.startswith("　") else "")
    if group == "girl" and "{font:" not in head:
        out = "{font:00}" + out
    if speaker:
        out += name_mark(speaker)+name_tail.replace("：", ":")
    quote = opened.replace("「", '"')

    def inner(text):
        """An [@X] speaker line inside the text."""
        jp = next((k for k, v in NAMES.items() if v[1:-1] == text), text)
        return name_mark(jp)+(":" if re.search(re.escape(jp)+"：", jp_text) else "")+"{nl}"

    if group not in FLOW:
        body = re.sub(r"\[@([^\]]*)\]", lambda m: inner(m[1]), body)
        out += quote
        used, limit = 1, px
        if not re.search(r"\{xy", jp_text):
            segments = re.split(r"(\{(?:clear|waitline|waitpage)\})", body)
        else:  # each cursor move starts its own field
            segments = re.split(r"(\{(?:clear|waitline|waitpage|xy:....|xy16:.{8})\})", body)
        most = max(most, max(s.count("{nl}")+1 for s in re.split(r"\{(?:clear|waitline|waitpage|xy)", jp_body)))
        for s in segments:
            if re.fullmatch(r"\{(?:clear|wait|xy)[^}]*\}", s):
                out += s
                continue
            lines = []
            for line in s.split("{nl}"):
                pad = line[:len(line)-len(line.lstrip(" "))]
                wrapped = wrap(line[len(pad):], limit-measure(pad, spacing), spacing)
                wrapped[0] = pad+wrapped[0]
                lines.extend(wrapped)
            for line in lines:
                if (w := measure(line, spacing)) > limit:
                    problems.append(f"{w}px over the {limit}px box: {TOKENS.sub('', line)!r}")
            if len(lines) > most:
                problems.append(f"{len(lines)} lines in a box of {most} ({limit}px each)")
            if group in ("skill-info", "item-info"):
                # Keep only explicit translator line breaks and let latin.asm's space word-wrap adapt to every
                # box width (256px status/equip, 250px Triangle details, 128px battle).
                out += s
            else:
                out += "{nl}".join(lines)
        return out+closed.replace("」", '"')+tail, problems

    limit = px-(measure('"', spacing) if opened or closed else 0)
    used = 1 if speaker else 0
    style = 0
    out += quote
    for piece in re.split(r"(\{(?:waitline|waitpage|clear|wait|nl)\}|\[@[^\]]*\])", body):
        if piece in ("{waitline}", "{waitpage}", "{clear}"):
            out, used = out.rstrip()+piece, 0
        elif piece == "{wait}":
            out, used = out+piece, 1
        elif piece == "{nl}":
            out += piece
        elif piece.startswith("[@"):
            out += inner(piece[2:-1])
            used += 1
        elif piece.strip():
            joined = piece if out.endswith("{wait}") else piece.lstrip()
            lines = wrap(joined, limit, spacing, style)
            _, style, _ = vram_width(joined, spacing, style)
            for i, line in enumerate(lines):
                if (w := measure(line, spacing)) > limit:
                    problems.append(f"word wider than the box ({w}px)")
                if used >= most:
                    out, used = re.sub(r"(\{nl\})+$", "", out)+"{waitline}", 0
                out += line+("{nl}" if i < len(lines)-1 else "")
                used += 1
    out = beats(out, jp_text)
    return out+closed.replace("」", '"')+tail, problems
