import docx
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml import parse_xml, OxmlElement
from docx.oxml.ns import nsdecls, qn

def set_cell_background(cell, fill_color):
    tcPr = cell._tc.get_or_add_tcPr()
    shd = parse_xml(f'<w:shd {nsdecls("w")} w:fill="{fill_color}"/>')
    tcPr.append(shd)

def set_cell_margins(cell, top=120, bottom=120, left=150, right=150):
    tcPr = cell._tc.get_or_add_tcPr()
    tcMar = parse_xml(f'<w:tcMar {nsdecls("w")}><w:top w:w="{top}" w:type="dxa"/><w:bottom w:w="{bottom}" w:type="dxa"/><w:left w:w="{left}" w:type="dxa"/><w:right w:w="{right}" w:type="dxa"/></w:tcMar>')
    tcPr.append(tcMar)

doc = docx.Document()
tbl = doc.add_table(rows=3, cols=3)
tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
headers = ["Col 1", "Col 2", "Col 3"]
for i, h in enumerate(headers):
    cell = tbl.cell(0, i)
    set_cell_background(cell, "0B2545")
    set_cell_margins(cell)
    p = cell.paragraphs[0]
    run = p.add_run(h)
    run.font.bold = True
    run.font.color.rgb = RGBColor(255, 255, 255)

doc.save('/filesystem/test_table.docx')
print("Table test passed")
