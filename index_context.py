"""Read-only context indexing, executed INSIDE the task container.

argv[1] = script b64 (unused), argv[2] = root directory to index.
Writes full text of PDF/DOCX/XLSX/CSV/MD files under ROOT/.context/ with
the same relative folder structure, and pre-renders up to 16 vector/scanned
drawing sheets (prioritizing drawing/plan PDFs <= 20 pages, max 6 per PDF,
skipping blank divider pages) to 150-DPI PNGs under ROOT/.context/_pages/.
Never modifies source files; skips anything that fails.
"""
import base64
import os
import re
import sys
import time

root = base64.b64decode(sys.argv[2]).decode("utf-8", "ignore")
made = failed = skipped = pages = 0
MAX_RENDERED_PAGES = 16
MAX_PER_PDF = 6
RENDER_BUDGET_SEC = 8.0
SKIP_DIRS = {".context", ".git", "node_modules", ".venv", "__pycache__"}
pdf_candidates = []

for dirpath, dirnames, filenames in os.walk(root):
    dirnames[:] = sorted(d for d in dirnames if d not in SKIP_DIRS)
    if ".context" in dirpath.split(os.sep):
        continue
    for fn in sorted(filenames):
        src = os.path.join(dirpath, fn)
        stem, ext = os.path.splitext(fn)
        ext = ext.lower()
        if ext not in (".pdf", ".docx", ".xlsx", ".csv", ".md", ".txt"):
            continue
        rel = os.path.relpath(dirpath, root)
        out_dir = os.path.join(root, ".context", rel)
        out = os.path.join(out_dir, stem + ".txt")
        if ext == ".pdf":
            pdf_candidates.append((src, rel, stem))
        if os.path.exists(out):
            skipped += 1
            continue
        text = None
        try:
            if ext == ".pdf":
                import pymupdf
                with pymupdf.open(src) as doc:
                    text = "\n".join(
                        f"=== page {pno}/{len(doc)} ===\n{pg.get_text() or ''}"
                        for pno, pg in enumerate(doc, 1)
                    )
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
        if not text or len(text.strip()) < 20:
            skipped += 1
            continue
        try:
            os.makedirs(out_dir, exist_ok=True)
            with open(out, "w", encoding="utf-8") as fh:
                fh.write(text)
            made += 1
        except OSError:
            failed += 1

# Second pass: render drawing/schematic PDF pages (short drawing sets first!)
render_start = time.monotonic()
try:
    import pymupdf
    scored_pdfs = []
    for src, rel, stem in pdf_candidates:
        try:
            with pymupdf.open(src) as doc:
                n = len(doc)
            low = (rel + "/" + stem).lower()
            kw = any(w in low for w in ("draw", "plan", "schem", "diagram", "sheet", "one-line", "oneline", "single", "layout", "detail", "site", "map", "fig"))
            scored_pdfs.append(((0 if kw else 1, 0 if n <= 20 else 1, n, src), src, rel, stem))
        except Exception:
            pass
    for _, src, rel, stem in sorted(scored_pdfs):
        if pages >= MAX_RENDERED_PAGES or (time.monotonic() - render_start) >= RENDER_BUDGET_SEC:
            break
        try:
            with pymupdf.open(src) as doc:
                if len(doc) > 30 and not any(w in (rel + "/" + stem).lower() for w in ("draw", "plan", "schem", "diagram", "sheet")):
                    continue
                per_doc = 0
                for pno, pg in enumerate(doc, 1):
                    if (
                        per_doc >= MAX_PER_PDF
                        or pages >= MAX_RENDERED_PAGES
                        or (time.monotonic() - render_start) >= RENDER_BUDGET_SEC
                    ):
                        break
                    pt = pg.get_text() or ""
                    non_ws = len(re.sub(r"\s+", "", pt))
                    try:
                        n_draw = len(pg.get_drawings())
                    except Exception:
                        n_draw = 0
                    try:
                        n_img = len(pg.get_images())
                    except Exception:
                        n_img = 0
                    # Skip blank divider pages; render vector drawings or image/diagram sheets
                    if n_draw >= 20 or (n_img >= 1 and non_ws < 800) or (10 <= non_ws < 250 and len(doc) <= 12):
                        pdir = os.path.join(root, ".context", "_pages")
                        os.makedirs(pdir, exist_ok=True)
                        slug = re.sub(
                            r"[^A-Za-z0-9._-]+",
                            "_",
                            os.path.join(rel, stem).lstrip("./_"),
                        )[-75:]
                        png_out = os.path.join(pdir, f"{slug}_p{pno:02d}.png")
                        if not os.path.exists(png_out):
                            pix = pg.get_pixmap(matrix=pymupdf.Matrix(150 / 72, 150 / 72), alpha=False)
                            pix.save(png_out)
                            pages += 1
                            per_doc += 1
        except Exception:
            continue
except Exception:
    pass

print("INDEX_DONE made=%d skipped=%d failed=%d pages=%d" % (made, skipped, failed, pages))
