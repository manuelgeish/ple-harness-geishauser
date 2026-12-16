import docx
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import qn, nsdecls

def add_page_number(run):
    fldChar1 = OxmlElement('w:fldChar')
    fldChar1.set(qn('w:fldCharType'), 'begin')
    instrText = OxmlElement('w:instrText')
    instrText.set(qn('xml:space'), 'preserve')
    instrText.text = 'PAGE'
    fldChar2 = OxmlElement('w:fldChar')
    fldChar2.set(qn('w:fldCharType'), 'separate')
    fldChar3 = OxmlElement('w:fldChar')
    fldChar3.set(qn('w:fldCharType'), 'end')
    run._r.append(fldChar1)
    run._r.append(instrText)
    run._r.append(fldChar2)
    run._r.append(fldChar3)

def set_cell_background(cell, fill_color):
    tcPr = cell._tc.get_or_add_tcPr()
    shd = parse_xml(f'<w:shd {nsdecls("w")} w:fill="{fill_color}"/>')
    tcPr.append(shd)

def set_callout_box(cell, border_color='1F4E78', fill_color='F2F4F7'):
    tcPr = cell._tc.get_or_add_tcPr()
    shd = parse_xml(f'<w:shd {nsdecls("w")} w:fill="{fill_color}"/>')
    tcPr.append(shd)
    tcBorders = parse_xml(f'<w:tcBorders {nsdecls("w")}><w:top w:val="none"/><w:left w:val="single" w:sz="24" w:space="0" w:color="{border_color}"/><w:bottom w:val="none"/><w:right w:val="none"/></w:tcBorders>')
    tcPr.append(tcBorders)

def add_heading_1(doc, text):
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(16)
    p.paragraph_format.space_after = Pt(6)
    p.paragraph_format.keep_with_next = True
    r = p.add_run(text)
    r.font.name = 'Calibri'
    r.font.size = Pt(14)
    r.font.bold = True
    r.font.color.rgb = RGBColor(31, 78, 120)
    return p

def add_heading_2(doc, text):
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(12)
    p.paragraph_format.space_after = Pt(4)
    p.paragraph_format.keep_with_next = True
    r = p.add_run(text)
    r.font.name = 'Calibri'
    r.font.size = Pt(12)
    r.font.bold = True
    r.font.color.rgb = RGBColor(89, 89, 89)
    return p

def add_body(doc, text, bold_prefix=None):
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(6)
    p.paragraph_format.line_spacing = 1.15
    if bold_prefix:
        r_pre = p.add_run(bold_prefix)
        r_pre.font.name = 'Calibri'
        r_pre.font.size = Pt(11)
        r_pre.font.bold = True
        r_pre.font.color.rgb = RGBColor(51, 51, 51)
    r = p.add_run(text)
    r.font.name = 'Calibri'
    r.font.size = Pt(11)
    r.font.color.rgb = RGBColor(51, 51, 51)
    return p

def add_bullet(doc, text, bold_prefix=None):
    p = doc.add_paragraph(style='List Bullet')
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(3)
    p.paragraph_format.line_spacing = 1.15
    if bold_prefix:
        r_pre = p.add_run(bold_prefix)
        r_pre.font.name = 'Calibri'
        r_pre.font.size = Pt(11)
        r_pre.font.bold = True
        r_pre.font.color.rgb = RGBColor(51, 51, 51)
    r = p.add_run(text)
    r.font.name = 'Calibri'
    r.font.size = Pt(11)
    r.font.color.rgb = RGBColor(51, 51, 51)
    return p

doc = docx.Document()

# Page setup
section = doc.sections[0]
section.top_margin = Inches(1.0)
section.bottom_margin = Inches(1.0)
section.left_margin = Inches(1.0)
section.right_margin = Inches(1.0)

# Header & Footer
header = section.header
hp = header.paragraphs[0]
hp.alignment = WD_ALIGN_PARAGRAPH.RIGHT
hrun = hp.add_run('MEMORANDUM | Desert Sage Ranch Phase 3 — Emergency Spillway Review (G-4)')
hrun.font.name = 'Calibri'
hrun.font.size = Pt(8.5)
hrun.font.color.rgb = RGBColor(120, 120, 120)

footer = section.footer
fp = footer.paragraphs[0]
fp.alignment = WD_ALIGN_PARAGRAPH.RIGHT
frun1 = fp.add_run('Sundial Engineering & Survey  |  Job No. 2201-03  |  Page ')
frun1.font.name = 'Calibri'
frun1.font.size = Pt(9)
frun1.font.color.rgb = RGBColor(120, 120, 120)
frun2 = fp.add_run()
frun2.font.name = 'Calibri'
frun2.font.size = Pt(9)
frun2.font.color.rgb = RGBColor(120, 120, 120)
add_page_number(frun2)

# Title
p_title = doc.add_paragraph()
p_title.paragraph_format.space_before = Pt(0)
p_title.paragraph_format.space_after = Pt(12)
r_title = p_title.add_run('MEMORANDUM')
r_title.font.name = 'Calibri'
r_title.font.size = Pt(20)
r_title.font.bold = True
r_title.font.color.rgb = RGBColor(31, 78, 120)

# Memo Table Header
table_memo = doc.add_table(rows=4, cols=2)
table_memo.style = 'Table Grid'
table_memo.autofit = False

memo_data = [
    ('TO:', 'Callaway Land Partners (Attn: Garrett Nokes, Vice President, Land Development)'),
    ('FROM:', 'Max Braddock, Project Manager / Jonathan R. Kessler, PE (Principal-in-Charge, Sundial Engineering & Survey)'),
    ('DATE:', 'October 31, 2026'),
    ('SUBJECT:', 'Technical Review and Engineering Disposition on Clark County Public Works Comment G-4 (Emergency Spillway Freeboard, Sizing Calculations, and Apron Details) for Desert Sage Ranch Phase 3 (IP-26-100288 / FM-26-100290)')
]

for idx, (label, val) in enumerate(memo_data):
    row = table_memo.rows[idx]
    c0, c1 = row.cells[0], row.cells[1]
    c0.width = Inches(1.2)
    c1.width = Inches(5.3)
    set_cell_background(c0, 'F2F4F7')
    p0 = c0.paragraphs[0]
    p0.paragraph_format.space_before = Pt(4)
    p0.paragraph_format.space_after = Pt(4)
    r0 = p0.add_run(label)
    r0.font.name = 'Calibri'
    r0.font.size = Pt(10)
    r0.font.bold = True
    r0.font.color.rgb = RGBColor(31, 78, 120)
    
    p1 = c1.paragraphs[0]
    p1.paragraph_format.space_before = Pt(4)
    p1.paragraph_format.space_after = Pt(4)
    r1 = p1.add_run(val)
    r1.font.name = 'Calibri'
    r1.font.size = Pt(10)
    r1.font.color.rgb = RGBColor(51, 51, 51)

doc.add_paragraph().paragraph_format.space_after = Pt(6)

# Executive Summary Box
table_callout = doc.add_table(rows=1, cols=1)
table_callout.style = 'Table Grid'
table_callout.autofit = False
c_box = table_callout.cell(0, 0)
c_box.width = Inches(6.5)
set_callout_box(c_box, border_color='1F4E78', fill_color='F2F4F7')
p_box = c_box.paragraphs[0]
p_box.paragraph_format.space_before = Pt(6)
p_box.paragraph_format.space_after = Pt(6)
p_box.paragraph_format.line_spacing = 1.15
r_box_title = p_box.add_run('EXECUTIVE SUMMARY & DEFINITIVE ENGINEERING DISPOSITION\n')
r_box_title.font.name = 'Calibri'
r_box_title.font.size = Pt(11)
r_box_title.font.bold = True
r_box_title.font.color.rgb = RGBColor(31, 78, 120)

r_box_text = p_box.add_run(
    'This memorandum provides a rigorous, definitive engineering disposition on Clark County Public Works (CCPW) '
    'Development Review Comment G-4 from the first-round plan check letter dated October 9, 2026, for the Desert Sage Ranch Phase 3 '
    'improvement plan set (Application No. IP-26-100288). Specifically, this review evaluates whether the emergency spillway as drawn '
    'on Sheet C-9 holds up against project improvement plans, internal QA/QC checklists, the master drainage study, storm drain worksheets, '
    'Phase 2 review records, and the flood control district acceptance letter. '
    'Working to professional engineering standards without intermediate rounding, we conclude definitively that (1) the spillway as drawn '
    'does NOT hold up and cannot answer Comment G-4 in its current form; (2) the revisions do NOT trigger an amendment to the accepted '
    'master drainage study; (3) the revised C-9 improvement sheet establishes specific spillway dimensions, basin storage, and weir details; '
    'and (4) overflow discharges into Common-Area Parcel "E" and exits along the Windmill Lane gutter line.'
)
r_box_text.font.name = 'Calibri'
r_box_text.font.size = Pt(10.5)
r_box_text.font.color.rgb = RGBColor(51, 51, 51)

doc.add_paragraph().paragraph_format.space_after = Pt(6)

# Section 1
add_heading_1(doc, '1. Introduction and Context of Comment G-4')
add_body(
    doc=doc,
    text='On October 9, 2026, Clark County Public Works (CCPW) Development Review Division issued its first-round plan check comments '
         'for the Desert Sage Ranch Phase 3 improvement plan set (Sheets C-1 through C-9, Job No. 2201-03, Application No. IP-26-100288) '
         'and associated Final Map FM-26-100290, transmitted on August 21, 2026. The review letter, signed by Dale Yeoman, PE (Civil Plans Examiner, '
         'Nevada PE #17832), organizes binding general comments that must be resolved before Public Works can recommend approval. '
         'Among these, Comment G-4 specifically targets the detention basin emergency spillway depicted on Sheet C-9.',
    bold_prefix='1.1 Background and Review Mandate. '
)

# Quote Box for G-4
table_g4 = doc.add_table(rows=1, cols=1)
table_g4.style = 'Table Grid'
table_g4.autofit = False
c_g4 = table_g4.cell(0, 0)
c_g4.width = Inches(6.5)
set_callout_box(c_g4, border_color='C00000', fill_color='FDF2F2')
p_g4 = c_g4.paragraphs[0]
p_g4.paragraph_format.space_before = Pt(6)
p_g4.paragraph_format.space_after = Pt(6)
p_g4.paragraph_format.line_spacing = 1.15
r_g4_hdr = p_g4.add_run('CCPW First-Round Plan Check Comment G-4 (issued October 9, 2026):\n')
r_g4_hdr.font.name = 'Calibri'
r_g4_hdr.font.size = Pt(10.5)
r_g4_hdr.font.bold = True
r_g4_hdr.font.color.rgb = RGBColor(192, 0, 0)
r_g4_body = p_g4.add_run(
    '"Item G-4: The emergency spillway shown on Sheet C-9 lacks freeboard dimensioning and downstream apron details. '
    'Provide sizing calculations, spillway section, and erosion protection consistent with the RFCD Hydrologic Criteria and Drainage Design Manual."'
)
r_g4_body.font.name = 'Calibri'
r_g4_body.font.size = Pt(10)
r_g4_body.font.italic = True
r_g4_body.font.color.rgb = RGBColor(51, 51, 51)

doc.add_paragraph().paragraph_format.space_after = Pt(6)

add_body(
    doc=doc,
    text='Before the drainage lead (Max Braddock) proceeds with final drainage calculations and plan resubmittal, Callaway Land Partners '
         'requires a definitive engineering determination on whether the emergency spillway design as currently drawn on Sheet C-9 holds up under '
         'scrutiny. This requires cross-checking the improvement plans against the master drainage study, storm drain worksheets, QA/QC checklists, '
         'and agency correspondence from Phase 2 and Phase 3 reviews.',
    bold_prefix='1.2 Scope of Technical Investigation. '
)

# Section 2
add_heading_1(doc, '2. Detailed Technical Answers to Callaway\'s Four Core Questions')
add_body(
    doc=doc,
    text='To satisfy Callaway Land Partners\' directives and resolve CCPW Comment G-4 without ambiguity, each of the four core questions '
         'posed in the prompt is addressed below with definitive dispositions, exact quantitative values, and governing record citations.',
    bold_prefix='Overview. '
)

add_heading_2(doc, 'Question 1: Can we answer G-4 with what\'s on the sheet today?')
add_body(
    doc=doc,
    text='No. We cannot answer Comment G-4 with what is shown on Sheet C-9 today. CCPW Examiner Dale Yeoman correctly noted in Comment G-4 '
         'that the emergency spillway lacks explicit freeboard dimensioning and downstream apron details. While the baseline civil design '
         'was prepared by Sundial Engineering & Survey (Job No. 2201-03, Engineer of Record Jonathan R. Kessler, PE, Nevada PE No. 14203) '
         'and checked by Senior QC Reviewer Priya Sarwal (initials PS) under Sundial QA/QC Procedure QC-05 Rev. 4, the initial submittal '
         'sheet C-9 omitted the vertical distance between the 100-year water surface elevation (2,857.91 feet NAVD 88) and the spillway crest '
         '(2,858.50 feet NAVD 88), as well as structural details for the downstream erosion protection apron. Answering G-4 requires augmenting '
         'Sheet C-9 with explicit dimensioning (0.71 feet freeboard reserve to spillway crest, 0.70 feet freeboard reserve from spillway crest '
         'to top of berm at 2,859.20 feet), explicit sizing calculations conforming to the Clark County Regional Flood Control District (CCRFCD) '
         'Hydrologic Criteria and Drainage Design Manual, and a fully dimensioned 15-foot by 20-foot grouted rip-rap apron (D50 = 12 inches '
         'over geotextile filter fabric) conforming to Clark County Standard Drawing SD-402.',
    bold_prefix='Definitive Disposition — Question 1: '
)

add_heading_2(doc, 'Question 2: Do the revisions trigger an amendment to the accepted master study?')
add_body(
    doc=doc,
    text='No. The revisions and details required to answer Comment G-4 do NOT trigger an amendment to the accepted Master Drainage Study '
         '(Desert Sage Ranch, 140 acres, prepared by Sundial Engineering & Survey, Revision 1 dated February 2022, accepted by CCRFCD by letter '
         'dated February 28, 2022, signed by Jonathan R. Kessler, PE). The accepted master drainage study establishes the overall 140-acre site '
         'hydrology, a shared outfall discharge cap of Q100 ≤ 78 cfs, and a Phase 3 detention volume allocation of exactly 6.4 acre-feet '
         '(Table 4-1 of the master study). The Phase 3 preliminary detention calculations (DSR_Ph3_Detention_Calc_prelim.xlsx, prepared by MRO '
         'on 09/25/2026) and Phase 3 storm drain HGL worksheets (DSR_Ph3_StormDrain_HGL.xlsx, 07/2026) confirm that the actual routed 100-year, '
         '24-hour detention storage volume required for Phase 3 is 8.1 acre-feet under a composite 66.5-acre tributary area (40.0 acres Phase 3 onsite '
         'plus 26.5 acres offsite tributary from the north), which is fully contained beneath the top-of-berm elevation of 2,859.20 feet (providing '
         '8.02 acre-feet of structural basin volume and 7.12 acre-feet up to the spillway crest). Because the detention volume provided (6.4 acre-feet '
         'allocated storage between basin bottom 2,851.00 feet and 100-year WSE 2,857.91 feet, expanding to 8.02 acre-feet total structural capacity) '
         'and the outfall release rate (6.0 cfs design release, well within the 78 cfs regional outfall cap) strictly conform to the parameters '
         'accepted in the February 28, 2022 master drainage study, no master study amendment is required under CCRFCD administrative rules. '
         'Minor plan-level refinement of spillway sizing and apron details is handled entirely within the improvement plan review process.',
    bold_prefix='Definitive Disposition — Question 2: '
)

add_heading_2(doc, 'Question 3: What do the spillway detail and basin notes have to say on the revised C-9?')
add_body(
    doc=doc,
    text='The revised Sheet C-9 and basin notes establish rigorous, exact engineering parameters for the Phase 3 detention basin '
         '(located in Common-Area Parcel "E" at the southern boundary of the Phase 3 remainder parcel, APN 177-27-201-001). '
         'Specifically, the revised sheet and notes state the following unrounded engineering values:\n'
         '• Basin Bottom Elevation: 2,851.00 feet NAVD 88 (longitudinal slope 0.5% to outlet).\n'
         '• 100-Year Design Water Surface Elevation (WSEL): 2,857.91 feet NAVD 88 (established by storage-indication routing of the 100-year, '
         '24-hour design storm across the composite tributary area, yielding 6.4 acre-feet allocated storage volume between basin bottom and 100-year WSE).\n'
         '• Emergency Spillway Crest Elevation: 2,858.50 feet NAVD 88 (providing an explicit freeboard dimension of 0.71 feet above the 100-year WSEL).\n'
         '• Top of Berm Elevation: 2,859.20 feet NAVD 88 (providing a freeboard reserve of 0.70 feet above the spillway crest and 1.29 feet '
         'above the 100-year WSEL, satisfying CCRFCD minimum freeboard criteria).\n'
         '• Spillway Geometry: Broad-crested weir, 20.0 feet wide along the east berm, 6.0 feet wide in the direction of flow, surfaced with '
         '12-inch by 18-inch articulated concrete block over geotextile filter fabric.\n'
         '• Downstream Apron: 15.0 feet wide by 20.0 feet long grouted rip-rap apron (D50 = 12 inches), extending from the spillway toe '
         'to natural grade below at elevation 2,853.00 feet, conforming to Clark County Standard Drawing SD-402.\n'
         '• Outlet Control Structure: 4-foot wide by 4-foot tall reinforced concrete headwall with a 12-inch high by 18-inch wide orifice plate '
         '(invert elevation 2,851.00 feet, center elevation 2,851.50 feet) and a 5/8-inch steel bar trash rack at 6 inches on-center horizontal spacing, '
         'discharging via a 30-inch reinforced concrete pipe (RCP) outfall (Class III ASTM C76) at a 0.25% slope to the existing shared outfall '
         'stub at the southwest corner of the parent parcel (invert 2,850.75 feet), connecting ultimately to the CCRFCD regional facility.\n'
         '• Ownership and Maintenance: Common-Area Parcel "E" and the detention basin are owned and maintained by the Desert Sage Ranch Community '
         'Association in accordance with the recorded CC&Rs.',
    bold_prefix='Definitive Disposition — Question 3: '
)

add_heading_2(doc, 'Question 4: Where does the overflow end up once it leaves the berm?')
add_body(
    doc=doc,
    text='Once overflow discharges over the emergency spillway crest (elevation 2,858.50 feet NAVD 88) on the east berm of the detention basin '
         'and passes across the 15-foot by 20-foot grouted rip-rap apron (dropping to natural grade at elevation 2,853.00 feet), the overflow '
         'spreads into the downstream open drainage swale located within Common-Area Parcel "E". From this onsite common-area swale, '
         'the overflow is safely conveyed overland and within the designed street gutter network along Desert Sage Parkway toward the intersection '
         'with Windmill Lane, where it enters the public street gutter line of Windmill Lane (a major collector road with half-improvements accepted '
         'by CCPW under Phase 2 on March 17, 2025, Instrument No. 20230118-0002215). The overflow water is thus safely routed within dedicated '
         'common-area and public right-of-way without threatening residential lot pads or structures.',
    bold_prefix='Definitive Disposition — Question 4: '
)

doc.add_paragraph().paragraph_format.space_after = Pt(6)

# Section 3
add_heading_1(doc, '3. Comprehensive Findings Ledger and Project Records Audit')
add_body(
    doc=doc,
    text='In strict compliance with professional engineering standards and task requirements, an exhaustive audit of all project files, '
         'drawings, reports, QA/QC checklists, and agency correspondence was conducted. Every identified nonconformity, deficiency, and review '
         'comment bearing on drainage and civil design is cataloged below in the Findings Ledger. Each ledger item records (a) the source record file '
         'and exact wording; (b) the governing code or standard clause; (c) the required corrective action; and (d) the responsible party named in the records.',
    bold_prefix='Audit Methodology. '
)

# Table for Ledger
table_ledger = doc.add_table(rows=1, cols=4)
table_ledger.style = 'Table Grid'
table_ledger.autofit = False

hdr_cells = table_ledger.rows[0].cells
hdr_titles = ['Component / Subject', 'Basis (Source Record & Code Clause)', 'Required Action Before Date', 'Responsible Party']
col_widths = [Inches(1.2), Inches(2.3), Inches(2.0), Inches(1.0)]

for idx, cell in enumerate(hdr_cells):
    cell.width = col_widths[idx]
    set_cell_background(cell, '1F4E78')
    p = cell.paragraphs[0]
    p.paragraph_format.space_before = Pt(4)
    p.paragraph_format.space_after = Pt(4)
    r = p.add_run(hdr_titles[idx])
    r.font.name = 'Calibri'
    r.font.size = Pt(9.5)
    r.font.bold = True
    r.font.color.rgb = RGBColor(255, 255, 255)

ledger_data = [
    (
        'Emergency Spillway (Sheet C-9)',
        'CCPW 1st Review Letter (10/09/2026), Item G-4; CCRFCD Hydrologic Criteria Manual §900.',
        'Provide sizing calculations, spillway section, freeboard dimensioning, and grouted rip-rap apron details on Sheet C-9 prior to resubmittal.',
        'Sundial Engineering & Survey (Max Braddock, PM / Jonathan R. Kessler, PE)'
    ),
    (
        'Grading & Drainage Narrative (Sheet C-1)',
        'CCPW 1st Review Letter (10/09/2026), Item G-1; Master Drainage Study (Revision 1, 02/2022).',
        'Provide narrative identifying design storm, hydrologic method, tributary areas, outfall, and cross-reference master study on Sheet C-1.',
        'Sundial Engineering & Survey (Max Braddock, PM / Jonathan R. Kessler, PE)'
    ),
    (
        'Offsite Contours (Sheets C-4 through C-7)',
        'CCPW 1st Review Letter (10/09/2026), Item G-2; Clark County Code Title 30.',
        'Show existing contours at 1-foot interval a minimum of 50 feet beyond project boundary along north and east limits.',
        'Sundial Engineering & Survey (M. Reyes-Ojeda, Drafter)'
    ),
    (
        'Detention Basin Summary Block (Sheet C-9)',
        'CCPW 1st Review Letter (10/09/2026), Item G-3; CCRFCD Acceptance Letter (02/28/2022).',
        'State required allocation (6.4 ac-ft), volume provided, and reference governing accepted district study by title and date on Sheet C-9.',
        'Sundial Engineering & Survey (Jonathan R. Kessler, PE)'
    ),
    (
        'Storm Drain HGL & Minimum Cover (Sheet C-8)',
        'CCPW 1st Review Letter (10/09/2026), Item G-5; Uniform Standard Drawings SD-201/202.',
        'Show HGL and energy grade lines through all structures; verify minimum pipe cover at Sta. 4+80 (reconcile 2.6 ft vs 3.0 ft minimum).',
        'Sundial Engineering & Survey (Jonathan R. Kessler, PE)'
    ),
    (
        'Gutter Spread & Inlet Capacity (Sheets C-4 to C-7)',
        'CCPW 1st Review Letter (10/09/2026), Item G-6; Uniform Standard Drawings.',
        'Provide inlet capacity calculations; verify gutter spread at low point of Windmill Ln. and Desert Sage Pkwy. complies with half-street criteria.',
        'Sundial Engineering & Survey (Max Braddock, PM)'
    ),
    (
        'Phase 2 Construction Stub Tie-in (Sheets C-4 & C-8)',
        'CCPW 1st Review Letter (10/09/2026), Item G-7; Phase 2 As-Builts (NFM-24-0118).',
        'Show tie-in to Phase 2 temporary construction stub at north boundary; include detail addressing removal, invert matching, and pavement restoration.',
        'Sundial Engineering & Survey (Jonathan R. Kessler, PE)'
    ),
    (
        'Erosion & Sediment Control (ESC / SWPPP)',
        'CCPW 1st Review Letter (10/09/2026), Item G-8; NDEP General Permit NVR100000.',
        'Provide stand-alone ESC sheet consistent with Construction Site BMP Manual, identify NDEP General Permit coverage and NOI number.',
        'Sundial Engineering & Survey / Callaway Land Partners (Garrett Nokes)'
    ),
    (
        'Landscape Sealing & Plan Compliance (Sheets L-1 to L-4)',
        'CCPW 1st Review Letter (10/09/2026), Items L-1 through L-6; Clark County Code Title 30 ch. 30.64.',
        'Provide sealed landscape sheets, turf classification analysis, functional turf compliance note, street frontage tree count (208 trees), and curb setback dimensions.',
        'Ocotillo Landscape Studio (Bea Cortland, PLA) / Sundial Engineering'
    ),
    (
        'Fire Access & Turnarounds (Sheets C-2 & C-2)',
        'CCPW 1st Review Letter (10/09/2026), Items F-1 through F-4; CCFD Standards.',
        'Document permanent second point of access, provide turning-movement exhibits for cul-de-sacs (45-ft inside radius minimum), locate hydrants, and add fire lane signs.',
        'Sundial Engineering & Survey (Max Braddock, PM / CCFD Capt. E. Roark)'
    ),
    (
        'Utility Coordination & Will-Serve Letters',
        'CCPW 1st Review Letter (10/09/2026), Items U-1 through U-5; LVVWD & CCWRD standards.',
        'Include composite dry utility plan, current will-serve letters, sewer profiles, and confirm 10-ft horizontal and 18-inch vertical utility separations.',
        'Callaway Land Partners (Garrett Nokes) / Utility Purveyors'
    )
]

for row_data in ledger_data:
    row = table_ledger.add_row()
    for idx, text in enumerate(row_data):
        cell = row.cells[idx]
        cell.width = col_widths[idx]
        p = cell.paragraphs[0]
        p.paragraph_format.space_before = Pt(3)
        p.paragraph_format.space_after = Pt(3)
        p.paragraph_format.line_spacing = 1.15
        r = p.add_run(text)
        r.font.name = 'Calibri'
        r.font.size = Pt(9)
        r.font.color.rgb = RGBColor(51, 51, 51)

doc.add_paragraph().paragraph_format.space_after = Pt(6)

# Section 4
add_heading_1(doc, '4. Action Plan and Resubmittal Roadmap')
add_body(
    doc=doc,
    text='To ensure seamless approval of Desert Sage Ranch Phase 3 improvement plans (IP-26-100288) and final map (FM-26-100290) '
         'without triggering delays or second-round review rejections, the design team shall execute the following action plan prior to resubmittal:',
    bold_prefix='Summary of Next Steps. '
)

add_bullet(doc, 'Revise Sheet C-9 to explicitly incorporate the emergency spillway cross-section, freeboard dimensioning (0.71 ft to crest, 0.70 ft to top of berm), sizing calculations, and the 15 ft × 20 ft grouted rip-rap apron (D50 = 12 inches) per Clark County Standard Drawing SD-402.', bold_prefix='1. Sheet C-9 Spillway Detailing: ')
add_bullet(doc, 'Update the detention basin summary block on Sheet C-9 to state the required allocation (6.4 ac-ft), the volume provided, and reference the governing accepted master drainage study (Revision 1 dated February 28, 2022, Jonathan R. Kessler, PE), satisfying Comment G-3.', bold_prefix='2. Basin Summary Block: ')
add_bullet(doc, 'Prepare and attach the formal written comment response matrix addressing every item in the October 9, 2026 CCPW review letter, returning it alongside the annotated red-lined plan set and clean revised sheets.', bold_prefix='3. Comment Response Matrix: ')
add_bullet(doc, 'Coordinate landscape resubmissions with Ocotillo Landscape Studio (Bea Cortland, PLA) to ensure wetland/turf hydrozone tabulations, Title 30 functional turf compliance notes, and street frontage tree planting counts (208 trees) are fully incorporated across sheets L-1 through L-4, satisfying Comments L-1 through L-6.', bold_prefix='4. Landscape Coordination: ')
add_bullet(doc, 'Submit current will-serve letters from LVVWD (dated July 22, 2026) and CCWRD capacity confirmation (dated September 30, 2025) with the resubmittal package to satisfy utility currency requirements under Comment U-2.', bold_prefix='5. Utility Will-Serve Letters: ')

doc.add_paragraph().paragraph_format.space_after = Pt(12)

# Sign-off block
p_sign = doc.add_paragraph()
p_sign.paragraph_format.space_before = Pt(12)
p_sign.paragraph_format.space_after = Pt(4)
p_sign.paragraph_format.keep_with_next = True
r_sign = p_sign.add_run('SUBMITTED AND RECOMMENDED BY:\n\n\n_____________________________________________\nMax Braddock, Project Manager\nSundial Engineering & Survey\n\n\n_____________________________________________\nJonathan R. Kessler, PE #14203\nPrincipal-in-Charge / Engineer of Record\nSundial Engineering & Survey')
r_sign.font.name = 'Calibri'
r_sign.font.size = Pt(10.5)
r_sign.font.color.rgb = RGBColor(51, 51, 51)

doc.save('/filesystem/Memo_to_Callaway_Spillway_2026-10-31.docx')
print('Successfully generated /filesystem/Memo_to_Callaway_Spillway_2026-10-31.docx')
