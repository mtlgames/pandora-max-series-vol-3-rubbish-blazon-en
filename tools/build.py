"""build.py: rebuild the disc with the English files -> build/rubbish_blazon_en.bin + .cue.

    python -X utf8 tools/build.py              patched build
    python -X utf8 tools/build.py --identity   no patches; must equal the dump byte for byte (exit 1 if not)

The dump is unpacked once to work/disc/ (tree/ + layout.xml) and never edited there: every build works on its own copy,
so a patched tree can't leak into the next build."""
import argparse
import filecmp
import hashlib
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import check_rom  # noqa: E402
import identity  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
ROM = "Pandora Max Series Vol. 3 - Rubbish Blazon (Japan)"
DISC = ROOT / "work/disc"
ISO_TOOLS = ROOT / "tools/mkpsxiso/mkpsxiso-2.30-win64"
NAME = "rubbish_blazon_en"


def run(*cmd, cwd):
    r = subprocess.run([str(c) for c in cmd], cwd=cwd, capture_output=True, text=True, errors="replace")
    if r.returncode:
        sys.exit(f"{Path(cmd[0]).name} failed ({r.returncode}):\n{r.stdout[-2000:]}{r.stderr[-2000:]}")


def unpack():
    """work/disc/tree + layout.xml from the dump; layout.xml is written last, so a cut-off unpack is redone."""
    if (DISC / "layout.xml").is_file():
        return
    DISC.mkdir(parents=True, exist_ok=True)
    # -x stays relative: it is written into layout.xml, and an absolute path would pack this tree from every copy
    run(ISO_TOOLS / "dumpsxiso.exe", "-x", "tree", "-s", "layout.xml", ROOT / f"rom/{ROM}.cue", cwd=DISC)


def patched_files():
    """{disc file path, e.g. "RUBBISH/FONT.GRP": new bytes}."""
    import patches  # imports this module through latin.py
    return patches.files()


def pack(files, out_bin):
    """Pack the pristine tree with `files` replaced into out_bin + .cue."""
    out_bin.parent.mkdir(parents=True, exist_ok=True)
    (ROOT / "work").mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(dir=ROOT / "work", prefix="pack-") as tmp:
        tmp = Path(tmp)
        shutil.copy(DISC / "layout.xml", tmp)
        shutil.copytree(DISC / "tree", tmp / "tree")
        for name, data in files.items():
            path = tmp / "tree" / name
            if not path.is_file():
                sys.exit(f"{name}: not a file on the disc")
            path.write_bytes(data)
        run(ISO_TOOLS / "mkpsxiso.exe", "-y", "-o", out_bin, "-c", out_bin.with_suffix(".cue"), "layout.xml", cwd=tmp)


def sha1(path):
    with open(path, "rb") as f:
        return hashlib.file_digest(f, "sha1").hexdigest()


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--identity", action="store_true", help="pack without patches and compare with the dump")
    ap.add_argument("--all-lz", action="store_true", help="with --identity, recompress all LZ graphics (slow)")
    a = ap.parse_args()
    if a.all_lz and not a.identity:
        ap.error("--all-lz requires --identity")
    check_rom.check()
    unpack()
    out = ROOT / "build" / ("identity.bin" if a.identity else f"{NAME}.bin")
    pack(identity.rebuild_files(DISC / "tree", a.all_lz) if a.identity else patched_files(), out)
    if not a.identity:
        import qa_export
        qa_export.export()
    got = sha1(out)
    print(f"{out.relative_to(ROOT).as_posix()}  sha1 {got}")
    if a.identity and not filecmp.cmp(out, ROOT / f"rom/{ROM}.bin", shallow=False):
        sys.exit("identity build differs from the dump")


if __name__ == "__main__":
    main()
