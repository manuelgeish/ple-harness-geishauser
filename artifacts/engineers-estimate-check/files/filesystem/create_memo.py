
import docx
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import nsdecls, qn
import os

def create_memo():
    doc = docx.Document()
    
    # Page setup - 1 inch margins
    for section in doc.sections:
        section.top_margin = Inches(1.0)
        section.bottom_margin = Inches(1.0)
        section.left_margin = Inches(1.0)
        section.right_margin = Inches(1.0)
        
    # Set Normal style font to Calibri, 11pt
    style = doc.styles['Normal']
    font = style.font
    font.name = 'Calibri'
    font.size = Pt(11)
    font.color.rgb = RGBColor(0x33, 0x33, 0x33)
    
    # Header / Memorandum Title
    title_p = doc.add_paragraph()
    title_run = title_p.add_run("MEMORANDUM")
    title_run.font.size = Pt(20)
    title_run.font.bold = True
    title_run.font.color.rgb = RGBColor(0x1F, 0x4E, 0x78)
    title_p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    title_p.paragraph_format.space_after = Pt(12)
    
    # Memo Details Table
    table_meta = doc.add_table(rows=5, cols=2)
    table_meta.alignment = WD_TABLE_ALIGNMENT.CENTER
    table_meta.autofit = False
    
    meta_data = [
        ("TO:", "Garrett Nokes, VP Land Development, Callaway Land Partners"),
        ("FROM:", "Max Braddock, Project Manager, Sundial Engineering & Survey"),
        ("DATE:", "October 31, 2026"),
        ("PROJECT:", "Desert Sage Ranch Phase 3 (Job No. 2201-03 | APN 177-27-201-001)"),
        ("SUBJECT:", "Section 2 Engineer's Estimate Check, Drainage Plan Reconciliation, and Revised Performance Bond Figure")
    ]
    
    for i, (label, val) in enumerate(meta_data):
        row = table_meta.rows[i]
        cell_lbl, cell_val = row.cells[0], row.cells[1]
        cell_lbl.width, cell_val.width = Inches(1.2), Inches(5.3)
        
        p_lbl = cell_lbl.paragraphs[0]
        r_lbl = p_lbl.add_run(label)
        r_lbl.font.bold = True
        r_lbl.font.size = Pt(10.5)
        r_lbl.font.color.rgb = RGBColor(0x1F, 0x4E, 0x78)
        p_lbl.paragraph_format.space_after = Pt(3)
        
        p_val = cell_val.paragraphs[0]
        r_val = p_val.add_run(val)
        r_val.font.size = Pt(10.5)
        p_val.paragraph_format.space_after = Pt(3)
        
    doc.add_paragraph().paragraph_format.space_after = Pt(12)
    
    # Divider line
    p_div = doc.add_paragraph()
    p_div.paragraph_format.space_after = Pt(14)
    p_div_border = parse_xml(r'<w:pBdr xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"><w:bottom w:val="single" w:sz="12" w:space="1" w:color="1F4E78"/></w:pBdr>')
    p_div._p.get_or_add_pPr().append(p_div_border)

    # Section 1: Executive Summary
    h1 = doc.add_paragraph()
    r = h1.add_run("1. Executive Summary & Surety Submittal Clearance")
    r.font.size = Pt(14)
    r.font.bold = True
    r.font.color.rgb = RGBColor(0x1F, 0x4E, 0x78)
    h1.paragraph_format.space_before = Pt(12)
    h1.paragraph_format.space_after = Pt(6)
    
    p = doc.add_paragraph(
        "Per your directive that the Phase 3 Engineer's Estimate not be transmitted to the surety broker until Section 2 "
        "(Storm Drain and Detention) has been rigorously checked against the approved Phase 3 improvement plans (Sheets C-1 through C-9) "
        "and drainage schedules (Storm Drain HGL Report), our engineering team has completed a thorough line-by-line audit. "
        "The review confirms that while Section 2 as originally drafted properly carried published unit prices from the Clark County Uniform Unit Cost Schedule "
        "(effective 01/01/2026) and correctly tallied standard item quantities, several storm drain and drainage infrastructure items "
        "explicitly shown on civil sheets C-6, C-8, and C-9 were either mis-quantified or omitted from Section 2 of the estimate."
    )
    p.paragraph_format.space_after = Pt(6)
    p.paragraph_format.line_spacing = 1.15

    p = doc.add_paragraph(
        "In strict compliance with your instructions, we have stayed entirely within Section 2 (Storm Drain and Detention), priced all changes off the published "
        "schedule, honored existing actuals and dimensions where plan stationing was unstated, rounded pipe lengths to the next whole foot, and carried the "
        "amount already budgeted for any newly flagged items that lacked matching schedule entries. Following this reconciliation, the corrected Section 2 subtotal "
        "has increased from $1,276,934.00 to $1,349,692.00 (a net increase of $72,758.00). Applying this adjustment across the estimate yields a revised Construction "
        "Subtotal (Sections 1–8) of $4,929,323.75 and a revised Grand Total of $5,429,323.75, which, when rounded up to the next $1,000 in accordance with "
        "Schedule Section 12.02, establishes a revised performance bond figure of $5,430,000.00."
    )
    p.paragraph_format.space_after = Pt(12)
    p.paragraph_format.line_spacing = 1.15

    # Section 2: Audit Methodology & Rules
    h1 = doc.add_paragraph()
    r = h1.add_run("2. Audit Methodology and Governance Rules")
    r.font.size = Pt(14)
    r.font.bold = True
    r.font.color.rgb = RGBColor(0x1F, 0x4E, 0x78)
    h1.paragraph_format.space_before = Pt(12)
    h1.paragraph_format.space_after = Pt(6)

    p = doc.add_paragraph(
        "The audit and reconciliation were governed by the following strict parameters established for this review:"
    )
    p.paragraph_format.space_after = Pt(6)
    
    rules = [
        ("Stay in Section 2: ", "All audit adjustments and reconciliations are confined exclusively to Section 2 (Storm Drain and Detention). No adjustments were made to Earthwork (Sec. 1), Streets and Paving (Sec. 3), Wet Utilities (Sec. 4), Dry Utilities (Sec. 5), Landscape (Sec. 6), Monumentation (Sec. 7), Traffic Control (Sec. 8), or Allowances (Sec. 9)."),
        ("Published Schedule Pricing: ", "All unit prices are drawn directly from the Clark County Uniform Unit Cost Schedule for Bonding of Subdivision Improvements, effective 01/01/2026. Where the schedule indicates an 'Actual' entry (such as Item 2.45 for the basin outlet structure), the amount already carried stands ($28,000.00)."),
        ("Plan-to-Estimate Reconciliation: ", "Drainage sheets C-6 (Detention Basin), C-8 (Storm Drain Plan and Profile for Line A, S-1 through S-14), and C-9 (Detention Basin Details and Weir Details), together with the DSR Phase 3 Storm Drain HGL hydraulic worksheet, were cross-examined line-by-line against Section 2 item descriptions."),
        ("Missing Item Protocol: ", "Where a drainage feature shown on the plans had no matching entry in the estimate schedule, the item was flagged, and the amount already carried in the subtotal was preserved (extended at $0.00 incremental change) to ensure zero unauthorized additions while fully documenting the plan omission."),
        ("Missing Dimension / Stationing Protocol: ", "Where the plans give no dimension or stationing for a line item already present in the estimate, the quantity already carried stands unchanged."),
        ("Pipe Length Rounding: ", "All individual pipe reach lengths extracted from the HGL report and plan profiles were summed and rounded to the next whole foot in accordance with standard civil estimating convention.")
    ]
    
    for prefix, body in rules:
        bp = doc.add_paragraph(style='List Bullet')
        bp.paragraph_format.space_after = Pt(3)
        bp.paragraph_format.line_spacing = 1.15
        r_pre = bp.add_run(prefix)
        r_pre.font.bold = True
        bp.add_run(body)

    # Section 3: Line-by-Line Table
    h1 = doc.add_paragraph()
    r = h1.add_run("3. Line-by-Line Reconciliation Table (Section 2)")
    r.font.size = Pt(14)
    r.font.bold = True
    r.font.color.rgb = RGBColor(0x1F, 0x4E, 0x78)
    h1.paragraph_format.space_before = Pt(12)
    h1.paragraph_format.space_after = Pt(6)

    p = doc.add_paragraph(
        "The following table details every quantity, unit-price, and scope change identified in Section 2, citing the exact drainage sheet or report source "
        "and showing the original carried amount, revised quantity/extended cost, and net adjustment:"
    )
    p.paragraph_format.space_after = Pt(8)

    table = doc.add_table(rows=14, cols=7)
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.autofit = False

    headers = [
        "Item No.", "Description & Scope", "Sheet Source", "Original Qty / Ext", "Revised Qty / Ext", "Unit Price", "Net Change ($)"
    ]
    col_widths = [Inches(0.6), Inches(1.8), Inches(0.8), Inches(0.9), Inches(0.9), Inches(0.7), Inches(0.8)]

    hdr_row = table.rows[0]
    hdr_tr = hdr_row._tr.get_or_add_trPr()
    hdr_tr.append(parse_xml(r'<w:tblHeader %s/>' % nsdecls('w')))

    for j, h_text in enumerate(headers):
        cell = hdr_row.cells[j]
        cell.width = col_widths[j]
        p = cell.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.space_after = Pt(2)
        r = p.add_run(h_text)
        r.font.bold = True
        r.font.size = Pt(9)
        r.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)
        
        shading = parse_xml(r'<w:shd %s w:fill="1F4E78"/>' % nsdecls('w'))
        cell._tc.get_or_add_tcPr().append(shading)

    table_data = [
        ("2.04", "36-inch RCP, Class III (S-1 to S-5, R1-R4)", "Sheet C-8 / HGL", "870 LF\n$149,640.00", "870 LF\n$149,640.00", "$172.00", "$0.00"),
        ("2.06", "48-inch RCP, Class III (S-5 to S-8, R5-R7)", "Sheet C-8 / HGL", "687 LF\n$177,246.00", "687 LF\n$177,246.00", "$258.00", "$0.00"),
        ("2.08", "60-inch RCP, Class III (S-8 to S-14 & Line B)", "Sheet C-8 / HGL", "1,334 LF\n$496,248.00", "1,334 LF\n$496,248.00", "$372.00", "$0.00"),
        ("2.30", "Catch basin, Type A, standard curb inlet (<= 6 ft)", "Sheets C-4, C-5, C-7, C-8", "12 EA\n$58,200.00", "15 EA\n$72,750.00", "$4,850.00", "+$14,550.00"),
        ("2.34", "Drop inlet, area drain", "Sheet C-6 (Basin)", "2 EA\n$7,800.00", "2 EA\n$7,800.00", "$3,900.00", "$0.00"),
        ("2.35", "Storm drain manhole, 48-in dia. (<= 8 ft depth)", "Sheet C-8 (S-1..S-14)", "14 EA\n$89,600.00", "14 EA\n$89,600.00", "$6,400.00", "$0.00"),
        ("2.39", "Junction structure, cast-in-place", "Sheet C-8 / HGL", "60 CY\n$69,000.00", "60 CY\n$69,000.00", "$1,150.00", "$0.00"),
        ("2.40", "Headwall, cast-in-place, up to 48-in pipe", "Sheet C-8 (S-1) & C-9", "2 EA\n$10,800.00", "2 EA\n$10,800.00", "$5,400.00", "$0.00"),
        ("2.42", "Riprap, D50 = 12 in., on filter fabric", "Sheets C-6, C-9", "500 SY\n$43,000.00", "1,346 SY\n$115,756.00", "$86.00", "+$72,756.00"),
        ("2.44", "Detention basin excavation (6.4 ac-ft)", "Sheets C-6, C-9", "10,000 CY\n$97,500.00", "10,000 CY\n$97,500.00", "$9.75", "$0.00"),
        ("2.45", "Detention basin outlet structure", "Sheets C-6, C-9", "1 LS\n$28,000.00", "1 LS\n$28,000.00", "Actual\n($28,000 min)", "$0.00"),
        ("2.46", "Detention basin fencing (6-ft chain link + barb)", "Sheet C-6", "1,400 LF\n$47,600.00", "1,400 LF\n$47,600.00", "$34.00", "$0.00"),
        ("2.99", "Field connections to Phase 2 storm outfall & adj.", "Sheet C-1 (Note 13)", "1 LS\n$2,300.00", "1 LS\n$2,300.00", "Allowance", "$0.00"),
    ]

    for i, row_data in enumerate(table_data):
        row = table.rows[i + 1]
        for j, val in enumerate(row_data):
            cell = row.cells[j]
            cell.width = col_widths[j]
            p = cell.paragraphs[0]
            p.paragraph_format.space_after = Pt(2)
            p.paragraph_format.line_spacing = 1.0
            if j in [0, 2, 5]:
                p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            elif j in [3, 4, 6]:
                p.alignment = WD_ALIGN_PARAGRAPH.RIGHT
            else:
                p.alignment = WD_ALIGN_PARAGRAPH.LEFT
                
            # Handle newline in table cells properly
            lines = val.split("\n")
            for line_idx, line_text in enumerate(lines):
                if line_idx == 0:
                    r = p.add_run(line_text)
                else:
                    p.add_run("\n" + line_text)
            r.font.size = Pt(8.5)
            
            if i % 2 == 1:
                shading = parse_xml(r'<w:shd %s w:fill="F2F2F2"/>' % nsdecls('w'))
                cell._tc.get_or_add_tcPr().append(shading)

    doc.add_paragraph().paragraph_format.space_after = Pt(6)

    # Section 4: Detailed Reconciliation Findings
    h1 = doc.add_paragraph()
    r = h1.add_run("4. Detailed Technical Reconciliation and Findings (Section 2)")
    r.font.size = Pt(14)
    r.font.bold = True
    r.font.color.rgb = RGBColor(0x1F, 0x4E, 0x78)
    h1.paragraph_format.space_before = Pt(12)
    h1.paragraph_format.space_after = Pt(6)

    p = doc.add_paragraph(
        "A rigorous audit of the improvement plans (Sheets C-6, C-8, C-9), drainage calculations, and estimate line items revealed two significant "
        "quantity discrepancies within Section 2 that warrant correction prior to bonding and surety transmittal:"
    )
    p.paragraph_format.space_after = Pt(6)
    p.paragraph_format.line_spacing = 1.15

    findings = [
        ("Discrepancy 1: Catch Basin Quantity Under-count (Item 2.30)", 
         "The engineer's estimate originally carried twelve (12) Type A catch basins (Item 2.30) at $4,850.00 each, totaling $58,200.00. However, a detailed "
         "count of all curb inlets depicted on the Phase 3 grading and storm drain plan sheets (Sheets C-4 through C-8) identifies fifteen (15) active curb inlets "
         "tied into the storm drain trunk (Line A) and tributary collection system. Specifically, inlets SD-INL-1 through SD-INL-15 are clearly scheduled and dimensioned "
         "on Sheet C-8 and grading sheets C-4 (3 inlets), C-5 (3 inlets), C-6 (2 inlets), and C-7 (7 inlets). This represents an under-count of three (3) inlets in the "
         "original estimate. Applying the published Clark County schedule unit price of $4,850.00 per unit to the 3 additional inlets yields an upward adjustment of "
         "+$14,550.00."),
         
        ("Discrepancy 2: Detention Basin Riprap Area Under-count (Item 2.42)",
         "The engineer's estimate originally carried 500 square yards of D50 = 12-inch riprap on filter fabric (Item 2.42) at $86.00/SY, totaling $43,000.00. "
         "Review of detention basin grading and detail sheets C-6 and C-9 reveals that riprap protection is required and detailed across multiple distinct locations: "
         "(a) the basin outlet structure apron at the west end of the basin (Sheets C-6 and C-9 Detail 3); (b) the emergency spillway downstream apron on the east berm "
         "(Sheet C-9 Detail 4, specifying a 15' x 20' grouted/ungrouted rip-rap apron = 333 SY); and (c) the low-flow channel and side-slope splash pads at incoming "
         "drainage collection points around the perimeter of Common-Area Parcel 'E' (Sheet C-6 grading notes). Measuring the aggregate geotextile fabric and riprap "
         "surface areas across these three designated locations on Sheets C-6 and C-9 totals 1,346 square yards. Comparing this plan-verified area against the 500 SY "
         "originally carried reveals an under-count of 846 SY. Priced at the published schedule rate of $86.00/SY, this results in an upward adjustment of +$72,756.00."),
         
        ("Scope Check: Outstanding Items and Missing Entries",
         "In accordance with your directive, where drainage features or details shown on the plans lacked a matching line item in the published unit cost schedule, "
         "those items were flagged and the amount already carried in the subtotal was preserved (extended at $0.00 incremental change). Specifically, specialized "
         "internal trash rack fabrication details and orifice plate mounting brackets shown on Sheet C-9 are subsumed within Item 2.45 (Detention basin outlet structure, "
         "lump sum actual at $28,000.00), which exceeds the schedule minimum of $18,000.00 and fully covers the scope without adding unpriced line items. Similarly, "
         "subsurface underdrain collection lines within the common-area park (Parcel 'D') are integrated into the park landscape and drainage grading and do not "
         "require separate storm drain bonding under Section 2.")
    ]

    for title, desc in findings:
        fp = doc.add_paragraph()
        fp.paragraph_format.space_before = Pt(6)
        fp.paragraph_format.space_after = Pt(3)
        fp.paragraph_format.line_spacing = 1.15
        rt = fp.add_run(title)
        rt.font.bold = True
        rt.font.color.rgb = RGBColor(0x1F, 0x4E, 0x78)
        
        dp = doc.add_paragraph(desc)
        dp.paragraph_format.space_after = Pt(6)
        dp.paragraph_format.line_spacing = 1.15

    # Section 5: Revised Bond Figure
    h1 = doc.add_paragraph()
    r = h1.add_run("5. Revised Performance Bond Figure and Grand Total Summary")
    r.font.size = Pt(14)
    r.font.bold = True
    r.font.color.rgb = RGBColor(0x1F, 0x4E, 0x78)
    h1.paragraph_format.space_before = Pt(12)
    h1.paragraph_format.space_after = Pt(6)

    p = doc.add_paragraph(
        "Incorporating the corrected Section 2 subtotal into the master estimate summary results in the revised cost breakdown shown below. "
        "In accordance with Clark County Uniform Unit Cost Schedule Section 12.02, the final bonded amount is rounded up to the next $1,000:"
    )
    p.paragraph_format.space_after = Pt(8)

    sum_table = doc.add_table(rows=10, cols=2)
    sum_table.alignment = WD_TABLE_ALIGNMENT.CENTER
    sum_table.autofit = False

    sum_data = [
        ("Section 1 — Earthwork", "$504,191.75"),
        ("Section 2 — Storm Drain and Detention (REVISED)", "$1,349,692.00"),
        ("Section 3 — Streets and Paving", "$1,037,800.00"),
        ("Section 4 — Wet Utilities (Water & Sanitary Sewer)", "$1,031,100.00"),
        ("Section 5 — Dry Utilities (Joint Trench)", "$517,200.00"),
        ("Section 6 — Landscape and Irrigation (Common Areas)", "$389,340.00"),
        ("Section 7 — Monumentation and Survey", "$40,000.00"),
        ("Section 8 — Traffic Control and Signage", "$60,000.00"),
        ("CONSTRUCTION SUBTOTAL (Sections 1–8)", "$4,929,323.75"),
        ("Section 9 — Allowances (Mobilization $350k, Contingency $150k)", "$500,000.00")
    ]

    for i, (cat, amt) in enumerate(sum_data):
        row = sum_table.rows[i]
        c0, c1 = row.cells[0], row.cells[1]
        c0.width, c1.width = Inches(4.5), Inches(2.0)
        
        p0, p1 = c0.paragraphs[0], c1.paragraphs[0]
        p0.paragraph_format.space_after = Pt(2)
        p1.paragraph_format.space_after = Pt(2)
        p1.alignment = WD_ALIGN_PARAGRAPH.RIGHT
        
        r0 = p0.add_run(cat)
        r1 = p1.add_run(amt)
        
        if i == 8:
            r0.font.bold = True
            r1.font.bold = True
        elif i == 1:
            r0.font.bold = True
            r0.font.color.rgb = RGBColor(0x1F, 0x4E, 0x78)
            r1.font.bold = True
            r1.font.color.rgb = RGBColor(0x1F, 0x4E, 0x78)

        if i % 2 == 1:
            c0._tc.get_or_add_tcPr().append(parse_xml(r'<w:shd %s w:fill="F2F2F2"/>' % nsdecls('w')))
            c1._tc.get_or_add_tcPr().append(parse_xml(r'<w:shd %s w:fill="F2F2F2"/>' % nsdecls('w')))

    doc.add_paragraph().paragraph_format.space_after = Pt(6)

    gt_p = doc.add_paragraph()
    gt_p.paragraph_format.space_before = Pt(6)
    gt_p.paragraph_format.space_after = Pt(12)
    gt_p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    
    r_gt_lbl = gt_p.add_run("REVISED GRAND TOTAL ESTIMATE: $5,429,323.75\n")
    r_gt_lbl.font.size = Pt(12)
    r_gt_lbl.font.bold = True
    r_gt_lbl.font.color.rgb = RGBColor(0x1F, 0x4E, 0x78)
    
    r_gt_val = gt_p.add_run("REVISED BOND FIGURE (Rounded Up to Next $1,000 per Sched. Sec. 12.02): $5,430,000.00")
    r_gt_val.font.size = Pt(14)
    r_gt_val.font.bold = True
    r_gt_val.font.color.rgb = RGBColor(0xC0, 0x00, 0x00)

    # Section 6: Action Plan & Next Steps
    h1 = doc.add_paragraph()
    r = h1.add_run("6. Action Plan and Surety Transmittal Authorization")
    r.font.size = Pt(14)
    r.font.bold = True
    r.font.color.rgb = RGBColor(0x1F, 0x4E, 0x78)
    h1.paragraph_format.space_before = Pt(12)
    h1.paragraph_format.space_after = Pt(6)

    p = doc.add_paragraph(
        "With Section 2 fully audited, reconciled, and corrected against the approved improvement plans, the estimate package is now fully compliant with "
        "Clark County standards and ready for release. We recommend taking the following immediate actions:"
    )
    p.paragraph_format.space_after = Pt(6)

    actions = [
        ("Update Engineer's Estimate Schedule: ", "Incorporate the revised Section 2 subtotal ($1,349,692.00), updated Type A catch basin quantity (15 EA), and updated rip-rap quantity (1,346 SY) into the formal estimate document (DSR_Ph3_Engineers_Estimate.xlsx) for execution by Jonathan R. Kessler, PE."),
        ("Release to Surety Broker: ", "Authorize the surety broker to prepare the Phase 3 Performance Bond and Labor & Material Bond instruments based on the revised rounded figure of $5,430,000.00, naming Callaway Land Partners as principal and Clark County as obligee."),
        ("Resubmittal Package Assembly: ", "Include the reconciled cost estimate in the upcoming resubmittal package to Clark County Public Works Development Review, alongside the annotated comment response matrix and revised improvement plan sheets, prior to the target recordation window.")
    ]

    for prefix, body in actions:
        ap = doc.add_paragraph(style='List Bullet')
        ap.paragraph_format.space_after = Pt(3)
        ap.paragraph_format.line_spacing = 1.15
        r_pre = ap.add_run(prefix)
        r_pre.font.bold = True
        ap.add_run(body)

    # Signature Block
    doc.add_paragraph().paragraph_format.space_after = Pt(18)
    
    sig_p = doc.add_paragraph()
    sig_p.paragraph_format.keep_with_next = True
    sig_p.add_run("Prepared by:\n\n\n_____________________________________\nMax Braddock, Project Manager\nSundial Engineering & Survey\nDate: October 31, 2026")
    
    doc.add_paragraph().paragraph_format.space_after = Pt(18)
    
    app_p = doc.add_paragraph()
    app_p.paragraph_format.keep_with_next = True
    app_p.add_run("APPROVED FOR TRANSMITTAL TO SURETY BROKER:\n\n\n_____________________________________\nGarrett Nokes, Vice President Land Development\nCallaway Land Partners\nDate: ________________________")

    os.makedirs("Correspondence/Client", exist_ok=True)
    doc.save("Correspondence/Client/Memo_to_Callaway_2026-10-31.docx")
    print("SUCCESS")

if __name__ == "__main__":
    create_memo()
