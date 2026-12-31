"""Export build/text.tsv, build/strings.tsv, build/widths.tsv, and build/file_map.lua from the built layout.

    python -X utf8 tools/qa_export.py

Used by boxes.py (width gate & stress picks), textcover.py (string coverage), qa_gate.py (scoped re-tours),
and tools/debug/cover.lua (live runtime string coverage logging).
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import batches  # noqa: E402
import insert  # noqa: E402
import latin  # noqa: E402
import limits  # noqa: E402
import tlform  # noqa: E402
import windows  # noqa: E402
from text_sources import EXE, JP, ROOT, require  # noqa: E402

BUILD = ROOT / "build"


def export():
    BUILD.mkdir(parents=True, exist_ok=True)
    # 1. Load groups per id from tbl/limits.tsv
    groups_of = {}
    for line in (ROOT / "tbl/limits.tsv").read_text(encoding="utf-8").splitlines()[1:]:
        if not line:
            continue
        sid, grp, *_ = line.split("\t")
        groups_of[sid] = [] if grp == "format" else grp.split(",")

    # 2. Compute exact built offsets per file via insert.convert(..., positions=pos)
    rows_by_key = insert.script_rows()
    sources = limits.sources(set(rows_by_key.keys()))
    ordered_keys = [EXE] + sorted(k for k in rows_by_key if k != EXE)
    file_idx_of = {k: i for i, k in enumerate(ordered_keys)}

    positions = {}
    ovl_sigs = {}
    for key in ordered_keys:
        pos = {}
        new_bytes, left = insert.convert(key, sources[key], rows_by_key[key], positions=pos)
        require(not left, (key, left))
        positions.update(pos)
        if key.startswith("OVERLAY."):
            ovl_sigs[key] = (file_idx_of[key], new_bytes[:8].hex())

    # 3. Write build/text.tsv and build/strings.tsv
    text_lines = ["id\tgroup\tjp\ten"]
    string_lines = ["# id\thex_id"]
    idx = batches.index()
    for sid, entry in idx.items():
        grps = groups_of.get(sid, [])
        if not grps:
            continue
        r = insert.Row(entry)
        val = r.value()
        if r.kind == "grid":
            en_drawn = "ABCDE    abcde     01234"
        elif r.kind == "card":
            en_drawn = "Rubbish Blazon"
        elif val is not None:
            en_drawn = windows.drawn(JP.decode(val, length=len(val))[0])
        else:
            en_drawn = windows.drawn(r.en or "")
        jp_drawn = windows.drawn(r.jp)
        for i, g in enumerate(grps):
            name = sid if i == 0 else f"{sid}#{i + 1}"
            text_lines.append("\t".join((name, g, jp_drawn, en_drawn)))

        fidx = file_idx_of[r.key]
        off = positions[sid]
        require(0 <= off < (1 << 20), (sid, off))
        hex_id = f"{(fidx << 20) | off:08X}"
        string_lines.append(f"{sid}\t{hex_id}")

    (BUILD / "text.tsv").write_text("\n".join(text_lines) + "\n", encoding="utf-8", newline="\n")
    (BUILD / "strings.tsv").write_text("\n".join(string_lines) + "\n", encoding="utf-8", newline="\n")

    # 4. Write build/widths.tsv for boxes.py --widest
    width_lines = [f"{ch}\t{px}" for ch, px in latin.WIDTHS.items()]
    (BUILD / "widths.tsv").write_text("\n".join(width_lines) + "\n", encoding="utf-8", newline="\n")

    # 5. Write build/file_map.lua for live runtime coverage logging
    lua = ["return {", "  ovl = {"]
    for key, (fidx, sig) in sorted(ovl_sigs.items()):
        lua.append(f'    ["{sig}"] = {fidx}, -- {key}')
    lua.append("  },")
    lua.append("  dat = {")
    for key in ordered_keys:
        if key.endswith(".DAT"):
            # VM stores paths like \SYSD.GRP\RU04_00.DAT -> normalize uppercase forward slash
            lua.append(f'    ["{key.upper()}"] = {file_idx_of[key]},')
    lua.append("  },")
    lua.append("}")
    (BUILD / "file_map.lua").write_text("\n".join(lua) + "\n", encoding="utf-8", newline="\n")
    print(f"exported {len(string_lines) - 1} strings, {len(text_lines) - 1} box contexts, {len(ordered_keys)} files")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    export()
