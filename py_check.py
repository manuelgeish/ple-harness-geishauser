# Deterministic script-deliverable smoke runner (in task container).
# The grading pipeline EXECUTES code deliverables, so a script that
# crashes on import/API misuse scores 0 even when its logic is fine.
# Pre-checks syntax with py_compile, then runs candidate .py files,
# reporting rc + traceback tail so the model repairs against real errors.
import base64
import os
import py_compile
import subprocess
import sys

SKIP_DIRS = {".context", ".git", "node_modules", ".venv", "__pycache__"}

root = (
    base64.b64decode(sys.argv[2]).decode("utf-8", "ignore")
    if len(sys.argv) > 2
    else "."
)

cands = []
for dirpath, dirnames, filenames in os.walk(root):
    dirnames[:] = [
        d for d in dirnames if not d.startswith(".") and d not in SKIP_DIRS
    ]
    for f in filenames:
        if f.endswith(".py"):
            p = os.path.join(dirpath, f)
            try:
                if os.path.getsize(p) > 200:
                    cands.append(p)
            except OSError:
                pass


def is_deliverable(p):
    pl = p.replace(os.sep, "/").lower()
    b = os.path.basename(pl)
    return (
        "/output/" in pl
        or "/submission/" in pl
        or b.startswith("solution")
    )


preferred = [p for p in cands if is_deliverable(p)]
pool = preferred if preferred else cands
pool = sorted(pool, key=lambda p: (len(p), p))[:3]

lines = []
for p in pool:
    rel = os.path.relpath(p, root)
    try:
        py_compile.compile(p, doraise=True)
    except py_compile.PyCompileError as exc:
        tail = " | ".join(str(exc).strip().splitlines()[-3:])[:260]
        lines.append("file=%s rc=SYNTAX tail=%s" % (rel, tail))
        continue
    try:
        r = subprocess.run(
            [sys.executable, p],
            capture_output=True,
            text=True,
            timeout=120,
            cwd=os.path.dirname(p),
        )
        rc, err = r.returncode, (r.stderr or "")
    except subprocess.TimeoutExpired:
        rc, err = -9, "TIMEOUT after 120s"
    tail = " | ".join(err.strip().splitlines()[-3:])[:260]
    lines.append("file=%s rc=%d%s" % (rel, rc, "" if rc == 0 else " tail=" + tail))

print("PYCHECK made=%d;" % len(pool), *lines, sep=" ")
