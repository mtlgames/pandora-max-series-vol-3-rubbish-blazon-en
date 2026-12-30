"""Branches of the story scripts (*.DAT bytecode), so a chapter export can mark which lines are alternatives.

marks(source, entries) -> {row id: [lines to show before it]}

Bytecode: two opcode bytes, then arguments: 03 <u32> file offset, 06 <s32> offset relative to the argument's end - 16,
08 .. 09 expression. 01 0A: go to the offset when the expression is true. 01 04: go to. 01 07: return.
13 xx: one entry of a choice window, with its text and, for 13 09, where it leads.
"""
import struct
from functools import lru_cache

import archives
from text_sources import ROOT

GOTO, IF, RETURN = (1, 4), (1, 0x0A), (1, 7)


def operand(b, i):
    k = b[i]
    if k in (0, 1, 2):
        return i+1+(1, 2, 4)[k]
    if k == 8:
        return expression(b, i)
    if 0x0A <= k <= 0x0E:
        return operand(b, i+1)
    if k == 7:
        return i+5
    raise ValueError(f"operand {k:02X} at {i:X}")


def expression(b, i):
    i = operand(b, i+1)
    while b[i] != 9:
        i = operand(b, i+1)
    return i+1


def ops(b, end):
    """(address, opcode, [file offsets in the arguments], [relative targets], [expressions])"""
    i = 0x10
    while i < end:
        at, code, offsets, targets, tests = i, (b[i], b[i+1]), [], [], []
        i += 2
        while i < end and b[i] in (3, 6, 8):
            if b[i] == 8:
                stop = expression(b, i)
                tests.append(b[i:stop])
                i = stop
            else:
                value = struct.unpack_from("<i", b, i+1)[0]
                i += 5
                offsets.append(value) if b[i-5] == 3 else targets.append(i+value-16)
        yield at, code, offsets, targets, tests


@lru_cache(None)
def member(source):
    archive, name = source.split("/", 1)
    a = archives.Archive((ROOT/"work/disc/tree/RUBBISH"/archive).read_bytes())
    return next((a.read(i) for i, m in enumerate(a.members) if m.name == name), None)


def marks(source, entries):
    """entries: [(id, offset, [places that point to it], is it shown)] of one script. A line that isn't shown (its text
    came up before) passes its marks on to the next one."""
    if not entries:
        return {}
    data = member(source)
    text = {offset: sid for sid, offset, *_ in entries}
    shown = {e[0] for e in entries if e[3]}
    code = list(ops(data, max(place for e in entries for place in e[2])+4))
    said = [(at, [text[o] for o in offsets if o in text]) for at, _, offsets, _, _ in code]
    spoken = [at for at, ids in said if ids]

    def crosses(a, z):  # a jump matters when it skips or repeats text
        return any(min(a, z) < at < max(a, z) for at in spoken)

    jumps, labels = {}, set()
    for at, op, offsets, targets, tests in code:
        to = targets[0] if op == GOTO and targets else offsets[-1] if op == IF and offsets else None
        if to is not None and crosses(at, to):
            jumps[at] = f"when {tests[0][1:-1].hex(' ')} {tests[-1][1:-1].hex(' ')}: go to {to:X}" if op == IF and tests \
                else f"go to {to:X}"
            labels.add(to)
        if op[0] == 0x13 and any(o in text for o in offsets):
            labels |= {o for o in offsets if o not in text}
    starts = {at for at, *_ in code}
    before, waiting = {}, []
    for (at, op, offsets, _, _), (_, ids) in zip(code, said):
        if at in labels:
            waiting.append(f"-- {at:X}:")
        if at in jumps:
            waiting.append(f"-- {jumps[at]}")
        elif op == RETURN and waiting[-1:] != ["-- return"]:
            waiting.append("-- return")
        if ids and op[0] == 0x13:
            to = [o for o in offsets if o not in text and o in starts]
            waiting.append("-- choice" + (f", leads to {to[0]:X}" if to else ""))
        for sid in ids:
            if len(waiting) > 8:  # a run of helper routines
                waiting[3:-3] = ["-- ..."]
            if waiting and sid in shown:
                before.setdefault(sid, []).extend(waiting)
                waiting = []
    return before
