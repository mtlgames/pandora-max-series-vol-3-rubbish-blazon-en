"""Run the in-game string viewer across all displayable strings for Phase 8 textcover.py coverage.

    python -X utf8 tools/qa_cover.py [--chunks 24] [--jobs 4]

Splits all strings in build/strings.tsv (excluding non-TextBox/unreachable waived rows) into parallel blocks,
renders every single string through the game's real VWF text engine (0x80017A3C) via string_viewer.lua, logs
"TEXT <hex_id>" under work/qa/cover/viewer_XX/log.txt, and verifies zero timeouts.
"""
import argparse
import hashlib
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import batches  # noqa: E402
import insert  # noqa: E402
import skill  # noqa: E402
from text_sources import ROOT  # noqa: E402

sys.path.append(str(Path(skill.SKILL) / "scripts"))
import pool  # noqa: E402

OUT = ROOT / "work/qa/cover"
ROM = ROOT / "build/rubbish_blazon_en.cue"
STRINGS = ROOT / "build/strings.tsv"
WAIVE = ROOT / "docs/text_unshown.tsv"


def load_waived():
    if not WAIVE.is_file():
        return set()
    out = set()
    for line in WAIVE.read_text(encoding="utf-8").splitlines():
        if not line or line.startswith("#"):
            continue
        cols = line.split("\t")
        if len(cols) >= 2 and cols[1].strip():
            out.add(cols[0].strip())
    return out


def write_lua(path: Path, entries: list[tuple[str, str, bytes]]):
    lines = ["return {"]
    for sid, hx, raw in entries:
        esc = "".join(f"\\{b}" for b in raw)
        lines.append(f'  {{ id = "{sid}", hex = "{hx}", raw = "{esc}" }},')
    lines.append("}")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--chunks", type=int, default=48)
    ap.add_argument("--jobs", type=int, default=4)
    a = ap.parse_args()

    waived = load_waived()
    hex_of = {}
    for line in STRINGS.read_text(encoding="utf-8").splitlines():
        if not line or line.startswith("#"):
            continue
        sid, hx = line.split("\t")[:2]
        hex_of[sid] = hx

    entries = []
    for sid, entry in batches.index().items():
        if sid not in hex_of or sid in waived:
            continue
        r = insert.Row(entry)
        val = r.value()
        if val is None:
            continue
        entries.append((sid, hex_of[sid], val))

    OUT.mkdir(parents=True, exist_ok=True)
    shutil.copy2(STRINGS, OUT / "strings.tsv")

    engine_hash = hashlib.sha256()
    for p in (ROOT / "tools/latin.py", ROOT / "tools/latin.asm", ROOT / "tools/debug/string_viewer.lua"):
        engine_hash.update(p.read_bytes())
    base_digest = engine_hash.hexdigest()[:16]

    n = len(entries)
    step = (n + a.chunks - 1) // a.chunks
    meta = {}
    for ci in range(a.chunks):
        part = entries[ci * step : (ci + 1) * step]
        if not part:
            continue
        name = f"viewer_{ci:02d}"
        cdir = OUT / name
        lua_path = (cdir / "strings.lua").resolve()
        write_lua(lua_path, part)
        key = base_digest + "_" + hashlib.sha256(lua_path.read_bytes()).hexdigest()[:16]
        frames = 1500 + max(3000, len(part) * 14)
        cmd = [
            sys.executable, "-X", "utf8", str(ROOT / "tools/skill.py"), "emu.py", str(ROM),
            "--out", str(cdir),
            "--script", str(ROOT / "tools/debug/string_viewer.lua"),
            "--var", "LATIN=1",
            "--var", "NO_SHOTS=1",
            "--var", f"STRINGS_LUA=[[{lua_path.as_posix()}]]",
            "--frames", str(frames),
        ]
        meta[name] = {
            "cmd": cmd,
            "dir": cdir,
            "key": key,
            "count": len(part),
            "log": cdir / "log.txt",
        }

    def run_one(name):
        m = meta[name]
        m["dir"].mkdir(parents=True, exist_ok=True)
        return pool.run_cmd(m["cmd"], m["dir"] / "run.log", timeout=600)

    print(f"Running {len(meta)} viewer blocks for {n} strings (jobs={a.jobs})...")
    res = pool.run_pool(
        list(meta),
        run_one,
        workers=a.jobs,
        key=lambda name: meta[name]["key"],
        marker=lambda name: meta[name]["dir"] / "done.key",
    )
    bad = {k: v for k, v in res.items() if v not in ("ok", "skipped")}
    if bad:
        sys.exit(f"Failed viewer blocks: {bad}")

    timeouts = 0
    logged = 0
    for name, m in meta.items():
        text = m["log"].read_text(encoding="utf-8", errors="replace")
        if f"VIEWER_DONE count={m['count']} " not in text:
            sys.exit(f"{name}: did not finish all {m['count']} strings")
        logged += sum(1 for ln in text.splitlines() if ln.startswith("TEXT "))
        timeouts += sum(1 for ln in text.splitlines() if ln.startswith("TIMEOUT "))
    print(f"viewer coverage complete: {logged}/{n} strings logged, {timeouts} timeouts")
    if timeouts:
        sys.exit(f"{timeouts} string timeouts in viewer")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
