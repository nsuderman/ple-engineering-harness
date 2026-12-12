# Pacific Crest Space Force Annex (PCSFA) — 13.8 kV Site Distribution Conveyance Study (FA4610-26-R-0031)

## 1. Determination & Recommended Conveyances (All 7 Circuits)

The complete 35% pre-design conveyance study for all seven 13.8 kV circuits (`C01`–`C07`) has been completed in accordance with **RFP Section 01 11 00 Amd 0002**, **PCSFA-IEDS Rev 3 (2026-05-01)**, **UFC 3-501-01 / 3-520-01 / 3-550-01 / 3-740-05**, **UFS 3-701-01**, **UFGS 26 20 00 / 33 71 01 / 33 71 02**, **29 CFR 1926 Subpart P**, and **29 CFR 1.6(c)(2)(ii)(A)**. All 7 recommended designs pass 100% of spatial, utility-clearance, tree-TPZ, ampacity, short-circuit, and cable-pulling checks (`0` violations).

| Item | Circuit / Route | Recommended Type | Cable / ACSR | Sets | Design Current (A) | Governing Ampacity / Set (A) | Route Length (ft) | Total Project Cost (USD) | Cost / LF (USD/LF) |
| :--- | :--- | :---: | :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| **C01** | SS-1 F1 `(280,640)` → MB-1 MSG-A `(1100,730)` | **CEDB** | `500 kcmil` XLPE Al | 2 | 640 | 331.5 | 857.3 | **$301,415.57** | $351.59 |
| **C02** | SS-1 F2 `(280,520)` → MB-1 MSG-B `(1330,420)` | **OH** | `336.4 ACSR` + `500 kcmil` UG risers | 2 | 560 | 331.5 | 1,510.0 | **$276,217.35** | $182.93 |
| **C03** | SS-1 F3 `(240,700)` → CUP-1 SWG-C1 South `(440,960)` | **CEDB** | `500 kcmil` XLPE Al | 1 | 400 | 490.1 | 502.4 | **$109,597.28** | $218.15 |
| **C04** | CUP-1 CF-2 `(600,1005)` → TX-LS2 `(1760,1160)` | **CEDB** | `250 kcmil` XLPE Al | 1 | 60 | 330.5 | 1,315.0 | **$301,092.09** | $228.97 |
| **C05** | MB-1 MSG-A `(1130,730)` → USS-A1 `(1440,640)` | **RMC** | `250 kcmil` XLPE Al in `5 in` RGS | 2 | 200 | 160.0 | 400.0 | **$208,764.29** | $521.91 |
| **C06** | SS-1 F4 `(180,480)` → TX-GH1 `(1800,130)` | **OH** | `1/0 ACSR` + `250 kcmil` UG risers | 1 | 40 | 196.0 | 1,993.7 | **$162,573.89** | $81.54 |
| **C07** | CUP-1 CF-1 `(470,1060)` → TX-W3 `(1030,1180)` | **CEDB** | `250 kcmil` XLPE Al | 1 | 120 | 330.5 | 680.0 | **$137,296.30** | $201.91 |
| **Total** | **7 Recommended Circuits** | — | — | — | — | — | **7,258.4** | **$1,496,956.77** | **$206.24** |

## 2. Key Engineering & Cost Basis Findings

- **Admissibility & Governing Clauses:**
  - `UEDB` and `DBC` are inadmissible for all six site circuits (`C01`–`C04`, `C06`, `C07`) under **PCSFA-IEDS Rev 3 §4.1** / **UFC 3-550-01 §3-11.2.2**.
  - `OH` is inadmissible for `C01`, `C03`, `C04`, and `C07` (terminals inside `AREA-CONGESTED` or facility restrictions per **PCSFA-IEDS Rev 3 §4.1**), but **admissible** for `C02` (`MSG-B` at `(1330,420)` is outside `AREA-CONGESTED`, saving `~$74k` direct cost vs. `CEDB`) and `C06` (saving `>$150k` vs. `CEDB`).
  - For `C05` (interior MB-1), `EMT` and `TRAY-LD` are prohibited for `>600 V` (**PCSFA-IEDS Rev 3 §5.1**, **UFC 3-520-01 Table 3-1**), and `TRAY-EN` (`18 in` required clearance) is inadmissible because **A-501 Rev 1** shows `16 in` clear ceiling height in `MR-2` and `14 in` in `COR-1D`/`COR-2`; **RMC** (`6 in` required) is the sole admissible conveyance, routed via `ER-A → MR-2 → MR-1` to avoid the `10 ft` SCIF keep-out around `IT-1`.
- **HDD Crossings & Cable Pulling:**
  - All HDD bores extending `>10 ft` outside pavement (`C01` Seg 2, `C04` Seg 2 & Seg 5, `C07` Seg 2) are designed at **`120 in` cover** per **PCSFA-IEDS Rev 3 §4.7** (clearing `W-12` by `>= 51 in >= 12 in`) and priced with the **+15% deep-bore surcharge** (`>96 in`) under **ADD-26-311 Condition 3**, with HDPE SDR 11 conduit included in `SUB-HDD` (no double-counting).
  - Cable pulling calculations enforce **SUB-33 71 02-07** (`SWBP <= 600 lb/ft`, jam ratio outside `2.8–3.2`) and **TD-15AL-133 Rev 3** (`<= 40%` fill in ductbank, `<= 30%` fill in HDD), using `HDPE-5` (`ID = 4.551 in`) as governing conduit on `C04 P1`, `C04 P3`, and `C07 P1`.
- **Cost Estimating Basis & Markups (Live Excel Formulas):**
  - **Labor:** **CA20260022 Mod 5 (2026-08-06)** (governs over Attachment J-3 Mod 2 under **29 CFR 1.6(c)(2)(ii)(A)**) + **Payroll Burden 2026** applied to base wages only (`FICA 7.65%`, `FUTA 0.60%`, `CA_SUI 3.40%`, Workers' Comp `7538 = 8.74%`, `5190 = 4.12%`, `6218 = 7.35%`); `PULL-MV-L` (`0.214 MH/LF`) applied for `250 kcmil` and larger.
  - **Equipment:** **EP 1110-1-8 Vol 7 Region VII (2016)** fuel/FOG-adjusted per **FSI-0826-2207** (`$5.12/gal` gas, `$4.38/gal` off-road diesel) + **RQ-26-0419** rentals.
  - **Materials:** **Q-2608-114** verbatim 46-line unit prices, waste allowances, **BLS PPI WPU102603** indexation (`494.096 / 482.612 = 1.023796` on `(I)` items), and `9.5%` Los Angeles County sales tax.
  - **Markups:** `JOOH = 9.5%`, `HOOH = 4.5%`, `Profit = 7.9494%` (UFC 3-740-05 Weighted Guidelines), `Bond = 1.2665%` (Sierra Surety Class B graduated schedule on the `$1,306,591.50` 7-circuit sum, `+3%` for 15-month duration), `Escalation = 1.019388` (UFS 3-701-01 `2026-09-15` to `2027-08-18`), `Contingency = 5.0%`, `SIOH = 5.7%`, `Area Cost Factor = 1.0`.
- **Government-Furnished Document Defects Reported (`Findings` sheet, `F-01`–`F-07`):**
  - Includes **F-03** (`GEO-24-0117 Table 2` misclassifies `B-7` and `B-10` as OSHA Type B despite granular sand/silty sand and shallow groundwater at `4.0 ft` / `3.0 ft`, violating **29 CFR 1926 Subpart P App A**), **F-06** (`Attachment J-3` binds obsolete `CA20260022 Mod 2` instead of `Mod 5`), plus discrepancies in `Protective_Device_Settings_Schedule`, `E-001`, `C-101`, `A-501`, and `Thermal_Resistivity_Field_Tests`.

## 3. Delivered Files

- **Primary Deliverable Archive:** `/filesystem/final_batch4__electrical_task12_conveyance_study__blind/output/submission.zip` (`56,583` bytes) containing at zip root:
  1. `conveyance_study.xlsx` (`54,571` bytes) — all 11 template sheets (`Items`, `Segments`, `Structures`, `Pulls`, `Alternatives`, `Takeoff`, `LaborRates`, `EquipmentRates`, `Markups`, `Register` [36 binding rows], `Findings` [7 rows]) with live Excel formulas in `Alternatives` (`544` formula cells) and `LaborRates` (`9` formula cells).
  2. `conveyance_study_report.md` (`13,244` bytes) — complete per-item engineering recommendations, labor hours, rates, and cost-per-LF comparison tables.
- **Unfinished items:** None — all 14/14 deliverable requirements are complete and verified (`check_deliverables.py`: `ALL CHECKS PASSED`).