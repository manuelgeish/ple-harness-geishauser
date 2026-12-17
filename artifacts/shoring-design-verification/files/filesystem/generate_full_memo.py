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

# Header Block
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

# SECTION 1
add_heading_1(doc, "1. PURPOSE")
add_body(doc, "This memorandum addresses Package A Register Item 048, which falls due on July 20, 2026. Item 048 covers the support of excavation (SOE) design for the Block B plant-room substructure (final excavation subgrade El. 726.0 from ground surface El. 750.0, total exposed wall height H = 24.0 ft). The Contractor, Rowan Bay Constructors, has scheduled the excavation to commence on August 10, 2026, and contractually conditioned this start on the formal closure of Item 048. Originally submitted as sealed Calculation Package 31-SH-B Rev.1, the design was supplemented by Kesterline Engineering, PC (Principal Engineer Byron A. Halvard, PE, Ohio License No. E-58730) under letter reference KE-L-2026-0713, dated July 13, 2026. This memorandum sets out the geotechnical and structural verification of Submittal 31-SH-B Rev.1 on its current revision against the logged groundwater and subsurface conditions for Package A, establishes the technical findings and working behind them, determines the disposition of the register item, identifies checks carried forward versus those modified, evaluates the impact on the permanent works already built at Block B, defines pre-excavation submittal and testing deliverables, and states the effect on the August 10, 2026 excavation start.")

# SECTION 2
add_heading_1(doc, "2. DOCUMENTS REVIEWED")
add_body(doc, "The verification and technical evaluation set forth in this memorandum were performed through a comprehensive review of the following project record documents:", "Thelbridge Review & Record Set: ")

docs_reviewed = [
    "Geotechnical Investigation Report KGI-2024-0417 Rev.2 (Kelbrook Geotechnical, Inc., issued 02/14/2025).",
    "Boring Logs and Groundwater Monitoring Record B-01 through B-09 (Kelbrook Geotechnical, Inc., Appendix A, 11-round piezometer record 11/22/2024–02/03/2025).",
    "Design Basis Memorandum CB-DBM-001 Rev.2 (Calloway Braddock Structural Engineers, LLC).",
    "Submittal 31-SH-B Rev.1 — Block B Plant-Room Support of Excavation Calculations (Kesterline Engineering, PC, sealed 06/11/2026).",
    "Submittal 31-SH-B Rev.2 Engineering Supplement — Letter Reference KE-L-2026-0713 (Kesterline Engineering, PC, signed and sealed by Byron A. Halvard, PE, dated 07/13/2026).",
    "Submittal 31-DW-A Rev.1 — Dewatering and Groundwater Control Plan (Rowan Bay Constructors, issued 06/04/2025).",
    "Architectural & Structural Drawings: Sheet S-101 Foundation Plan Rev.4 (issued 05/29/2026); Sheet S-102 Basement Levels Drainage and Joint Layout Rev.2; Sheet S-201 Foundation Sections and Details Rev.4.",
    "Project Specifications: Section 03 20 00 Concrete Reinforcing Rev.3; Section 03 30 00 Cast-in-Place Concrete Rev.3; Section 31 20 00 Earth Moving Rev.3.",
    "Field Observation Reports: Field Observation Report — Excavation and Groundwater; Pile Installation Records — Block B; Fill Placement Records — Block B.",
    "Thelbridge Review Comment and Verification Register — Package A (Workbook file Thelbridge_Verification_Register_PkgA.xlsx, last updated 07/15/2026)."
]

for d in docs_reviewed:
    p = doc.add_paragraph(style='List Bullet')
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(3)
    p.paragraph_format.line_spacing = 1.15
    r = p.add_run(d)
    r.font.name = 'Arial'
    r.font.size = Pt(10.5)
    r.font.color.rgb = RGBColor(51, 51, 51)

# SECTION 3
add_heading_1(doc, "3. BASIS OF REVIEW")
add_body(doc, "The review and verification of Submittal 31-SH-B on its Rev.2 basis were conducted in strict accordance with the governing project technical criteria, standards, and code clauses established in the contract documents:", "Governing Criteria & Standards: ")

bases = [
    "Design Basis Memorandum CB-DBM-001 Rev.2 §6.2 (Base Heave Stability: required Factor of Safety ≥ 1.50 against artesian uplift on clay plug; 0.90 resistance factor applied to soil plug weight).",
    "ASCE 7-16 (Minimum Design Loads and Associated Criteria for Buildings and Other Structures) and AISC 360-16 (Specification for Structural Steel Buildings, Chapter F flexural design provisions, allowable bending stress Fb = 0.60 Fy = 30.0 ksi for Grade 50 steel).",
    "U.S. Steel Sheet Piling Design Manual (Anchored Bulkhead Design in Cohesive and Granular Soils, free-earth support method, net passive resistance formulation, rotational toe safety factor FS ≥ 1.50).",
    "FHWA-IF-99-015 (Geotechnical Engineering Circular No. 7 — Ground Anchors and Anchored Systems, Table 4 bond stress limits for pressure-grouted anchors in cohesive/granular soils, design bond stress τbond = 20 psi).",
    "Project Specification Section 31 20 00 Rev.3 (Earth Moving) and Section 03 20 00 Rev.3 / Section 03 30 00 Rev.3 (Cast-in-Place Concrete).",
    "Thelbridge Register Conventions and Governance Rules (Thelbridge uses the terms VERIFIED, VERIFIED WITH COMMENT, or NOT VERIFIED for design review; ACCEPTED or REJECTED for materials acceptance. The word 'approved' is strictly reserved for the Engineer of Record, Calloway Braddock)."
]

for b in bases:
    p = doc.add_paragraph(style='List Bullet')
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(3)
    p.paragraph_format.line_spacing = 1.15
    r = p.add_run(b)
    r.font.name = 'Arial'
    r.font.size = Pt(10.5)
    r.font.color.rgb = RGBColor(51, 51, 51)

# SECTION 4
add_heading_1(doc, "4. FINDINGS")
add_body(doc, "The detailed technical examination of Kesterline Engineering's Submittal 31-SH-B Rev.1 as supplemented by Rev.2 (Letter KE-L-2026-0713) yielded the following seven findings, complete with the governing project record citations and the engineering working behind each evaluation:")

findings = [
    ("Finding 1: Subsurface Stratigraphy, Groundwater Regime, and Dewatering Coordination",
     "Geotechnical Investigation Report KGI-2024-0417 Rev.2, Sections 3, 4, 7, and 9; Boring Logs B-01 to B-09; Submittal 31-DW-A Rev.1; Kesterline Supplement KE-L-2026-0713 Section R2.1.",
     "The geotechnical record establishes three principal strata across the Block B footprint: (a) Stratum 1 (upper sand/fill), extending from ground surface El. 750.0 down to El. 738.0 (12 ft of engineered fill placed over natural ground), total unit weight 118 pcf, hosting the shallow phreatic water table at design elevation El. 742.0; (b) Stratum 2 (confining clay aquitard), an 18-ft-thick lean clay (CL) of medium plasticity extending from El. 738.0 to El. 720.0, total unit weight 120 pcf, undrained shear strength su = 1,400 psf, consolidation parameters Cc = 0.28, e0 = 0.92, preconsolidation pressure σ'p = 1,900 psf; and (c) Stratum 3 (deep confined aquifer), consisting of very dense well-graded sand and gravel (SW-GW) below El. 720.0, total unit weight 130 pcf, exhibiting an initial unpumped artesian piezometric head at El. 738.0 (18 ft of head above the aquifer top). The Contractor's dewatering plan, Submittal 31-DW-A Rev.1, is strictly limited to the Block B footprint and does not provide active drawdown for Block B. Kesterline's initial Rev.1 design erroneously assumed a dry excavation. Rev.2 formally withdraws this assumption and introduces active depressurization via four 8-in diameter pressure-relief wells (RW-B1 through RW-B4) installed at the pit corners, screened from El. 718.0 to 705.0 in the deep aquifer with continuous bentonite-cement grout seals across the clay aquitard (El. 721.0 to 738.0). Pumping shall hold the confined head at or below El. 726.5 throughout excavation and substructure construction (a required drawdown of 11.5 ft). Three vibrating-wire piezometers (VW-B1 to VW-B3, tips at El. 719.0) shall monitor depressurization, enforced by a mandatory 72-hour confirmation hold before excavating below El. 732.0."),

    ("Finding 2: Excavation Base Heave Stability Against Artesian Uplift",
     "Design Basis Memorandum CB-DBM-001 Rev.2 §6.2; Geotechnical Investigation Report KGI-2024-0417 Rev.2 §9.4; Kesterline Supplement KE-L-2026-0713 Section R2.2.",
     "With final excavation subgrade at El. 726.0 and the confined aquifer top at El. 720.0, a 6.0 ft clay plug remains below the base. Base heave stability against artesian uplift is verified at the controlled piezometric head of El. 726.5 (hw = 726.5 − 720.0 = 6.5 ft above aquifer top). Unfactored clay plug weight (W) for the 6.0 ft plug at γclay = 120 pcf is W = 6.0 × 120 = 720 psf. Applying the DBM §6.2 resistance factor of 0.90 yields a factored resisting weight of 0.9W = 648 psf. Upward hydrostatic pressure (u) at the controlled head is u = (726.5 − 720.0) × 62.4 = 405.6 psf. The base heave factor of safety is FS = 648 / 405.6 = 1.60, satisfying the DBM §6.2 requirement of FS ≥ 1.50 (OK)."),

    ("Finding 3: Layered Effective-Stress Lateral Earth Pressure and Hydrostatic Loading",
     "Geotechnical Investigation Report KGI-2024-0417 Rev.2 §7; Submittal 31-SH-B Rev.1 §4.1; Kesterline Supplement KE-L-2026-0713 Section R2.3.",
     "Lateral loads acting on the 24.0 ft exposed wall height (El. 750.0 to 726.0) combine layered effective soil pressures with a uniform 250 psf surface surcharge and full hydrostatic pressure below the design water table at El. 742.0. Total horizontal driving load above subgrade is 19,610 lb/ft, with a driving moment about the anchor at El. 745.5 of MD = 237,293 ft-lb/ft. Total vertical overburden stress behind the wall at subgrade El. 726.0 is σv0 = 250 + (12.0 × 118) + (12.0 × 120) = 3,106 psf."),

    ("Finding 4: Sheet-Pile Toe Embedment and Rotational Stability",
     "U.S. Steel Sheet Piling Design Manual (Anchored Bulkhead in Clay); Kesterline Supplement KE-L-2026-0713 Section R2.4.",
     "The steel sheet-pile wall is embedded D = 6.5 ft below subgrade (El. 726.0) to a revised tip elevation of El. 719.5 (total length 30.5 ft, revising Rev.1 Section 13.1 item 3). Below subgrade, the wall embeds in the CL clay aquitard (su = 1,400 psf). Using the net passive resistance formula pn = 4su − σv0 = 4(1,400) − 3,106 = 2,494 psf, the unfactored passive toe force is Pp = 2,494 × 6.5 = 16,211 lb/ft acting at mid-embedment El. 722.75. The resisting passive moment about the anchor at El. 745.5 (arm 22.75 ft) is MR = 368,800 ft-lb/ft. The rotational toe factor of safety against the driving moment of 237,293 ft-lb/ft is FS = 368,800 / 237,293 = 1.55, satisfying the required FS ≥ 1.50 (OK). The tip at El. 719.5 extends 0.5 ft into the deep sand-and-gravel aquifer, bearing below the clay as contemplated in GIR §9.4, without relying on the sheets as an impermeable cutoff against confined flow."),

    ("Finding 5: Tieback Ground Anchor Design and Capacity",
     "FHWA-IF-99-015 Table 4; Kesterline Supplement KE-L-2026-0713 Section R2.5.",
     "Lateral support near the top is provided by a single row of multi-strand tiebacks at waler elevation El. 745.5, inclined at 20° below horizontal and spaced at 6.0 ft centers (25 ft free length, 24 ft bond length, 49 ft total). Crediting allowable passive toe resistance (Pp,allow = 16,211 / 1.50 = 10,807 lb/ft) against total driving load (19,610 lb/ft), required horizontal anchor reaction is Th = 8,803 lb/ft. For 6 ft spacing at 20° inclination, design working load is Tdesign = (8,803 × 6.0) / cos 20° = 56.2 kips. Using a 6.0-in drill hole and allowable bond stress τbond = 20 psi (FHWA-IF-99-015 Table 4), ultimate bond capacity for the 24 ft bond length is Qult = π × 6.0 × (24 × 12) × 20 = 108,573 lb = 108.6 kips. Factor of safety is FS = 108.6 / 56.2 = 1.93 (adequate). Tendon: (4) 0.6-in Grade 270 strands (140 kips capacity). Each anchor is proof tested to 1.33 × 56.2 = 74.8 kips (33% excess) and locked off at 42.2 kips."),

    ("Finding 6: Sheet-Pile Structural Bending and Flexural Capacity",
     "AISC 360-16 Chapter F; Kesterline Supplement KE-L-2026-0713 Section R2.6.",
     "The PZ-35 Grade 50 sheet-pile section (Fy = 50 ksi, elastic section modulus Sx = 48.5 in³/ft) is retained. Allowable bending stress is Fb = 0.60 Fy = 30.0 ksi, yielding allowable flexural capacity Mallow = (30.0 × 48.5) / 12 = 121 kip-ft/ft. Under revised lateral loading, point of zero shear occurs at El. 733.1, producing a maximum bending moment demand of Mmax = 62.4 kip-ft/ft. Flexural factor of safety is FS = 121 / 62.4 = 1.94, satisfying the required FS ≥ 1.50 (PZ-35 section is structurally adequate)."),

    ("Finding 7: Wall Deflection and Piezometer Construction Triggers",
     "Kesterline Supplement KE-L-2026-0713 Section R2.7; Submittal 31-SH-B Rev.1 §12.3.",
     "Predicted maximum lateral wall deflection is 1.3 in at El. 738.0. Comparing against allowable criterion H/200 = 288 in / 200 = 1.44 in confirms δmax = 1.3 in < 1.44 in (OK). In addition to the mandatory 72-hour pre-excavation confirmation hold above El. 732.0, active construction monitoring shall enforce a mandatory stop-work trigger if piezometers VW-B1 through VW-B3 read above El. 727.0 during excavation below El. 732.0, halting work until pumping restores head to ≤ El. 726.5.")
]

for title, ref, body_text in findings:
    add_heading_2(doc, title)
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(2)
    p.paragraph_format.line_spacing = 1.15
    r_ref = p.add_run(f"Governing Record References: {ref}\n")
    r_ref.font.name = 'Arial'
    r_ref.font.size = Pt(9.5)
    r_ref.font.italic = True
    r_ref.font.color.rgb = RGBColor(112, 128, 144)
    
    r_body = p.add_run(body_text)
    r_body.font.name = 'Arial'
    r_body.font.size = Pt(10.5)
    r_body.font.color.rgb = RGBColor(51, 51, 51)

# SECTION 5
add_heading_1(doc, "5. CONCLUSION AND RECOMMENDATION")
add_body(doc, "Based on the comprehensive technical review set forth above, Submittal 31-SH-B Rev.1 as supplemented by Rev.2 (Letter KE-L-2026-0713) is hereby VERIFIED. The design is geotechnically and structurally sound and fully complies with project standards and code requirements.")

add_callout(doc, 
    "REGISTER DISPOSITION: Item 048 is hereby CLOSED-W-COMMENT, dated July 20, 2026, under the signature of Adrian Vance (Project Engineer, Thelbridge). The design is verified on the basis of Rev.1 as supplemented by Rev.2, subject to strict adherence to all mandatory hold points, relief-well installation and operation, piezometer monitoring thresholds, and anchor testing protocols prior to and during excavation.",
    "DISPOSITION & REGISTER STATUS: ")

add_heading_2(doc, "5.1 Checks Carried Forward vs. Modified Checks")
add_body(doc, "Per Kesterline's supersession matrix (Letter KE-L-2026-0713 Section 1), the following design elements and checks from Submittal 31-SH-B Rev.1 are carried forward as they stand without modification: Sections 1 and 2 (Project Scope, Codes & Standards); Sections 3.1 to 3.3 (Subsurface Stratigraphy & Soil Parameters); Sections 4.1 and 4.2 (Surface Surcharge of 250 psf & Construction Equipment Loads); Section 8 (Global Overturning & Sliding Stability Checks); Sections 11.3 and 11.4 (Waler, Bearing Plate & Anchor Head Details); and Sections 12 and 13 (Construction Sequence Notes & Submittal Drawings, except for item 3 of §13.1 which is amended to the revised toe elevation El. 719.5). Conversely, the checks that could not stand as originally submitted and were formally modified and superseded by Rev.2 are: Section 3.4 (withdrawing the dry-excavation assumption in favor of active relief-well depressurization); Section 4.3 (layered effective-stress lateral loading); Section 5 (base heave stability); Section 6 (sheet-pile toe embedment depth to El. 719.5); Section 7 (tieback ground anchor design); Section 9 (sheet-pile flexural check); and Section 10 / R2.7 (wall deflection limits and piezometer trigger levels).")

add_heading_2(doc, "5.2 Impact of Excavation on Permanent Work Already Built at Block B")
add_body(doc, "The plant-room excavation to subgrade El. 726.0 (24 ft deep) is immediately adjacent to the permanent below-grade structure already constructed at Block B—specifically, the driven pipe piles installed November 2005 (Item 015 / Calculation CB-GEO-004), the structural pile caps cast in December 2005 (Item 018), the basement mat placed on January 12, 2026 (Item 020 / Calculation CB-STR-011 at underside El. 731.5), and the exterior basement walls cast in March 2026 (Item 023). Because the sheet-pile wall is braced by a single row of prestressed tieback anchors at El. 745.5 and embedded 6.5 ft into stiff clay below subgrade, predicted lateral wall deflection is limited to 1.3 in (well within the H/200 limit of 1.44 in). Furthermore, the maintenance of the confined piezometric head at or below El. 726.5 via relief-well pumping prevents any unmitigated artesian uplift or loss of ground beneath the existing pile caps and basement mat. Consequently, the excavation will cause negligible lateral movement or settlement of the permanent work already built at Block B, and no structural distress is anticipated.")

add_heading_2(doc, "5.3 Required Pre-Excavation Submittals, Deliverables, and Responsible Parties")
add_body(doc, "Before the Block B plant-room excavation can commence, the Contractor (Rowan Bay Constructors) and its specialty subcontractors (Kesterline Engineering and drilling/shoring specialty contractors) must produce, submit, and successfully complete the following mandatory deliverables:")

pre_excavation_deliverables = [
    "Installation and testing records for the four 8-in diameter pressure-relief wells (RW-B1 through RW-B4) and three vibrating-wire piezometers (VW-B1 through VW-B3), confirming successful operation and baseline readings (Responsible Party: Rowan Bay Constructors / Specialty Drilling Subcontractor).",
    "Completed 72-hour piezometer monitoring record confirming that the confined aquifer piezometric head is successfully held at or below El. 726.5 prior to excavating below El. 732.0 (Responsible Party: Rowan Bay Constructors / Geotechnical Monitoring Specialist).",
    "Tieback anchor proof-test certificates for all production anchors, confirming successful proof testing to 74.8 kips (1.33 × design load) and lock-off at 42.2 kips (Responsible Party: Kesterline Engineering / Shoring Subcontractor).",
    "Written hold-point release issued by Adrian Vance (Thelbridge) confirming satisfaction of all pre-excavation verification conditions (Responsible Party: Adrian Vance, Thelbridge Project Engineer)."
]

for d in pre_excavation_deliverables:
    p = doc.add_paragraph(style='List Bullet')
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(3)
    p.paragraph_format.line_spacing = 1.15
    r = p.add_run(d)
    r.font.name = 'Arial'
    r.font.size = Pt(10.5)
    r.font.color.rgb = RGBColor(51, 51, 51)

add_heading_2(doc, "5.4 Effect on the August 10, 2026 Excavation Start")
add_body(doc, "The verification of Submittal 31-SH-B on its Rev.2 basis and the formal closure of Register Item 048 on July 20, 2026, remove the contractual and technical barrier to the Block B plant-room excavation. The Contractor's planned excavation start date of August 10, 2026, IS SUPPORTED TO PROCEED, provided that all pre-excavation relief wells, piezometers, 72-hour monitoring holds, and tieback anchor proof tests are successfully executed and verified prior to breaking ground.")

# Sign-off block
p_space = doc.add_paragraph()
p_space.paragraph_format.space_before = Pt(12)
p_space.paragraph_format.space_after = Pt(0)

p_sign = doc.add_paragraph()
p_sign.paragraph_format.space_before = Pt(0)
p_sign.paragraph_format.space_after = Pt(2)
p_sign.paragraph_format.keep_with_next = True
r_name = p_sign.add_run("Adrian Vance")
r_name.bold = True
r_name.font.name = 'Arial'
r_name.font.size = Pt(11)
r_name.font.color.rgb = RGBColor(11, 37, 69)

p_title2 = doc.add_paragraph()
p_title2.paragraph_format.space_before = Pt(0)
p_title2.paragraph_format.space_after = Pt(2)
p_title2.paragraph_format.keep_with_next = True
r_title2 = p_title2.add_run("Project Engineer (Structural/Geotechnical)")
r_title2.font.name = 'Arial'
r_title2.font.size = Pt(10.5)
r_title2.font.color.rgb = RGBColor(51, 51, 51)

p_org2 = doc.add_paragraph()
p_org2.paragraph_format.space_before = Pt(0)
p_org2.paragraph_format.space_after = Pt(2)
p_org2.paragraph_format.keep_with_next = True
r_org2 = p_org2.add_run("Thelbridge Project Management Services — Owner's Representative")
r_org2.font.name = 'Arial'
r_org2.font.size = Pt(10.5)
r_org2.font.color.rgb = RGBColor(51, 51, 51)

p_date2 = doc.add_paragraph()
p_date2.paragraph_format.space_before = Pt(0)
p_date2.paragraph_format.space_after = Pt(0)
r_date2 = p_date2.add_run("Date: July 20, 2026")
r_date2.font.name = 'Arial'
r_date2.font.size = Pt(10.5)
r_date2.font.color.rgb = RGBColor(51, 51, 51)

output_path = "/filesystem/Thelbridge_Verification_Memo_Item048_BlockB.docx"
doc.save(output_path)
print(f"Verification memo successfully generated and saved to {output_path}")
