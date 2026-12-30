"""Tick docs/polish.md: every open `- [ ] ID - ...` line whose English changed to the suggestion or to our own wording
is done; the rest need a reason.

    python -X utf8 tools/polish.py                    list the open lines that nothing settles yet
    python -X utf8 tools/polish.py --tick REASONS     tick the settled lines; REASONS is a TSV `ID<TAB>reason` for the
                                                      lines turned down (`*` as ID: the reason for all others)
"""
from pathlib import Path
import re
import sys

import batches

ROOT = Path(__file__).resolve().parents[1]
POLISH = ROOT / "docs/polish.md"
OPEN = re.compile(r"- \[ \] \W*([A-Z0-9_.]+_[0-9A-F]{5})\b")


def settled(line, english):
    text = line.partition("suggested EN:")[2].strip().strip("`")
    return bool(text) and text == english.strip()


def main(argv):
    index = batches.index()
    reasons = dict(r[:2] for r in batches.read_tsv(Path(argv[1]))) if argv[:1] == ["--tick"] else {}
    out, left = [], []
    for line in POLISH.read_text(encoding="utf-8").splitlines():
        if m := OPEN.match(line):
            if settled(line, index[m[1]]["en"] if m[1] in index else ""):
                line = line.replace("- [ ]", "- [x]", 1)
            elif why := reasons.get(m[1], reasons.get("*")):
                line = line.replace("- [ ]", "- [x]", 1) + f" - {why}"
            else:
                left.append(line)
        elif line.startswith("- [ ]"):
            left.append(line)
        out.append(line)
    if argv[:1] == ["--tick"]:
        POLISH.write_text("\n".join(out) + "\n", encoding="utf-8", newline="\n")
    print(f"{len(left)} open")
    print("\n".join(line[:200] for line in left))
    return 1 if left else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main(sys.argv[1:]))
