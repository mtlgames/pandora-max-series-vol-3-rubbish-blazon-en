"""Release checks for built disc: leftover Japanese scan (jp_left.py) and debug-tool-off check.

    python -X utf8 tools/jp_check.py             unpack build/rubbish_blazon_en.cue and check all built strings + EXE/overlays
    python -X utf8 tools/jp_check.py --debug-off verify no debug hooks/menus are compiled into the release disc
"""
import argparse
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import archives  # noqa: E402
import build  # noqa: E402
import insert  # noqa: E402
import pandora_lz  # noqa: E402
import skill  # noqa: E402
from text_sources import EXE, ROOT  # noqa: E402

sys.path.append(str(Path(skill.SKILL) / "scripts"))
import jp_left  # noqa: E402

KNOWN_EXE = ROOT / "docs/jp_known.txt"
# Documented single-run binary noise in overlays (audited per offset, never by region).
KNOWN_OVERLAY = {
    "SNDTEST.BIN": {0x9A69},  # 8B data bytes decoding coincidentally to "怏武く焔"
}


def load_built_slots():
    rows_by_key = insert.script_rows()
    ordered_keys = [EXE] + sorted(k for k in rows_by_key if k != EXE)
    slots_by_key = {k: [] for k in ordered_keys}
    for line in (ROOT / "build/strings.tsv").read_text(encoding="utf-8").splitlines():
        if not line or line.startswith("#"):
            continue
        sid, hx = line.split("\t")
        val = int(hx, 16)
        fidx, off = val >> 20, val & 0xFFFFF
        slots_by_key[ordered_keys[fidx]].append((off, sid))
    return slots_by_key


def check_jp_left(cue: Path) -> int:
    slots_by_key = load_built_slots()
    locs = {}
    for line in (ROOT / "docs/re/text-copies.tsv").read_text(encoding="utf-8").splitlines()[1:]:
        key, path, indices = line.split("\t")
        if key != EXE and key not in locs:
            locs[key] = (path.split("/")[0], tuple(map(int, indices.split("/"))))

    errors = []
    checked_slots = 0
    with tempfile.TemporaryDirectory(dir=ROOT / "work", prefix="jpleft-") as tmp:
        tmp = Path(tmp)
        build.run(build.ISO_TOOLS / "dumpsxiso.exe", "-x", "tree", cue.resolve(), cwd=tmp)
        tree = tmp / "tree"

        # 1. Decompressed EXE: full --sjis CLI scan (with --known) + strict --dbcs slot scan
        exe_bytes = (tree / EXE).read_bytes()
        exe_raw = pandora_lz.decompress(exe_bytes[2048:])[0][8:]
        exe_file = tmp / "SLPS_026.37.raw"
        exe_file.write_bytes(exe_raw)
        r = subprocess.run(
            [sys.executable, "-X", "utf8", str(ROOT / "tools/skill.py"), "jp_left.py",
             str(exe_file), "--sjis", "--known", str(KNOWN_EXE)],
            cwd=ROOT, capture_output=True, text=True, encoding="utf-8",
        )
        if r.returncode != 0:
            errors.append(f"EXE jp_left.py failed:\n{r.stdout}{r.stderr}")

        def scan_slots(key, data):
            nonlocal checked_slots
            slots = slots_by_key.get(key, [])
            if not slots:
                return
            reach = jp_left.slot_reach([(off, off) for off, _ in slots], data, ends=(b"\0",))
            runs = jp_left.scan_dbcs(data, jp_left.sjis_char, reach, 0, len(data), 1)
            checked_slots += len(slots)
            for s, e in runs:
                txt = data[s:e].decode("cp932", "replace")
                errors.append(f"{key} @ 0x{s:X}: leftover Japanese in built string: {txt!r}")

        scan_slots(EXE, exe_raw)

        # 2. All 21 overlays: full --sjis + spaced_runs scan against KNOWN_OVERLAY
        ov = archives.Archive((tree / "RUBBISH/OVERLAY.GRP").read_bytes())
        for i, m in enumerate(ov.members):
            d = ov.read(i)
            if m.name.endswith(".LZ"):
                d, _ = pandora_lz.decompress(d)
            known = KNOWN_OVERLAY.get(m.name.upper(), set())
            for s, e in jp_left.scan(d, jp_left.sjis_char, 0, len(d), 4):
                t = d[s:e].decode("cp932", "replace")
                if jp_left.text_like(t) and not any(s - 2 <= k < e for k in known):
                    errors.append(f"OVERLAY.GRP/{m.name} @ 0x{s:X}: {t!r}")
            for off, gap, t in jp_left.spaced_runs(d, 6):
                if jp_left.text_like(t):
                    errors.append(f"OVERLAY.GRP/{m.name} @ 0x{off:X} (spaced {gap}B): {t!r}")

        # 3. All 493 non-EXE text leaves: strict --dbcs --min 1 on every built string slot
        for key, (grp, idxs) in sorted(locs.items()):
            data = (tree / "RUBBISH" / grp).read_bytes()
            for idx in idxs:
                data = archives.Archive(data).read(idx)
            if key.endswith(".LZ"):
                data, _ = pandora_lz.decompress(data)
            scan_slots(key, data)

    if errors:
        print("\n".join(errors[:50]))
        print(f"jp_check: {len(errors)} leftover Japanese hit(s)")
        return 1
    print(f"jp_check ok: 0 Japanese runs across {checked_slots} built string slots, EXE, and {len(ov.members)} overlays")
    return 0


def check_debug_off(cue: Path) -> int:
    # 1. Static check: build/patches pipeline must not reference tools/debug
    for src in ("tools/build.py", "tools/patches.py", "tools/insert.py", "tools/latin.py", "tools/subs.py"):
        txt = (ROOT / src).read_text(encoding="utf-8")
        if "debug" in txt.lower() and "warp" in txt.lower():
            print(f"debug_off FAIL: {src} references debug warp")
            return 1
    # 2. Disc check: unpack built disc and verify no debug artifacts and boot EXE target is not DBGMENU
    with tempfile.TemporaryDirectory(dir=ROOT / "work", prefix="dbgoff-") as tmp:
        tmp = Path(tmp)
        build.run(build.ISO_TOOLS / "dumpsxiso.exe", "-x", "tree", cue.resolve(), cwd=tmp)
        tree = tmp / "tree"
        for p in tree.rglob("*"):
            if p.suffix.lower() == ".lua":
                print(f"debug_off FAIL: Lua script on disc: {p}")
                return 1
        exe_bytes = (tree / EXE).read_bytes()
        orig_exe = (ROOT / "work/disc/tree" / EXE).read_bytes()
        exe_raw = pandora_lz.decompress(exe_bytes[2048:])[0][8:]
        orig_raw = pandora_lz.decompress(orig_exe[2048:])[0][8:]
        # Boot script string at EXE+0x00..0x100 must remain identical to retail (MAIN.DAT, never DBGMENU.DAT)
        if b"DBGMENU" in exe_raw and b"DBGMENU" not in orig_raw:
            print("debug_off FAIL: DBGMENU injected into EXE")
            return 1
        if exe_raw[0x00:0x100] != orig_raw[0x00:0x100]:
            print("debug_off FAIL: EXE boot path table (0x00..0x100) modified")
            return 1
    print("debug_off ok: no debug tool or hooks compiled into release disc")
    return 0


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--cue", type=Path, default=ROOT / "build/rubbish_blazon_en.cue")
    ap.add_argument("--debug-off", action="store_true")
    a = ap.parse_args()
    sys.exit(check_debug_off(a.cue) if a.debug_off else check_jp_left(a.cue))


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
