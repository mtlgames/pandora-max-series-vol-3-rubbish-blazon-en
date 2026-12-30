"""Turn review reports' "suggested EN" lines into fix files for batches.py fix, and apply them.

    python -X utf8 tools/review_fixes.py [--apply] NAME ..

NAME is a report in work/review/ (NAME.report.md) or work/qa/story/reports/ (NAME.md). Each finding is
`ID - meaning - problem - suggested EN: TEXT`; the texts go to work/review/fix_NAME.tsv. work/review/over.tsv
(id<TAB>English, or id<TAB>- to turn a suggestion down) wins over the suggestions: put shorter or better lines there.
Every file is dry-run; --apply then writes the clean ones into script/. Findings without a suggestion are listed.
"""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import re
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
REVIEW, STORY = ROOT / "work/review", ROOT / "work/qa/story/reports"
ID = r"[A-Z0-9_]+_[0-9A-F]{5}(?![0-9A-Z])"
FINDING = re.compile(rf"^\W*({ID})\W")


def tsv(path):
    return dict(line.split("\t", 1) for line in path.read_text(encoding="utf-8").splitlines() if line) \
        if path.exists() else {}


def fixes(report):
    rows, without = {}, []
    for line in report.read_text(encoding="utf-8").splitlines():
        if not (m := FINDING.match(line)):
            continue
        _, found, text = line.partition("suggested EN:")
        text = text.strip()
        if len(text) > 1 and text[0] == text[-1] == "`":
            text = text[1:-1]
        if found and text:
            rows[m[1]] = text
        else:
            without.append(line)
    return rows, without


def fix(path, *more):
    done = subprocess.run([sys.executable, "-X", "utf8", "tools/batches.py", "fix", str(path), *more], cwd=ROOT,
                          capture_output=True, text=True, encoding="utf-8")
    return done.returncode, (done.stdout + done.stderr).strip()


def one(name, apply):
    story = not (REVIEW / f"{name}.report.md").exists()
    rows, without = fixes(STORY / f"{name}.md" if story else REVIEW / f"{name}.report.md")
    over = tsv(REVIEW / "over.tsv")
    left = [w for w in without if FINDING.match(w)[1] not in over]
    rows = {i: over.get(i, en) for i, en in {**rows, **{FINDING.match(w)[1]: "-" for w in without}}.items()}
    rows = {i: en for i, en in rows.items() if en != "-"}
    out = REVIEW / f"fix_{name}.tsv"
    out.write_text("".join(f"{i}\t{en}\n" for i, en in rows.items()), encoding="utf-8", newline="\n")
    since = ["--since", "none"] if story else []
    code, said = fix(out, "--dry", *since)
    if apply and not code:
        code, said = fix(out, *since)
    return "\n".join([f"## {name}: {len(rows)} fixes, {'OK' if not code else 'PROBLEMS'}", *left, said])


def main(argv):
    names = [a for a in argv if a != "--apply"]
    if not names:
        sys.exit(__doc__)
    if "--apply" in argv:  # one at a time: they write the same script files
        for name in names:
            print(one(name, True))
    else:
        with ThreadPoolExecutor(4) as pool:
            print("\n".join(pool.map(lambda n: one(n, False), names)))


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main(sys.argv[1:])
