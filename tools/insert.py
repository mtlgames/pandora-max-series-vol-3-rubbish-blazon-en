"""insert.py: the English of script/*.tsv compiled into the original files (tools/build.py uses it).

    python -X utf8 tools/insert.py        report: bytes per archive, and every string that does not fit (exit 1)

A file's own text slots are the room for its English: the freed slots are pooled, each string goes where it fits and
its pointers follow. VM scripts (*.DAT), song texts and the numbered bonus files may grow; the EXE and the overlays may
not."""
import re
import struct
import sys
from bisect import insort
from collections import defaultdict
from pathlib import Path

import batches
import text_ranges
import tlform
from text_sources import EXE, JP, ROOT, require, u32

# code at 80022340 writes the slot digit into these messages: string offset -> offset of its sb (the lui is before it)
SLOT_DIGIT = {s: 0x12344+8*i for i, s in enumerate((0x12a13, 0x12b2f, 0x12b56, 0x12b9d, 0x12bf6, 0x12c4f, 0x12ca0))}
OVERLAY_BASE = 0x801DE4B0
EXE_BASE = 0x80010000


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
        markup, bad = tlform.compose({"jp": self.jp}, self.en, self.box, self.limit)
        require(not bad, (self.id, bad))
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


def place(data, rows, end, point, movable=lambda r: True):
    """Pool the slots of the movable rows and store every value once, longest first; the others stay where they are.
    Returns [(rows, value)] that found no room.

    end(row): terminator bytes; point(row, offset) writes the pointers."""
    texts, extents, left, record = defaultdict(list), [], [], steps(rows)
    for r in rows:
        v = r.value()
        if v is None:
            continue
        stop = r.off+r.size
        zeros = stop
        while zeros < len(data) and not data[zeros]:
            zeros += 1
        # The padding behind a string is free up to the next word, or to the next record of an array. More zeros can be
        # a variable: the pause menu keeps the switch of a debug meter right behind a string.
        spare = min(zeros, r.off+record[r.id] if r.id in record else stop+1+-(stop+1) % 4)
        if movable(r):
            stop = max(stop+end(r), spare)
            extents.append((r.off, stop))
            texts[v+bytes(end(r))].append(r)
        elif len(v) <= max(r.size, spare-r.off-1):
            data[r.off:max(stop, r.off+len(v))] = v.ljust(r.size, b"\0")
            unused = max(stop, r.off+len(v))+4
            if r.id in record and spare == r.off+record[r.id] and unused < spare:  # the end of a long fixed record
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
    return left


def pointer(data):
    """Moves file-relative pointers."""
    def point(r, at):
        for kind, where in r.refs:
            require(kind == "abs" and u32(data, int(where, 16)) == r.off, r.id)
            struct.pack_into("<I", data, int(where, 16), at)
    return point


def append(left, point, at):
    """The strings without room as one block for file offset `at`, word-aligned."""
    grown = bytearray()
    for rows, v in left:
        for r in rows:
            point(r, at+len(grown))
        grown += v
    return grown+bytes(-len(grown) % 4)


def vm(original, rows):
    """A script: overflow goes between the string pool and the label table, whose offset is the first word."""
    data = bytearray(original)
    point = pointer(data)
    left = place(data, rows, lambda r: 4 if r.kind == "dialogue" else 1, point)
    tail = u32(data)
    grown = append(left, point, tail)
    struct.pack_into("<I", data, 0, tail+len(grown))
    return bytes(data[:tail]+grown+data[tail:])


def song(original, rows):
    """An ending file: overflow goes to its end. No timing entry shows the lines without a pointer, so they move too."""
    data = bytearray(original)
    point = pointer(data)
    left = place(data, rows, lambda r: 1, point)
    data += bytes(-len(data) % 4)
    return bytes(data+append(left, point, len(data))), []


def bonus(original, rows):
    r, = rows
    require(r.off == 20 and u32(original) == len(original)-4, r.id)
    v = r.value()+bytes(4)
    body = original[4:20]+v+bytes(-len(v) % 4)
    return struct.pack("<I", len(body)+4)+body+bytes(4)


def records(original, rows, width):
    """The unused fixed-size copies of the bonus texts, cut to their record at a word."""
    data = bytearray(original)
    for r in rows:
        v = r.value()
        if len(v) >= width:
            v = v[:v.rindex(b" ", 0, width-1)]
        data[r.off:r.off+width] = v.ljust(width, b"\0")
    return bytes(data)


def lists(original, rows):
    """Comma and line separated names: the fields change length."""
    out, at = bytearray(), 0
    for r in sorted(rows, key=lambda r: r.off):
        v = r.value()
        out += original[at:r.off]+(original[r.off:r.off+r.size] if v is None else v)
        at = r.off+r.size
    return bytes(out+original[at:])


def table(original, rows):
    data = bytearray(original)
    return bytes(data), place(data, rows, lambda r: 4, pointer(data))


def pair(data, where, base):
    """(lui offset, addiu offset, file offset of the address that they load)."""
    a, b = (int(x, 16) for x in where.split("+"))
    low = u32(data, b) & 0xffff
    return a, b, ((u32(data, a) & 0xffff) << 16)+(low ^ 0x8000)-0x8000-base


def set_pair(data, a, b, address):
    struct.pack_into("<H", data, a, (address+0x8000) >> 16)
    struct.pack_into("<H", data, b, address & 0xffff)


def code(original, rows, base):
    data = bytearray(original)
    bases = {}
    if base == EXE_BASE:
        for targets, _ in text_ranges.tables(original):
            bases.update({where: target-u32(original, where) for target, where in targets.items()})
        struct.pack_into("<H", data, 0x1233c, ord("1"))  # addiu a0,a0,0x50: the low byte of a fullwidth digit

    def point(r, at):
        for kind, where in r.refs:
            if kind == "rel":
                struct.pack_into("<I", data, int(where, 16), at-bases[int(where, 16)] & 0xffffffff)
            elif kind == "ptr":
                struct.pack_into("<I", data, int(where, 16), base+at)
            else:
                a, b, _ = pair(data, where, base)
                set_pair(data, a, b, base+at)
        if base == EXE_BASE and r.off in SLOT_DIGIT:
            sb = SLOT_DIGIT[r.off]
            digit = re.search(rb"[Ss]lot 1", r.value())
            require(digit, r.id)
            set_pair(data, sb-4, sb, base+at+digit.end()-1)

    # a string that code loads, followed by one without a pointer, can be the base of an array: it stays
    order = sorted(rows, key=lambda r: r.off)
    record = steps(rows)
    first = {a.id for a, b in zip(order, order[1:]) if not b.refs and any(k == "hi" for k, _ in a.refs)
             and record.get(b.id, b.off-a.off) == b.off-a.off}

    def movable(r):
        if not r.refs or r.id in first:
            return False
        for kind, where in r.refs:
            if kind == "hi" and pair(original, where, base)[2] != r.off:
                return False
            if kind == "ptr" and u32(original, int(where, 16)) != base+r.off:
                return False
        return True

    left = place(data, rows, lambda r: 4 if r.refs[0][0] == "rel" else 1, point, movable)
    return bytes(data), left


def script_rows():
    found = defaultdict(list)
    for e in batches.index().values():
        r = Row(e)
        found[r.key].append(r)
    return found


def convert(key, original, rows):
    """(new bytes, [(rows, value)] without room) of one unpacked source file."""
    stem = Path(key).stem
    if key == EXE:
        return code(original, rows, EXE_BASE)
    if key.startswith("OVERLAY."):
        return code(original, rows, OVERLAY_BASE)
    if key.startswith(("LBSS.", "LBSO.")):
        width = {"QDAT": 50, "ADAT": 230, "DDAT": 350, "SDAT": 350, "RDAT": 350}.get(stem)
        return (records(original, rows, width) if width else bonus(original, rows)), []
    if key.endswith(".TXT"):
        return lists(original, rows), []
    if key.endswith("SL_NAME2.BIN"):
        return table(original, rows)
    if key.endswith(".BIN"):
        return song(original, rows)
    return vm(original, rows), []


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
