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

def set_cell_margins(cell, top=100, bottom=100, left=150, right=150):
    tcPr = cell._tc.get_or_add_tcPr()
    tcMar = parse_xml(f'<w:tcMar {nsdecls("w")}><w:top w:w="{top}" w:type="dxa"/><w:bottom w:w="{bottom}" w:type="dxa"/><w:left w:w="{left}" w:type="dxa"/><w:right w:w="{right}" w:type="dxa"/></w:tcMar>')
    tcPr.append(tcMar)

def add_callout(doc, text, bold_prefix=""):
    tbl = doc.add_table(rows=1, cols=1)
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    cell = tbl.cell(0, 0)
    set_cell_background(cell, "F2F4F7")
    set_cell_margins(cell, top=140, bottom=140, left=200, right=200)
    
    tcPr = cell._tc.get_or_add_tcPr()
    borders = parse_xml(f'''
        <w:tcBorders {nsdecls("w")}>
            <w:top w:val="none"/>
            <w:left w:val="single" w:sz="36" w:space="0" w:color="0B2545"/>
            <w:bottom w:val="none"/>
            <w:right w:val="none"/>
        </w:tcBorders>
    ''')
    tcPr.append(borders)
    
    p = cell.paragraphs[0]
    p.paragraph_format.space_before = Pt(4)
    p.paragraph_format.space_after = Pt(4)
    p.paragraph_format.line_spacing = 1.15
    if bold_prefix:
        run_b = p.add_run(bold_prefix)
        run_b.bold = True
        run_b.font.name = 'Arial'
        run_b.font.size = Pt(10)
        run_b.font.color.rgb = RGBColor(11, 37, 69)
    run_t = p.add_run(text)
    run_t.font.name = 'Arial'
    run_t.font.size = Pt(10)
    run_t.font.color.rgb = RGBColor(51, 51, 51)
    
    p_after = doc.add_paragraph()
    p_after.paragraph_format.space_before = Pt(0)
    p_after.paragraph_format.space_after = Pt(6)

def add_heading_1(doc, text):
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(14)
    p.paragraph_format.space_after = Pt(4)
    p.paragraph_format.keep_with_next = True
    run = p.add_run(text)
    run.font.name = 'Arial'
    run.font.size = Pt(13)
    run.font.bold = True
    run.font.color.rgb = RGBColor(11, 37, 69)
    return p

def add_heading_2(doc, text):
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(10)
    p.paragraph_format.space_after = Pt(3)
    p.paragraph_format.keep_with_next = True
    run = p.add_run(text)
    run.font.name = 'Arial'
    run.font.size = Pt(11.5)
    run.font.bold = True
    run.font.color.rgb = RGBColor(19, 64, 116)
    return p

def add_body(doc, text, bold_prefix=""):
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(6)
    p.paragraph_format.line_spacing = 1.15
    if bold_prefix:
        r_b = p.add_run(bold_prefix)
        r_b.bold = True
        r_b.font.name = 'Arial'
        r_b.font.size = Pt(11)
        r_b.font.color.rgb = RGBColor(51, 51, 51)
    r_t = p.add_run(text)
    r_t.font.name = 'Arial'
    r_t.font.size = Pt(11)
    r_t.font.color.rgb = RGBColor(51, 51, 51)
    return p

doc = docx.Document()

for section in doc.sections:
    section.top_margin = Inches(1.0)
    section.bottom_margin = Inches(1.0)
    section.left_margin = Inches(1.0)
    section.right_margin = Inches(1.0)

style_normal = doc.styles['Normal']
style_normal.font.name = 'Arial'
style_normal.font.size = Pt(11)
style_normal.font.color.rgb = RGBColor(51, 51, 51)
style_normal.paragraph_format.line_spacing = 1.15
style_normal.paragraph_format.space_after = Pt(6)

# Memo Header Block
p_org = doc.add_paragraph()
p_org.paragraph_format.space_after = Pt(2)
r_org = p_org.add_run("THELBRIDGE PROJECT MANAGEMENT SERVICES")
r_org.font.name = 'Arial'
r_org.font.size = Pt(14)
r_org.font.bold = True
r_org.font.color.rgb = RGBColor(11, 37, 69)

p_addr = doc.add_paragraph()
p_addr.paragraph_format.space_after = Pt(12)
r_addr = p_addr.add_run("500 South High Street, Suite 720, Columbus, OH 43215  |  (614) 555-0125  |  thelbridgepm.com")
r_addr.font.name = 'Arial'
r_addr.font.size = Pt(9.5)
r_addr.font.color.rgb = RGBColor(112, 128, 144)

p_title = doc.add_paragraph()
p_title.paragraph_format.space_after = Pt(12)
r_title = p_title.add_run("VERIFICATION MEMORANDUM")
r_title.font.name = 'Arial'
r_title.font.size = Pt(16)
r_title.font.bold = True
r_title.font.color.rgb = RGBColor(11, 37, 69)

# Metadata Table
meta_table = doc.add_table(rows=4, cols=2)
meta_table.alignment = WD_TABLE_ALIGNMENT.CENTER
meta_data = [
    ("TO:", "Rachel Marlbeck, University Program Director, Thornbury State University (Owner)"),
    ("FROM:", "Adrian Vance, Project Engineer (Structural/Geotechnical), Thelbridge Project Management Services (Owner's Representative)"),
    ("DATE:", "July 20, 2026"),
    ("SUBJECT:", "Verification of Package A Register Item 048 — Block B Plant-Room Support of Excavation Design (Kesterline Submittal 31-SH-B Rev.1 as supplemented by Rev.2, Letter Reference KE-L-2026-0713)")
]

col_widths = [Inches(1.1), Inches(5.4)]
for i, (label, val) in enumerate(meta_data):
    row = meta_table.rows[i]
    cell_lbl, cell_val = row.cells[0], row.cells[1]
    cell_lbl.width, cell_val.width = col_widths[0], col_widths[1]
    set_cell_margins(cell_lbl, 60, 60, 100, 100)
    set_cell_margins(cell_val, 60, 60, 100, 100)
    
    p_l = cell_lbl.paragraphs[0]
    p_l.paragraph_format.space_after = Pt(2)
    r_l = p_l.add_run(label)
    r_l.bold = True
    r_l.font.name = 'Arial'
    r_l.font.size = Pt(10)
    r_l.font.color.rgb = RGBColor(11, 37, 69)
    
    p_v = cell_val.paragraphs[0]
    p_v.paragraph_format.space_after = Pt(2)
    r_v = p_v.add_run(val)
    r_v.font.name = 'Arial'
    r_v.font.size = Pt(10)
    r_v.font.color.rgb = RGBColor(51, 51, 51)

p_div = doc.add_paragraph()
p_div.paragraph_format.space_before = Pt(6)
p_div.paragraph_format.space_after = Pt(12)
r_div = p_div.add_run("—" * 68)
r_div.font.color.rgb = RGBColor(180, 190, 200)

print("Header created successfully.")
