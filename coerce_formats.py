"""Stdlib-only format coercion, executed INSIDE the task container.

argv[1] = script b64 (unused), argv[2] = task instruction b64.
For every deliverable the instruction demands at an exact path (worded
"as /some/path.ext"), if that file is missing but a markdown/text sibling
with the same stem exists, build a real .docx from it (minimal OOXML zip).
"""
import base64
import glob
import os
import re
import sys
import zipfile
from xml.sax.saxutils import escape

QU = chr(34)
instr = base64.b64decode(sys.argv[2]).decode("utf-8", "ignore")
pattern = "as[ ]+(/[A-Za-z0-9_./-]+[.](?:docx|pdf|xlsx|txt|md))"
targets = re.findall(pattern, instr, re.IGNORECASE)
made = []


def para(line):
    return ("<w:p><w:r><w:t xml:space=" + QU + "preserve" + QU + ">"
            + escape(line.strip()) + "</w:t></w:r></w:p>")


def xml_doc(parts):
    return ("<?xml version=" + QU + "1.0" + QU + " standalone=" + QU + "yes"
            + QU + "?>") + parts


for tgt in targets:
    tgt = tgt.rstrip(".,;")
    if os.path.isfile(tgt) or not tgt.lower().endswith(".docx"):
        continue
    stem, _ = os.path.splitext(tgt)
    cands = [p for p in glob.glob(stem + ".*")
             if os.path.splitext(p)[1].lower() in
             (".md", ".txt", ".markdown") and os.path.getsize(p) > 80]
    if not cands:
        continue
    src = max(cands, key=os.path.getsize)
    text = open(src, encoding="utf-8", errors="ignore").read()
    body = "".join(para(l) for l in text.splitlines())
    ct = xml_doc(
        "<Types xmlns=" + QU + "http://schemas.openxmlformats.org/package/"
        "2006/content-types" + QU + "><Default Extension=" + QU + "rels" + QU
        + " ContentType=" + QU + "application/vnd.openxmlformats-package."
        "relationships+xml" + QU + "><Default Extension=" + QU + "xml" + QU
        + " ContentType=" + QU + "application/xml" + QU + "><Override "
        "PartName=" + QU + "/word/document.xml" + QU + " ContentType=" + QU
        + "application/vnd.openxmlformats-officedocument.wordprocessingml."
        "document.main+xml" + QU + "/></Types>")
    rels = xml_doc(
        "<Relationships xmlns=" + QU + "http://schemas.openxmlformats.org/"
        "package/2006/relationships" + QU + "><Relationship Id=" + QU
        + "rId1" + QU + " Type=" + QU + "http://schemas.openxmlformats.org/"
        "officeDocument/2006/relationships/officeDocument" + QU + " Target="
        + QU + "word/document.xml" + QU + "/></Relationships>")
    doc = xml_doc(
        "<w:document xmlns:w=" + QU + "http://schemas.openxmlformats.org/"
        "wordprocessingml/2006/main" + QU + "><w:body>" + body
        + "</w:body></w:document>")
    try:
        os.makedirs(os.path.dirname(tgt), exist_ok=True)
        with zipfile.ZipFile(tgt, "w", zipfile.ZIP_DEFLATED) as z:
            z.writestr("[Content_Types].xml", ct)
            z.writestr("_rels/.rels", rels)
            z.writestr("word/document.xml", doc)
        made.append(tgt + "<-" + os.path.basename(src))
    except OSError:
        pass
print("COERCED:" + (",".join(made) if made else "none"))
