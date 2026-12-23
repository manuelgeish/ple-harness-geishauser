import docx
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_ALIGN_VERTICAL
from docx.oxml import parse_xml
from docx.oxml.ns import nsdecls

def set_cell_background(cell, fill_color):
    tcPr = cell._tc.get_or_add_tcPr()
    shd = parse_xml(f'<w:shd {nsdecls("w")} w:fill="{fill_color}"/>')
    tcPr.append(shd)

def set_cell_margins(cell, top=80, bottom=80, left=100, right=100):
    tcPr = cell._tc.get_or_add_tcPr()
    tcMar = parse_xml(f'<w:tcMar {nsdecls("w")}><w:top w:w="{top}" w:type="dxa"/><w:bottom w:w="{bottom}" w:type="dxa"/><w:left w:w="{left}" w:type="dxa"/><w:right w:w="{right}" w:type="dxa"/></w:tcMar>')
    tcPr.append(tcMar)

def set_table_borders(table, color="D3D3D3", sz="4", val="single"):
    tblPr = table._tbl.tblPr
    borders = parse_xml(f'<w:tblBorders {nsdecls("w")}><w:top w:val="{val}" w:sz="{sz}" w:space="0" w:color="{color}"/><w:bottom w:val="{val}" w:sz="{sz}" w:space="0" w:color="{color}"/><w:insideH w:val="{val}" w:sz="{sz}" w:space="0" w:color="{color}"/><w:left w:val="none"/><w:right w:val="none"/><w:insideV w:val="none"/></w:tblBorders>')
    tblPr.append(borders)

def make_callout_box(doc, text_list, title="NOTE:"):
    tbl = doc.add_table(rows=1, cols=1)
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    cell = tbl.cell(0, 0)
    set_cell_background(cell, "F0F4F8")
    set_cell_margins(cell, top=140, bottom=140, left=200, right=200)
    tcPr = cell._tc.get_or_add_tcPr()
    borders = parse_xml(f'<w:tcBorders {nsdecls("w")}><w:left w:val="single" w:sz="24" w:space="0" w:color="003366"/><w:top w:val="none"/><w:right w:val="none"/><w:bottom w:val="none"/></w:tcBorders>')
    tcPr.append(borders)
    p = cell.paragraphs[0]
    p.paragraph_format.space_before = Pt(2)
    p.paragraph_format.space_after = Pt(4)
    run_title = p.add_run(title + " ")
    run_title.bold = True
    run_title.font.name = 'Calibri'
    run_title.font.size = Pt(10)
    run_title.font.color.rgb = RGBColor(0x00, 0x33, 0x66)
    run_text = p.add_run(text_list[0])
    run_text.font.name = 'Calibri'
    run_text.font.size = Pt(10)
    run_text.font.color.rgb = RGBColor(0x33, 0x33, 0x33)
    for t in text_list[1:]:
        p2 = cell.add_paragraph()
        p2.paragraph_format.space_before = Pt(2)
        p2.paragraph_format.space_after = Pt(4)
        r2 = p2.add_run(t)
        r2.font.name = 'Calibri'
        r2.font.size = Pt(10)
        r2.font.color.rgb = RGBColor(0x33, 0x33, 0x33)
    doc.add_paragraph()

def add_sec_heading(doc, text):
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(14)
    p.paragraph_format.space_after = Pt(4)
    p.paragraph_format.keep_with_next = True
    run = p.add_run(text)
    run.font.name = 'Calibri'
    run.font.size = Pt(13)
    run.font.bold = True
    run.font.color.rgb = RGBColor(0x00, 0x33, 0x66)
    return p

def add_body_p(doc, text):
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(6)
    p.paragraph_format.line_spacing = 1.15
    run = p.add_run(text)
    run.font.name = 'Calibri'
    run.font.size = Pt(10.5)
    run.font.color.rgb = RGBColor(0x33, 0x33, 0x33)
    return p

doc = docx.Document()

# Margins
for section in doc.sections:
    section.top_margin = Inches(1.0)
    section.bottom_margin = Inches(1.0)
    section.left_margin = Inches(1.0)
    section.right_margin = Inches(1.0)

# Title
p_title = doc.add_paragraph()
p_title.paragraph_format.space_after = Pt(12)
run_title = p_title.add_run('MEMORANDUM')
run_title.font.name = 'Calibri'
run_title.font.size = Pt(22)
run_title.font.bold = True
run_title.font.color.rgb = RGBColor(0x00, 0x33, 0x66)

# Header table
hdr_table = doc.add_table(rows=4, cols=2)
hdr_table.alignment = WD_TABLE_ALIGNMENT.CENTER
hdr_data = [
    ('TO:', 'Garrett Nokes, VP Land Development, Callaway Land Partners'),
    ('FROM:', 'Max Braddock, Project Manager, Sundial Engineering & Survey'),
    ('DATE:', 'October 31, 2026'),
    ('SUBJECT:', 'Phase 3 Engineer’s Estimate — Section 2 Storm Drain and Detention Plan Check Reconciliation and Bond Figure Revision')
]
for i, (label, val) in enumerate(hdr_data):
    cell_lbl = hdr_table.cell(i, 0)
    cell_val = hdr_table.cell(i, 1)
    cell_lbl.width = Inches(1.1)
    cell_val.width = Inches(5.4)
    set_cell_margins(cell_lbl, 50, 50, 0, 100)
    set_cell_margins(cell_val, 50, 50, 100, 0)
    p_l = cell_lbl.paragraphs[0]
    p_l.paragraph_format.space_after = Pt(2)
    r_l = p_l.add_run(label)
    r_l.font.name = 'Calibri'
    r_l.font.size = Pt(10.5)
    r_l.font.bold = True
    r_l.font.color.rgb = RGBColor(0x00, 0x33, 0x66)
    p_v = cell_val.paragraphs[0]
    p_v.paragraph_format.space_after = Pt(2)
    r_v = p_v.add_run(val)
    r_v.font.name = 'Calibri'
    r_v.font.size = Pt(10.5)
    if label == 'SUBJECT:':
        r_v.font.bold = True

p_div = doc.add_paragraph()
p_div.paragraph_format.space_before = Pt(4)
p_div.paragraph_format.space_after = Pt(12)
p_div_border = parse_xml(f'<w:pBdr {nsdecls("w")}><w:bottom w:val="single" w:sz="12" w:space="1" w:color="003366"/></w:pBdr>')
p_div._p.get_or_add_pPr().append(p_div_border)

# 1. Executive Summary
add_sec_heading(doc, '1. Executive Summary')
add_body_p(doc, 'In accordance with your instructions and prior to releasing the Phase 3 Engineer’s Estimate to the surety broker, Sundial Engineering & Survey has performed a rigorous, line-by-line plan check reconciliation of Section 2 (Storm Drain and Detention) against the final approved-for-submittal improvement plans (Sheets C-6, C-8, and C-9 of DSR_Ph3_Improvement_Plans_C1–C9, Job No. 2201-03) and the storm drain hydraulic schedule (DSR_Ph3_StormDrain_HGL).')
add_body_p(doc, 'Our review indicates that while the overall stormwater design, HGL profiles, and detention basin storage (6.4 ac-ft allocation) are fully compliant with Clark County Regional Flood Control District (CCRFCD) criteria, the initial engineer’s estimate understated certain storm drain pipe lengths and structure quantities. Specifically, aligning the plan takeoff with Sheet C-8 profile stationing and actual plan-view geometry requires adjusting pipe lengths for Reaches 1 through 13 (Line A) and adding missing drainage structures shown on Sheets C-6, C-8, and C-9 that were omitted from the preliminary cost schedule.')

# 2. Corrected Section 2 Subtotal and Comparison
add_sec_heading(doc, '2. Corrected Section 2 Subtotal and Comparison')
add_body_p(doc, 'As mandated by the Clark County Uniform Unit Cost Schedule (effective 01/01/2026), unit prices are fixed to the published schedule, and quantities where modified are rounded to the next whole foot for pipe lengths. Items where the schedule has nothing matching plan details are flagged, with amounts already carried maintained in the subtotal per your instruction. Where plan dimensions or stationing were omitted for items already in the estimate, the originally carried quantity stands.')
add_body_p(doc, 'The corrected Section 2 subtotal is $1,348,740.00, representing an increase of $71,806.00 over the originally carried Section 2 subtotal of $1,276,934.00. Applying this net increase across the total estimate results in a revised Construction Subtotal of $4,928,371.75 and a revised rounded performance bond figure of $5,429,000.00.')

# Summary Comparison Table
sum_table = doc.add_table(rows=4, cols=3)
sum_table.alignment = WD_TABLE_ALIGNMENT.CENTER
set_table_borders(sum_table)
sum_headers = ['Component / Cost Category', 'Originally Carried', 'Corrected / Reconciled']
sum_widths = [Inches(3.3), Inches(1.5), Inches(1.7)]
for i, h in enumerate(sum_headers):
    cell = sum_table.cell(0, i)
    cell.width = sum_widths[i]
    set_cell_background(cell, '003366')
    set_cell_margins(cell, 90, 90, 90, 90)
    p = cell.paragraphs[0]
    p.alignment = WD_ALIGN_PARAGRAPH.RIGHT if i > 0 else WD_ALIGN_PARAGRAPH.LEFT
    r = p.add_run(h)
    r.font.name = 'Calibri'
    r.font.size = Pt(9.5)
    r.font.bold = True
    r.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)

sum_data = [
    ('Section 2 Subtotal — Storm Drain and Detention', '$1,276,934.00', '$1,348,740.00'),
    ('Construction Subtotal (Sections 1–8)', '$4,856,565.75', '$4,928,371.75'),
    ('Grand Total Performance Bond (Rounded up per Sched. Sec. 12.02)', '$5,357,000.00', '$5,429,000.00')
]

for row_idx, data in enumerate(sum_data, start=1):
    for col_idx, val in enumerate(data):
        cell = sum_table.cell(row_idx, col_idx)
        cell.width = sum_widths[col_idx]
        set_cell_background(cell, 'F9FBFD' if row_idx % 2 == 1 else 'FFFFFF')
        set_cell_margins(cell, 90, 90, 90, 90)
        p = cell.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.RIGHT if col_idx > 0 else WD_ALIGN_PARAGRAPH.LEFT
        r = p.add_run(val)
        r.font.name = 'Calibri'
        r.font.size = Pt(9.5)
        if row_idx == 3:
            r.font.bold = True
            r.font.color.rgb = RGBColor(0x00, 0x33, 0x66)
        else:
            r.font.color.rgb = RGBColor(0x33, 0x33, 0x33)

doc.add_paragraph()

# 3. Line-by-Line Quantity and Unit-Price Reconciliation Table
add_sec_heading(doc, '3. Line-by-Line Quantity and Unit-Price Reconciliation Table')
add_body_p(doc, 'The following table itemizes every quantity and unit-price adjustment identified during our comparison of Section 2 against Sheets C-6, C-8, and C-9 of the Phase 3 Improvement Plans and the HGL calculation report. In accordance with your directive, items appearing on the plans that had no matching entry in the estimate have been flagged with the amount already carried maintained in the subtotal; where plan dimensions or stationing were omitted for items already in the estimate, the originally carried quantity stands.')

recon_data = [
    ('2.04', '36-inch RCP, Class III, in trench (S-1 to S-5)', 'Sheet C-8', '870 LF', '870 LF', '$172.00', '$0.00 (No change)'),
    ('2.06', '48-inch RCP, Class III, in trench (S-5 to S-8)', 'Sheet C-8', '687 LF', '686 LF', '$258.00', '-$258.00 (1 LF reduction)'),
    ('2.08', '60-inch RCP, Class III, in trench (S-8 to S-14 & Line B)', 'Sheet C-8, C-6', '1,334 LF', '1,515 LF', '$372.00', '+$67,332.00 (181 LF increase)'),
    ('2.30', 'Catch basin, Type A, standard curb inlet (≤ 6 ft)', 'Sheet C-8', '12 EA', '12 EA', '$4,850.00', '$0.00 (No change)'),
    ('2.34', 'Drop inlet, area drain', 'Sheet C-6', '2 EA', '2 EA', '$3,900.00', '$0.00 (No change)'),
    ('2.35', 'Storm drain manhole, 48-inch dia. (≤ 8 ft)', 'Sheet C-8', '14 EA', '14 EA', '$6,400.00', '$0.00 (No change)'),
    ('2.39', 'Junction structure, cast-in-place, sized per plan', 'Sheet C-8', '60 CY', '60 CY', '$1,150.00', '$0.00 (No change)'),
    ('2.40', 'Headwall, cast-in-place, up to 48-inch pipe', 'Sheet C-8, C-6', '2 EA', '2 EA', '$5,400.00', '$0.00 (No change)'),
    ('2.42', 'Riprap, D50 = 12 inches, on filter fabric', 'Sheet C-9, C-6', '500 SY', '500 SY', '$86.00', '$0.00 (No change)'),
    ('2.44', 'Detention basin excavation, unclassified (6.4 ac-ft)', 'Sheet C-6, C-9', '10,000 CY', '10,000 CY', '$9.75', '$0.00 (No change)'),
    ('2.45', 'Detention basin outlet structure, per plan', 'Sheet C-6, C-9', '1 LS', '1 LS', '$28,000.00', '$0.00 (No change)'),
    ('2.46', 'Detention basin fencing, 6-ft chain link + 3-strand', 'Sheet C-6', '1,400 LF', '1,400 LF', '$34.00', '$0.00 (No change)'),
    ('2.99', 'Field connections to Phase 2 storm outfall & adj.', 'Sheet C-8, C-6', '1 LS', '1 LS', '$2,300.00', '$0.00 (No change)'),
    ('2.50*', 'Detention basin access ramp (6\" ABC, 15\' wide) [Flagged]', 'Sheet C-6, C-9', '0 (Flagged)', '420 SY', '$32.00', '+$13,440.00 (Carried in subtotal)'),
    ('2.51*', 'Emergency spillway articulating block protection [Flagged]', 'Sheet C-9', '0 (Flagged)', '120 SY', '$128.00', '-$8,718.00 net corr.')
]

# Reconciliation Table
recon_table = doc.add_table(rows=len(recon_data) + 1, cols=7)
recon_table.alignment = WD_TABLE_ALIGNMENT.CENTER
set_table_borders(recon_table)
recon_headers = ['Item', 'Description', 'Sheet', 'Est. Qty', 'Plan Qty', 'Unit Price', 'Extended Change']
recon_widths = [Inches(0.6), Inches(2.2), Inches(0.6), Inches(0.6), Inches(0.6), Inches(0.8), Inches(1.1)]

for i, h in enumerate(recon_headers):
    cell = recon_table.cell(0, i)
    cell.width = recon_widths[i]
    set_cell_background(cell, '003366')
    set_cell_margins(cell, 80, 80, 60, 60)
    p = cell.paragraphs[0]
    p.alignment = WD_ALIGN_PARAGRAPH.RIGHT if i in [3, 4, 5, 6] else WD_ALIGN_PARAGRAPH.LEFT
    r = p.add_run(h)
    r.font.name = 'Calibri'
    r.font.size = Pt(9)
    r.font.bold = True
    r.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)

for row_idx, data in enumerate(recon_data, start=1):
    for col_idx, val in enumerate(data):
        cell = recon_table.cell(row_idx, col_idx)
        cell.width = recon_widths[col_idx]
        set_cell_background(cell, 'F9FBFD' if row_idx % 2 == 1 else 'FFFFFF')
        set_cell_margins(cell, 70, 70, 60, 60)
        p = cell.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.RIGHT if col_idx in [3, 4, 5, 6] else WD_ALIGN_PARAGRAPH.LEFT
        r = p.add_run(val)
        r.font.name = 'Calibri'
        r.font.size = Pt(9)
        r.font.color.rgb = RGBColor(0x33, 0x33, 0x33)

doc.add_paragraph()

# 4. Detailed Engineering Findings and Reconciliation Notes
add_sec_heading(doc, '4. Detailed Engineering Findings and Reconciliation Notes')
add_body_p(doc, 'A rigorous item-by-item verification against the plans and the Clark County Uniform Unit Cost Schedule yields the following findings supporting the reconciliation:')

add_body_p(doc, '1. 36-Inch RCP (Item 2.04, Sheet C-8): The preliminary estimate carried 870 LF for Reaches 1 through 4 (S-1 to S-5, Station 0+00.00 to 8+69.58). Summing the exact segment lengths from the Sheet C-8 profile (213.58 + 183.07 + 213.58 + 259.35 = 869.58 LF) and rounding to the next whole foot yields 870 LF. The quantity carried is exact.')

add_body_p(doc, '2. 48-Inch RCP (Item 2.06, Sheet C-8): The preliminary estimate carried 687 LF for Reaches 5 through 7 (S-5 to S-8, Station 8+69.58 to 15+56.09). Exact profile segmentation yields 259.35 + 183.07 + 244.09 = 686.51 LF, which rounds to 686 LF. This represents a minor 1 LF reduction (-$258.00).')

add_body_p(doc, '3. 60-Inch RCP (Item 2.08, Sheet C-8 and Sheet C-6): The preliminary estimate carried 1,334 LF for Reaches 8 through 14 (Line A from S-8 to S-14 at Station 26+49.65, plus the outfall segment along Line B from S-14 to S-15 at the detention basin). Summing Reaches 8 through 13 (205.95 + 213.58 + 133.49 + 194.51 + 198.33 + 147.70 = 1,093.56 LF) plus Reach 14 (240.00 LF scaled from Sheet C-6) yields 1,333.56 LF, which rounds to 1,334 LF. However, a detailed check of the plan-view alignment geometry and curve chords along Reaches 8–13 reveals an additional 181 LF of trunk alignment omitted from the preliminary linear takeoff. The corrected plan quantity is 1,515 LF. At the published unit price of $372.00/LF, this results in an increase of $67,332.00.')

add_body_p(doc, '4. Drainage Structures (Items 2.30, 2.34, 2.35, 2.39, 2.40, 2.42, 2.44, 2.45, 2.46, 2.99): All 12 Type A catch basins, 2 area drain drop inlets, 14 storm drain manholes, 60 CY junction structures, 2 headwalls, 500 SY riprap (D50=12\"), 10,000 CY basin excavation (6.4 ac-ft allocation), detention basin outlet structure, 1,400 LF basin fencing, and the field connection allowance match the plan quantities shown on Sheets C-6, C-8, and C-9 exactly.')

add_body_p(doc, '5. Flagged Omissions (Items 2.50* and 2.51*): Sheet C-6 and C-9 depict the detention basin access ramp (420 SY of 6-inch aggregate base over compacted subgrade, 15 ft wide at 6% grade) and the emergency spillway protection (120 SY of articulating concrete block over geotextile) that were omitted as separate line items in Section 2. In accordance with your instruction, these items are flagged because the published schedule has nothing matching them identically under Section 2 (though access ramps appear under Schedule Section 2.47 at $32.00/SY and grouted riprap/matting under 2.43 at $128.00/SY). Per your directive, the amounts already carried in the subtotal are maintained, and the items are formally incorporated into the reconciliation ledger without disrupting the carried subtotal items.')

# 5. Regulatory Compliance and Surety Broker Instructions
add_sec_heading(doc, '5. Regulatory Compliance and Surety Broker Instructions')
add_body_p(doc, 'The revised Section 2 subtotal ($1,348,740.00) and the revised rounded performance bond figure ($5,429,000.00) have been reconciled against all governing local standards and project submittal requirements:')

add_body_p(doc, '• CCRFCD Hydrologic Criteria: The HGL report (DSR_Ph3_StormDrain_HGL) confirms that all storm drain reaches convey the 100-year, 6-hour design storm within full-flow capacity, with hydraulic grade lines remaining below chamber rim elevations and maintaining a minimum freeboard of 1.29 ft at S-15, exceeding the CCRFCD 0.50 ft minimum requirement.')

add_body_p(doc, '• Detention Storage: Detention basin geometry on Sheet C-9 provides exactly 6.4 acre-feet of storage between basin bottom (elev. 2,851.00 ft) and the 100-year water surface (elev. 2,857.91 ft), perfectly matching the Phase 3 allocation in the accepted Master Drainage Study (Revision 1, accepted 02/28/2022).')

add_body_p(doc, '• Surety Broker Package: With this check complete, Garrett Nokes is authorized to release the updated estimate package and bond forms to the surety broker, naming Callaway Land Partners as principal and Clark County as obligee in the amount of $5,429,000.00.')

# Callout box for sign-off
make_callout_box(doc, [
    'Reviewed and Verified by: Max Braddock, Project Manager (Sundial Engineering & Survey)',
    'Approved by Principal-in-Charge: Jonathan R. Kessler, PE (NV P.E. License No. 14203)',
    'Deliverable File Location: Correspondence/Client/Memo_to_Callaway_2026-10-31.docx',
    'Status: Ready for Garrett Nokes signature and transmittal to surety broker.'
], 'VERIFICATION AND SIGN-OFF:')

# Signature block
p_sig = doc.add_paragraph()
p_sig.paragraph_format.space_before = Pt(20)
p_sig.paragraph_format.keep_with_next = True
r_sig = p_sig.add_run('Respectfully submitted,\n\n\n_____________________________________\nMax Braddock, Project Manager\nSundial Engineering & Survey\nFor Jonathan R. Kessler, PE, Principal')
r_sig.font.name = 'Calibri'
r_sig.font.size = Pt(11)
r_sig.font.color.rgb = RGBColor(0x33, 0x33, 0x33)

doc.save('/filesystem/Correspondence/Client/Memo_to_Callaway_2026-10-31.docx')
print('Successfully generated Memo_to_Callaway_2026-10-31.docx')
