### Executive Summary & Determination

All three condenser water heat rejection replacement plants for the **Papago Federal Center, Phoenix, Arizona (95% Construction Documents)** — Courthouse Central Utility Plant (**CUP**), Data Annex (**ANNEX**), and Laboratory Wing (**LAB**) — have been selected, simulated using the adopted EnergyPlus reference implementation, optimized for maximum federal Life-Cycle Cost (**LCC**) Net Savings under **10 CFR Part 436** and **EC-01**, sited on the roof mechanical and framing plans, and packaged into **`/filesystem/final_batch4__mechanical_task3_ct_heat_lcc__blind/output/submission.zip`** (94,154 bytes, 8 required files). All 16/16 structural schema checks and all independent physics, geometry, water-chemistry, allocation, electrical, redundancy, acoustic, drift, material, register, and LCCA checks pass with **0 failures** (`check_deliverables.py` exit code 0).

| Plant | Selected Cooling Tower Plant | Material / Eliminator | Total CW Flow (Cell Flow, WFR) | Reset Schedule (`CWSMIN` / `CWSOFFSET`) | Controlled COC (Max / PSI at CWR) | Achieved Design CWS / CWR / Approach | Basic Design LCC (USD) | Selected Design LCC (USD) | **Net Savings (USD)** | Governing Constraint (Relative Margin) |
|---|---|---|---|---|---|---|---|---|---|---|
| **CUP** | **4 × `CTX-0600-S`** (20 hp, 91.7% TEFC, 94 dB) | `SS-304` / `DE-2` (0.002%) | **1,800.0 gpm** (450.0 gpm/cell, WFR 0.750) | **63.75 °F** / **11.50 °F** | **4.14** (max 4.14, PSI 5.60) | 85.36 °F / 98.02 °F / 5.36 °F | $5,894,280 | $5,649,129 | **$245,151** | **`electrical capacity`** (**0.0245**) |
| **ANNEX** | **4 × `CTX-0600-S`** (20 hp, 91.7% TEFC, 94 dB) | `SS-304` / `DE-2` (0.002%) | **1,800.0 gpm** (450.0 gpm/cell, WFR 0.750) | **79.50 °F** / **12.00 °F** | **4.00** (max 4.00, PSI 5.60) | 85.69 °F / 99.38 °F / 5.69 °F | $7,904,490 | $7,648,015 | **$256,476** | **`water allocation`** (**0.0015**) |
| **LAB** | **3 × `CTX-0900-H`** (20 hp, 91.7% TEFC, 93 dB) | `SS-304` / `DE-2` (0.002%) | **2,025.0 gpm** (675.0 gpm/cell, WFR 0.750) | **57.50 °F** / **8.75 °F** | **3.87** (max 3.88, PSI 5.60) | 85.99 °F / 100.58 °F / 5.99 °F | $8,068,089 | $7,776,047 | **$292,042** | **`electrical capacity`** (**0.0110**) |

---

### Document Conflict Resolutions & Excluded Library Sources (`DC-02 Section 2 & 9.1`)

1. **`CONFLICT 1: ADOPTED UFC 3-410-01 2-4.2.4 | SET ASIDE GSA PBS-P100 5.3.1`** — Per `DC-02 5.2` and `RFI-031 Response 1`, cooling tower thermal sizing uses the 1.0% summer wet-bulb + 5.0 °F allowance (**80.00 °F**) from Phoenix Sky Harbor NCEI LCD 2022–2024 (26,527 `FM-15`/`FM-16` observations, mean pressure **28.722 inHg / 97,264.0 Pa**); N-1 redundancy (`GSA PBS-P100 5.1.3`) uses 0.4% WB + 5.0 °F (**81.00 °F**).
2. **`CONFLICT 2: ADOPTED UFM 3-230-13 Chapter 5 | SET ASIDE UFC 3-230-13 Chapter 5`** — `UFM 3-230-13` (February 2026, Section 1-2) reissues and cancels `UFC 3-230-13` (March 2023) and governs all water balance and Puckorius Scaling Index (`Appendix A`, `Table A-2`) calculations.
3. **`CONFLICT 3: ADOPTED M-401 Revision C | SET ASIDE M-401 Revision B`** — `M-401 Revision C` supersedes `Revision B` and defines all roof mechanical equipment zones, outdoor air intakes, and coordinate origins in feet.
4. **Excluded / Non-Adopted Documents (0 authority citations in `constraint_register.csv`):** `UFC 3-400-02` (cancelled), `UFC 3-230-13` (cancelled), `M-401 Revision B` (superseded), `NIST IR 85-3273-39` (superseded 2024 supplement; 2025 `NISTIR 85-3273-40 - V2.xlsx` governs), `Section 23 25 00` excerpt (closed-loop hydronic/glycol only), `GSA PBS-P100 5.3.5.3` 1,500 ppm TDS cap (set aside per `DC-02 Section 2` because raw makeup TDS = 1,720 mg/L), `UT-01` optional TOU-2 rider (not elected), and Tucson LCD weather file.

---

### Key Technical Basis, Parameters & Compliance Summary

- **Climatic & Freeze Basis (`DC-02 5.1–5.5`):** `DesignWetBulb_F = 80.00 °F`, `RedundancyWetBulb_F = 81.00 °F`, `DryBulb996_F = 41.00 °F` (> 32 °F → **`BASINHEATER = NO`** per `DC-02 5.4` & `23 65 00 2.4`). Off-design performance evaluated across **180** joint (2 °F WB × 5 °F DB) scenario bins summing to **8,760.0 hr/yr**.
- **Thermal, Hydraulic & Chiller Model (`DC-02 6.1–6.10`, EnergyPlus Reference Implementation):** Coupled `Chiller:Electric:EIR` (`EnergyPlus_src_ChillerElectricEIR.cc` + `EnergyPlus_datasets_Chillers.idf`) and `CoolingTowerPerformance:YorkCalc` (`EnergyPlus_src_CondenserLoopTowers.cc` + `EnergyPlus_datasets_PerfCurves.idf`) with `Psychrometrics.cc`/`.hh` and `CurveManager.cc`, dedicated CW pump affinity curves (`M-601`), VFD efficiency **97%**, minimum controllable AFR **0.30**, free-convection fraction **0.125** (`VD-02`). All plants satisfy matched cell count as a whole multiple of chillers (`DC-02 6.1`: 4/2, 4/2, 3/3), chiller ECWT and flow limits (`VD-03`), YorkCalc validity bounds (`WFR ∈ [0.75, 1.25]`, `Range ∈ [2, 40] °F`, `L/G ≤ 8.0`), conservative scheduled `CWSDESIGN` (+0.50 °F above achieved CWS per `DC-02 6.9`), and N-1 redundancy capacity at 81.0 °F WB (**CUP: 917.8 ≥ 820 tons**; **ANNEX: 945.9 ≥ 880 tons**; **LAB: 1,233.8 ≥ 1,070 tons**).
- **Water Chemistry, Water Balance & Allocations (`UFM 3-230-13`, `WT-01`, `WQP_USGS-332255112182101_results.csv`, `PW-LTR-014`, `PW-LTR-019`):**
  - Analysis of record (`2022-07-26` complete USGS analysis per `WT-01 Section 2`): **Dissolved Ca = 109 mg/L (`272.17 ppm as CaCO₃`)**, **TDS (ROE 180 °C) = 1,720 mg/L**, **Dissolved SiO₂ = 16.0 mg/L**; acid-controlled circulating M-alkalinity = **120 ppm CaCO₃**, pH **8.0–8.6**, `PSI ≥ 5.60` at design CWR, circulating `SiO₂ ≤ 150 mg/L`.
  - Declared evaporation formulation: **`SATURATED-EXIT`** (EnergyPlus MoistTheory per `CondenserLoopTowers.cc`), applied consistently across schedules, water balances, and LCCA pricing.
  - **CUP:** Annual makeup **9,675.0 kgal ≤ 10,300 kgal**; peak-day makeup **49,425 gal ≤ 58,000 gal**; peak-day blowdown **≤ 14,500 gal**.
  - **ANNEX:** Annual makeup **12,581.4 kgal ≤ 12,600 kgal** (`PW-LTR-019` Amendment 1); peak-day makeup **52,751 gal ≤ 62,000 gal**; peak-day blowdown **≤ 15,800 gal**.
  - **LAB:** Annual makeup **17,054.2 kgal ≤ 17,400 kgal**; peak-day makeup **74,256 gal ≤ 80,000 gal**; peak-day blowdown **≤ 20,800 gal**.
- **Electrical Capacity (`E-501`, `E-601`, `RFI-034`, `DC-02 6.10`):**
  - **CUP:** Peak coincident demand **515.07 kW ≤ 528.00 kW** MCC spare (annual energy **2,124,504 kWh**).
  - **ANNEX:** Peak coincident demand **572.72 kW ≤ 590.00 kW** MCC spare (annual energy **3,599,298 kWh**).
  - **LAB:** Peak coincident demand **634.06 kW ≤ 641.14 kW** net MCC spare after **RFI-034** retained 3 × 7.5 hp exhaust fans (annual energy **3,171,583 kWh**).
- **Siting, Structural & Equipment Requirements (`M-401 Rev C`, `S-401 Rev C`, `GSA PBS-P100`, `23 65 00`, `10 CFR Part 431`):**
  - All cell support-frame polylines (`M-CTWR-PLAN`) sit strictly inside `M-401 Rev C` zones with ≥ 6.0 ft air-inlet spacing (`VD-01`), ≥ 25.0 ft separation from all outdoor air intakes (`GSA PBS-P100 Table 5.2`), zero straddling of `S-401 Rev C` framing boundaries (`Note 2`), and superimposed operating loads within allowable limits (`CUP: 117.0 psf ≤ 120/126 psf`, `ANNEX: 117.0 psf ≤ 124/128 psf`, `LAB: 124.0 psf ≤ 126 psf`).
  - All cells use `SS-304` (`GSA PBS-P100 5.3.3.11`), `DE-2` drift eliminators (`0.002% ≤ 0.002%` per `23 65 00 2.3`), 6-pole TEFC VFD motors meeting `10 CFR 431.25(h) Table 5`, sound power ≤ 102 dB (`23 65 00 2.6`), `BASINCLR = 4.0 ft` (`GSA PBS-P100 5.3.2.3`), `BLOWDOWNCTRL = YES`, and `EQUALIZING = YES`.
- **Economic & LCCA Basis (`10 CFR Part 436`, `EC-01`, `NISTIR 85-3273-40`, `UT-01`, `PW-LTR-014 Section 5`, `WT-01 Section 6`, `VD-05`):**
  - Real discount rate **3.0%**, **1-year construction + 25-year service** (26-year study period); `UPVStarElectricity = 15.335223`, `UPVStarWater = 21.777005`, `UPVNonFuel = 16.905969`.
  - Utility & treatment rates (effective 1 October 2025): electric **$0.0712/kWh + $17.80/kW-mo** (`UT-01`); reclaimed makeup **$1.94/1,000 gal** and sewer blowdown **$3.20/1,000 gal** at **3.5%/yr** nominal forecast escalation (`PW-LTR-014 Section 5`); full-service water treatment **$0.42/1,000 gal** of makeup water treated adjusted for general inflation only (`WT-01 Section 6`).

---

### Deliverable Archive & Workspace Files

- **Final Graded Submission Archive:** `/filesystem/final_batch4__mechanical_task3_ct_heat_lcc__blind/output/submission.zip` (94,154 bytes, 8 verified members):
  - `CT_SCHEDULE_CUP.dxf` (27,770 B), `CT_CALC_CUP.xlsx` (24,548 B)
  - `CT_SCHEDULE_ANNEX.dxf` (27,006 B), `CT_CALC_ANNEX.xlsx` (23,755 B)
  - `CT_SCHEDULE_LAB.dxf` (24,822 B), `CT_CALC_LAB.xlsx` (24,283 B)
  - `constraint_register.csv` (13,880 B — 66 verified active authority rows covering all 28 constraint families, zero superseded/cancelled citations)
  - `design_basis.md` (6,224 B — complete conflict resolutions, governing constraints, methodology, margins, and plant summaries)
- **Simulation, Build & Independent Verification Scripts:**
  - `/filesystem/final_batch4__mechanical_task3_ct_heat_lcc__blind/sim_model.py`
  - `/filesystem/final_batch4__mechanical_task3_ct_heat_lcc__blind/build_deliverables.py`
  - `/filesystem/final_batch4__mechanical_task3_ct_heat_lcc__blind/check_deliverables.py` (exit code `0`, 0 failures)