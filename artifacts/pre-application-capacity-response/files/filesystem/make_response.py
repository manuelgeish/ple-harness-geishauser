import docx
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn

def set_cell_background(cell, fill_hex):
    tcPr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement('w:shd')
    shd.set(qn('w:val'), 'clear')
    shd.set(qn('w:color'), 'auto')
    shd.set(qn('w:fill'), fill_hex)
    tcPr.append(shd)

doc = docx.Document()

# Page Margins
sections = doc.sections
for section in sections:
    section.top_margin = Inches(1.0)
    section.bottom_margin = Inches(1.0)
    section.left_margin = Inches(1.0)
    section.right_margin = Inches(1.0)

# Styles / Colors
# Primary: Deep Navy (#003366), Secondary: Slate Grey (#555555)
normal_style = doc.styles['Normal']
normal_style.font.name = 'Calibri'
normal_style.font.size = Pt(11)
normal_style.font.color.rgb = RGBColor(0x33, 0x33, 0x33)
normal_style.paragraph_format.line_spacing = 1.15
normal_style.paragraph_format.space_after = Pt(6)

# Header / Letterhead
p_head = doc.add_paragraph()
p_head.alignment = WD_ALIGN_PARAGRAPH.RIGHT
run_head = p_head.add_run("ALLENIOM UTILITIES — DER PROGRAM OFFICE\n4200 Veldmere Boulevard, Halston, Alleron 01HA\nContact: der.program@alleniom.com | (612) 555-0100")
run_head.font.size = Pt(9.5)
run_head.font.color.rgb = RGBColor(0x55, 0x55, 0x55)

doc.add_paragraph() # Spacing

# Date & Recipient Block
p_date = doc.add_paragraph()
run_date = p_date.add_run("Date: August 8, 2025\n")
run_date.bold = True
p_date.add_run("To:\nPeter Ashford, Director of Project Development\nNorthline Renewables LLC\n1840 Ferngate Parkway, Suite 210\nHalston, Alleron 02HA\n\nFrom:\nAlleniom Utilities — DER Program Office\nCase Management & Interconnection Queue Operations\n\nSubject:\nFORMAL WRITTEN RESPONSE TO PRE-APPLICATION REQUEST — FEEDER ALN-108 (ELDERPINE SUBSTATION, 3 MW PURE-GENERATION PROJECT)")

doc.add_paragraph()

# Section 1: Introduction and Purpose
h1 = doc.add_heading(level=1)
run_h1 = h1.add_run("1. Introduction and Administrative Context")
run_h1.font.color.rgb = RGBColor(0x00, 0x33, 0x66)

p1 = doc.add_paragraph(
    "Alleniom Utilities DER Program Office issues this formal written response to Northline Renewables LLC's pre-application request "
    "dated July 2, 2025, concerning proposed interconnection capacity on Feeder ALN-108 (Elderpine substation service area, 13.2 kV distribution segment). "
    "This review and response are conducted pursuant to Alleniom's Interconnection Standard DIS-01 (Rev 4), Supplemental Review Procedure SRP-3 (Rev 3), "
    "and the DER Program Office's ongoing commercial queue backlog review directive issued on June 27, 2025, in response to the Alleron Municipal League escalation. "
    "This determination is issued formally prior to the August 15, 2025 Municipal League response deadline."
)

# Section 2: Summary of Pre-Application Request and Stated Basis
h2 = doc.add_heading(level=1)
run_h2 = h2.add_run("2. Summary of Pre-Application Request and Stated Basis")
run_h2.font.color.rgb = RGBColor(0x00, 0x33, 0x66)

p2 = doc.add_paragraph(
    "In its pre-application submittal of July 2, 2025, Northline Renewables LLC requested written confirmation of available capacity "
    "for a proposed 3 MW pure-generation photovoltaic project (working name: Elderpine Solar I, approximately 3.9 MW-DC / 3 MW-AC nameplate, "
    "central inverters, 100% export, ground-mount single-axis tracking). The applicant's sizing decision relied exclusively upon the Alleniom Utilities "
    "Feeder Hosting Capacity Map published on May 15, 2024 (HCM-2024-Q2), which lists Feeder ALN-108 as having 3.0 MW of published available capacity "
    "under the pure-generation DER category, supported by a last completed planning study date of April 2024."
)

# Section 3: Comprehensive Findings and Technical Review Against DER Records as of July 14, 2025
h3 = doc.add_heading(level=1)
run_h3 = h3.add_run("3. Comprehensive Findings and Technical Review (As of July 14, 2025)")
run_h3.font.color.rgb = RGBColor(0x00, 0x33, 0x66)

p3 = doc.add_paragraph(
    "In accordance with standard DER Program Office protocol and the mandate for exhaustive record review, the Program Office and Distribution Planning "
    "have evaluated the pre-application request against all governing records, queue reports, planning studies, and standards as they stand at July 14, 2025. "
    "The findings ledger governing this determination is detailed below:"
)

# Findings Table
table = doc.add_table(rows=1, cols=4)
table.alignment = WD_TABLE_ALIGNMENT.CENTER
hdr_cells = table.rows[0].cells
hdr_titles = ['Component / Subject', 'Basis (Record File & Governing Standard)', 'Action Required Before Date', 'Responsible Party']
for i, title in enumerate(hdr_titles):
    hdr_cells[i].text = title
    set_cell_background(hdr_cells[i], '003366')
    p = hdr_cells[i].paragraphs[0]
    for run in p.runs:
        run.font.bold = True
        run.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)
        run.font.size = Pt(10)

findings_data = [
    (
        "Feeder ALN-108 Published Capacity vs. Interim Netting",
        "Record: Feeder Hosting Capacity Map HCM-2024-Q2 (.context/Planning/Hosting_Capacity_Map_Export_2024-05-15.txt) showing 3.0 MW published available capacity as of 05/15/2024. Basis modified by Distribution Planning Interim Study PLN-ALN-108-2024-10 (.context/Planning/2024-10-15_ALN-108_Planning_Study.docx), which identified a post-publication queue entry of 1.2 MW (Project PXA-2024-0231, Grantwyck Solar LLC, System Impact Study stage, queued 09/18/2024) under DIS-01 Rev 4. Net available capacity is 1.8 MW (3.0 MW - 1.2 MW).",
        "Decline unstudied 3.0 MW request; confirm working interim available capacity of 1.8 MW; require formal application or project downsizing before formal queue entry. Action required by August 15, 2025.",
        "Alleniom DER Program Office & Distribution Planning (June Halloway)"
    ),
    (
        "Active Interconnection Queue Status on Feeder ALN-108",
        "Record: Active Queue Report as of 07/14/2025 (.context/Queue/2025-07-14_Active_Queue_Report.txt). Feeder ALN-108 carries multiple pending/executed entries: (1) PXA-2023-0894 (Ravenford Data Services, 1.1 MW, ISA executed); (2) PXA-2024-0091 (Fenwyn Industries Corp, 690 kW, construction); (3) PXA-2024-0231 (Grantwyck Solar LLC, 1.2 MW, System Impact Study); (4) PXA-2025-0044 (Cindermere Renewables LLC, 1.0 MW, technical screening). Governing Standard: DIS-01 Rev 4 Queue Management & Tariff Excerpt S12.",
        "Incorporate cumulative queue loading into all pre-application disclosures and schedule full feeder re-study prior to next quarterly HCM refresh. Action required prior to formal application processing.",
        "Distribution Planning (June Halloway) & DER Program Office"
    ),
    (
        "Pre-Application Request Case Tracking & Closure",
        "Record: Program Office Case Tracking System & OpenProject DER Backlog Review Project (Project ID: 3, Work Package #48). Governing Mandate: Correspondence/2025-06-27_Backlog_Review_Directive.docx and Correspondence/2025-07-01_RegAffairs_Tasking_Memo.docx.",
        "Record call on request's case in case tracking, log follow-up for pre-application dialogue, and close case formally. Action completed on August 8, 2025, in advance of the August 15, 2025 League response.",
        "DER Program Office Case Manager"
    ),
    (
        "Pre-Application Dialogue & Scoping Requirements",
        "Record: Northline Renewables Pre-Application Request dated 07/02/2025 (.context/Planning/2025-07-02_PreApp_Request_ALN-108.txt) requesting scoping meeting and guidance. Governing Standard: DIS-01 Rev 4 Section 3 (Pre-Application Report) and SRP-3 Rev 3 (Supplemental Review Procedure).",
        "Schedule pre-application dialogue meeting between Northline Renewables (Peter Ashford), Distribution Planning, and DER Program Office to review 1.8 MW limitation, inverter controls, and potential system impact study requirements. Action required prior to formal filing.",
        "Alleniom DER Program Office & Northline Renewables (Peter Ashford)"
    )
]

for row_data in findings_data:
    row_cells = table.add_row().cells
    for i, text in enumerate(row_data):
        row_cells[i].text = text
        p = row_cells[i].paragraphs[0]
        p.runs[0].font.size = Pt(9.5)

doc.add_paragraph()

# Section 4: Determinations and Official Call
h4 = doc.add_heading(level=1)
run_h4 = h4.add_run("4. Determinations and Official Program Office Call")
run_h4.font.color.rgb = RGBColor(0x00, 0x33, 0x66)

p4 = doc.add_paragraph(
    "Based upon the exhaustive review of records as of July 14, 2025, the Alleniom Utilities DER Program Office issues the following formal determinations "
    "and official call regarding Northline Renewables LLC's pre-application request for Feeder ALN-108:\n\n"
    "1. Published Capacity vs. Interim Netting Determination: While the published Hosting Capacity Map (HCM-2024-Q2, dated 05/15/2024) indicates "
    "3.0 MW of available capacity on Feeder ALN-108, official Distribution Planning records (Interim Study PLN-ALN-108-2024-10, dated October 15, 2024) "
    "and the active queue position as of July 14, 2025, establish that a subsequent queue addition (Project PXA-2024-0231, Grantwyck Solar LLC, 1.2 MW, "
    "queued September 18, 2024) has been logged against the feeder. Consequently, the valid interim netted available capacity on Feeder ALN-108 is 1.8 MW.\n\n"
    "2. Official Call on 3 MW Request: The request for confirmation of 3.0 MW available capacity is formally DECLINED as submitted. The Program Office cannot "
    "reserve unstudied capacity exceeding the interim netted figure of 1.8 MW. However, the Program Office CONFIRMS that 1.8 MW of available capacity is "
    "currently available on Feeder ALN-108 for a pure-generation project.\n\n"
    "3. Pathways for Applicant: Northline Renewables LLC may elect either to: (a) downsize the proposed Elderpine Solar I project nameplate AC capacity "
    "to 1.8 MW to fit within the current interim available capacity without triggering an immediate system impact study requirement on thermal/voltage headroom grounds; "
    "or (b) proceed with the proposed 3.0 MW nameplate capacity, recognizing that the project will require a full System Impact Study under DIS-01 Rev 4 to evaluate "
    "thermal loading, protection coordination, and potential distribution upgrade costs."
)

# Section 5: Case Tracking, Follow-Up Log, and Case Closure
h5 = doc.add_heading(level=1)
run_h5 = h5.add_run("5. Case Tracking, Follow-Up Log, and Case Closure")
run_h5.font.color.rgb = RGBColor(0x00, 0x33, 0x66)

p5 = doc.add_paragraph(
    "In compliance with Program Office directives and internal case management standards:\n\n"
    "• Case Call Logged: The formal determination, findings, and official call have been recorded against the pre-application request case in the "
    "DER Program Office case tracking system and OpenProject DER Backlog Review project (Work Package #48).\n\n"
    "• Follow-Up Logged: The following follow-up actions are logged: (1) Transmit this formal written response to Northline Renewables (Peter Ashford) "
    "prior to August 15, 2025; (2) Coordinate a pre-application dialogue meeting between Northline Renewables, Distribution Planning (June Halloway), "
    "and the Program Office to discuss project sizing (1.8 MW vs 3.0 MW study path);\n\n"
    "• Case Closure: The pre-application case file for Northline Renewables Feeder ALN-108 is hereby CLOSED in the Program Office tracking system, "
    "satisfying all interim pre-application response requirements prior to the August 15, 2025 Municipal League response deadline."
)

# Signature Block
p_sig = doc.add_paragraph()
p_sig.add_run("\n\nSincerely,\n\n\n________________________________________\n"
              "DER Program Office Case Management\n"
              "Alleniom Utilities\n"
              "der.program@alleniom.com | (612) 555-0100\n"
              "Filed in Program Office Correspondence Folder & OpenProject Case Tracker")

doc.save("/filesystem/ALN-108_PreApplication_Response.docx")
print("Successfully generated /filesystem/ALN-108_PreApplication_Response.docx")
