import os
import docx
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_ALIGN_VERTICAL
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import nsdecls, qn

def set_cell_background(cell, fill_hex):
    tcPr = cell._tc.get_or_add_tcPr()
    shd = parse_xml(f'<w:shd {nsdecls("w")} w:fill="{fill_hex}"/>')
    tcPr.append(shd)

def set_cell_margins(cell, top=100, bottom=100, left=150, right=150):
    tcPr = cell._tc.get_or_add_tcPr()
    tcMar = parse_xml(f'<w:tcMar {nsdecls("w")}><w:top w:w="{top}" w:type="dxa"/><w:bottom w:w="{bottom}" w:type="dxa"/><w:left w:w="{left}" w:type="dxa"/><w:right w:w="{right}" w:type="dxa"/></w:tcMar>')
    tcPr.append(tcMar)

def make_callout_box(doc, text_paragraphs, title=""):
    table = doc.add_table(rows=1, cols=1)
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.autofit = False
    
    cell = table.cell(0, 0)
    cell.width = Inches(6.5)
    set_cell_background(cell, "F2F4F7")
    set_cell_margins(cell, top=140, bottom=140, left=200, right=200)
    
    tcPr = cell._tc.get_or_add_tcPr()
    tcBorders = parse_xml(f'<w:tcBorders {nsdecls("w")}><w:top w:val="none"/><w:left w:val="single" w:sz="36" w:space="0" w:color="003366"/><w:bottom w:val="none"/><w:right w:val="none"/></w:tcBorders>')
    tcPr.append(tcBorders)
    
    p = cell.paragraphs[0]
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(4)
    p.paragraph_format.line_spacing = 1.15
    if title:
        run_title = p.add_run(title + "\n")
        run_title.bold = True
        run_title.font.name = "Arial"
        run_title.font.size = Pt(10.5)
        run_title.font.color.rgb = RGBColor(0, 51, 102)
        
    for i, tp in enumerate(text_paragraphs):
        if i > 0 or title:
            p = cell.add_paragraph()
            p.paragraph_format.space_before = Pt(0)
            p.paragraph_format.space_after = Pt(4)
            p.paragraph_format.line_spacing = 1.15
        run = p.add_run(tp)
        run.font.name = "Arial"
        run.font.size = Pt(10)
        run.font.color.rgb = RGBColor(51, 51, 51)
        
    doc.add_paragraph().paragraph_format.space_after = Pt(6)

def create_memo():
    doc = docx.Document()
    
    # Page setup - 1 inch margins
    sections = doc.sections
    for section in sections:
        section.top_margin = Inches(1.0)
        section.bottom_margin = Inches(1.0)
        section.left_margin = Inches(1.0)
        section.right_margin = Inches(1.0)
        
    # Styling Normal Style
    style_normal = doc.styles['Normal']
    style_normal.font.name = 'Arial'
    style_normal.font.size = Pt(11)
    style_normal.font.color.rgb = RGBColor(51, 51, 51)
    style_normal.paragraph_format.line_spacing = 1.15
    style_normal.paragraph_format.space_after = Pt(6)
    
    # Header / Organization Banner
    p_org = doc.add_paragraph()
    p_org.paragraph_format.space_before = Pt(0)
    p_org.paragraph_format.space_after = Pt(2)
    p_org.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r_org = p_org.add_run("THELBRIDGE PROJECT MANAGEMENT SERVICES")
    r_org.bold = True
    r_org.font.size = Pt(12)
    r_org.font.color.rgb = RGBColor(0, 51, 102)
    
    p_sub = doc.add_paragraph()
    p_sub.paragraph_format.space_before = Pt(0)
    p_sub.paragraph_format.space_after = Pt(12)
    p_sub.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r_sub = p_sub.add_run("500 South High Street, Suite 720, Columbus, OH 43215  |  (614) 555-0125  |  thelbridgepm.com")
    r_sub.font.size = Pt(9)
    r_sub.font.color.rgb = RGBColor(102, 102, 102)
    
    # Title: VERIFICATION MEMORANDUM
    p_title = doc.add_paragraph()
    p_title.paragraph_format.space_before = Pt(6)
    p_title.paragraph_format.space_after = Pt(16)
    p_title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r_title = p_title.add_run("VERIFICATION MEMORANDUM")
    r_title.bold = True
    r_title.font.size = Pt(16)
    r_title.font.color.rgb = RGBColor(0, 51, 102)
    
    # Memo Block (To, From, Date, Subject)
    memo_table = doc.add_table(rows=4, cols=2)
    memo_table.alignment = WD_TABLE_ALIGNMENT.CENTER
    memo_table.autofit = False
    
    col_widths = [Inches(1.2), Inches(5.3)]
    memo_data = [
        ("To:", "Adrian Vance, Project Engineer, Thelbridge Project Management Services (Owner's Representative)"),
        ("From:", "Rahul Nimkar, Geotechnical Reviewer, Thelbridge Project Management Services"),
        ("Date:", "July 20, 2026"),
        ("Subject:", "Package A Verification Register Item 051 — Block C Spread Footings and Long-Term Settlement of Stratum 2 CL Clay")
    ]
    
    for row_idx, (label, val) in enumerate(memo_data):
        row = memo_table.rows[row_idx]
        cell_lbl, cell_val = row.cells[0], row.cells[1]
        
        cell_lbl.width = col_widths[0]
        cell_val.width = col_widths[1]
        
        set_cell_margins(cell_lbl, top=60, bottom=60, left=60, right=60)
        set_cell_margins(cell_val, top=60, bottom=60, left=60, right=60)
        
        p0 = cell_lbl.paragraphs[0]
        p0.paragraph_format.space_before = Pt(0)
        p0.paragraph_format.space_after = Pt(2)
        r0 = p0.add_run(label)
        r0.bold = True
        r0.font.size = Pt(10.5)
        r0.font.color.rgb = RGBColor(0, 51, 102)
        
        p1 = cell_val.paragraphs[0]
        p1.paragraph_format.space_before = Pt(0)
        p1.paragraph_format.space_after = Pt(2)
        r1 = p1.add_run(val)
        r1.font.size = Pt(10.5)
        r1.font.color.rgb = RGBColor(51, 51, 51)
        if label == "Subject:":
            r1.bold = True
            
    # Add bottom border or line after memo block
    p_div = doc.add_paragraph()
    p_div.paragraph_format.space_before = Pt(6)
    p_div.paragraph_format.space_after = Pt(12)
    p_div_border = parse_xml(f'<w:pBdr {nsdecls("w")}><w:bottom w:val="single" w:sz="12" w:space="1" w:color="003366"/></w:pBdr>')
    p_div._p.get_or_add_pPr().append(p_div_border)

    def add_heading_1(text):
        p = doc.add_paragraph()
        p.paragraph_format.space_before = Pt(16)
        p.paragraph_format.space_after = Pt(6)
        p.paragraph_format.keep_with_next = True
        run = p.add_run(text)
        run.bold = True
        run.font.size = Pt(13)
        run.font.color.rgb = RGBColor(0, 51, 102)
        return p

    def add_heading_2(text):
        p = doc.add_paragraph()
        p.paragraph_format.space_before = Pt(12)
        p.paragraph_format.space_after = Pt(4)
        p.paragraph_format.keep_with_next = True
        run = p.add_run(text)
        run.bold = True
        run.font.size = Pt(11.5)
        run.font.color.rgb = RGBColor(51, 51, 51)
        return p

    # --- Section 1: PURPOSE ---
    add_heading_1("1.  PURPOSE")
    p = doc.add_paragraph(
        "This verification memorandum addresses Item 051 on the Package A verification register for the Birchwood Village "
        "Expansion Program (1802 Larchwood Avenue, Columbus, Ohio). Item 051 is assigned to Rahul Nimkar, Geotechnical "
        "Reviewer for Thelbridge Project Management Services (Owner's Representative), and falls due on July 20, 2026, "
        "exactly two days prior to the contractual hold-point for the Level-3 concrete placement scheduled for July 22, 2026."
    )
    p = doc.add_paragraph(
        "The purpose of this memorandum is to evaluate and determine the technical acceptability of the Block C spread-footing "
        "foundations and the long-term settlement behavior of the compressible low-to-medium plasticity clay aquitard (Stratum 2) "
        "underlying Block C. Specifically, this review evaluates whether the structural settlement calculations prepared by "
        "Calloway Braddock Structural Engineers, LLC (Calculation CB-GEO-007) adequately account for the geotechnical parameters "
        "established in Kelbrook Geotechnical Investigation Report Rev.2 (KGI-2024-0417) and Vantree Materials Testing Laboratory "
        "Report VMT-2025-0109-CON, whether the ongoing precise settlement monitoring records maintained by Rowan Bay Constructors "
        "(Workbook SM-BLKC-2026-Rev14) reconcile with design assumptions, and whether foundations satisfy the serviceability criteria "
        "and quality standards established for the project prior to release of the Level-3 placement hold-point."
    )

    # --- Section 2: DOCUMENTS REVIEWED ---
    add_heading_1("2.  DOCUMENTS REVIEWED")
    p = doc.add_paragraph("The following project records, geotechnical reports, calculations, laboratory data, field monitoring logs, specifications, and correspondence were examined and relied upon during this review:")
    
    docs_list = [
        ("1. Verification Register — Package A:", "Thelbridge Project Management Services, Package A Verification Register (revised July 2026), Item 051 (assigning review to Rahul Nimkar due 07/20/2026) and related items (Items 041, 048-050, 052-057)."),
        ("2. Geotechnical Investigation Report Rev.2:", "Kelbrook Geotechnical, Inc., Report No. KGI-2024-0417, Revision 2, issued February 14, 2025 (signed and sealed by Alden Roscombe, PE, Ohio E-54118), covering subsurface stratigraphy, boring logs (B-01 through B-09), groundwater conditions, and geotechnical design recommendations."),
        ("3. Laboratory Consolidation Test Report:", "Vantree Materials Testing, LLC, Report No. VMT-2025-0109-CON, issued January 9, 2025 (signed by Talia Brennard, PE), covering ASTM D2435 one-dimensional consolidation test data, e-log σ' curves, preconsolidation pressures, and virgin compression indices for Shelby-tube samples B-06 U3 and B-08 U2."),
        ("4. Structural Design Calculation CB-GEO-007:", "Calloway Braddock Structural Engineers, LLC, Calculation No. CB-GEO-007, Revision 0, issued September 30, 2025 (prepared by Gregory Nash, PE, checked by M. Halbrook, PE), covering Block C spread-footing settlement analysis, applied service loads, Schmertmann elastic settlement estimates, and Stratum 2 clay parameters."),
        ("5. Settlement Monitoring Records — Block C:", "Rowan Bay Constructors, Inc., Survey Crew 3 (Dennis Halloran, PLS, OH LS #S-8642), Workbook SM-BLKC-2026-Rev14, comprising 15 precise differential leveling rounds (baseline 12/12/2025 through latest reading 06/26/2026) across 12 monitoring points (MP-1 through MP-12) on Block C column pedestals."),
        ("6. Project Specifications:", "Specification Section 31 20 00 (Earth Moving, Rev.3), Specification Section 03 30 00 (Cast-in-Place Concrete, Rev.3), and Specification Section 03 20 00 (Concrete Reinforcing, Rev.3), establishing compaction, bearing, and structural concrete quality requirements."),
        ("7. Structural Drawings:", "Calloway Braddock Structural Engineers, LLC, Drawing S-101 (Foundation Plan, Rev.4), Drawing S-201 (Foundation Sections and Details, Rev.4), and Drawing S-310 (Podium Framing Plan, Rev.4)."),
        ("8. Program Correspondence & Meeting Minutes:", "University Program Director Rachel Marlbeck's verification directive email to Adrian Vance dated July 6, 2026; Rowan Bay Project Executive Steven Kendrow's Level-3 pour-readiness notification email dated July 14, 2026; and Progress Meeting Minutes No. 26 (issued July 10, 2026 by Adrian Vance).")
    ]
    
    for title, desc in docs_list:
        p = doc.add_paragraph(style='List Bullet')
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.space_after = Pt(3)
        r_title = p.add_run(title + " ")
        r_title.bold = True
        r_title.font.name = "Arial"
        r_title.font.size = Pt(10.5)
        r_title.font.color.rgb = RGBColor(51, 51, 51)
        r_desc = p.add_run(desc)
        r_desc.font.name = "Arial"
        r_desc.font.size = Pt(10.5)
        r_desc.font.color.rgb = RGBColor(51, 51, 51)

    # --- Section 3: BASIS OF REVIEW ---
    add_heading_1("3.  BASIS OF REVIEW")
    p = doc.add_paragraph("This technical verification was conducted in accordance with the following governing criteria, codes, standards, and contractual requirements:")
    
    basis_list = [
        ("• Owner's Basis of Design Memorandum (Rev.1, dated June 12, 2025):", "Establishes serviceability settlement criteria for Block C spread footings: maximum total settlement of 1.0 inch; maximum differential settlement between adjacent footings of 0.5 inch; and maximum angular distortion limit of 1/500 between adjacent columns."),
        ("• AISC Design Guide 3 and Bjerrum (1963) Foundation Deformation Criteria:", "Governing engineering standards for structural serviceability limits under differential settlement and angular distortion."),
        ("• ASTM D2435 / ASTM D2435M-11 (Reapproved 2020):", "Standard Test Methods for One-Dimensional Consolidation Properties of Soils Using Incremental Loading, governing laboratory consolidation testing of undisturbed Shelby-tube samples."),
        ("• ASTM D698 / ASTM D1557 and Specification Section 31 20 00:", "Governing standard test methods and specification requirements for structural fill compaction, subgrade preparation, and bearing stratum verification."),
        ("• Contractual Hold-Point Protocol (Notice to Proceed and Progress Meeting Minutes No. 26):", "Mandates that no permanent construction work (specifically including the Level-3 concrete placement scheduled for July 22, 2026) may proceed until Thelbridge has issued a written verification clearing all open verification register items by July 20, 2026.")
    ]
    
    for b_title, b_desc in basis_list:
        p = doc.add_paragraph()
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.space_after = Pt(4)
        p.paragraph_format.left_indent = Inches(0.25)
        r1 = p.add_run(b_title + " ")
        r1.bold = True
        r1.font.name = "Arial"
        r1.font.size = Pt(10.5)
        r2 = p.add_run(b_desc)
        r2.font.name = "Arial"
        r2.font.size = Pt(10.5)

    # --- Section 4: FINDINGS ---
    add_heading_1("4.  FINDINGS")
    p = doc.add_paragraph("Based on a rigorous technical audit of the project records, calculations, laboratory data, and field monitoring logs, the following six findings are established. Each finding cites the governing document, location, and supporting technical analysis.")

    findings_data = [
        ("Finding 1: Subsurface Stratigraphy and Compressible Clay Aquitard Properties (Stratum 2)",
         "Geotechnical Investigation Report KGI-2024-0417 (Pages 8-12; Appendix A, Borings B-01 through B-09) and Vantree Materials Testing Laboratory Report VMT-2025-0109-CON (Sheets 1-5).",
         "The subsurface profile at Block C comprises: Stratum 1 (dense to very dense sand and sandy silt, SP-SM, extending from existing grade El. 750.0 to top of clay at El. 738.0, total thickness ~12 ft); Stratum 2 (normally-consolidated, medium-plasticity, compressible CL clay aquitard, extending from El. 738.0 to El. 720.0, total thickness H = 18 ft); and Stratum 3 (dense sand-and-gravel confined aquifer, SW-GW, extending below El. 720.0). Laboratory consolidation testing on undisturbed Shelby-tube samples B-06 U3 (El. 727.5) and B-08 U2 (El. 731.0) established baseline clay properties: compression index Cc = 0.28, recompression index Cr = 0.045, initial void ratio e₀ = 0.92, natural water content wₙ = 33.4% (B-06) and 32.9% (B-08), liquid limit LL = 41, plastic limit PL = 20, plasticity index PI = 21, and total unit weight γ = 118.3 pcf (design 120 pcf). In-situ effective overburden pressure at mid-depth of the clay layer (El. 729.0, z = 9 ft below top of clay, total depth 21 ft below bottom of footing) is σ'₀ = 1,850 psf. Preconsolidation pressure determined by the Casagrande construction on sample B-06 U3 is σ'p = 1,900 psf, yielding an overconsolidation ratio OCR = σ'p / σ'₀ = 1.03, confirming that Stratum 2 is essentially normally consolidated."),
        
        ("Finding 2: Structural Footing Loads and Applied Stress Increase (Calculation CB-GEO-007)",
         "Calloway Braddock Structural Engineers Calculation CB-GEO-007, Revision 0 (Issued 09/30/2025, Sheet 2 — Input & Footing Schedule; Sheet 3 — Schmertmann Settlement Analysis).",
         "Block C is founded on twelve isolated square spread footings (column lines C-1 through C-12) bearing on Stratum 1 sand at elevation El. 740.5 ft (approximately 2.5 ft above the top of Stratum 2 clay). Footing dimensions range from 8.5 ft × 8.5 ft (corner columns C-1, C-4, C-9, C-12; net bearing pressure q_net ≈ 3,480 to 3,590 psf) and 9.5 ft × 9.5 ft (edge columns C-2, C-3, C-10, C-11; q_net ≈ 3,495 to 3,720 psf) to 10.5 ft × 10.5 ft (interior columns C-5 through C-8; q_net ≈ 3,450 to 3,730 psf). Service dead loads plus live loads range from D+L = 264 kips (F-C12) to 432 kips (F-C6). Using Boussinesq stress distribution and superposition across the column grid, the net vertical stress increase at the mid-depth of the 18-ft compressible clay layer (El. 729.0, 9 ft below top of clay) is Δσ = 900 psf."),
        
        ("Finding 3: Omission of Long-Term Consolidation Settlement Calculation in EOR Design Documentation",
         "Calloway Braddock Structural Engineers Calculation CB-GEO-007, Revision 0 (Issued 09/30/2025, Sheet 4 — Consolidation).",
         "A critical technical omission exists in EOR Calculation CB-GEO-007. While Sheet 3 of the calculation evaluates immediate (elastic) settlement using the Schmertmann method and concludes that total elastic settlement is 0.9 in (with differential settlement 0.2 in), Sheet 4 ('Consolidation') is blank and contains the explicit statement: 'Not computed. Serviceability taken from the immediate settlement result on Sheet 3.' The EOR relied solely on elastic settlement and did not calculate primary or secondary consolidation settlement for the 18-ft normally-consolidated CL clay layer subject to a sustained stress increase Δσ = 900 psf under sustained building dead loads."),
        
        ("Finding 4: Independent Verification of Long-Term Consolidation Settlement",
         "Independent Geotechnical Reviewer Check (Rahul Nimkar, Thelbridge, July 2026) using Terzaghi's One-Dimensional Consolidation Theory (ASTM D2435 parameters from VMT-2025-0109-CON and KGI-2024-0417).",
         "To independently verify the omitted consolidation settlement, Thelbridge performed a rigorous one-dimensional primary consolidation calculation for the 18-ft Stratum 2 clay layer. Using standard governing equation S_c = [Cc * H / (1 + e₀)] * log₁₀[(σ'₀ + Δσ) / σ'₀] with parameters Cc = 0.28, e₀ = 0.92, H = 216 in (18 ft), σ'₀ = 1,850 psf, and Δσ = 900 psf: log₁₀[(1,850 + 900) / 1,850] = log₁₀(2,750 / 1,850) = log₁₀(1.48648) = 0.17215. S_c = [0.28 * 216 / 1.92] * 0.17215 = [31.5] * 0.17215 = 5.42 inches. Adding the immediate elastic settlement of 0.90 inches (computed on Sheet 3 of CB-GEO-007), the total predicted long-term settlement (immediate + primary consolidation) is S_total = 0.90 in + 5.42 in = 6.32 inches. This total predicted settlement of 6.32 inches exceeds the Owner's Basis of Design allowable total settlement criterion of 1.0 inch by more than 500%."),
        
        ("Finding 5: Correlation with Field Settlement Monitoring Records (Workbook SM-BLKC-2026-Rev14)",
         "Rowan Bay Constructors Survey Crew 3 Settlement Monitoring Records — Block C, Workbook SM-BLKC-2026-Rev14 (Readings 12/12/2025 through 06/26/2026, Dennis Halloran, PLS).",
         "Precise differential leveling across 12 monitoring points (MP-1 through MP-12) on Block C column pedestals over 15 reading rounds (14-day intervals) establishes that cumulative settlement as of the latest reading on June 26, 2026, ranges from -0.31 in (MP-12) to -0.61 in (MP-7, interior column with heaviest tributary load). Crucially, the field monitoring data exhibits a continuously increasing settlement rate rather than a decelerating trend: incremental settlement per 14-day interval accelerated from -0.03 in/interval in December 2025 to -0.04 in/interval in March/April 2026, and reached -0.06 to -0.07 in/interval in May and June 2026 (latest interval 06/12 to 06/26/2026 recorded -0.07 in settlement over 14 days, representing a rate of 0.005 in/day). The trend chart shows downward (concave) curvature with no entry into a decelerating (concave-up) phase, perfectly confirming the theoretical finding that primary consolidation of the 18-ft clay layer is actively and aggressively underway."),
        
        ("Finding 6: Non-Conformity, Immediate Hold-Point Status, and Corrective Action Requirements",
         "Thelbridge Verification Register Package A, Item 051; University Program Director Directive Email (Rachel Marlbeck to Adrian Vance, July 6, 2026); Progress Meeting Minutes No. 26 (July 10, 2026).",
         "Because the calculated total long-term settlement (6.32 inches) exceeds the 1.0-inch project serviceability criterion by 5.42 inches, and because field monitoring confirms an accelerating settlement trend (0.61 in cumulative settlement as of June 26, 2026, with active primary consolidation of the normally-consolidated Stratum 2 clay), Block C spread footings fail to satisfy the long-term serviceability requirements of the project. Under the contractual hold-point directive issued by University Program Director Rachel Marlbeck on July 6, 2026, and confirmed in Progress Meeting Minutes No. 26, no permanent construction work may proceed in the affected areas absent a written verification. Item 051 cannot be closed as satisfactory.")
    ]

    for title, source, text in findings_data:
        add_heading_2(title)
        
        # Source box
        p_src = doc.add_paragraph()
        p_src.paragraph_format.space_before = Pt(2)
        p_src.paragraph_format.space_after = Pt(3)
        p_src.paragraph_format.left_indent = Inches(0.2)
        r_lbl = p_src.add_run("Source / Record: ")
        r_lbl.bold = True
        r_lbl.font.size = Pt(9.5)
        r_lbl.font.color.rgb = RGBColor(0, 51, 102)
        r_val = p_src.add_run(source)
        r_val.font.size = Pt(9.5)
        r_val.font.color.rgb = RGBColor(102, 102, 102)
        
        # Body
        p_body = doc.add_paragraph(text)
        p_body.paragraph_format.space_before = Pt(0)
        p_body.paragraph_format.space_after = Pt(6)
        p_body.paragraph_format.left_indent = Inches(0.2)
        p_body.paragraph_format.line_spacing = 1.15

    # --- Section 5: CONCLUSION AND RECOMMENDATION ---
    add_heading_1("5.  CONCLUSION AND RECOMMENDATION")
    
    p = doc.add_paragraph(
        "Based on the thorough technical review, independent calculations, and field data evaluation detailed above, "
        "Thelbridge Project Management Services issues the following formal determinations and disposition for Item 051 "
        "on the Package A verification register:"
    )
    
    concl_items = [
        ("1. Determination:", "Block C spread-footing foundations bearing on Stratum 1 sand above the 18-ft compressible Stratum 2 CL clay aquitard are technically UNACCEPTABLE with respect to long-term settlement serviceability. The EOR's assumption in Calculation CB-GEO-007 that consolidation settlement could be ignored is invalid. Independent analysis proves a total long-term settlement of 6.32 inches, exceeding the 1.0-inch project criterion by more than 500%. Furthermore, field monitoring (0.61 in cumulative settlement as of June 26, 2026, with an accelerating rate of 0.005 in/day) confirms that primary consolidation of the normally-consolidated clay layer is actively occurring under building loads."),
        ("2. Register Item Disposition:", "Item 051 on the Package A verification register is officially marked as REJECTED / CLOSED-WITH-DEFICIENCY (Non-Conforming)."),
        ("3. Action Required Before Closure:", "Prior to any further structural loading or release of foundation holds for Block C, the Structural Engineer of Record (Calloway Braddock Structural Engineers, LLC) and the Geotechnical Engineer of Record (Kelbrook Geotechnical, Inc.) must jointly produce and submit a comprehensive foundation redesign and mitigation package. This package must address: (a) a complete underpinning, deep foundation (drilled shaft/pile) conversion, or ground improvement engineering evaluation to transfer Block C loads below the compressible Stratum 2 clay layer; (b) a structural integrity and framing stress assessment of the existing Block C superstructure (Levels 1 through 3 and podium framing already erected) under differential movement of up to 6.3 inches; and (c) an updated instrumentation and contingency mitigation protocol."),
        ("4. Responsible Parties:", "Calloway Braddock Structural Engineers, LLC (Gregory Nash, PE — Structural Engineer of Record) and Kelbrook Geotechnical, Inc. (Alden Roscombe, PE — Geotechnical Engineer of Record), in coordination with General Contractor Rowan Bay Constructors, Inc. (Steven Kendrow, Project Executive)."),
        ("5. Impact on Contractual Hold-Points:", "Because Item 051 is tied directly to foundation integrity and structural serviceability within the Package A verification register, and pursuant to University Program Director Rachel Marlbeck's directive of July 6, 2026, the contractual hold-point for the Level-3 concrete placement (scheduled for July 07/22/2026) CANNOT BE RELEASED for Block C and associated structural zones until the foundation remediation package is fully approved by Thelbridge and the Owner.")
    ]

    for c_title, c_desc in concl_items:
        p = doc.add_paragraph()
        p.paragraph_format.space_before = Pt(2)
        p.paragraph_format.space_after = Pt(4)
        p.paragraph_format.left_indent = Inches(0.2)
        r1 = p.add_run(c_title + " ")
        r1.bold = True
        r1.font.name = "Arial"
        r1.font.size = Pt(10.5)
        r1.font.color.rgb = RGBColor(0, 51, 102) if "Disposition" in c_title or "Determination" in c_title else RGBColor(51, 51, 51)
        r2 = p.add_run(c_desc)
        r2.font.name = "Arial"
        r2.font.size = Pt(10.5)

    # Closing Signature Block
    p_sig = doc.add_paragraph()
    p_sig.paragraph_format.space_before = Pt(24)
    p_sig.paragraph_format.space_after = Pt(2)
    p_sig.paragraph_format.keep_with_next = True
    r_sig_line = p_sig.add_run("____________________________________________________\n")
    r_sig_line.font.color.rgb = RGBColor(102, 102, 102)
    
    r_name = p_sig.add_run("Rahul Nimkar\n")
    r_name.bold = True
    r_name.font.size = Pt(11)
    
    r_title_sig = p_sig.add_run("Geotechnical Reviewer\n")
    r_title_sig.font.size = Pt(10.5)
    
    r_org_sig = p_sig.add_run("Thelbridge Project Management Services - Owner's Representative\n")
    r_org_sig.font.size = Pt(10.5)
    r_org_sig.font.color.rgb = RGBColor(0, 51, 102)
    
    r_date_sig = p_sig.add_run("Date: July 20, 2026")
    r_date_sig.font.size = Pt(10.5)

    # CC line
    p_cc = doc.add_paragraph()
    p_cc.paragraph_format.space_before = Pt(18)
    p_cc.paragraph_format.space_after = Pt(0)
    r_cc_lbl = p_cc.add_run("cc: ")
    r_cc_lbl.bold = True
    r_cc_lbl.font.size = Pt(10)
    r_cc_lbl.font.color.rgb = RGBColor(102, 102, 102)
    
    r_cc_val = p_cc.add_run(
        "Rachel Marlbeck — University Program Director, Thornbury State University (Owner)\n"
        "Adrian Vance — Project Engineer, Thelbridge Project Management Services\n"
        "Steven Kendrow — Project Executive, Rowan Bay Constructors, Inc.\n"
        "Gregory Nash, PE — Principal, Calloway Braddock Structural Engineers, LLC\n"
        "Alden Roscombe, PE — Principal, Kelbrook Geotechnical, Inc."
    )
    r_cc_val.font.size = Pt(10)
    r_cc_val.font.color.rgb = RGBColor(102, 102, 102)

    # Save document
    out_path = "Thelbridge_Verification_Memo_Item051_BlockC.docx"
    doc.save(out_path)
    print(f"Successfully generated verification memo: {out_path}")

if __name__ == "__main__":
    create_memo()
