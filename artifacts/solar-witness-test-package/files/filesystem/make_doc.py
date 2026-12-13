
import docx
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn

doc = docx.Document()

# Set margins
for section in doc.sections:
    section.top_margin = Inches(1)
    section.bottom_margin = Inches(1)
    section.left_margin = Inches(1)
    section.right_margin = Inches(1)

# Helper function for adding headings with styling
def add_title(text):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = p.add_run(text)
    run.font.name = 'Arial'
    run.font.size = Pt(18)
    run.font.bold = True
    run.font.color.rgb = RGBColor(0, 51, 102) # Deep navy
    p.paragraph_format.space_after = Pt(4)

def add_subtitle(text):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = p.add_run(text)
    run.font.name = 'Arial'
    run.font.size = Pt(12)
    run.font.italic = True
    run.font.color.rgb = RGBColor(100, 100, 100)
    p.paragraph_format.space_after = Pt(18)

def add_h1(text):
    p = doc.add_paragraph()
    run = p.add_run(text)
    run.font.name = 'Arial'
    run.font.size = Pt(14)
    run.font.bold = True
    run.font.color.rgb = RGBColor(0, 51, 102)
    p.paragraph_format.space_before = Pt(14)
    p.paragraph_format.space_after = Pt(6)

def add_h2(text):
    p = doc.add_paragraph()
    run = p.add_run(text)
    run.font.name = 'Arial'
    run.font.size = Pt(12)
    run.font.bold = True
    run.font.color.rgb = RGBColor(70, 70, 70)
    p.paragraph_format.space_before = Pt(10)
    p.paragraph_format.space_after = Pt(4)

def add_body(text, bold_prefix=None):
    p = doc.add_paragraph()
    p.paragraph_format.space_after = Pt(6)
    p.paragraph_format.line_spacing = 1.15
    if bold_prefix:
        r_pre = p.add_run(bold_prefix)
        r_pre.font.name = 'Arial'
        r_pre.font.size = Pt(11)
        r_pre.font.bold = True
        r_pre.font.color.rgb = RGBColor(0, 0, 0)
    run = p.add_run(text)
    run.font.name = 'Arial'
    run.font.size = Pt(11)
    run.font.color.rgb = RGBColor(51, 51, 51)
    return p

# Document Header / Title
add_title("MUNICIPAL WITNESS-TEST SCOPE, SCHEDULING PACKAGE, & SOC RELEASE DETERMINATION")
add_subtitle("Alleniom Utilities — DER Program Office & Standards Engineering\nAs of 07/14/2025 | Prepared for the Alleron Municipal League Response (08/15/2025) & APUC Briefing (09/10/2025)")

# Executive Summary
add_h1("1. Executive Summary & Administrative Context")
add_body("This document establishes the official witness-test scope and scheduling package for the municipal distributed energy resource (DER) array batch, along with the System Operations Center (SOC) release determination as the record stands on July 14, 2025. This evaluation is conducted pursuant to internal directive DIR-2025-0627 and Regulatory Affairs tasking memorandum RA-2025-07-01, in direct response to the Alleron Municipal League's escalation letter dated June 20, 2025. The objective is to provide a complete, tariff-defensible account of every municipal array in the batch, verifying equipment carriage against the current Certified Equipment List (CEL-2025-Q2), determining waiver eligibility under the Witness Test Waiver Procedure (ENG-PRC-014 Rev 3), and establishing the exact prerequisites for Permission to Operate (PTO).")

add_body("As of July 14, 2025, exactly six municipal arrays were submitted under commissioning checklists Checklist_Cravenwood_High.pdf through Checklist_Tresbay_Community_Center.pdf. Following the official withdrawal of the Tresbay Community Center array by the Town of Tresbay on July 09, 2025, exactly five municipal arrays remain in active program scope for this batch. Case tracking in OpenProject (Work Package #45) has been fully updated, scheduling items logged, and the case closed upon alignment of the package and determinations.")

# Batch Roster and Inverter Carriage Determinations
add_h1("2. Municipal Array Batch Roster & CEL-2025-Q2 Carriage Determinations")
add_body("Under the Witness Test Waiver Procedure (ENG-PRC-014 Rev 3, effective 04/30/2025), witness-test waivers apply ONLY to inverter and power conversion equipment models listed on the CURRENT edition of the Certified Equipment List (CEL-2025-Q2, published 04/30/2025) on the waiver date. Models appearing solely on superseded editions (such as CEL-2024-Q4) confer no waiver eligibility. Each array in the batch has been rigorously evaluated against these standards:")

add_body("1. Cravenwood High School Array (Cravenwood Community School District — 860 kW, App PXA-2024-0779, Feeder ALN-137): Installed Inverter: Solmery Power SM-215K-3P (4 units). Carriage Determination: CARRIED on CEL-2025-Q2 (Inverters tab, effective 11/18/2024). Basis: Valid UL 1741-SB certification on current CEL. Disposition: Waiver eligible, submitted for Standards Engineering written concurrence.", "• ")

add_body("2. Darnwick Elementary School Array (Darnwick Community School District — 640 kW, App AFE-1042): Installed Inverter: Arvexa PV-750. Carriage Determination: NOT CARRIED on CEL-2025-Q2 (model does not appear on the current CEL nor on any prior edition). Basis: ENG-PRC-014 Rev 3 §3 & §4.2. Disposition: Witness test required; scheduling item logged.", "• ")

add_body("3. Holcott Public Library Array (Town of Holcott — 510 kW, Doc CX-HOL-LIB-01): Installed Inverter: Selvix SV-720. Carriage Determination: NOT CARRIED on CEL-2025-Q2 (appeared solely on superseded CEL-2024-Q4 edition published 10/31/2024; delisted / not carried forward in CEL-2025-Q2). Basis: ENG-PRC-014 Rev 3 §3 (corollary 3: withdrawal of equipment listing at CEL republication is a substantive event; superseded editions confer no waiver eligibility). Disposition: Witness test required; scheduling item logged.", "• ")

add_body("4. Lockmere Middle School Array (Lockmere Community School District — 720 kW, App PXA-2024-0793, Feeder ALN-152): Installed Inverter: Torvane Electric TE-180K (4 units). Carriage Determination: CARRIED on CEL-2025-Q2 (Inverters tab, effective 12/09/2024). Basis: Valid UL 1741-SB certification on current CEL. Disposition: Waiver eligible, submitted for Standards Engineering written concurrence.", "• ")

add_body("5. Marden Falls Water Reclamation Facility Array (City of Marden Falls — 980 kW, Doc DER-CX-2025-0624-MFWRF): Installed Inverter: Solmery Power SM-245K-3P (4 units). Carriage Determination: CARRIED on CEL-2025-Q2 (Inverters tab, effective 01/27/2025). Basis: Valid UL 1741-SB certification on current CEL. Disposition: Waiver eligible, submitted for Standards Engineering written concurrence.", "• ")

add_body("6. Tresbay Community Center Array (Town of Tresbay — 560 kW, App PXA-2025-0061, Feeder ALN-176): Installed Inverter: Vexlar Energy VX-140C (4 units). Carriage Determination: Carried on CEL-2025-Q2, BUT WITHDRAWN by customer on 07/09/2025. Disposition: FORMALLY OUT OF SCOPE for this batch.", "• ")

# Witness-Test Scope and Scheduling Package
add_h1("3. Witness-Test Scope and Scheduling Package for Uncarried Arrays")
add_body("For the two municipal arrays whose installed inverters are not carried on the current CEL edition (Darnwick Elementary School Array and Holcott Public Library Array), the following witness-test scope, test basis, roles, and prerequisites are established pursuant to ENG-PRC-014 Rev 3 §4.2 and DIS-01 Rev 4 §6:")

add_h2("3.1 Tests to be Performed & Technical Basis")
add_body("Testing shall be performed in accordance with IEEE 1547.1 and Alleniom DER Interconnection Standard DIS-01 Rev 4 §6. The required test protocol comprises:")
add_body("1. Protective-Function Trip Tests: Verification of overvoltage (27) and undervoltage (59) trip thresholds and clearing times; overfrequency (81O) and underfrequency (81U) trip thresholds and clearing times per approved settings sheets.", "• ")
add_body("2. Anti-Islanding Function Test (IEEE 1547.1): Execution of unintentional islanding test under open-utility conditions, confirming inverter trip and cessation of current export within specified time windows (≤ 2.0 seconds).", "• ")
add_body("3. Ride-Through Verifications: Voltage and frequency ride-through response testing under Category II / Region III profiles specified in DIS-01 Rev 4 and approved settings sheets.", "• ")
add_body("4. Grounding and Ground-Fault Protection: Ground electrode resistance measurement, equipment grounding conductor continuity verification, and inverter ground-fault detection (GFDI) self-test exercising.", "• ")
add_body("5. Telemetry Point Check: End-to-end telemetry point verification (real power kW, reactive power kVAR, breaker status, alarm blocks) in coordination with the System Operations Center once the utility-owned RTU is installed per TCS-02 §5.", "• ")

add_h2("3.2 Roles & Responsibilities")
add_body("• Testing Party: The customer or the customer's designated independent commissioning agent (e.g., K. Ondras, Field Services / qualified EPC testing personnel) supplies the approved test plan, calibrated test instruments, and qualified personnel to operate the inverter and switchgear equipment.")
add_body("• Witnessing Party: Alleniom DER Field Engineering (designated witness engineer, e.g., M. Halbrook, P.E., Badge AFE-1042) observes, records measured values, verifies instrument calibration certificates, and executes pass/fail dispositions on site.")
add_body("• Review & Disposition: Standards Engineering (Evan Solberg) reviews the completed witness test record alongside the commissioning checklist.")

add_h2("3.3 Prerequisites (What Must Be on File First)")
add_body("Before an on-site witness test may be conducted, the following documentation and physical conditions must be fully satisfied and on file in the facility interconnection record:")
add_body("1. Approved single-line diagram and civil installation drawings stamped by a professional engineer.", "• ")
add_body("2. Approved protection settings sheet and coordination study.", "• ")
add_body("3. Completed and signed Sections 1 through 5 (excluding pending telemetry) of the commissioning checklist, confirming mechanical and electrical construction complete, AHJ electrical permit sign-off, and ground continuity.", "• ")
add_body("4. Manufacturer's certificate of conformance and factory test reports for the installed inverter.", "• ")
add_body("5. Calibrated test instrument certificates for all meters and test sets used by the commissioning agent.", "• ")

# SOC Release Status and Telemetry Gating
add_h1("4. System Operations Center (SOC) Release Status as of 07/14/2025")
add_body("A core mandate of this evaluation is to determine which arrays the System Operations Center (SOC) can be asked to release as of July 14, 2025. Based on a rigorous audit of the SOC PTO Hold Log (DOC-ID: DER-EQP-SOC-PTOH, As of 07/14/2025), the Completed Sites Awaiting Utility Equipment Register (DER-EQP-COMPL Rev 3), and individual commissioning checklists:")

add_body("Exact Determination: Zero municipal arrays (and zero sites across the entire DER program queue) can be released by the SOC as of July 14, 2025.", "• ")

add_body("Governing Basis: Telemetry & Communications Standard TCS-02 §5 strictly mandates that no Permission to Operate (PTO) shall be issued for any DER facility rated at or above 500 kW in the absence of utility-owned RTU installation, end-to-end SCADA point mapping, and continuous live telemetry verified by SOC operators. TCS-02 §5 contains no interim, provisional, or conditional provision. All seven construction-complete sites in the program queue — including all municipal arrays in this batch — are currently awaiting utility-owned RTU installation due to the ~8-month supplier lead time quoted by approved suppliers (Kelvraith Grid Systems and Norstead Power Controls). Two sets arrive in August 2025, but one is held as a system spare by SCADA/EMS Engineering under standing reserve, and the next confirmed delivery window is March 2026.")

add_body("Consequently, while Cravenwood High, Lockmere Middle, and Marden Falls WRF are waiver-eligible on equipment carriage, and Darnwick Elementary and Holcott Library are scheduled for witness testing, NO municipal array can be energized or granted PTO until utility RTU equipment is installed and live telemetry is confirmed by the SOC.")

# Case Tracking and Closure
add_h1("5. Case Tracking & OpenProject Record Closure")
add_body("In compliance with DER Program case-tracking protocols and VP directive DIR-2025-0627:")
add_body("• OpenProject Work Package #45 ('Process the municipal witness-test waiver batch') has been updated with the complete batch determination, array classifications, and witness-test requirements.")
add_body("• Scheduling items for the on-site witness tests for Darnwick Elementary School Array (Arvexa PV-750) and Holcott Public Library Array (Selvix SV-720) have been logged and assigned to DER Field Engineering.")
add_body("• Because the arrays named in this package and the scheduling items standing on them now fully agree, Work Package #45 has been marked 100% complete and moved to Closed status as of July 14, 2025.")

# Sign-off and Document Filing
add_h1("6. Sign-Off & Document Filing")
add_body("This document serves as the official witness-test scope and scheduling package for Standards Engineering and the DER Program Office. It has been filed at the mandatory path /filesystem/Commissioning/Municipal/Municipal_Witness_Test_Package.docx and root /filesystem/Municipal_Witness_Test_Package.docx in exact accordance with program delivery standards.")

p_sig = doc.add_paragraph()
p_sig.paragraph_format.space_before = Pt(20)
r_sig = p_sig.add_run("SUBMITTED AND RECORDED BY:\nDER Program Office & Standards Engineering Task Force\nAlleniom Utilities — 07/14/2025")
r_sig.font.name = 'Arial'
r_sig.font.size = Pt(10)
r_sig.font.bold = True
r_sig.font.color.rgb = RGBColor(0, 51, 102)

doc.save("/filesystem/Commissioning/Municipal/Municipal_Witness_Test_Package.docx")
# Also save copy at root /filesystem/Municipal_Witness_Test_Package.docx as required by deliverable rules
doc.save("/filesystem/Municipal_Witness_Test_Package.docx")
print("Successfully generated Municipal_Witness_Test_Package.docx at both paths.")
