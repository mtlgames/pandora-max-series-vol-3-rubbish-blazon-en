"""ASCII extension of the Rubbish Blazon 2bpp font. Row masks, top to bottom."""
import struct
import tempfile
from pathlib import Path

import build
from text_sources import ROOT, require, u32

# Nine rows above baseline, up to two descender rows. Each base-32 digit
# is one five-pixel scanline, with the most significant bit on the left.
ROWS = {
    ' ': '0', '!': '444444044', '"': 'aaa', '#': '0aavaava0', '$': '4flkk75lu4',
    '%': 'chh26c8hh6', '&': 'cikk8llid', "'": '444', '(': '248888842', ')': '842222248',
    '*': '004le4el', '+': '00044v440', ',': '00000006648', '-': '00000v', '.': '000000066',
    '/': '1122448gg', '0': 'ehhjlphhe', '1': '4ck44444e', '2': 'eh11248gv',
    '3': 'eh11611he', '4': '226aaiiv2', '5': 'vgggu11he', '6': '68gguhhhe',
    '7': 'v11224488', '8': 'ehhhehhhe', '9': 'ehhhf112c', ':': '000660066',
    ';': '00066006648', '<': '001248421', '=': '0000v0v', '>': '00g84248g', '?': 'eh1124044',
    '@': 'ehhnllngf', 'A': '4ahhhvhhh', 'B': 'uhhhuhhhu', 'C': 'ehggggghe',
    'D': 'sihhhhhis', 'E': 'vgggugggv', 'F': 'vgggugggg', 'G': 'ehggnhhhf',
    'H': 'hhhhvhhhh', 'I': 'e4444444e', 'J': '7111111he', 'K': 'hhikokihh',
    'L': 'ggggggggv', 'M': 'hrrlllhhh', 'N': 'hhppljjhh', 'O': 'ehhhhhhhe',
    'P': 'uhhhugggg', 'Q': 'ehhhhhlie1', 'R': 'uhhhukihh', 'S': 'ehgge11he',
    'T': 'v44444444', 'U': 'hhhhhhhhe', 'V': 'hhhhhaaa4', 'W': 'hhhlllrra',
    'X': 'hhaa4aahh', 'Y': 'hhaa44444', 'Z': 'v112448gv',
    '[': 'e8888888e', '\\': 'gg8844211', ']': 'e2222222e', '^': '4ah', '_': '000000000v',
    '\x60': '84', 'a': '000e1fhhf', 'b': 'ggguhhhhu', 'c': '000ehgghe', 'd': '111fhhhhf',
    'e': '000ehvggf', 'f': '348u88888', 'g': '000fhhhhf1e', 'h': 'ggguhhhhh',
    'i': '404444444', 'j': '2022222222c', 'k': 'ggghikokj', 'l': '888888884',
    'm': '000qlllll', 'n': '000uhhhhh', 'o': '000ehhhhe', 'p': '000uhhhhugg',
    'q': '000fhhhhf11', 'r': '000mkgggg', 's': '000fge11u', 't': '088u88893',
    'u': '000hhhhhf', 'v': '000hhhaa4', 'w': '000hhllla', 'x': '000ha44ah',
    'y': '000hhhhf12c', 'z': '000v1248v', '{': '344484443', '|': '4444444444',
    '}': 'o4442444o', '~': '00009m',
}
FONTS = {'CTFONT', 'CHILLFNT', 'RBFONT', 'DKGFONT', 'YKTFONT0', 'YKTFONT1',
         'YKTFONT2', 'ROLLFONT', 'FONT'}


def glyph(char, fixed=False):
    ink = {(x, y+2) for y, mask in enumerate(ROWS[char]) for x in range(5)
           if int(mask, 32) & (16 >> x)}
    left = min((x for x, y in ink), default=0)
    ink = {(x-left+1, y) for x, y in ink}
    width = max((x for x, y in ink), default=2)+2
    if fixed:
        ink = {(x+(9-width)//2, y) for x, y in ink}
        width = 9
    outline = {(x+i, y+j) for x, y in ink for i in (-1, 0, 1) for j in (-1, 0, 1)}
    packed = bytearray(width*4)
    for x, y in outline:
        index = y*width+x
        packed[index//4] |= (3 if (x, y) in ink else 1) << (2*(index % 4))
    return bytes([ord(char), width, width, 15]), packed


ASCII = [glyph(chr(n)) for n in range(32, 127)]
WIDTHS = {chr(m[0]): m[2] for m, b in ASCII}


def extend(data, fixed=False):
    """Repack whole lead blocks, retaining the low pages (symbols, digits, kana).

    Fit within each original allocation. The marker only needs the Latin page
    plus legacy symbols and numbers dynamically emitted by the game.
    """
    glyphs = [glyph(c, True) for c in WIDTHS] if fixed else ASCII
    blocks = [(0x80, b''.join(m for m, b in glyphs)+bytes(4), b''.join(b for m, b in glyphs))]
    size = 16 + len(blocks[0][1]) + len(blocks[0][2])
    for off in range(0, len(data), 8):
        word, bitmap = struct.unpack_from('<II', data, off)
        if not word:
            break
        lead, table = word & 255, word >> 8
        require(lead != 0x80, 'occupied ASCII page')
        if fixed and lead < 0x81:
            continue
        pos, stop = table, bitmap
        while data[pos] and not (fixed and lead == 0x82 and data[pos] > 0x58):
            stop += data[pos+1]*4
            pos += 4
        metrics, pixels = data[table:pos]+bytes(4), data[bitmap:stop]
        size += 8+len(metrics)+len(pixels)
        if size > len(data):
            break
        blocks.append((lead, metrics, pixels))
    require(0x82 in dict((k, m) for k, m, _ in blocks), 'missing number page')
    header = bytearray(8*(len(blocks)+1))
    start = len(header)
    bits = start+sum(len(m) for _, m, _ in blocks)
    for i, (lead, metrics, pixels) in enumerate(blocks):
        struct.pack_into('<II', header, i*8, start*256+lead, bits)
        start += len(metrics)
        bits += len(pixels)
    return (bytes(header)+b''.join(m for _, m, _ in blocks)
            +b''.join(b for _, _, b in blocks)).ljust(len(data), b'\0')


def patch(raw):
    require(u32(raw, 0x7d50) == 0x26310002, 'unexpected glyph reader')
    with tempfile.TemporaryDirectory(dir=ROOT/'work') as tmp:
        path = Path(tmp)/'main.bin'
        path.write_bytes(raw)
        build.run(ROOT/'tools/armips/armips.exe', ROOT/'tools/latin.asm', '-erroronwarning', cwd=tmp)
        new = path.read_bytes()
    require(len(new) == len(raw) and u32(new, 0x7d50) == 0x022e8821, 'armips reader patch')
    # Slot -1 lives in the executable. Cursor pitch = 9 + 3, 24 cells.
    return new[:0x5aad0]+extend(new[0x5aad0:0x5c048], fixed=True)+new[0x5c048:]
