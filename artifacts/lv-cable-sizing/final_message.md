## Low-Voltage Wire Schedule — Building 4210 Consolidated Support Facility (Project P-4210)

### 1. Determination & Executive Summary

The complete low-voltage conductor, equipment grounding conductor (EGC), interior raceway, and underground duct-bank assignment package for all **32 circuits** of Building 4210 (`SE-1`, `F-01`–`F-13`, `B-01`–`B-18`) has been engineered, globally cost-optimized, independently verified from the archive against every active criterion in the data room, and packaged at:

- **`/filesystem/electrical__lv_cable_sizing__blind/output/submission.zip`** (40,688 bytes; 5 top-level deliverables):
  1. `wire_schedule.csv` (8,508 bytes) — 32-circuit wire schedule with all 27 required columns
  2. `E-621_wire_schedule.dxf` (39,092 bytes) — IFC contract sheet `E-621` carrying project number `P-4210`, sheet number `E-621`, abbreviation legend, and all 32 schedule rows in exact 27-column CSV order (`TEXT`/`MTEXT`)
  3. `calc_book.xlsx` (8,671 bytes) — Stored-value workbook with sheets `front_sheet`, `duct_assignment`, and `cost_ledger`
  4. `design_basis.md` (16,227 bytes) — Opening fenced `json` block and complete 8-section engineering basis narrative
  5. `constraint_register.xlsx` (14,609 bytes) — 70 atomic code-compliance rows tracing every engineered requirement and conflict resolution

**Key Verified Design Totals:**
- **Total Installed Package Cost:** **`$150,523.78`** (`$96,849.19` material + `$53,674.59` labor; exact `$0.00` penny reconciliation across `calc_book.xlsx` `cost_ledger`, `front_sheet`, `design_basis.md`, and independent recomputation from vendor and unit-price tables)
- **Total Conductor Footage:** **`40,888 ft`** (`30,251 ft` phase conductors + `10,637 ft` copper EGCs, using 3 phase conductors for 3-phase circuits and 2 phase conductors for 208 V L–L two-wire single-phase circuits per `EDS-26 Rev 4 §5.2`, plus `16 ft` termination allowance per circuit per `EDS-26 Rev 4 §6.2`), qualifying for the **6% campus quantity break** (`>= 38,000 ft` per `Cascadia_Wire_price_list_2026.csv`)
- **Large-Conductor Standardization (`> #1 AWG`):** Exactly **5 distinct sizes** (`4/0`, `300 kcmil`, `400 kcmil`, `500 kcmil`, `600 kcmil`), satisfying `EDS-26 Rev 4 §8.1` (`<= 5` sizes)
- **Compliance:** All 32 circuits satisfy ampacity, `75 °C` termination temperature caps, coupled Neher-McGrath underground duct-bank thermal equilibrium, roof cable-tray solar/grouping/width limits, NEC Table 250.122 + `§250.122(B)` proportional EGC upsizing, interior RSC fill/jam/reference trade-size requirements, and cumulative voltage-drop limits from `T-1` secondary lugs without reset at `K-13`.

---

### 2. Codes of Record, Precedence & Resolved Conflicts

| Topic | Governing Document & Clause | Resolution / Superseded Material Rejected |
|---|---|---|
| **Codes of Record** | `UFC 1-200-01` (01 Sep 2022, Change 4 of 17 Dec 2024; §§1-6.1, 1-6.2, 2-27) & Sheet `G-001` | Adopts **2024 IBC** and **2023 NFPA 70 (NEC)**. |
| **Criteria Precedence** | `NSA-WR_EDS-26_electrical_design_standard_rev4.pdf §1.1`; Sheet `G-001` General Notes | Most restrictive (conservative) requirement governs where two active criteria differ; federal UFCs (`UFC 3-501-01` of 27 Nov 2024; `UFC 3-520-01` of 16 Jan 2025) govern where `EDS-26 Rev 4` is silent. |
| **Installation Standard Revision** | `NSA-WR_EDS-26_electrical_design_standard_rev4.pdf` | Supersedes `NSA-WR_EDS-26_electrical_design_standard_rev2_SUPERSEDED.pdf` in full. |
| **One-Line Diagram Revision** | `E-601_one_line_diagram.dxf` (IFC Rev 0) | Supersedes `E-601_one_line_REV_A_SUPERSEDED.pdf`. |
| **Basis-of-Design Conductors** | Spec `26 05 19`; `Cascadia_Wire_engineering_data_2026.pdf` & `Cascadia_Wire_price_list_2026.csv` | **Cascadia Wire & Cable XHHW-2 (90 °C wet/dry, CU & AA-8000 AL)** is the sole BOD dataset. `Meridian_Cable_building_wire_datasheet.pdf` is not BOD and is excluded. |
| **Ampacity Basis** | `EDS-26 Rev 4 §5.1–§5.4`; `NFPA 70 (2023) §310.14(B)` & `§110.14(C)` | Engineered Neher-McGrath calculation for underground duct banks (`§310.14(B)`), Cascadia solar/tray model for `CT-R1`, and Cascadia `90 °C` raceway ampacities corrected for ambient/CCC and capped at `75 °C` equipment terminations (`§110.14(C)`). |

---

### 3. Environmental Parameters & Provenance

| Parameter | Value | Unit | Governing Source & Clause |
|---|---:|---|---|
| Outdoor Design Dry-Bulb (`outdoor_design_dry_bulb_c`) | `42` | °C | `NOAA_daily_normals_1991-2020_USW00003145.csv` (peak `DLY-TMAX-NORMAL = 106.8 °F = 41.56 °C`, rounded up to `42 °C` per `EDS-26 Rev 4 §5.4`) |
| Roof Ambient (`roof_ambient_c`) | `46` | °C | `EDS-26 Rev 4 §5.4` (`42 °C + 4 K = 46 °C`), corroborated by `M-501-C` |
| Earth Ambient (`earth_ambient_c`) | `27.45` | °C | `NOAA_daily_normals_1991-2020_USW00003145.csv` (annual mean `DLY-TAVG-NORMAL = 76.00 °F = 24.45 °C`) `+ 3 K` per `EDS-26 Rev 4 §5.3.2` |
| Interior Ambients | `30` / `35` / `40` | °C | `M-501-C` ambient coordination memo & `P-4210_connected_load_schedule.xlsx` |
| Soil / Backfill Thermal Resistivity (`soil_thermal_resistivity_k_m_w`) | `0.60` | K·m/W | `GEO-4210-T_thermal_resistivity_report.pdf §2.2` & Sheet `E-619` General Note (engineered fluidized thermal backfill; native `0.95 K·m/W` SP-SM soil rejected and logged separately on `front_sheet`) |
| Concrete Encasement Resistivity (`encasement_thermal_resistivity_k_m_w`) | `0.85` | K·m/W | `EDS-26 Rev 4 §5.3.1` & `GEO-4210-T` |
| Daily Load Factor (`load_factor`) | `0.75` | — | `EDS-26 Rev 4 §5.3.1` |
| Roof Solar Irradiance (`solar_irradiance_w_m2`) | `1030` | W/m² | `EDS-26 Rev 4 §5.4` (`alpha_s = 0.6`, `h = 14.0 W/(m²·K)`) |
| Termination Allowance (`termination_allowance_ft`) | `16` | ft | `EDS-26 Rev 4 §6.2` (added to DXF plan + vertical rise per circuit) |

---

### 4. Voltage-Drop Budget, Duct-Bank Thermal Coupling & Key Sizing Decisions

- **VD Starting Point & Transformer Reset:** Cumulative voltage drop starts at utility transformer **`T-1` secondary lugs** (point of Government ownership per `WRPU_service_availability_letter.pdf` and `UFC 3-501-01 §3-2.7.4.2`) and does **not** reset at interior dry-type transformer `K-13` (`transformer_reset = false`, `EDS-26 Rev 4 §3.2`). All **18 branch circuits** (`B-01`–`B-10` on `LP-1`, `B-11`–`B-15` on `MCC-1`, `B-16`–`B-18` on `DP-3`) inherit upstream feeder voltage drop.
- **Achieved Feeder-Chain Voltage Drops (Limit `<= 3.00%`):**
  - `SE-1` (`T-1` → `MSB-1`): **1.04%**
  - `DP-2` chain (`SE-1` + `F-02`): **1.41%**
  - `MCC-1` chain (`SE-1` + `F-01`): **2.58%** (max branch cumulative `B-15` = **3.77%** `<= 5.00%`)
  - `DP-3` chain (`SE-1` + `F-05`, Bldg 4212): **2.58%** (max branch cumulative `B-17` = **4.93%** `<= 5.00%`)
  - `LP-1` chain (`SE-1` + `F-02` + `F-06` + `F-07`): **2.77%** (max branch cumulative `B-06`/`B-09` = **4.86%** `<= 5.00%`)
  - `F-10` chain (`SE-1` + `F-10`): **2.78%**
  - **Fire Pump `F-03`** (`1×#2 CU` in `2"` RSC, `NFPA 70 §695.7`): **1.41%** FL cumulative (`<= 5.00%`), **3.09%** LR starting cumulative at `543 A` (`<= 15.00%`).
- **Duct Bank DB-1 (`E-619`, 10 of 12 ducts available; `D11` & `D12` reserved):**
  - `SE-1`: **`6 × 500 kcmil CU`** (EGC `4/0 CU`) in **`D1, D2, D3, D5, D9, D10`** → `366.98 A/set × 6 = 2,201.9 A >= 2,000 A`, `1.04%` VD. Leaves central buffer ducts `D6, D7` unoccupied to minimize core mutual heating and preserves upstream VD budget for all downstream circuits.
  - `F-10`: **`2 × 500 kcmil AL`** (EGC `#1 CU`) in **`D4, D8`** (outer right column, maximally separated from `SE-1`) → `300.2 A/set × 2 = 600.4 A >= 600 A`, `2.78%` cumulative VD.
  - **DB-1 Max Mutual Heating Rise:** **`27.59 K`**.
- **Duct Bank DB-2 (`E1`–`E4`):** `F-05` (`646 ft` to Bldg 4212 `DP-3`): **`3 × 600 kcmil AL`** (EGC `250 kcmil CU`, proportionally upsized per `NEC 250.122(B)`) in **`E1, E2, E3`** → `336.0 A/set × 3 = 1,008.0 A >= 400 A`, max mutual heating rise **`1.59 K`**, VD `1.54%` (cumulative `2.58%`).
- **Roof Cable Tray `CT-R1` (`F-04`, `F-08`, `F-12`, `F-13`):** `N_ccc = 18` at `46 °C` and `1030 W/m²`; `F-04` & `F-12` = `2×4/0 AL` (`343.9 A >= 310 A`), `F-08` & `F-13` = `1×4/0 AL` (`171.9 A >= 151.2 A`); total cable OD sum **`12.206 in <= 16.200 in`** (`90%` of `18 in` tray width).
- **Material & Raceway Rules:** Copper on all conductors `<= #6 AWG`, all EGCs, and fire pump `F-03`; AA-8000 aluminum on cost-optimal `>= #3 AWG` feeders/branches; Cascadia reference RSC trade sizes on all interior raceways (`<= 40%` fill, 3-conductor jam ratio outside `2.8–3.2`).

---

### 5. Exact Cost Ledger (`calc_book.xlsx` `cost_ledger` & `design_basis.md`)

| Line | Quantity | Unit | Material (USD) | Labor (USD) | Amount (USD) |
|---|---:|---|---:|---:|---:|
| Phase conductors (XHHW-2 CU/AL) | 30,251 | ft | 60,313.06 | 20,322.85 | 80,635.91 |
| Equipment grounding conductors (CU) | 10,637 | ft | 14,521.82 | 4,136.93 | 18,658.75 |
| Campus quantity break (`6% >= 38,000 ft`) | 40,888 | ft | -4,490.09 | -1,467.59 | -5,957.68 |
| Terminations (all sets, both ends) | 90 | set-end | 5,098.32 | 4,498.88 | 9,597.20 |
| Interior raceway (RSC conduit) | 4,257 | ft | 21,406.08 | 26,183.52 | 47,589.60 |
| **Total** | | | **$96,849.19** | **$53,674.59** | **$150,523.78** |

- Net Conductors (`$80,635.91 + $18,658.75 - $5,957.68`): **`$93,336.98`**
- Terminations: **`$9,597.20`**
- Interior Raceway: **`$47,589.60`**
- Sum check: `$93,336.98 + $9,597.20 + $47,589.60 = $150,523.78` == `$96,849.19 + $53,674.59 = $150,523.78` (`$0.00` discrepancy).

---

### 6. Deliverable Paths & Verification Summary

- **Deliverable Archive:** `/filesystem/electrical__lv_cable_sizing__blind/output/submission.zip`
  - Top-level members: `wire_schedule.csv`, `E-621_wire_schedule.dxf`, `calc_book.xlsx`, `design_basis.md`, `constraint_register.xlsx`
- **Build & Verification Scripts:** `/filesystem/electrical__lv_cable_sizing__blind/{project_data.py, solve_design.py, build_deliverables.py, check_deliverables.py}`
- **Verification Result:** `check_deliverables.py` executed against `output/submission.zip` and raw `project/` sources — **PASS (exit code 0, zero failures)** across schema, DXF 27-column order, stored workbook values, cross-file penny reconciliation, coupled Neher-McGrath DB-1/DB-2 thermal physics, `CT-R1` roof tray thermal/fill physics, EGC `250.122(B)`, RSC fill/jam, cumulative voltage-drop chains (including fire pump LR), 5-size standardization cap, and 70-row atomic register integrity.