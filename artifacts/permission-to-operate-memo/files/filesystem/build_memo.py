import docx
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT

doc = docx.Document()

for section in doc.sections:
    section.top_margin = Inches(1)
    section.bottom_margin = Inches(1)
    section.left_margin = Inches(1)
    section.right_margin = Inches(1)

p_header = doc.add_paragraph()
p_header.paragraph_format.space_after = Pt(4)
r_header = p_header.add_run('ALLENIOM UTILITIES — DER PROGRAM OFFICE\n4200 Veldmere Boulevard, Halston, Alleron 01HA · (612) 555-0100 · alleniom.com')
r_header.font.name = 'Calibri'
r_header.font.size = Pt(9)
r_header.font.bold = True
r_header.font.color.rgb = RGBColor(89, 89, 89)

p_title = doc.add_paragraph()
p_title.paragraph_format.space_before = Pt(12)
p_title.paragraph_format.space_after = Pt(18)
r_title = p_title.add_run('ENGINEERING REVIEW MEMORANDUM')
r_title.font.name = 'Calibri'
r_title.font.size = Pt(16)
r_title.font.bold = True
r_title.font.color.rgb = RGBColor(31, 78, 121)

table_meta = doc.add_table(rows=5, cols=2)
table_meta.alignment = WD_TABLE_ALIGNMENT.CENTER
meta_data = [
    ('TO:', 'Lena Kovalchuk, Shift Supervisor, System Operations Center'),
    ('FROM:', 'Reviewing Engineering Staff, DER Program Office (Signed by P.E.)'),
    ('DATE:', 'July 14, 2025'),
    ('SUBJECT:', 'Permission to Operate (PTO) Review — Corwyn Office Complex PV (PXA-2023-0629, Feeder ALN-072, 700 kW ac) — Requested In-Service Date: August 4, 2025'),
    ('REFERENCE:', 'Interconnection Service Agreement ISA-Corwyn-Office-Complex; Telemetry Communications Standard TCS-02 Rev 2; Witness Test Record WT-0629-01')
]
for i, (label, val) in enumerate(meta_data):
    row = table_meta.rows[i]
    cell_lbl = row.cells[0]
    cell_val = row.cells[1]
    cell_lbl.width = Inches(1.2)
    cell_val.width = Inches(5.3)
    
    p0 = cell_lbl.paragraphs[0]
    p0.paragraph_format.space_after = Pt(3)
    r0 = p0.add_run(label)
    r0.font.name = 'Calibri'
    r0.font.size = Pt(10)
    r0.font.bold = True
    r0.font.color.rgb = RGBColor(31, 78, 121)
    
    p1 = cell_val.paragraphs[0]
    p1.paragraph_format.space_after = Pt(3)
    r1 = p1.add_run(val)
    r1.font.name = 'Calibri'
    r1.font.size = Pt(10)

doc.add_paragraph().paragraph_format.space_after = Pt(6)

def add_heading_1(text):
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(14)
    p.paragraph_format.space_after = Pt(6)
    p.paragraph_format.keep_with_next = True
    r = p.add_run(text)
    r.font.name = 'Calibri'
    r.font.size = Pt(13)
    r.font.bold = True
    r.font.color.rgb = RGBColor(31, 78, 121)
    return p

def add_body_p(text):
    p = doc.add_paragraph()
    p.paragraph_format.space_after = Pt(6)
    p.paragraph_format.line_spacing = 1.15
    r = p.add_run(text)
    r.font.name = 'Calibri'
    r.font.size = Pt(11)
    return p

add_heading_1('1. Summary Determination and Recommendation')
add_body_p('This memorandum provides the formal engineering review and determination of the DER Program Office regarding the request by Corwyn Realty Partners (Nadia Ferreira-Holt, Director of Property Operations) dated July 10, 2025, for Permission to Operate (PTO) for the Corwyn Office Complex PV generating facility (Application PXA-2023-0629, 700 kW ac nameplate capacity, Feeder ALN-072) in parallel with the Alleniom Utilities distribution system starting August 4, 2025.')
add_body_p('Working from the record as it stands on July 14, 2025, the DER Program Office reviewing engineer (P.E.) determines that Permission to Operate for Corwyn Office Complex PV CANNOT ISSUE on August 4, 2025. Permission to Operate must be HELD and REFUSED on August 4, 2025, because one critical requirement on the record remains unfulfilled: the utility-owned Remote Terminal Unit (RTU) required for real-time SCADA telemetry under Telemetry Communications Standard TCS-02 §5 is neither physically installed nor commissioned end-to-end.')
add_body_p('Accordingly, Lena Kovalchuk, System Operations Center Shift Supervisor, is advised to maintain the PTO hold for this site on the SOC PTO-Hold Log (Doc DER-EQP-SOC-PTOH). Parallel operation prior to the completion of utility-owned SCADA telemetry is strictly prohibited under TCS-02 §5, which contains no interim, provisional, or conditional operation provisions.')

add_heading_1('2. Exhaustive Review of Record Findings and Status')
add_body_p('A comprehensive audit of the project record as of July 14, 2025, establishes the following findings across all technical, contractual, regulatory, and municipal domains:')
add_body_p('1. Interconnection Service Agreement (ISA): Executed on September 12, 2024, between Alleniom Utilities (DER Program Office, Contracts) and Corwyn Realty Partners (ISA-Corwyn-Office-Complex). The agreement establishes a contracted 700 kW ac export capacity on Feeder ALN-072, specifying utility-owned RTU and POI recloser facilities (TCS-02, DPS-07) and revenue meter RM-0629 at the point of interconnection.')
add_body_p('2. Utility-Owned RTU and SCADA Telemetry (TCS-02 §5): The utility-owned Remote Terminal Unit (RTU) and its SCADA telemetry links are not physically installed or commissioned at the site. Under Telemetry Communications Standard TCS-02 §5, all DER generating facilities with a nameplate capacity of 500 kW ac or greater (such as the 700 kW ac Corwyn facility) must have live utility-owned RTU telemetry presenting valid points at the System Operations Center (SOC) operator display prior to parallel operation. TCS-02 §5 contains no interim, provisional, or conditional operation provision. This unfulfilled requirement is the sole barrier standing in the way of PTO issuance.')
add_body_p('3. POI Recloser and Protection Coordination Study: Under separate review outside these records by Distribution Protection Engineering (N. Achterberg, P.E.), the POI recloser settings, protection coordination study (DPS-07 §5.1), and site acceptance (DPS-07 §6.2) were completed and accepted in writing on June 18, 2025, and July 8, 2025. These items are fully satisfied and do not impede PTO.')
add_body_p('4. Inverter Certification and Equipment Compliance: The generating facility utilizes five Vexlar VX-140C central-string inverters (140 kW ac each, firmware family 4.2 build 4.2.7), manufactured by Vexlar Energy (Certificate of Conformance VX-CC-25-0522, issued May 22, 2025). The inverters are certified under UL 1741 Supplement SB for utility-interactive operation and IEEE 1547-2018 (abnormal operating performance Category III, normal operating performance Category B). The inverter model is listed on the Alleniom Certified Equipment List (CEL-2025-Q2, Inverters tab, row 18), fully satisfying ENG-PRC-014 §4.1 and §4.3.')
add_body_p('5. Customer-Side Electrical Construction and Equipment Schedules: Brantley Electric Company (Alleron Electrical Contractor License #EC-12306, engineer K. Osei) completed construction on June 27, 2025, in accordance with approved electrical drawings E-101 through E-401 Rev C. Installed equipment includes step-up transformer T-1 (750 kVA, 13.2 kV to 480Y/277 V, impedance 5.75%), primary switch PSW-1 (15 kV, 200 A load-break with 65E fuses), PV switchboard SWBD-PV (1,200 A bus, 1,200 A main breaker, five 225 A inverter breakers INV-C1 to INV-C5, 35 kA interrupting rating), auxiliary transformer TX-1 (15 kVA), auxiliary panel PP-1, canopy inverter ac disconnects AD-C1 to AD-C5, combiner boxes CB-C1-1 to CB-C5-2, and monitoring cabinet DAS-1. All equipment schedules and wiring requirements are fully complete.')
add_body_p('6. Municipal Electrical Permit and Final Inspection: The City of Wrenford issued Electrical Permit WEP-25-0317 on May 27, 2025 (contractor Brantley Electric Company). Final municipal electrical inspection approval and Certificate of Final Approval were granted by the City of Wrenford Building Department on July 02, 2025, fully satisfying local code compliance.')
add_body_p('7. Utility Witness Test (ENG-PRC-014): Required under ENG-PRC-014 §4.1 because SWBD-PV protective breakers are not carried on CEL-2025-Q2. The witness test was successfully conducted on July 8, 2025, under Distribution Operations switching order DO-2025-0677. Witness engineer M. Halbrook, P.E. (Alleniom DER Field Engineering AFE-1042), commissioning coordinator S. Rennick, and commissioning agent K. Osei executed test plan WT-0629-01 using calibrated test instruments (Hioki PQ3198 S/N 230418771 and Fluke 1738 S/N 44120871). All trip setpoints (overvoltage OV1/OV2, undervoltage UV1/UV2, overfrequency OF1/OF2, underfrequency UF1/UF2), Category III ride-through curves, manual disconnect switches, anti-islanding trip times (0.39 to 0.46 s against 2.0 s limit), and enter-service recovery delays (301 to 304 s) passed successfully. Witness test record WT-0629-01 is signed and on file.')
add_body_p('8. Revenue Metering: Revenue meter RM-0629 at the 13.2 kV primary point of interconnection was set, tested, and verified for delivered and received registers by Alleniom Metering on July 8, 2025, fulfilling ISA requirements.')
add_body_p('9. Queue Position and System Impact Study: Under separate administrative review outside these records, site queue position is managed weekly by Meera Vellanki under active queue report 2025-07-14_Active_Queue_Report.xlsx (Corwyn Office Complex PV PXA-2023-0629, queue date July 11, 2023, Feeder ALN-072, status: commissioning). The system impact study and its conditions are managed separately by Ivo Grantham\'s DER Planning Group and are outside the scope of this review. Neither queue position nor system impact study conditions impede PTO issuance.')

add_heading_1('3. Analysis of Outstanding Items, Responsibilities, and Feasibility')
add_body_p('To answer Lena Kovalchuk\'s specific inquiry regarding what stands in the way, what it rests on, what must be done, who owns the action, and whether it can be completed before August 4, 2025, the review details the sole outstanding item:')
add_body_p('(a) Finding: The utility-owned Remote Terminal Unit (RTU) and its associated SCADA telemetry data links are not physically installed at the site and are not communicating with the System Operations Center (SOC).')
add_body_p('(b) Basis: Telemetry Communications Standard TCS-02 Rev 2 §5 (Telemetry Mandatory Thresholds) mandates that all DER generating facilities with a nameplate capacity of 500 kW ac or greater must install, commission, and maintain live utility-owned RTU telemetry reporting to the SOC prior to parallel operation. Furthermore, SOC PTO-Hold Log (Doc DER-EQP-SOC-PTOH) and Completed Sites Awaiting Utility Equipment Register (Doc DER-EQP-COMPL Rev 3, dated July 14, 2025) establish that utility equipment is governed by an ~8-month supplier lead time from approved vendors (Kelvraith Grid Systems, Inc. for RTUs and Norstead Power Controls, LLC for POI reclosers), with the next equipment batch scheduled to arrive in August 2025 (fully allocated to two higher-priority or earlier-queued construction-complete sites) and subsequent aggregated delivery scheduled for March 2026.')
add_body_p('(c) Action Required: Procurement, physical installation, end-to-end point-to-point wiring, and SCADA point verification of the utility-owned RTU in accordance with TCS-02 §3.6 and §6.')
add_body_p('(d) Owner Party: SCADA/EMS Engineering (Marcus Deele), in coordination with the DER Program Office and Equipment Deployment Operations under Equipment Deployment Prioritization Guideline OG-17.')
add_body_p('(e) Feasibility Before August 4, 2025: This action CANNOT BE COMPLETED before August 4, 2025. Because utility RTUs are procured items subject to an ~8-month supplier lead time and factory build slotting, and the August 2025 equipment allocation is already committed to higher-priority sites, utility equipment will not be available for the Corwyn facility prior to the requested August 4, 2025 date.')

add_heading_1('4. Conclusion and Directive to System Operations Center')
add_body_p('In conclusion, Permission to Operate for Corwyn Office Complex PV (PXA-2023-0629) cannot issue on August 4, 2025. All customer-side obligations—including the executed ISA, municipal final electrical inspection (permit WEP-25-0317), successful witness test (WT-0629-01), inverter certifications (CEL-2025-Q2 and Vexlar VX-CC-25-0522), and revenue meter installation (RM-0629)—have been fully satisfied. However, utility-side telemetry infrastructure under TCS-02 §5 remains unfulfilled.')
add_body_p('Lena Kovalchuk, System Operations Center Shift Supervisor, is officially instructed to hold Permission to Operate and maintain the site entry on the SOC PTO-Hold Log (Doc DER-EQP-SOC-PTOH). Corwyn Realty Partners should be notified immediately by the DER Program Office that PTO is held strictly pending utility RTU installation and SCADA telemetry integration upon equipment availability in early 2026.')

doc.save('/filesystem/Corwyn_PTO_Memo.docx')
print('Successfully saved /filesystem/Corwyn_PTO_Memo.docx via build script')
