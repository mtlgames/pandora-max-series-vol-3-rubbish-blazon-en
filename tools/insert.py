"""insert.py: the English of script/*.tsv compiled into the original files (tools/build.py uses it).

    python -X utf8 tools/insert.py        report: bytes per archive, and every string that does not fit (exit 1)

A file's own text slots are the room for its English: the freed slots are pooled, each string goes where it fits and
its pointers follow. VM scripts (*.DAT), song texts and the numbered bonus files may grow; the EXE and the overlays may
not."""
import re
import struct
import sys
import tempfile
from bisect import insort
from collections import defaultdict
from pathlib import Path

import batches
import build
import text_ranges
import tlform
from text_sources import EXE, JP, ROOT, require, u32

# code at 80022340 writes the slot digit into these messages: string offset -> offset of its sb (the lui is before it)
SLOT_DIGIT = {s: 0x12344+8*i for i, s in enumerate((0x12a13, 0x12b2f, 0x12b56, 0x12b9d, 0x12bf6, 0x12c4f, 0x12ca0))}
OVERLAY_BASE = 0x801DE4B0
EXE_BASE = 0x80010000
# 6x24 Latin keyboard for OVERLAY.GRP/NAME.BIN (0xD9C..0xEC8): spaces become 81 40 (skipped by cursor),
# printable ASCII becomes 80 xx (9px fixed cell + 3px tracking = 12px pitch).
NAME_GRID = (
    "ABCDE    abcde     01234",
    "FGHIJ    fghij     56789",
    "KLMNO    klmno     !?'-.",
    "PQRST    pqrst     ,&/()",
    "UVWXY    uvwxy     +*~:;",
    "Z        z              ",
)
# VM 12 00 time-card window in RU01_03.DAT and RD_7_20.DAT: widen & center on 320px screen (same 13 bytes)
TIME_CARD_OLD = bytes.fromhex("08018000090800700908004009")
TIME_CARD_RU01 = bytes.fromhex("08007a09080070090801800009")  # 128x16 at (122,112) for "1 Hour In" / "1 Week In"
TIME_CARD_RD7  = bytes.fromhex("08006809080070090801800009")  # 128x16 at (104,112) for "10 minutes later"
TIME_CARDS = {
    "SYSD.GRP/RU01_03.DAT": ((0x10a8, TIME_CARD_RU01), (0x31ab, TIME_CARD_RU01)),
    "SYSD.GRP/RD_7_20.DAT": ((0x10e3, TIME_CARD_RD7),),
}
# PS1 BIOS memory card manager title at EXE+0x5CEF4 (46 bytes = 23 fullwidth SJIS chars before the 000:00:00 clock).
CARD_TITLE_OFF = 0x5CEF4
CARD_TITLE = "Ｒｕｂｂｉｓｈ　Ｂｌａｚｏｎ".ljust(23, "　").encode("cp932")


class Row:
    def __init__(self, entry):
        r = entry["_row"]
        self.id, self.kind, self.jp, self.key = r["id"], r["box"], tlform.source(r), r["source"]
        self.off, self.size = int(r["offset"], 16), int(r["size"])
        self.refs = [] if r["refs"] == "-" else [x.split(":") for x in r["refs"].split(",")]
        self.box, self.limit = entry["box"], entry["limit"]
        self.en = entry["en"] or tlform.automatic(entry["jp"])

    def value(self):
        """The bytes to store, without a terminator; None keeps the original."""
        if self.box == "format" or self.kind in ("grid", "card") or self.en is None:
            return None
        # Concept-art page counters (/30, /18, /68) sit beside native fullwidth {num} digits: keep fullwidth baseline.
        if self.id in ("OVERLAY_LBSG_O_03810", "OVERLAY_LBSG_O_03818", "OVERLAY_LBSG_O_03820"):
            return JP.encode(self.jp)
        markup, bad = tlform.compose({"jp": self.jp}, self.en, self.box, self.limit)
        require(not bad, (self.id, bad))
        if self.id == "OVERLAY_LBSM_O_002A4":
            markup = markup.replace("{xy:CD00}", "{xy:D400}")
        return JP.encode(markup)


class Room:
    """Free byte ranges of one file; best fit."""

    def __init__(self, ranges):
        self.free = []
        for a, z in sorted(ranges):
            if self.free and self.free[-1][1] >= a:
                self.free[-1][1] = max(z, self.free[-1][1])
            else:
                self.free.append([a, z])
        self.free = sorted((z-a, a) for a, z in self.free)

    def take(self, n):
        for i, (size, at) in enumerate(self.free):
            if size >= n:
                del self.free[i]
                if size > n:
                    insort(self.free, (size-n, at+n))
                return at
        return None


def steps(rows):
    """{id: record size} of the rows in arrays: equal steps, and no pointer except to the first."""
    order = sorted(rows, key=lambda r: r.off)
    record = {}
    for a, b, c in zip(order, order[1:], [*order[2:], None]):
        step = b.off-a.off
        if not b.refs and (step == record.get(a.id) or c and not c.refs and c.off-b.off == step):
            record[a.id] = record[b.id] = step
    return record


def place(data, rows, end, point, movable=lambda r: True, writable=lambda r: False, positions=None):
    """Pool the slots of the movable rows and store every value once, longest first; the others stay where they are.
    Writable runtime buffers stay in place and never release their slack to the pool.
    Returns [(rows, value)] that found no room.

    end(row): terminator bytes; point(row, offset) writes the pointers."""
    texts, extents, left, record = defaultdict(list), [], [], steps(rows)
    for r in rows:
        v = r.value()
        if v is None:
            if positions is not None:
                positions[r.id] = r.off
            continue
        stop = r.off+r.size
        zeros = stop
        while zeros < len(data) and not data[zeros]:
            zeros += 1
        # The padding behind a string is free up to the next word, or to the next record of an array. More zeros can be
        # a variable: the pause menu keeps the switch of a debug meter right behind a string.
        spare = zeros if writable(r) else min(zeros, r.off+record[r.id] if r.id in record else stop+1+-(stop+1) % 4)
        if not writable(r) and movable(r):
            stop = max(stop+end(r), spare)
            extents.append((r.off, stop))
            texts[v+bytes(end(r))].append(r)
        elif len(v) <= max(r.size, spare-r.off-1):
            data[r.off:max(stop, r.off+len(v))] = v.ljust(r.size, b"\0")
            if positions is not None:
                positions[r.id] = r.off
            unused = max(stop, r.off+len(v))+4
            if not writable(r) and r.id in record and spare == r.off+record[r.id] and unused < spare:
                extents.append((unused, spare))
        else:
            left.append(([r], v))
    for a, z in extents:
        data[a:z] = bytes(z-a)
    order = sorted(texts, key=lambda v: (-len(v), v))
    for _ in range(40):  # a small shortage is often only bad packing: what found no room goes first next time
        room = Room(extents)
        spots = {v: room.take(len(v)) for v in order}
        lost = [v for v in order if spots[v] is None]
        if not lost or sum(map(len, order)) > sum(z-a for a, z in extents):
            break
        order = lost+[v for v in order if spots[v] is not None]
    for v, at in spots.items():
        if at is None:
            left.append((texts[v], v))
            continue
        data[at:at+len(v)] = v
        for r in texts[v]:
            point(r, at)
            if positions is not None:
                positions[r.id] = at
    return left


def pointer(data):
    """Moves file-relative pointers."""
    def point(r, at):
        for kind, where in r.refs:
            require(kind == "abs" and u32(data, int(where, 16)) == r.off, r.id)
            struct.pack_into("<I", data, int(where, 16), at)
    return point


def append(left, point, at, positions=None):
    """The strings without room as one block for file offset `at`, word-aligned."""
    grown = bytearray()
    for rows, v in left:
        for r in rows:
            point(r, at+len(grown))
            if positions is not None:
                positions[r.id] = at+len(grown)
        grown += v
    return grown+bytes(-len(grown) % 4)


# VM choice-box width assignment (var[1] = W before centered choice helper call) and town location-ribbon cursor pad
CHOICE_VAR1_RE = re.compile(rb"\x08\x07\xff\xe1\x01\x00\x09\x09\x08(?:\x00(.)|\x01(..))\x09", re.S)
CHOICE_OPS = (b"\x13\x03", b"\x13\x05", b"\x13\x09", b"\x13\x0a")
RIBBON_RE = re.compile(rb"\x12\x09\x08\x00\x01\x09\x08\x00\x20\x0a\x00(.)\x09\x08\x00\x16\x09\x12[\x02\x0b]\x08\x00\x01\x09\x03(....)", re.S)


def _line_px(en, spacing=1):
    """Widest line pixel width of an English choice/ribbon string (excluding control tags)."""
    from latin import WIDTHS
    clean = re.sub(r"\{[^}]*\}", "", re.sub(r"\[(?!n\])[^\]]*\]", "", en or ""))
    return max((sum(WIDTHS.get(c, 12) + spacing for c in ln) for ln in clean.split("[n]")), default=0)


def vm_layout_patches(key, original, rows):
    """Exact in-place VM bytecode layout patches [(offset, old_bytes, new_bytes, label)] for one .DAT script:
    1) widened/centered time-card windows (TIME_CARDS);
    2) centered town location-ribbon X padding (x = 32 + pad centered on ribbon mid x=80);
    3) widened choice-box var[1] widths so no English choice wraps and overwrites option 1."""
    patches = [(at, TIME_CARD_OLD, new_tc, f"time_card@{at:#x}") for at, new_tc in TIME_CARDS.get(key, ())]
    by_off = {r.off: r for r in rows}

    # Town location ribbon centering (IFUREE, SETIMA, TARTA: inner ribbon center is x=80, base x=32)
    for m in RIBBON_RE.finditer(original):
        pad_off = m.start(1)
        old_pad = m.group(1)
        r = by_off.get(int.from_bytes(m.group(2), "little"))
        if not r or not getattr(r, "en", None):
            continue
        en_w = _line_px(r.en, 1)
        new_pad = bytes([max(0, min(60, 80 - en_w // 2 - 32))])
        if new_pad != old_pad:
            patches.append((pad_off, old_pad, new_pad, f"ribbon@{pad_off:#x}({r.id})"))

    # Centered VM choice windows (var[1] width): ensure every choice fits on 1 line with ~40px bullet+border room
    need_by_val = {}
    for r in rows:
        if not getattr(r, "en", None):
            continue
        for _, rh in r.refs:
            ro = int(rh, 16)
            if not any(op in original[max(0, ro - 24):ro] for op in CHOICE_OPS):
                continue
            lo = max(0, ro - 400)
            ms = list(CHOICE_VAR1_RE.finditer(original[lo:ro]))
            if not ms:
                continue
            m = ms[-1]
            is_u16 = m.group(2) is not None
            val_off = lo + m.start(2 if is_u16 else 1)
            old_b = m.group(2) if is_u16 else m.group(1)
            w_val = int.from_bytes(old_b, "little")
            need = (_line_px(r.en, 1) + 40 + 1) & ~1
            if need > w_val:
                prev = need_by_val.get(val_off)
                if not prev or need > prev[2]:
                    need_by_val[val_off] = (is_u16, old_b, need, r.id)

    for val_off, (is_u16, old_b, need, sid) in sorted(need_by_val.items()):
        cap = 304 if is_u16 else 254
        w_new = min(cap, need)
        new_b = struct.pack("<H" if is_u16 else "<B", w_new)
        if new_b != old_b:
            patches.append((val_off, old_b, new_b, f"choice_w@{val_off:#x}({sid})"))

    return patches


def vm(original, rows, positions=None):
    """A script: overflow goes between the string pool and the label table, whose offset is the first word."""
    data = bytearray(original)
    key = getattr(rows[0], "key", "") if rows else ""
    for at, old_b, new_b, label in vm_layout_patches(key, original, rows):
        require(bytes(data[at:at+len(old_b)]) == old_b, f"unexpected bytes for {label} in {key}+{at:#x}")
        data[at:at+len(old_b)] = new_b
    point = pointer(data)
    left = place(data, rows, lambda r: 4 if r.kind == "dialogue" else 1, point, positions=positions)
    tail = u32(data)
    grown = append(left, point, tail, positions=positions)
    struct.pack_into("<I", data, 0, tail+len(grown))
    return bytes(data[:tail]+grown+data[tail:])


def song(original, rows, positions=None):
    """An ending file: overflow goes to its end. No timing entry shows the lines without a pointer, so they move too."""
    data = bytearray(original)
    point = pointer(data)
    left = place(data, rows, lambda r: 1, point, positions=positions)
    data += bytes(-len(data) % 4)
    return bytes(data+append(left, point, len(data), positions=positions)), []


def bonus(original, rows, positions=None):
    r, = rows
    require(r.off == 20 and u32(original) == len(original)-4, r.id)
    if positions is not None:
        positions[r.id] = 20
    v = r.value()+bytes(4)
    body = original[4:20]+v+bytes(-len(v) % 4)
    return struct.pack("<I", len(body)+4)+body+bytes(4)


def records(original, rows, width, positions=None):
    """The unused fixed-size copies of the bonus texts, cut to their record at a word."""
    data = bytearray(original)
    for r in rows:
        if positions is not None:
            positions[r.id] = r.off
        v = r.value()
        if len(v) >= width:
            v = v[:v.rindex(b" ", 0, width-1)]
        data[r.off:r.off+width] = v.ljust(width, b"\0")
    return bytes(data)


def lists(original, rows, positions=None):
    """Comma and line separated names: the fields change length."""
    out, at = bytearray(), 0
    for r in sorted(rows, key=lambda r: r.off):
        v = r.value()
        out += original[at:r.off]
        if positions is not None:
            positions[r.id] = len(out)
        out += original[r.off:r.off+r.size] if v is None else v
        at = r.off+r.size
    return bytes(out+original[at:])


def table(original, rows, positions=None):
    data = bytearray(original)
    left = place(data, rows, lambda r: 4, pointer(data), positions=positions)
    return bytes(data), left


def pair(data, where, base):
    """(lui offset, addiu offset, file offset of the address that they load)."""
    a, b = (int(x, 16) for x in where.split("+"))
    low = u32(data, b) & 0xffff
    return a, b, ((u32(data, a) & 0xffff) << 16)+(low ^ 0x8000)-0x8000-base


def set_pair(data, a, b, address):
    struct.pack_into("<H", data, a, (address+0x8000) >> 16)
    struct.pack_into("<H", data, b, address & 0xffff)


def scan_refs(b, base, targets):
    """All direct pointers and LUI + ADDIU/ORI pairs (up to 40 instructions apart) targeting any offset in `targets`."""
    found = defaultdict(list)
    words = [x for x, in struct.iter_unpack("<I", b)]
    for i, w in enumerate(words):
        if base <= w < base+len(b) and (w-base) in targets:
            found[w-base].append(["ptr", f"{4*i:X}"])
        if w >> 26 != 15:
            continue
        reg, hi = (w >> 16) & 31, (w & 0xffff) << 16
        for j in range(i+1, min(i+40, len(words))):
            lo = words[j]
            op = lo >> 26
            if op in (9, 13) and ((lo >> 21) & 31) == reg:
                imm = lo & 0xffff
                if op == 9 and imm >= 32768:
                    imm -= 65536
                target = hi+imm-base
                if target in targets:
                    found[target].append(["hi", f"{4*i:X}+{4*j:X}"])
                if ((lo >> 16) & 31) == reg:
                    break
            if op == 15 and ((lo >> 16) & 31) == reg:
                break
            if op in (2, 3) and reg in (1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 24, 25):
                break
            if op == 0 and (lo & 0x3f) == 8:
                break
    return found


def code(original, rows, base, positions=None):
    data = bytearray(original)
    bases = {}
    if base == EXE_BASE:
        for targets, _ in text_ranges.tables(original):
            bases.update({where: target-u32(original, where) for target, where in targets.items()})
        struct.pack_into("<H", data, 0x1233c, ord("1"))  # addiu a0,a0,0x50: the low byte of a fullwidth digit
        require(len(CARD_TITLE) == 46 and original[CARD_TITLE_OFF+46:CARD_TITLE_OFF+48] == b"\x82\x4f",
                "unexpected memory card title")
        data[CARD_TITLE_OFF:CARD_TITLE_OFF+46] = CARD_TITLE

    # Discover longer-distance lui+addiu pairs that text_ranges.references (8-insn window) missed, e.g. LBSG_O minigame help.
    extra = scan_refs(original, base, {r.off for r in rows})
    refs_of = {}
    for r in rows:
        merged = list(r.refs)
        seen = {(k, w) for k, w in merged}
        for k, w in extra.get(r.off, ()):
            if (k, w) not in seen:
                merged.append([k, w])
                seen.add((k, w))
        refs_of[r.id] = merged

    key = getattr(rows[0], "key", "") if rows else ""
    if key == "OVERLAY.GRP/LBSM_O.LZ":
        # Full-name joiner between first name and surname: 0x81 0x45 ('・') -> ASCII space ' ' + NUL.
        for hi_off, lo_off in ((0x0E74, 0x0E90), (0x0F04, 0x0F20), (0x0F94, 0x0FB0), (0x1024, 0x1040)):
            require(u32(original, hi_off) == 0x24030081 and u32(original, lo_off) == 0x24030045,
                    f"unexpected LBSM_O joiner at {hi_off:#x}")
            struct.pack_into("<H", data, hi_off, 0x20)
            struct.pack_into("<H", data, lo_off, 0x00)
        # Status screen Arts tab bottom-right "Details" label: shift 10 px left (-0x4F -> -0x59) to clear right arrow.
        require(u32(original, 0x5E80) == 0x2502FFB1, "unexpected LBSM_O status Details X")
        struct.pack_into("<H", data, 0x5E80, 0xFFA7)
        # Equipment screen stat labels (Attack/Defense/Wisdom/Speed): shift 8 px left (0x18 -> 0x10) so Defense clears 3-digit values.
        require(u32(original, 0xAECC) == 0x24020018, "unexpected LBSM_O equip stats X")
        struct.pack_into("<H", data, 0xAECC, 0x0010)
    if key == "OVERLAY.GRP/BATTLE.BIN":
        for r in rows:
            if r.id == "OVERLAY_BATTLE_09187":
                # BATTLE.BIN+15A0 overwrites byte +2 with the leveling character's index (sb $s3, 2($a1)).
                require(r.value().startswith(b"\x02\x1b\x00"), "OVERLAY_BATTLE_09187 must start with {name:00}")

    if key == "OVERLAY.GRP/NAME.BIN":
        grid = bytearray()
        for line in NAME_GRID:
            require(len(line) == 24, f"NAME_GRID row len {len(line)}")
            for ch in line:
                grid += b"\x81\x40" if ch == " " else bytes([0x80, ord(ch)])
            grid += b"\x01\x07"
        require(len(grid) == 300 and original[0xEC8] == 0, "unexpected NAME.BIN grid span")
        data[0xD9C:0xEC8] = grid
        require(u32(original, 0x690) == 0x00044025 and u32(original, 0xC40) == 0x00A04025,
                "unexpected NAME.BIN routines")
        with tempfile.TemporaryDirectory(dir=ROOT/"work") as tmp:
            path = Path(tmp)/"name.bin"
            path.write_bytes(data)
            build.run(ROOT/"tools/armips/armips.exe", ROOT/"tools/name.asm", "-erroronwarning", cwd=tmp)
            data = bytearray(path.read_bytes())
        require(len(data) == len(original), "NAME.BIN size changed")

    moved = {}

    def point(r, at):
        moved[r.off] = at
        for kind, where in refs_of[r.id]:
            if kind == "rel":
                struct.pack_into("<I", data, int(where, 16), at-bases[int(where, 16)] & 0xffffffff)
            elif kind == "ptr":
                struct.pack_into("<I", data, int(where, 16), base+at)
            else:
                a, b, _ = pair(data, where, base)
                set_pair(data, a, b, base+at)

    # a string that code loads, followed by one without a pointer, can be the base of an array: it stays
    order = sorted(rows, key=lambda r: r.off)
    record = steps(rows)
    first = {a.id for a, b in zip(order, order[1:]) if not b.refs and any(k == "hi" for k, _ in a.refs)
             and record.get(b.id, b.off-a.off) == b.off-a.off}

    # LBSM_O's names pools (0x1142C..0x11565 and 0x118E0..0x11A19) are writable runtime name buffers overwritten via memcpy.
    def writable(r):
        return r.key == "OVERLAY.GRP/LBSM_O.LZ" and r.kind == "names"

    def movable(r):
        if not refs_of[r.id] or r.id in first or writable(r):
            return False
        for kind, where in refs_of[r.id]:
            if kind == "hi" and pair(original, where, base)[2] != r.off:
                return False
            if kind == "ptr" and u32(original, int(where, 16)) != base+r.off:
                return False
        return True

    left = place(data, rows, lambda r: 4 if refs_of[r.id][0][0] == "rel" else 1, point, movable, writable, positions=positions)
    if base == EXE_BASE:
        for r in rows:
            if r.off in SLOT_DIGIT:
                sb = SLOT_DIGIT[r.off]
                at = moved.get(r.off, r.off)
                digit = re.search(rb"[Ss]lot 1", r.value())
                require(digit, r.id)
                set_pair(data, sb-4, sb, base+at+digit.end()-1)
    vacated = {off for off, at in moved.items() if at != off and off not in moved.values()}
    if vacated:
        stale = {off: refs for off, refs in scan_refs(bytes(data), base, vacated).items()
                 if any((k, w) in {(rk, rw) for r in rows if r.off == off for rk, rw in refs_of[r.id]} for k, w in refs)}
        require(not stale, f"stale refs left in {key}: {stale}")
    return bytes(data), left


def script_rows():
    found = defaultdict(list)
    for e in batches.index().values():
        r = Row(e)
        found[r.key].append(r)
    return found


def convert(key, original, rows, positions=None):
    """(new bytes, [(rows, value)] without room) of one unpacked source file."""
    stem = Path(key).stem
    if key == EXE:
        return code(original, rows, EXE_BASE, positions=positions)
    if key.startswith("OVERLAY."):
        return code(original, rows, OVERLAY_BASE, positions=positions)
    if key.startswith(("LBSS.", "LBSO.")):
        width = {"QDAT": 50, "ADAT": 230, "DDAT": 350, "SDAT": 350, "RDAT": 350}.get(stem)
        return (records(original, rows, width, positions=positions) if width else bonus(original, rows, positions=positions)), []
    if key.endswith(".TXT"):
        return lists(original, rows, positions=positions), []
    if key.endswith("SL_NAME2.BIN"):
        return table(original, rows, positions=positions)
    if key.endswith(".BIN"):
        return song(original, rows, positions=positions)
    return vm(original, rows, positions=positions), []


def main():
    import limits
    rows = script_rows()
    data = limits.sources(rows.keys())
    growth = defaultdict(lambda: [0, 0, 0])
    bad = 0
    for key, rs in sorted(rows.items()):
        try:
            new, left = convert(key, data[key], rs)
        except ValueError as e:
            print(f"{key}: {str(e)[:300]}")
            bad += 1
            continue
        g = growth[key.split("/")[0]]
        g[0] += 1
        g[1] += len(new)-len(data[key])
        g[2] = max(g[2], len(new)-len(data[key]))
        bad += len(left)
        for (r, *_), v in left:
            print(f"{key}: no room: {r.id} {len(v)} bytes, slot {r.size}, refs {r.refs}: {v[:50]}")
    for k, (n, total, most) in growth.items():
        print(f"{k}: {n} files, {total:+} bytes, most grown {most:+}")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())
