"""check.py: the one-command check (the pre-commit hook runs it): every tests/test_*.py,
`tools/limits.py --check`, the text lint (`tools/batches.py lint`) and the graphics check (`tools/gfx.py check`),
side by side."""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PY = [sys.executable, "-X", "utf8"]


def main():
    steps = [[*PY, "-m", "pytest", "-q", str(p)] for p in sorted((ROOT / "tests").glob("test_*.py"))]
    if not steps:
        sys.exit("no tests found")
    steps += [
        [*PY, "tools/limits.py", "--check"],
        [*PY, "tools/batches.py", "lint"],
        [*PY, "tools/gfx.py", "check"],
    ]
    runs = [subprocess.Popen(cmd, cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.STDOUT) for cmd in steps]
    failed = False
    for run in runs:
        out = run.communicate()[0]
        sys.stdout.buffer.write(out + b"\n")
        failed |= run.returncode != 0
    sys.exit(failed)


if __name__ == "__main__":
    main()
