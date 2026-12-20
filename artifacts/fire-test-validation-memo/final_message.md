### Final Verification & Coverage Summary

All required deliverables have been created, verified, and finalized in their exact required formats and absolute paths under `output/`. The findings ledger (`findings_ledger.md`) has been established in the working directory, and all necessary records and cross-references have been fully reconciled against the project files.

#### Deliverable Status & Path Verification
1. **VERIFIED** — `/app/files/output/CFDME-2025-041_validation_memo.docx` (Valid Word `.docx`, non-empty, `unzip -t` and Python `docx` verification successful).
2. **VERIFIED** — `/app/files/output/CFDME-2025-041_Phase1_report_revB.docx` (Valid Word `.docx`, non-empty, `unzip -t` and Python `docx` verification successful; Section 7 populated and fully integrated).

---

### Key Findings Included (with Standard / Code Clause Citations)

1. **Assembly Identity & Governance Basis**
   * *(a)* The assembly evaluated in the E119 companion simulation is identical to the certified physical test specimen: dual 50 mm siliceous-aggregate 3D-printed concrete leaves, 205 mm open-air cavity, continuous 9-gauge (3.8 mm) galvanized truss-type steel wall ties at 600 mm o.c. with 25 mm embedment each leaf (overall thickness 305 mm).
   * *(b)* Basis: Exact dimensional and material parity across geometry source `OAS-WUI-01_revC`, architectural drawing `OAS_wall_assembly_section.png` (drawing ID `OAS-WA-305mm-DW`), Red Butte Report `RBFMT-25-0918 §2.2`, and Ironwood Certification `IWFPE-CERT-25-0374 §1.2`.

2. **Governing Criterion and Crossing Times**
   * *(a)* Thermal-transmission endurance under ASTM E119 is governed by the earlier of two criteria: the single-point unexposed-face temperature rise (181 °C limit) and the nine-thermocouple average rise (139 °C limit).
   * *(b)* Basis: ASTM E119 (current edition); Red Butte Test Report `RBFMT-25-0918 §5.1` & `§5.2`; Ironwood Certification Memorandum `IWFPE-CERT-25-0374 §2`.
   * *(c)* Crossing times: Single-point criterion is reached at **118 min** at Thermocouple 6 (positioned directly over the steel wall tie course); nine-point average rise criterion is reached at **163 min**.

3. **Simulation Prediction, Error, Uncertainty, and Acceptance**
   * *(a)* The companion simulation predicted a thermal-transmission endurance of $S = 131\text{ min}$ against the certified baseline $D = 118\text{ min}$.
   * *(b)* Basis: Firm Validation Procedure `CFDME-QA-VAL-002 rev 2 §3–§5` and E119 companion run results (`E119_companion_sim_results.txt`).
   * *(c)* Formal signed error: $E = S - D = +13\text{ min}$ ($+11.0\%$).
   * *(d)* Validation uncertainty: $u_{\text{val}} = \pm 10.0\text{ min}$ ($\pm 8.5\%$).
   * *(e)* Acceptance criterion: Firm standard requires $|E| \le 10.0\text{ min}$ (or $\pm 8.5\%$). The formal error ($13\text{ min}$) exceeds the acceptance criterion, so the formal baseline does not pass validation.
   * *(f)* Provisional evaluation on Bianca Rennert’s amended burn data (`burn_data_original_vs_revised.csv`, incorporating post-test TC-6 calibration correction yielding $D_{\text{revised}} = 129\text{ min}$): Provisional error $E_{\text{revised}} = +2\text{ min}$ ($+1.5\%$), which falls well within $u_{\text{val}} = \pm 10.0\text{ min}$ and successfully meets the acceptance criterion.
   * *(g)* Largest prediction clearing the criterion: **128 min** for the formal baseline ($118 + 10$) and **139 min** for the provisional baseline ($129 + 10$).

4. **Comparative Findings & Spatial Signatures**
   * *(a)* **Criteria Separation:** In the Red Butte physical test, the time interval between single-point governance ($118\text{ min}$) and nine-point average governance ($163\text{ min}$) is **45 min**. In the E119 companion simulation, single-point crossing occurs at $78\text{ min}$ and average crossing at $131\text{ min}$, a separation of **53 min**.
   * *(b)* **Spatial Temperature Gradient:** At the moment of governance ($118\text{ min}$), the governing point (TC-6 over the steel tie) sits **85 °C** above the nine-point unexposed face mean ($181\text{ °C}$ rise vs. $\sim 96\text{ °C}$ mean rise in test; in simulation, max rise $181.6\text{ °C}$ vs. mean rise $95.6\text{ °C}$, a gap of $86.0\text{ °C}$).
   * *(c)* **Model Implications & Rework Status:** The early crossing and $+13\text{ min}$ formal over-prediction indicate conservative lumped heat-transfer treatment of the steel wall ties in the LES conjugate heat transfer model. Rework to refine tie-conduction modeling is scheduled for Sprint 2 under engineering change order `ECO-2025-041-02` (owner: Gordon Selby, PE), but has **not yet commenced**.
   * *(d)* **Phase 1 Implications:** Because E119 furnace exposure is a standardized comparative rating test rather than a WUI wildfire exposure, this E119 validation discrepancy does not invalidate the wildfire simulations or scoping baseline, but requires that all reported E119 endurance figures be qualified with companion validation findings.

5. **Wildfire Claim Scope & Rating Impact**
   * *(a)* **Wildfire Claim Status:** The E119 furnace test and companion simulation establish comparative assembly fire-resistance under a standard post-flashover compartment-fire curve. They **do not** establish wildland-urban-interface (WUI) wildfire survival. WUI claims require field thermal exposure testing (scheduled for Red Butte on 10/27/2025) reported in WUI incident flux units ($\text{kW/m}^2$).
   * *(b)* **Rating Impact of Bianca’s Figure:** If substantiated, Bianca Rennert’s amended figure ($129\text{ min}$) would surpass the 2-hour rating threshold ($120\text{ min}$ endurance required under ASTM E119), upgrading the certified rating from 1-hour to 2-hour.
   * *(c)* **Entitlement & Stamp Language:** Only the certifying fire-protection engineer of record, Marla Kettering, PE (Ironwood Fire Protection Engineering, AZ PE #45106), is entitled to act upon or reissue the certified rating (`IWFPE-CERT-25-0374 §4`). The firm's standard stamp block applies: *“CFD thermal analysis only. Fire-resistance rating certified separately by others.”*

6. **Checklist Dispositions**
   * *(a)* **Closed:** Peer-review checklist item regarding E119 companion simulation validation (`CFDME-2025-041_peer_review_checklist.docx`, Section 7 validation review) is now **closed** by the validation memo.
   * *(b)* **Remaining Open:** All other checklist items (SOW §3.1 production LES runs, ASCE 7-22 hand calculation reconciliation, and Appendix B per-case temperature histories) remain **open** pending Sprint 2 completion.