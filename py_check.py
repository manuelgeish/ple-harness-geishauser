# Deterministic script-deliverable smoke runner (in task container).
# The grading pipeline EXECUTES code deliverables, so a script that
# crashes on import/API misuse scores 0 even when its logic is fine.
# Run the candidate .py files, report rc + traceback tail so the model
# can repair against the real error instead of guessing APIs.
import base64
import os
import subprocess
import sys

root = (
    base64.b64decode(sys.argv[2]).decode("utf-8", "ignore")
    if len(sys.argv) > 2
    else "."
)

cands = []
for dirpath, dirnames, filenames in os.walk(root):
    dirnames[:] = [d for d in dirnames if not d.startswith(".")]
    for f in filenames:
        if f.endswith(".py"):
            p = os.path.join(dirpath, f)
            try:
                if os.path.getsize(p) > 200:
                    cands.append(p)
            except OSError:
                pass
# grader-facing paths first: /output/ dirs and files named solution.py
def rank(p):
    b = os.path.basename(p)
    return ("output" not in p and "solution" not in b, len(p), p)
cands = sorted(cands, key=rank)[:3]

lines = []
for p in cands:
    rel = os.path.relpath(p, root)
    try:
        r = subprocess.run(
            [sys.executable, p],
            capture_output=True,
            text=True,
            timeout=240,
            cwd=os.path.dirname(p),
        )
        rc, err = r.returncode, (r.stderr or "")
    except subprocess.TimeoutExpired:
        rc, err = -9, "TIMEOUT after 240s"
    tail = " | ".join(err.strip().splitlines()[-3:])[:260]
    lines.append("file=%s rc=%d%s" % (rel, rc, "" if rc == 0 else " tail=" + tail))

print("PYCHECK made=%d;" % len(cands), *lines, sep=" ")
