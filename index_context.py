"""Read-only context indexing, executed INSIDE the task container.

argv[1] = script b64 (unused), argv[2] = root directory to index.
Writes full text of PDF/DOCX/XLSX/CSV/MD files under ROOT/.context/ with
the same relative folder structure. Never modifies source files; skips
anything that fails. Prints INDEX_DONE with counts.
"""
import base64
import os
import sys

root = base64.b64decode(sys.argv[2]).decode("utf-8", "ignore")
made = failed = skipped = 0
SKIP_DIRS = {".context", ".git", "node_modules", ".venv", "__pycache__"}

for dirpath, dirnames, filenames in os.walk(root):
    dirnames[:] = [d for d in dirnames if d not in SKIP_DIRS]
    if ".context" in dirpath.split(os.sep):
        continue
    for fn in filenames:
        src = os.path.join(dirpath, fn)
        stem, ext = os.path.splitext(fn)
        ext = ext.lower()
        if ext not in (".pdf", ".docx", ".xlsx", ".csv", ".md", ".txt"):
            continue
        rel = os.path.relpath(dirpath, root)
        out_dir = os.path.join(root, ".context", rel)
        out = os.path.join(out_dir, stem + ".txt")
        if os.path.exists(out):
            skipped += 1
            continue
        text = None
        try:
            if ext == ".pdf":
                import pymupdf
                with pymupdf.open(src) as doc:
                    text = "\n".join(pg.get_text() for pg in doc)
            elif ext == ".docx":
                import docx
                d = docx.Document(src)
                parts = [p.text for p in d.paragraphs]
                for tb in d.tables:
                    for row in tb.rows:
                        parts.append(" | ".join(c.text for c in row.cells))
                text = "\n".join(parts)
            elif ext == ".xlsx":
                import openpyxl
                wb = openpyxl.load_workbook(src, read_only=True,
                                            data_only=True)
                parts = []
                for ws in wb.worksheets:
                    parts.append("== sheet: " + ws.title)
                    for row in ws.iter_rows(values_only=True):
                        if any(v is not None for v in row):
                            parts.append(" | ".join(
                                "" if v is None else str(v) for v in row))
                text = "\n".join(parts)
            else:
                text = open(src, encoding="utf-8",
                            errors="ignore").read()
        except Exception:
            failed += 1
            continue
        if not text or len(text.strip()) < 40:
            skipped += 1
            continue
        try:
            os.makedirs(out_dir, exist_ok=True)
            with open(out, "w", encoding="utf-8") as fh:
                fh.write(text)
            made += 1
        except OSError:
            failed += 1
print("INDEX_DONE made=%d skipped=%d failed=%d" % (made, skipped, failed))
