
import docx
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_ALIGN_VERTICAL
from docx.oxml import OxmlElement
from docx.oxml.ns import qn

def set_cell_background(cell, fill_hex):
    tcPr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement('w:shd')
    shd.set(qn('w:val'), 'clear')
    shd.set(qn('w:color'), 'auto')
    shd.set(qn('w:fill'), fill_hex)
    tcPr.append(shd)

def set_cell_margins(cell, top=100, bottom=100, left=150, right=150):
    tcPr = cell._tc.get_or_add_tcPr()
    tcMar = OxmlElement('w:tcMar')
    for m, val in [('top', top), ('bottom', bottom), ('left', left), ('right', right)]:
        node = OxmlElement(f'w:{m}')
        node.set(qn('w:w'), str(val))
        node.set(qn('w:type'), 'dxa')
        tcMar.append(node)
    tcPr.append(tcMar)

doc = docx.Document()

# Set standard page margins (1 inch)
sections = doc.sections
for section in sections:
    section.top_margin = Inches(1.0)
    section.bottom_margin = Inches(1.0)
    section.left_margin = Inches(1.0)
    section.right_margin = Inches(1.0)

# Colors
NAVY = RGBColor(0, 51, 102)     # #003366
CHARCOAL = RGBColor(51, 51, 51) # #333333
GREY = RGBColor(100, 100, 100)  # #646464

# Configure Normal style
style_normal = doc.styles['Normal']
style_normal.font.name = 'Arial'
style_normal.font.size = Pt(11)
style_normal.font.color.rgb = CHARCOAL

# Header / Letterhead
p_header = doc.add_paragraph()
p_header.alignment = WD_ALIGN_PARAGRAPH.CENTER
run_org = p_header.add_run("ALLENIOM UTILITIES — DER PROGRAM OFFICE\n")
run_org.bold = True
run_org.font.size = Pt(12)
run_org.font.color.rgb = NAVY

run_meta = p_header.add_run("4200 Veldmere Boulevard, Halston, Alleron 01HA  ·  (612) 555-0100  ·  alleniom.com")
run_meta.font.size = Pt(9)
run_meta.font.color.rgb = GREY

doc.add_paragraph() # Spacing

# Title
p_title = doc.add_paragraph()
p_title.alignment = WD_ALIGN_PARAGRAPH.CENTER
run_title = p_title.add_run("SUPPLEMENTAL REVIEW SCREEN DETERMINATION (MEMO OF RECORD)")
run_title.bold = True
run_title.font.size = Pt(14)
run_title.font.color.rgb = NAVY

p_sub = doc.add_paragraph()
p_sub.alignment = WD_ALIGN_PARAGRAPH.CENTER
run_sub = p_sub.add_run("Superseding Determination — Bramwick Commons Solar (1.8 MW, Feeder ALN-214)")
run_sub.font.size = Pt(11)
run_sub.italic = True
run_sub.font.color.rgb = GREY

doc.add_paragraph()

# Metadata Box (Table)
table_meta = doc.add_table(rows=6, cols=2)
table_meta.alignment = WD_TABLE_ALIGNMENT.CENTER
table_meta.autofit = False

meta_data = [
    ("To:", "Meera Vellanki, Manager, Interconnection Studies"),
    ("From:", "Priya Ranganathan, Interconnection Studies (Reviewed by Meera Vellanki, Manager)"),
    ("Date:", "July 14, 2025"),
    ("Subject:", "Supplemental Review Screen Determination (Memo of Record) — Bramwick Commons Solar"),
    ("Application ID:", "PXA-2024-0351 (Bramwick Commons Solar LLC) / Feeder ALN-214"),
    ("Document Number:", "IS-BRAM-2025-07-14 (Supersedes IS-BRAM-2025-06-25, Rev v1)")
]

for i, (k, v) in enumerate(meta_data):
    row = table_meta.rows[i]
    cell_k, cell_v = row.cells[0], row.cells[1]
    cell_k.width = Inches(1.8)
    cell_v.width = Inches(4.7)
    
    p_k = cell_k.paragraphs[0]
    r_k = p_k.add_run(k)
    r_k.bold = True
    r_k.font.size = Pt(10)
    r_k.font.color.rgb = NAVY
    
    p_v = cell_v.paragraphs[0]
    r_v = p_v.add_run(v)
    r_v.font.size = Pt(10)
    r_v.font.color.rgb = CHARCOAL
    
    set_cell_background(cell_k, "F0F4F8")
    set_cell_background(cell_v, "FAFAFA")
    set_cell_margins(cell_k, 80, 80, 100, 100)
    set_cell_margins(cell_v, 80, 80, 100, 100)

doc.add_paragraph()

def add_heading_1(text):
    p = doc.add_paragraph()
    r = p.add_run(text)
    r.bold = True
    r.font.size = Pt(13)
    r.font.color.rgb = NAVY
    p.paragraph_format.space_before = Pt(12)
    p.paragraph_format.space_after = Pt(4)
    return p

def add_body_p(text):
    p = doc.add_paragraph()
    r = p.add_run(text)
    r.font.size = Pt(11)
    r.font.color.rgb = CHARCOAL
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(6)
    p.paragraph_format.line_spacing = 1.15
    return p

# Section 1
add_heading_1("1. Purpose and Background")
add_body_p("This supplemental review memorandum serves as the official memo of record for the interconnection application of Bramwick Commons Solar LLC (Project: Bramwick Commons Solar, 1.8 MW AC nameplate photovoltaic facility, proposed on Feeder ALN-214 connected to Larkspur Ridge substation). Pursuant to the Backlog Review Directive issued by Vice President Dana Whitcomb (DIR-2025-0627) and Regulatory Affairs Tasking Memorandum (07/01/2025) under APUC Docket APUC-2025-ER-014, Interconnection Studies has conducted a rigorous quality control review of all pending screening determinations as they stand at July 14, 2025.")
add_body_p("An earlier screening determination memo (Bramwick_Commons_Screening_Memo_v1.docx, Doc ID: IS-BRAM-2025-06-25, dated June 25, 2025) was previously executed by staff analyst Priya Ranganathan and countersigned by Meera Vellanki, Manager of Interconnection Studies. That memo concluded that the project failed Screen D (100%-of-minimum-load screen for solar) and recommended issuing a Study Agreement. However, a re-examination of the underlying AMI interval load data on Feeder ALN-214 against the mandatory requirements of the Supplemental Review Procedure (SRP-3 Rev 3 §4, effective February 10, 2025) reveals a procedural and technical discrepancy requiring immediate correction. This memo formally supersedes version v1 in its entirety.")

# Section 2
add_heading_1("2. Governing Procedure and Standards")
add_body_p("Supplemental review of in-scope commercial DER applications (≥500 kW) is governed strictly by Alleniom Utilities' Supplemental Review Procedure (SRP-3 Rev 3, effective February 10, 2025), read in conjunction with the Alleniom DER Interconnection Standard (DIS-01 Rev 4) and the APUC-filed interconnection tariff (§12).")
add_body_p("Specifically, SRP-3 Rev 3 §4 establishes mandatory technical parameters for Screen D (100%-of-minimum-load screen for solar):")
add_body_p("• Daytime Window Requirement: For solar DER, the minimum load used in this screen shall be the minimum load observed within the daytime window 10:00–16:00 local clock time on the subject feeder, determined from feeder AMI interval data. The absolute overnight minimum shall NOT be used.")
add_body_p("• Capacity Comparison: Requested DER capacity (1.8 MW) must be less than or equal to this daytime-window minimum load for the site to pass the screen.")
add_body_p("• Data Window and Cadence: The daytime-window minimum must be computed from feeder AMI interval data covering the most recent complete twelve (12) calendar months (July 1, 2024 – June 30, 2025), aggregated to fifteen-minute (15-min) intervals aligned to the feeder AMI collection cadence, evaluated strictly over intervals whose start time falls within 10:00–16:00 local clock time.")
add_body_p("• Superseding Rule: Where a prior supplemental review memo on the same feeder has applied a different minimum-load basis (such as an overnight absolute minimum or unaligned hourly averages), the reviewing engineer is required to recompute the value under SRP-3 Rev 3 §4 and, if the two disagree, formally supersede the earlier memo in the file.")

# Section 3
add_heading_1("3. Re-Analysis and AMI Data Evaluation")
add_body_p("Pursuant to SRP-3 Rev 3 §5(a), the authoritative data source for Screen D is the feeder AMI interval data extracted from the Alleniom AMI Data Warehouse for Feeder ALN-214 (File: ./Studies/ALN-214_AMI_Interval_Load_Export.xlsx). Interconnection Studies analyzed the complete twelve-month record covering July 1, 2024 through June 30, 2025 (35,040 individual 15-minute intervals).")
add_body_p("Findings from the re-analysis are detailed below:")
add_body_p("1. Flaw in Version v1 Memo Basis: Version v1 of the screening memo (dated 06/25/2025) erroneously cited an absolute feeder minimum load of 1.1 MW (1,100 kW). Audit of the AMI dataset indicates that 1,100 kW occurred during a single overnight interval (March 23, 2025 at 03:45:00). Using an absolute overnight minimum directly violates SRP-3 Rev 3 §4, which explicitly mandates restricting the evaluation window to daytime hours (10:00–16:00) when solar generation is active.")
add_body_p("2. Corrected Daytime-Window Minimum Load: Evaluating the AMI dataset strictly over intervals whose start time falls between 10:00:00 and 16:00:00 local clock time across the 12-month period yielded a corrected daytime minimum feeder load of 2.4 MW (2,400 kW), observed on February 12, 2025 at 11:30:00.")
add_body_p("3. Interval Exclusions: No intervals during the review window were affected by known feeder outages, load transfers, or planned switching that required exclusion under SRP-3 Rev 3 §4.")

# Section 4
add_heading_1("4. Screen D Determination and Comparison")
add_body_p("Comparing the requested DER capacity against the corrected daytime minimum load establishes the formal screening determination:")

# Summary Table
table_res = doc.add_table(rows=5, cols=2)
table_res.alignment = WD_TABLE_ALIGNMENT.CENTER
table_res.autofit = False

res_headers = [
    ("Parameter / Metric", "Value / Determination Record"),
    ("Subject Feeder", "Feeder ALN-214 (Larkspur Ridge Substation, 12.47 kV)"),
    ("Data Source & Window", "Alleniom AMI Data Warehouse — 12 complete months (07/01/2024 – 06/30/2025; 35,040 intervals at 15-min cadence)"),
    ("Daytime Minimum Load (10:00–16:00)", "2.4 MW (2,400 kW), observed 2025-02-12 at 11:30:00 per SRP-3 Rev 3 §4"),
    ("Requested DER Capacity & Result", "1.8 MW requested capacity vs. 2.4 MW daytime minimum load — PASSED (1.8 MW ≤ 2.4 MW)")
]

for i, (k, v) in enumerate(res_headers):
    row = table_res.rows[i]
    cell_k, cell_v = row.cells[0], row.cells[1]
    cell_k.width = Inches(2.3)
    cell_v.width = Inches(4.2)
    
    p_k = cell_k.paragraphs[0]
    r_k = p_k.add_run(k)
    r_k.font.size = Pt(9.5)
    if i == 0:
        r_k.bold = True
        r_k.font.color.rgb = RGBColor(255, 255, 255)
        set_cell_background(cell_k, "003366")
        set_cell_background(cell_v, "003366")
        p_v = cell_v.paragraphs[0]
        r_v = p_v.add_run(v)
        r_v.bold = True
        r_v.font.size = Pt(9.5)
        r_v.font.color.rgb = RGBColor(255, 255, 255)
    else:
        r_k.bold = True
        r_k.font.color.rgb = NAVY
        set_cell_background(cell_k, "F0F4F8")
        set_cell_background(cell_v, "FAFAFA")
        p_v = cell_v.paragraphs[0]
        r_v = p_v.add_run(v)
        r_v.font.size = Pt(9.5)
        r_v.font.color.rgb = CHARCOAL

    set_cell_margins(cell_k, 80, 80, 100, 100)
    set_cell_margins(cell_v, 80, 80, 100, 100)

doc.add_paragraph()

# Section 5
add_heading_1("5. Recommended Disposition and File Action")
add_body_p("Based on the correct application of SRP-3 Rev 3 §4, Bramwick Commons Solar successfully passes Screen D. Accordingly, the following actions are ordered, effective immediately:")
add_body_p("1. Supersession of Version v1 Memo: Memorandum IS-BRAM-2025-06-25 (dated 06/25/2025) is hereby superseded, flagged in the Interconnection Studies file as superseded by this document (IS-BRAM-2025-07-14), and a cross-reference has been added to its cover record.")
add_body_p("2. Withdrawal of Study Agreement Requirement: The requirement for a System Impact Study Agreement issued under version v1 is rescinded. The application is confirmed to have passed supplemental review for Screen D.")
add_body_p("3. Queue Advancement: The PXA record for Bramwick Commons Solar (PXA-2024-0351) is unheld and advanced from supplemental review to the next standard processing stage (Interconnection Service Agreement / Facilities Study drafting or final technical review per DIS-01 Rev 4).")
add_body_p("4. Applicant Notification: Interconnection Studies shall return the file to the DER Program Office with the passed-screen flag on Feeder ALN-214 and notify Bramwick Commons Solar LLC of the positive supplemental review determination.")

doc.add_paragraph()
doc.add_paragraph()

# Signatures
p_sig = doc.add_paragraph()
p_sig.paragraph_format.keep_with_next = True
p_sig.add_run("Prepared by:\n\n\n________________________________________\nPriya Ranganathan\nStaff Analyst, Interconnection Studies\nAlleniom Utilities\npriya.ranganathan@alleniom.com\nDate: July 14, 2025").font.size = Pt(10)

doc.add_paragraph()

p_rev = doc.add_paragraph()
p_rev.paragraph_format.keep_with_next = True
p_rev.add_run("Reviewed and Countersigned by:\n\n\n________________________________________\nMeera Vellanki\nManager, Interconnection Studies\nAlleniom Utilities\nmeera.vellanki@alleniom.com\nDate: July 14, 2025").font.size = Pt(10)

doc.save("Bramwick_Commons_Screen_Memo.docx")
print("Successfully generated Bramwick_Commons_Screen_Memo.docx")
