"""Extract SLPS-02637. --write creates script/*.tsv, --check compares without touching English."""
import argparse
import hashlib
import re
from collections import Counter, defaultdict
from pathlib import Path

import check_rom
from build import ROM
from text_ranges import DIGITS, POOLS, references, tables
from text_sources import EXE, JP, ROOT, require, sources, u32

FIXED = {"QDAT": (50, 50), "ADAT": (50, 230), "DDAT": (30, 350),
         "SDAT": (18, 350), "RDAT": (68, 350)}
HEADER = "id\tbox\ten\tjp\tsource\toffset\tsize\trefs"
DATA = {"empty", "path", "label", "jump", "digits", "control", "trace", "soundlist", "clock"}


def read(b, start, limit, plain=False):
    """Never split at zero-valued arguments. Read only within this record."""
    if plain:
        n = b.index(0, start, limit) - start
        return JP.decode(b, start, n)[0], start+n
    text, n = JP.decode(b, start, maxlen=limit-start)
    require(start+n <= limit, f"control overrun {start:X}")
    return text.removesuffix("{end}"), start+n-1


class Inventory:
    def __init__(self):
        self.script = defaultdict(list)
        self.data = []
        self.copies = ["source\tpath\tindices"]
        self.summary = ["source\tbytes\tsha256\tcopies\ttext\tdata\tpayload_bytes"]
        self.counts = Counter()

    def extract(self, key, b, locations):
        self.key = key
        self.b = b
        self.cover = bytearray(len(b))
        self.stem = Path(key).stem
        self.prefix = key.split(".")[0] + "_" + self.stem if key != EXE else "EXE"
        self.group = key.split(".")[0].lower()
        before = self.counts.total()
        excluded = len(self.data)
        for path, slots in locations:
            self.copies.append(f"{key}\t{path}\t" + ("/".join(map(str, slots)) or "-"))
        if key == EXE or key.startswith("OVERLAY."):
            self.code()
        elif key.startswith(("LBSS.", "LBSO.")):
            self.bonus()
        elif key.endswith(".TXT"):
            self.group = "lists"
            self.lists()
        elif key.endswith("SL_NAME2.BIN"):
            self.group = "lists"
            require(u32(b) == len(b)-4 and u32(b, 16) == 0xe4 and not u32(b, 0xe0), key)
            self.relative({u32(b, i): i for i in range(16, 0xe0, 4)}, u32(b), "convert")
        elif key.endswith(".BIN"):
            self.group = "ending"
            self.ending()
        else:
            self.vm()
        excluded = len(self.data) - excluded
        rows = self.counts.total() - before - excluded
        self.summary.append(f"{key}\t{len(b)}\t{hashlib.sha256(b).hexdigest()}\t{len(locations)}"
                            f"\t{rows}\t{excluded}\t{sum(self.cover)}")

    def add(self, start, stop, kind, refs=(), text=None):
        b = self.b
        require(0 <= start <= stop <= len(b) and not any(self.cover[start:stop]),
                f"{self.key} overlap or bounds {start:X}..{stop:X}")
        raw = b[start:stop]
        if text is None:
            text, used = JP.decode(raw, length=len(raw))
            require(used == len(raw), f"{self.key} truncated token at {start:X}")
        sid = f"{self.prefix}_{start:05X}"
        require(JP.encode(text) == raw, f"{sid} failed roundtrip")
        self.cover[start:stop] = b"\1" * len(raw)
        if not text:
            kind = "empty"
        elif re.fullmatch(r"(?:\{\w+(?::[0-9A-F]+)?\})+", text):
            kind = "control"
        self.counts[kind] += 1
        line = "\t".join((sid, kind, "", text, self.key, f"{start:X}", str(len(raw)),
                          ",".join(refs) or "-"))
        (self.data if kind in DATA else self.script[self.group]).append(line)

    def vm(self):
        b = self.b
        tail = u32(b)
        labels = range(tail, len(b)-4, 32)
        if tail == 16:
            require(len(b) == 20, self.key)
            return
        high = max((u32(b, i+28) for i in labels), default=16)
        candidates = defaultdict(list)
        for m in re.finditer(b"\x03", b[16:tail-4]):
            p = m.start()+17
            v = u32(b, p)
            if high < v < tail:
                candidates[v].append(p)
        # In thirteen maps 03 also targets a shared code block after the last label.
        # A literal has its own copy even when identical to another literal.
        start = min(v for v, ps in candidates.items() if len(ps) == 1)
        require(start % 4 == 0 and high < start, self.key)
        for v, ps in candidates.items():
            require(max(ps)+4 <= start, f"{self.key} pointer inside pool")
            if v < start:
                require(len(ps) in (3, 4) and b[v:v+2] in (b"\x18+", b"\x01\x08"),
                        f"{self.key} unexpected code ref {v:X}")
            else:
                require(len(ps) == 1, self.key)
        require(not re.search(rb"(?:[\x82\x83][\x40-\xfc]){3,}", b[16:start]), self.key)
        for i in labels:
            self.add(i, i+len(b[i:i+24].split(b"\0", 1)[0]), "label")
        vs = sorted(v for v in candidates if v >= start)
        display = False
        for v, stop in zip(vs, vs[1:]+[tail]):
            p, = candidates[v]
            # First pool is ASCIZ. The second starts aligned and has FOUR
            # terminator bytes per entry, even for a one-command string.
            if not display and v % 4 == 0 and b[v] not in (0, 92) and b[stop-4:stop] == bytes(4):
                display = True
            text, end = read(b, v, stop, plain=not display)
            pad = 4 if display else 1
            require(b[end:end+pad] == bytes(pad) and 0 <= stop-end-pad <= 3,
                    f"{self.key} gap at {v:X}..{stop:X} end {end:X}")
            if display:
                require(stop-end == 4 or stop == tail, f"{self.key} extra bytes at {end:X}")
                kind = "dialogue"
            elif b[p-3:p-1] == b"\x01\x5c":
                kind = "title"
            elif b[p-7:p-1] == b"\x27\x01\x08\0\0\x09":
                kind = "debug"
            else:
                kind = "path" if "\\" in text else "label"
            if not display and stop-end > 1:
                require(stop % 4 == 0, f"{self.key} unexpected ASCIZ padding at {end:X}")
            self.add(v, end, kind, [f"abs:{p:X}"], text)
        require(display, self.key)

    def lists(self):
        b = self.b
        if self.key.startswith("RUSOUND"):
            for m in re.finditer(rb"[^\t\r\n]+", b):
                self.add(*m.span(), "soundlist")
            return
        require(b.endswith(b"\r\n") and b"EOF\r\n" in b, self.key)
        for m in re.finditer(rb"([^\r\n]*)\r\n", b):
            line = m[1]
            if not line or line == b"EOF":
                continue
            if self.stem == "ENEMYDAT":
                fields = line.split(b",")
                require(len(fields) == 6 and fields[0].isdigit(), line)
                a = m.start()+len(fields[0])+1
                self.add(a, a+len(fields[1]), "enemy")
            else:
                kind = {"LABEL": "label", "TITLE": "title", "FILELIST": "path"}[self.stem]
                self.add(*m.span(1), kind)

    def bonus(self):
        b = self.b
        if self.stem in FIXED:
            count, width = FIXED[self.stem]
            require(len(b) == count*width, self.key)
            for i in range(0, len(b), width):
                end = b.index(0, i, i+width)
                require(not any(b[end:i+width]), self.key)
                self.add(i, end, "fixed", [f"slot:{width}"])
        else:
            require(u32(b) == len(b)-4 and u32(b, 16) == 20 and not u32(b, len(b)-4), self.key)
            self.relative({20: 16}, u32(b), "question" if self.stem[0] == "Q" else "comment")

    def ending(self):
        b = self.b
        index = u32(b, 4)
        stop = u32(b, index)
        refs = defaultdict(list)
        for i in range(12, index, 16):
            require(u32(b, i-4) == 2 and u32(b, i+4) == (0 if i+8 == index else 1), self.key)
            refs[u32(b, i)].append(f"abs:{i:X}")
        i = min(refs)
        require(u32(b, i-4) == 0 and b[u32(b):].startswith(b"ending.xad\\"), self.key)
        while i < stop and b[i]:
            text, end = read(b, i, stop)
            self.add(i, end, "lyrics", refs.pop(i, ()), text)
            i = end+1
        require(not refs and stop-i <= 3 and not any(b[i:stop]), self.key)
        self.add(u32(b), len(b)-1, "path", ["abs:0"])

    def relative(self, targets, limit, kind):
        vs = list(targets)
        for v, stop in zip(vs, vs[1:]+[limit]):
            text, end = read(self.b, v, stop)
            require(self.b[end:end+4] == bytes(4) and
                    (stop-end == 4 or stop == limit and 4 <= stop-end <= 11),
                    f"{self.key} table gap {v:X}..{stop:X}")
            tag = "rel" if self.key == EXE else "abs"
            self.add(v, end, kind, [f"{tag}:{targets[v]:X}"], text)

    def code(self):
        k = EXE if self.key == EXE else self.stem
        b = self.b
        refs = references(b, 0x80010000 if k == EXE else 0x801de4b0)
        if k == EXE:
            for targets, limit in tables(b):
                self.relative(targets, limit, "catalog")
        for kind, ranges in POOLS.get(k, {}).items():
            for i, stop in ranges:
                while i < stop:
                    if not b[i]:
                        i += 1
                        continue
                    text, end = read(b, i, stop, plain=kind == "trace")
                    # Some pointers enter a suffix. The name grid has six row
                    # pointers and the card template's clock is updated in place.
                    cuts = [v for v in range(i+1, end) if v in refs]
                    for v in cuts:
                        require((k == EXE and v in (0x12dbd, 0x5cf22)) or
                                (k == "NAME" and v in range(0xdce, 0xec8, 50)),
                                f"unreviewed interior reference {v:X}: {refs[v]}")
                    for a, z in zip([i]+cuts, cuts+[end]):
                        box = "clock" if k == EXE and a == 0x5cf22 else kind
                        self.add(a, z, box, refs[a], None if cuts else text)
                    i = end+1
        for v in DIGITS.get(k, ()):
            require(b[v:v+20] == "０１２３４５６７８９".encode("cp932"), f"{k} digits {v:X}")
            self.add(v, v+(32 if k == EXE else 20), "digits", refs[v])
        # Independent of the pool boundaries. The only remaining kana runs
        # are the two copies of the SDK's code conversion table.
        for m in re.finditer(rb"(?:\x82[\x9f-\xf1]|\x83[\x40-\x7e\x80-\x96]){3,}", b):
            if k == EXE and m.start() in (0x751a1, 0x751b7, 0x752c1, 0x752d7):
                continue
            require(all(self.cover[m.start():m.end()]), f"uncovered kana {k} at {m.start():X}")


def collect():
    check_rom.check()
    dump = ROOT / f"rom/{ROM}.bin"
    result = Inventory()
    for key, b, locations in sorted(sources(dump)):
        try:
            result.extract(key, b, locations)
        except ValueError as e:
            raise ValueError(f"{key}: {e}") from e
    return result


def validate(lines, expected, path):
    """Ignore only the editable English field. In particular, never strip spaces."""
    require(len(lines) == len(expected), f"{path}: expected {len(expected)} lines, got {len(lines)}")
    for n, (line, original) in enumerate(zip(lines, expected), 1):
        if line != original and n > 1:
            cols = line.split("\t")
            require(len(cols) == 8, f"{path}:{n}: expected eight columns")
            cols[2] = ""
            line = "\t".join(cols)
        require(line == original, f"{path}:{n}: extraction mismatch")


def save(path, lines):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines)+"\n", encoding="utf8", newline="\n")


def verify(result, write=False):
    script = ROOT / "script"
    audit = ROOT / "docs/re"
    files = {script / f"{key}.tsv": [HEADER]+rows for key, rows in result.script.items()}
    files[audit / "text-copies.tsv"] = result.copies
    files[audit / "text-coverage.tsv"] = result.summary
    ids = set()
    for lines in result.script.values():
        for row in lines:
            cols = row.split("\t")
            require(len(cols) == 8 and cols[0] not in ids and cols[3], row)
            ids.add(cols[0])
    if write:
        # Initial export only. Never erase work in a later translation phase.
        for path in files:
            if path.parent == script and path.exists():
                require(all(len(c) == 8 and not c[2] for c in
                            (line.split("\t") for line in path.read_text(encoding="utf8").splitlines()[1:])),
                        f"{path} contains translations or malformed rows")
        for path, lines in files.items():
            save(path, lines)
    for path, lines in files.items():
        got = path.read_text(encoding="utf8").splitlines()
        if path.parent == script:
            validate(got, lines, path)
        else:
            require(got == lines, f"{path}: changed coverage")
    for path in script.glob("*.tsv"):
        if path not in files:
            require(not path.read_text(encoding="utf8").startswith(HEADER), f"unexpected {path}")
    save(ROOT / "work/extract/data.tsv", [HEADER]+result.data)
    print(f"Original disc: {len(result.copies)-1} locations, {len(result.summary)-1} distinct sources")
    print(f"Roundtrip: {len(ids)} text rows, {len(result.data)} non-translatable records, "
          f"{result.counts.total()} total. Coverage and source columns match.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--write", action="store_true", help="export before translation starts")
    mode.add_argument("--check", action="store_true", help="check all source columns against the dump")
    args = parser.parse_args()
    verify(collect(), args.write)


if __name__ == "__main__":
    main()
