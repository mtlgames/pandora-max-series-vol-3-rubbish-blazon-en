"""Run the in-game string viewer on any set of string IDs (from a script .DAT, EXE table, or TSV).

    python -X utf8 tools/debug/view_strings.py --rom build/rubbish_blazon_en.cue --out work/qa/viewer_demo
           --dat SYSD.GRP/RU01_00.DAT --limit 12 --sheet
    python -X utf8 tools/debug/view_strings.py --rom build/rubbish_blazon_en.cue --out work/qa/viewer_tsv
           --tsv script/sysd.tsv --col jp --start 5576 --limit 6 --sheet

Generates a Lua table of {id, raw} entries, runs PCSX-Redux with tools/debug/string_viewer.lua (--debugger),
logs "TEXT <id>" for textcover.py, and optionally builds a cropped 2x dialogue-box contact sheet via sheet.py.
"""
import argparse
import struct
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
RUBBISH = ROOT / "work/disc/tree/RUBBISH"
sys.path.append(str(HERE.parent))
from text_sources import JP  # noqa: E402


def parse_grp_member(grp_name: str, member: str) -> bytes:
    path = RUBBISH / grp_name
    data = path.read_bytes()
    _, count = struct.unpack_from("<II", data, 0)
    for i in range(count):
        name_off, _, size, offset = struct.unpack_from("<HHII", data, 8 + i * 12)
        end = data.find(b"\x00", name_off)
        name = data[name_off:end].decode("ascii", "replace")
        if name.upper() == member.upper():
            return data[offset : offset + size]
    raise KeyError(f"{member} not found in {grp_name}")


# Exact payload lengths (first byte N) for each valid text control sub-op 0x00..0x24 (docs/re/text-engine.md)
CTRL_LEN = {
    0x00: 1, 0x01: 2, 0x02: 1, 0x03: 1, 0x04: 1, 0x05: 1, 0x06: 1, 0x07: 1,
    0x08: 1, 0x09: 1, 0x0A: 1, 0x0B: 1, 0x0C: 2, 0x0D: 2, 0x0E: 2, 0x0F: 2,
    0x10: 2, 0x11: 1, 0x12: 1, 0x13: 1, 0x14: 1, 0x15: 1, 0x16: 1, 0x17: 2,
    0x18: 2, 0x19: 3, 0x1A: 5, 0x1B: 2, 0x1C: 1, 0x1D: 2, 0x1E: 1, 0x1F: 1,
    0x20: 2, 0x21: 2, 0x22: 2, 0x23: 2, 0x24: 3,
}


def read_game_string(b: bytes, start: int, end_limit: int) -> bytes | None:
    """Read and validate one game dialogue string starting at `start`, stepping over self-framing control codes."""
    p = start
    sjis_chars = 0
    while p < end_limit:
        ch = b[p]
        if ch == 0x00:
            return b[start:p] if sjis_chars > 0 else None
        if 0x01 <= ch <= 0x20:
            if p + ch >= end_limit:
                return None
            sub = b[p + 1]
            if CTRL_LEN.get(sub) != ch:
                return None
            p += ch + 1
        else:
            if p + 1 >= end_limit:
                return None
            b1 = b[p + 1]
            if ((0x81 <= ch <= 0x9F) or (0xE0 <= ch <= 0xFC)) and (0x40 <= b1 <= 0xFC and b1 != 0x7F):
                sjis_chars += 1
            elif not (0x21 <= ch <= 0x7E and 0x21 <= b1 <= 0x7E):
                return None
            p += 2
    return None


def load_from_dat(spec: str, start: int, limit: int) -> list[tuple[str, bytes]]:
    grp_name, member = spec.split("/", 1)
    b = parse_grp_member(grp_name, member)
    u0 = struct.unpack_from("<I", b, 0)[0]
    # String pool always sits after the highest bytecode label offset
    nlabels = (len(b) - u0) // 32
    max_code = 0x10
    for i in range(nlabels):
        boff = struct.unpack_from("<I", b, u0 + i * 32 + 28)[0]
        if max_code < boff < u0:
            max_code = boff
    seen = set()
    rows = []
    for p in range(0x10, u0 - 5):
        if b[p] == 0x03:
            v = struct.unpack_from("<I", b, p + 1)[0]
            if max_code < v < u0 and v not in seen:
                raw = read_game_string(b, v, u0)
                if raw and b"\\" not in raw:
                    seen.add(v)
                    rows.append((f"{member}_{v:05X}", raw))
    rows.sort(key=lambda r: r[0])
    return rows[start : start + limit] if limit > 0 else rows[start:]


def load_from_tsv(path: Path, id_col: str, text_col: str, start: int, limit: int) -> list[tuple[str, bytes]]:
    lines = path.read_text(encoding="utf-8").splitlines()
    hdr = lines[0].split("\t")
    i_id = hdr.index(id_col)
    i_tx = hdr.index(text_col)
    rows = []
    for ln in lines[1:]:
        if not ln.strip():
            continue
        cols = ln.split("\t")
        sid = cols[i_id]
        tx = cols[i_tx] if i_tx < len(cols) else ""
        if not tx:
            continue
        # Extracted rows use named controls, including zero-valued arguments.
        raw = JP.encode(tx.replace("\\n", "{nl}"))
        rows.append((sid, raw))
    return rows[start : start + limit] if limit > 0 else rows[start:]


def write_lua_table(path: Path, rows: list[tuple[str, bytes]]) -> None:
    lines = ["return {"]
    for sid, raw in rows:
        esc = "".join(f"\\{b}" for b in raw)
        sid_esc = sid.replace("\\", "\\\\").replace('"', '\\"')
        lines.append(f'  {{ id = "{sid_esc}", raw = "{esc}" }},')
    lines.append("}")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--rom", type=Path, default=ROOT / "build/rubbish_blazon_en.cue")
    ap.add_argument("--out", type=Path, required=True)
    src = ap.add_mutually_exclusive_group(required=True)
    src.add_argument("--dat", help="archive/file in work/disc/tree/RUBBISH, e.g. SYSD.GRP/RU01_00.DAT")
    src.add_argument("--tsv", type=Path, help="TSV file with id and text columns")
    ap.add_argument("--id-col", default="id")
    ap.add_argument("--col", default="jp", help="TSV text column to render")
    ap.add_argument("--start", type=int, default=0)
    ap.add_argument("--limit", type=int, default=12)
    ap.add_argument("--frames", type=int, default=12000)
    ap.add_argument("--sheet", action="store_true", help="build 2x cropped dialogue-box contact sheet")
    ap.add_argument("--crop", default="0,140,320,100", help="x,y,w,h dialogue box crop for --sheet")
    a = ap.parse_args()

    if a.dat:
        rows = load_from_dat(a.dat, a.start, a.limit)
    else:
        rows = load_from_tsv(a.tsv, a.id_col, a.col, a.start, a.limit)
    if not rows:
        sys.exit("no strings selected")

    a.out.mkdir(parents=True, exist_ok=True)
    lua_data = (a.out / "strings.lua").resolve()
    write_lua_table(lua_data, rows)

    cmd = [
        sys.executable, "-X", "utf8", str(ROOT / "tools/skill.py"), "emu.py", str(a.rom),
        "--out", str(a.out),
        "--debugger",
        "--script", str(HERE / "string_viewer.lua"),
        "--var", f"STRINGS_LUA=[[{lua_data.as_posix()}]]",
        "--frames", str(a.frames),
        "--smoke",
    ]
    r = subprocess.run(cmd, cwd=ROOT)
    if r.returncode != 0:
        sys.exit(r.returncode)

    log = (a.out / "log.txt").read_text(encoding="utf-8", errors="replace")
    shown = sum(1 for ln in log.splitlines() if ln.startswith("TEXT "))
    print(f"viewer ok: {shown}/{len(rows)} strings logged in {a.out / 'log.txt'}")
    if shown != len(rows):
        sys.exit(f"viewer mismatch: expected {len(rows)} TEXT lines, got {shown}")

    if a.sheet:
        shots = sorted(a.out.glob("s*.png"))
        if shots:
            scmd = [
                sys.executable, "-X", "utf8", str(ROOT / "tools/skill.py"), "sheet.py",
                *[str(p) for p in shots],
                "--crop", a.crop, "--zoom", "2", "--cols", "2",
                "--out", str(a.out / "viewer_sheet.png"),
            ]
            subprocess.run(scmd, cwd=ROOT, check=True)


if __name__ == "__main__":
    main()
