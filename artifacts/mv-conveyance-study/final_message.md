# Pacific Crest Space Force Annex — 13.8 kV Site Distribution Conveyance Study (Solicitation FA4610-26-R-0031)

## 1. Explicit Determination & Recommended Conveyance Package

Under the governing contract hierarchy (**PCSFA-IEDS Rev 3 §1.2** > DoD UFC/UFGS > Federal regulations), all seven 13.8 kV medium-voltage circuits (`C01`–`C07`) were evaluated across all 34 required conveyance alternatives (`CEDB`, `UEDB`, `DBC`, `HDD`, `OH` for site items `C01`–`C04`, `C06`–`C07`; `RMC`, `EMT`, `TRAY-EN`, `TRAY-LD` for interior MB-1 item `C05`). The lowest-cost permitted conveyance is recommended for each circuit, yielding a combined Total Project Cost of **$1,389,917.50** (Study Date: September 15, 2026; Midpoint of Construction: August 18, 2027):

| Item | Circuit Description | Recommended Type | Underground Cable (15 kV 133% EPR Al) | Overhead Conductor (ACSR) | Sets | Design Current (A) | Governing Ampacity/Set (A) | Route Length (ft) | Total Project Cost ($) | Cost/LF ($/LF) |
| :--- | :--- | :--- | :--- | :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| **C01** | SS-1 (F1, Bus A) to MB-1 (ER-A) | **CEDB** | 500 kcmil | — | 2 | 640 | 331.5 | 826.9 | $300,110.34 | $362.95 |
| **C02** | SS-1 (F2, Bus B) to MB-1 (ER-B) | **OH** | 500 kcmil (risers) | 336.4 kcmil Linnet | 2 | 560 | 428.0 | 1,430.0 | $257,442.83 | $180.03 |
| **C03** | SS-1 (F3, Bus A) to CUP-1 (South) | **CEDB** | 500 kcmil | — | 1 | 400 | 461.3 | 453.5 | $100,688.46 | $222.05 |
| **C04** | CUP-1 (East) to Lift Station LS-2 | **CEDB** | 250 kcmil | — | 1 | 60 | 277.0 | 1,178.5 | $242,897.14 | $206.10 |
| **C05** | MB-1 Interior: MSG-A to USS-A1 | **RMC** | 250 kcmil | — | 2 | 200 | 160.0 | 400.0 | $210,230.88 | $525.58 |
| **C06** | SS-1 (F4, Bus B) to Gate House GH-1 | **OH** | 250 kcmil (risers) | 1/0 Raven | 1 | 40 | 196.0 | 1,884.3 | $149,035.19 | $79.09 |
| **C07** | CUP-1 (North) to Warehouse W-3 | **CEDB** | 250 kcmil | — | 1 | 120 | 277.0 | 695.4 | $129,512.66 | $186.24 |
| **TOTAL** | **All 7 Circuits** | — | — | — | — | — | — | **6,868.6** | **$1,389,917.50** | — |

---

## 2. Key Engineering Findings, Governing Citations, and Calculated Figures

### 2.1 Electrical & Admissibility Criteria
- **Short-Circuit Minimum Conductor Size (`PCSFA-IEDS Rev 3 §2.4`, `Protective_Device_Settings_Schedule_RevD.xlsx`, `TD-15AL-133 §4.10`):** Available fault currents across `C01`–`C07` range from `14.2 kA` to `16.5 kA` at `0.5 s` clearing time. Because `4/0 AWG` Al EPR withstand is `14.1 kA < 14.2 kA`, **`250 kcmil Al` (`16.6 kA`)** is the minimum permissible underground/building conductor on all seven items.
- **Site Conveyance Admissibility (`PCSFA-IEDS Rev 3 §§4.1–4.3`, `UFC 3-550-01 §§3-11.2.1, 3-11.3.1, 3-11.4.1`):**
  - `UEDB` (unencased conduit) and `DBC` (direct-buried cable) are prohibited for primary distribution on all six site items.
  - Full-run `HDD` is prohibited; HDD is authorized only for road, rail, and drainage-channel crossings (`<= 50 ft` beyond pavement edge, `< 25%` of total run length so no deep-bore ampacity derating applies).
  - `OH` is prohibited inside the `C-101` ADP 2024 Congested Industrial Area (`C01`, `C03`, `C04`, `C07`) and W-3 crane operating area (`C07`). For **`C02`** (routed south of `y = 300` and east of `x = 1150`) and **`C06`** (routed south of `y = 300` at `y = 250`), `OH` is permitted and is strictly less expensive than `CEDB`.
- **Interior MB-1 Conveyance Admissibility (`C05` — `UFC 3-520-01 Table 3-1`, `UFGS 26 20 00 §3.1.6.7`, `PCSFA-IEDS Rev 3 §5.1`, `A-501`):**
  - `EMT` is prohibited above 600 V (`UFGS 26 20 00 §3.1.6.7`).
  - `TRAY-LD` (open ladder tray) is prohibited (`UFC 3-520-01 Table 3-1 Art. 328`).
  - `TRAY-EN` (enclosed solid-bottom tray) requires `18 in` clear vertical ceiling space (`PCSFA-IEDS §5.1`), which is blocked by `MR-2` (`16 in`), `COR-1D` (`14 in` over `40 ft`, exceeding the 3-ft-in-20-ft exception), and `COR-2` (`14 in`) per `A-501`.
  - **`RMC`** (`6 in` required) is the sole permitted conveyance. Because `1 set` of `500 kcmil` in `5 in RGS` (`ID = 5.047 in`, `OD = 1.64 in`) yields a jam ratio of `3.077` inside the prohibited `[2.8, 3.2]` jam zone, `C05` is designed with **`2 sets` of `250 kcmil` in `5 in RGS`** (`2 × 160 A = 320 A >= 200 A`, `SC = 16.6 >= 15.8 kA`, `jam = 3.63`, `fill = 22.8%`), routed through `MR-2` clear of the `IT-1` SCIF `10 ft` keep-out (`[1240..1360, 710..810]`) with pull box `PB-C05-1` at `(1280, 695)`.

### 2.2 Site Routing, Shared Infrastructure, Geotech, and Pulling Verification
- **Shared `C04` + `C07` Corridor:** `C04` and `C07` share a `2×2` `5 in` ductbank from `x = 750` to `x = 1030`, a shared `50 ft` `MISSION-DR` HDD crossing (`90 in` cover, clearing `W-12` at `56 in` depth per `SUE-24-0117` by `> 18 in`), and two shared manholes (`MH-C04C07-1` at `(850, 1060)` and `MH-C04C07-2` at `(1030, 1060)`, both `>= 200 ft` from fueling point `FP-1 (640, 950)` per `UFC 3-550-01 §3-11.5.5`).
- **Rail & Channel Crossings:** `C07` turns north at `x = 1030` (`28 ft` east of the active `RR-SPUR-2` bumper post per `RFI-03`), avoiding any rail crossing. `C04` crosses `DC-1` and its `25 ft` USACE Section 404 buffer (`x = 1575..1665`) via a `100 ft` HDD bore at `120 in` cover (`x = 1570..1670`).
- **Bus A / Bus B Separation & Clearances:** `C01` (`y >= 640`, Bus A) and `C02` (`y <= 520`, Bus B) maintain `>= 120 ft` horizontal separation (`>> 20 ft` required by `PCSFA-IEDS §4.4`). All routes respect `5 ft` parallel / `18 in` vertical utility clearances (`UFGS 33 71 02 §3.2.1`) and `1 ft/in DBH` retained-tree TPZs (`TS-24-0117`).
- **Cable Pulling (`SUB-33 71 02-07`, `TD-15AL-133`):** Across all 20 pulls of the 7 recommended designs, maximum pulling tension is `990.1 lb` (limits: `4,500 lb` for 250 kcmil, `9,000 lb` for 500 kcmil), maximum sidewall bearing pressure is `114.7 lb/ft` (limit: `1,000 lb/ft`), maximum conduit fill is `29.1%` (limit: `40%`), and all jam ratios are `3.21–3.79` (outside `[2.8, 3.2]`).

### 2.3 Estimating Basis, Rates, and Markups (`RFP §01 11 00 ¶¶3.2–3.8`)
- **Labor:** `WD CA20260022 Mod 5` (superseding Attachment J-3 Mod 2 per `29 CFR 1.6`) with `Payroll_Burden_and_Insurance_2026.xlsx` burden (`15.77%`–`20.39%`); P-405 labor units adjusted by `67/80`; `PULL-MV`, `DBC-LAY`, `XARM`, `GUY`, `STRING` adjusted by `0.85`; `STRING` adjusted by `1.414` for ACSR > 4/0.
- **Equipment & Materials:** Owned equipment from `EP 1110-1-8 Vol 7 Region VII (2016)` fuel-adjusted per `§§3.9–3.10` with `FSI-0826-2207`; rentals per `RQ-26-0419`; materials per `Q-2608-114` + waste + BLS PPI `WPU102603` (`444.342 / 482.612 = 0.920702`) on indexed conductors + `9.5%` LA County sales tax.
- **Markups:** `JOOH = 9.5%`, `HOOH = 4.5%`, `Profit = 7.9494%` (`UFC 3-740-05 §11-2.2`), `Bond = 1.2848%` (Sierra Surety Class B graduated × `1.03` for 15 mo = `$15,583.34` on `$1,212,945.60` pre-bond subtotal), `Escalation = 1.019388` (`UFS 3-701-01 Table 4-2`), `Contingency = 5.0%`, `SIOH = 5.7%`, `Area Cost Factor = 1` (no double-counting of LA County locality).

---

## 3. Government-Furnished Document Defects, Risks & Required Actions

Eight defects/inconsistencies in Government-furnished documents are documented in the `Findings` sheet and report, with required actions for the Government / Design-Build team prior to 35% design:
1. **`FND-01` (`C-101` vs. `SUE-24-0117`):** `W-12` water main depth is `56 in` (QL-A), not `72 in` as annotated on `C-101`. *Action:* Base Civil/Design-Build team to update `C-101` and maintain `90 in` HDD cover under `MISSION-DR`.
2. **`FND-02` (`C-101` vs. `TS-24-0117`):** Retained 14-in DBH oak `T-208 (170, 395)` is omitted from `C-101`. *Action:* Add `T-208` and its `14 ft` TPZ to `C-101`; keep `C06` underground riser at `x = 200` (`33.5 ft` clear).
3. **`FND-03` (`Attachment J-3`):** Superseded `CA20260022 Mod 2` is attached to the RFP. *Action:* Contracting Officer to incorporate `CA20260022 Mod 5` via solicitation amendment per `29 CFR 1.6`.
4. **`FND-04` (`Government_Estimate_Template_PCSFA_FY26.xlsx`):** Template applies `ACF = 1.24` on top of local LA County wages/quotes. *Action:* Retain `ACF = 1` per `UFC 3-740-05 §4-2`.
5. **`FND-05`–`FND-07`:** Superseded `Protective_Device_Settings_Schedule_RevC`, `PCSFA-IEDS Rev 2`, and `RFP Amd 0001` remain in workspace folders. *Action:* Remove from design distribution; govern by `Rev D`, `Rev 3`, and `Amd 0002` per `Transmittal T-0117-09`.
6. **`FND-08` (`E-001` / `A-501`):** `1 set 500 kcmil` in `5 in RGS` violates the `[2.8, 3.2]` jam ratio (`3.077`). *Action:* Confirm `2 sets 250 kcmil` in `5 in RGS` on `E-001`/`E-101` at 35% design.

---

## 4. Deliverable File Paths & Verification

- **Deliverable Package:** `/filesystem/final_batch4__electrical_task12_conveyance_study__blind/output/submission.zip` (`61,165 bytes`)
  - `conveyance_study.xlsx` (`57,531 bytes`) — all 11 template sheets (`Items`, `Segments`, `Structures`, `Pulls`, `Alternatives` with live Excel formulas in columns `K`–`U`, `Takeoff` with 647 lines, `LaborRates` with live Excel formulas in column `G`, `EquipmentRates`, `Markups`, `Register` with 27 governing clauses, `Findings` with 8 defects).
  - `conveyance_study_report.md` (`18,566 bytes`) — complete conveyance study report with executive summary, craft/equipment rate tables, per-item labor hours and cost/LF tables for all 34 alternatives, pulling verification table, and Government-furnished document findings.
- **Verification:** `check_deliverables.py` passed (`exit code 0`: all schema, live formula, route continuity, and engineering checks verified). No connected external app records were required or modified.