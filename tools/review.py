"""Independent reviews through the review agent (docs/decisions.md D7), several at once.

    python -X utf8 tools/review.py batch b001 b002-b005 ..   one review per argument (a range is one review)
                                                             -> work/review/<name>.txt (pairs), <name>.report.md
    python -X utf8 tools/review.py rest                      the texts no review has seen (batches.py pairs --rest)
    python -X utf8 tools/review.py story [CHAPTER ..]        chapters without a current verdict (or the named ones)
                                                             -> work/qa/story/reports/, verdicts/, Minors in docs/polish.md
    python -X utf8 tools/review.py issues NAME ..            only the Critical and Important lines of those reports
"""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import os
import re
import subprocess
import sys

from skill import SKILL

ROOT = Path(__file__).resolve().parents[1]
AGENT = os.environ.get("REVIEW_AGENT", "claude:claude-sonnet-5-6")
AT_ONCE = 8
PY = [sys.executable, "-X", "utf8"]
REVIEW, STORY = ROOT / "work/review", ROOT / "work/qa/story"


def text(path):
    return (ROOT / path).read_text(encoding="utf-8")


def run(*cmd, ok=(0,)):
    done = subprocess.run([*PY, *map(str, cmd)], cwd=ROOT, capture_output=True, text=True, encoding="utf-8")
    if done.returncode not in ok:
        sys.exit(f"{cmd}: {done.stdout}{done.stderr}")
    return done.stdout


def cast():
    return text("docs/synopsis.md").split("# Chapters")[0]


def ask(brief, body, report):
    prompt = "\n\n".join([text(brief), "# Names and rulings\n" + text("glossary.md"), text("docs/style-reference.md"),
                          body])
    report.parent.mkdir(parents=True, exist_ok=True)
    done = subprocess.run([*PY, f"{SKILL}/scripts/review_agent.py", AGENT, "--out", str(report), "--timeout", "2400"],
                          input=prompt.encode("utf-8"), cwd=ROOT, capture_output=True)
    note = "" if done.returncode == 0 else f"FAILED {done.returncode} {done.stderr.decode('utf-8', 'replace')[-300:]}"
    return f"{report.name}: {note or summary(report)}"


def sections(report):
    """{Critical: [lines], Important: [...], Minor: [...]} of a report."""
    out, now = {}, None
    for line in report.read_text(encoding="utf-8").splitlines():
        if m := re.match(r"#+\s*(Critical|Important|Minor|Assessment)", line):
            now = m[1]
        elif now and line.strip() and not re.match(r"\W*(none|no issues)\b", line.strip(), re.I):
            out.setdefault(now, []).append(line.strip())
    return out


def summary(report):
    s = sections(report)
    return ", ".join(f"{k} {len(s.get(k, []))}" for k in ("Critical", "Important", "Minor")) + \
        " | " + " ".join(s.get("Assessment", ["no assessment"]))[:160]


def batch(arg):
    first, _, last = arg.partition("-")
    names = [f"b{n:03d}" for n in range(int(first[1:]), int((last or first)[1:])+1)]
    pairs = REVIEW / f"{arg}.txt"
    run("tools/batches.py", "pairs", *names, "--out", pairs.relative_to(ROOT).as_posix())
    return ask("docs/reviewer-brief.md", cast() + "\n\n# Pairs\n" + pairs.read_text(encoding="utf-8"),
               REVIEW / f"{arg}.report.md")


def rest(_):
    run("tools/batches.py", "pairs", "--rest", "--out", "work/review/rest.txt")
    return ask("docs/reviewer-brief.md", cast() + "\n\n# Pairs\n" + text("work/review/rest.txt"), REVIEW / "rest.report.md")


def story(chapter):
    path = STORY / f"chapters/{chapter}.txt"
    report = STORY / f"reports/{chapter}.md"
    line = ask("docs/story-reviewer-brief.md", text("docs/synopsis.md") + "\n\n# Chapter\n" +
               path.read_text(encoding="utf-8"), report)
    return line


def main(argv):
    if not argv or argv[0] not in ("batch", "rest", "story", "issues"):
        sys.exit(__doc__)
    cmd, args = argv[0], argv[1:]
    if cmd == "issues":
        for name in args:
            path = next(p for p in (REVIEW / f"{name}.report.md", STORY / f"reports/{name}.md") if p.exists())
            s = sections(path)
            print(f"== {name}: {summary(path)}")
            print("\n".join(f"{k[0]} {line}" for k in ("Critical", "Important") for line in s.get(k, [])))
        return 0
    if cmd == "rest":
        args = ["rest"]
    if cmd == "story":
        gate = f"{SKILL}/scripts/qa_gate.py"
        run("tools/batches.py", "chapters")
        run(gate, "init", STORY / "manifest.tsv", STORY / "chapters", "--glob", "*.txt")
        todo = run(gate, "todo", STORY / "manifest.tsv", STORY / "verdicts", "--size", "1", ok=(0, 1))
        args = args or sorted({m for m in re.findall(r"(\d\d_\w+)\.txt", todo)})
        print(f"{len(args)} chapters: {' '.join(args)}", flush=True)
    failed = 0
    with ThreadPoolExecutor(AT_ONCE) as pool:
        for name, line in zip(args, pool.map({"batch": batch, "rest": rest, "story": story}[cmd], args)):
            failed += "FAILED" in line
            print(line, flush=True)
            if cmd == "story" and "FAILED" not in line:
                print(run(gate, "verdict", STORY / f"reports/{name}.md", STORY / f"verdicts/{name}.tsv",
                          "--polish", "docs/polish.md", ok=(0, 1)).strip(), flush=True)
    return 1 if failed else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main(sys.argv[1:]))
