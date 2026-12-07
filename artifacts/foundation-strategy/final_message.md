### 1. Explicit Determination & Campus Foundation Programme Recommendation

For Phase 1 of the Cattail Run Data Campus (`CR-P1` through `CR-P6`, Loudoun County, Virginia; 36 total foundations), the globally cost-optimal, fully code-compliant foundation strategy is a **hybrid spread-footing and rammed-aggregate-pier (`IMPROVED_SPREAD`) campus programme**:

- **Pads Improved with Rammed Aggregate Piers (4):** `CR-P1`, `CR-P2`, `CR-P4`, and `CR-P6` (all founded at the `42 in` frost-protection minimum, `0` dewatering days).
- **Pads on Conventional Shallow Spread Footings (2):** `CR-P3` (founded at `45 in`, `0` dewatering days) and `CR-P5` (founded at `48 in`, `0` dewatering days).
- **Ground-Improvement Rig Mobilisation:** **2 mobilised rigs** (`RIG-1`: `CR-P1`, `CR-P2`; `RIG-2`: `CR-P4`, `CR-P6`) at `$40,000/rig` = **$80,000.00**, plus **4 production modulus verification tests** (1 per improved pad at `$9,500/EA` = **$38,000.00**).
- **Total Campus Programme Cost:** **$343,108.04** at project unit prices (independently repriced by `check_deliverables.py` to `$343,108.08`, matching within `$0.04` rounding).

**Optimisation Rationale:** `CR-P1`, `CR-P2`, and `CR-P6` are underlain by thick, compressible Stratum I clay-silt (`Es = 85–110 ksf`) where spread-only footings require deep excavations (`99–129 in`) and dewatering; RAPs at `42 in` save `$134,213.60` to `$191,923.74` per pad. Because three improved pads already require **2 rigs** (`max 2 pads/rig` per Kettleridge Proposal `KGS-26-0917` Sec. 4), the second rig provides a fourth pad slot at **$0 incremental mobilisation cost**, allowing `CR-P4` to capture an additional **$41,391.03** net savings (`$76,572.82` spread-only vs. `$35,181.79` improved). `CR-P3` and `CR-P5` bear shallowly on stiff soils (`Es = 210–250 ksf`), where spread footings are strictly cheaper by `$8,385.84` and `$12,000.00`, respectively.

---

### 2. Key Findings, Governing Citations, and Calculated Figures

#### 2.1 Pad-by-Pad Summary & Alternative Cost Comparison

| Pad | Building | Occupancy (`FS_bc`) | Max SO4% / Exposure | Concrete (`f'c`, `max w/cm`) | GWT (ft) | Selected `Df` (in) | Spread-Only Cost (USD) | Improved Cost Excl. Mob (USD) | Decision | Pad Governing Constraint |
|---|---|---|---:|---|---:|---:|---:|---:|---|---|
| **CR-P1** | Data Hall 1 | Light Industrial, Public (`3.5`) | `0.14%` (`F1,W1,C1,S1`) | `4000 psi`, `0.50` | `8.0` | `42` | $246,858.58 | $54,934.84 | `IMPROVED_SPREAD` | `ANGULAR_DISTORTION` |
| **CR-P2** | Data Hall 2 | Light Industrial, Public (`3.5`) | `0.23%` (`F1,W1,C1,S2`) | `4500 psi`, `0.45` | `9.0` | `42` | $246,717.01 | $65,691.06 | `IMPROVED_SPREAD` | `SETTLEMENT` |
| **CR-P3** | Electrical Yard Building | Light Industrial, Public (`3.5`) | `0.07%` (`F1,W1,C1,S0`) | `4000 psi`, `0.50` | `19.0` | `45` | $30,685.95 | $39,071.79 | `SPREAD` | `BEARING` |
| **CR-P4** | Admin & Operations Bldg | Apartments, Office (`3.0`) | `0.11%` (`F1,W1,C1,S1`) | `4000 psi`, `0.50` | `8.0` | `42` | $76,572.82 | $35,181.79 | `IMPROVED_SPREAD` | `ANGULAR_DISTORTION` |
| **CR-P5** | Logistics & Spares Whse | Warehouse (`2.5`) | `0.05%` (`F3,W1,C1,S0`) | `5000 psi`, `0.40` | `21.0` | `48` | $17,029.67 | $29,029.67 | `SPREAD` | `BEARING` |
| **CR-P6** | Data Hall 3 | Light Industrial, Public (`3.5`) | `0.26%` (`F1,W1,C1,S2`) | `4500 psi`, `0.45` | `8.5` | `42` | $193,798.34 | $59,584.74 | `IMPROVED_SPREAD` | `SETTLEMENT` |

#### 2.2 Governing Code/Standard Citations & Conflict Resolutions

- **Frost Depth (`42 in`):** `NOAA_NCEI_AFI_1981-2010_rtp_tavg_afzndx.txt` (Station `USC00444909`, Leesburg) gives `100-yr AFI = 556 F-days`, superseding the `1951–1980` product (`416 F-days`). Because `556 > 500 F-days`, `Loudoun_County_AHJ_amendment_letter_LC-BD-26-0774.pdf` Amendment 3 mandates **`42 in`** minimum frost depth (`UFC 3-220-01` Sec. 2-4.7.3), overriding the 36 in baseline.
- **Bearing Capacity & Groundwater:** Presumptive bearing values are prohibited (`UFC 3-220-01` Sec. 2-4.6.2). Net allowable bearing pressure `q_allow,net = (q_ult - sigma'_zD) / FS` is computed as the **least of Meyerhof (1963), Brinch Hansen (1970), and Vesic (1973/1975)** (`UFC 3-220-20` Sec. 5-3.2, Eq. 5-14, Tables 5-6 & 5-8; `EM 1110-1-1905` Ch. 4, Tables 4-4 & 4-5; `RFI-021`). Occupancy factors of safety follow `UFC 3-220-20` Table 5-9 (`3.5` / `3.0` / `2.5`). Groundwater correction (`UFC 3-220-20` Fig. 5-6) uses seasonal-high design GWT from `AV-CR-2604_grading_and_groundwater_record.pdf` (`RFI-009`), superseding dry-season boring observations.
- **Settlement & Angular Distortion:** `UFC 3-220-01` Sec. 2-4.6.2 governs: total settlement `<= 1.0 in` and adjacent angular distortion `<= 1/500 (0.002)` across all 5 adjacent pairs on Column Line A (including `<= 0.120 in` across the `5.0 ft` `F5–W1` span). Layered elastic settlement uses `0.25 ft` sublayers to `max(4B, 40 ft)` with 2V:1H stress spread (`RFI-019`). All six units are analyzed individually without overlap penalty (`RFI-017`). `FHWA_GEC6_Shallow_Foundations_bridges.pdf` is rejected as a highway-bridge manual.
- **Rammed Aggregate Piers (RAPs):** `D = 30 in`, minimum `1.0 ft` clear spacing (`3.5 ft` c-t-c), treatment depth `8–25 ft`, `q_g <= 18,000 psf`, pad-specific stiffness modulus `k_g` (`165`, `140`, `195`, `155 pci` for `CR-P1`, `CR-P2`, `CR-P4`, `CR-P6`), and `1` production modulus test per improved pad (`Kettleridge_Ground_Systems_budget_proposal.pdf` Secs. 2–5). Minimum `Ra >= 0.33`, stress concentration ratio `ns = 10.0`, composite shear strength (`phi_pier = 45 deg`, `gamma_pier = 135 pcf`), and two-zone settlement follow `FHWA_GEC13_Vol1_Ground_Modification_Methods.pdf` Ch. 5 Secs. 4.1.2.8, 4.2.1, 4.2.3, Eqs. 5-11 to 5-14 and `RFI-011`.
- **Shear-Wall Footing `W1` Stability:** All six `W1` footings satisfy sliding `FS >= 2.0` under `0.6D + W` (`UFC 3-220-01` Sec. 2-4.6.3; `EM 1110-2-2502` `delta = 2/3 phi'` + `<= 50%` Rankine passive resistance), overturning eccentricity `e <= L/6` under `SERVICE_D_PLUS_L_PLUS_W` (`UFC 3-220-20` Eq. 5-5), and uplift `FS >= 1.0` under `0.6D + W` (`AV-CR-2604_load_combination_memo.docx`).
- **RC Structural Design & Concrete Durability:** Two-way (punching) and one-way (beam) shear (`phi_v = 0.75`) and flexural strength (`phi_f = 0.90`, `fy = 60,000 psi`, `d = h - 4 in`) follow `EM 1110-2-2104`, `UFC 3-301-01` Sec. 2-6.1, `UFC 3-220-01` Sec. 2-4.7.7, and `BOD Rev. 3` Sec. 3. Project minimum reinforcement ratio `0.0018` governs over the `0.0015` thick-footing floor; all footings use `>= #4` bars at `<= 12 in` spacing on a `3 in` dimensioning grid (`thickness >= 12 in`, `B >= 24 in` column, `B >= 20 in` wall). Sulfate exposure (`EM 1110-2-2000` Table 2-2) and durability limits (`UFGS 03 30 00` Sec. 2.5.2) govern pad concrete strength and `w/cm`.
- **Set-Aside Documents:** `UFC_3-220-01N_Foundation_Design_2005_CANCELLED.pdf`, `UFC_3-220-10N_Soil_Mechanics_2005_CANCELLED.pdf`, `AV-CR-2604_Basis_of_Design_Structural_Rev1_SUPERSEDED.docx`, `AV-CR-2604_Geotechnical_Addendum_1_SUPERSEDED.pdf`, `Adjacent_Parcel_Report_Broadview_Commons_2023.pdf`, `NOAA_NCEI_AFI_return_periods_1951-1980.xls`, and `FHWA_GEC6_Shallow_Foundations_bridges.pdf`.

---

### 3. Required Construction Actions & Verification Conditions

- **RAP Production Modulus Testing (Kettleridge Ground Systems / Geotechnical EOR):** Execute `1` production modulus test on each of the 4 improved pads (`CR-P1`, `CR-P2`, `CR-P4`, `CR-P6`) prior to footing concrete placement to verify design stiffness moduli (`165`, `140`, `195`, `155 pci`).
- **Excavation & Subgrade Control (Site Contractor / Earthwork QA):** Maintain `1.0 ft` working room each side; enforce `1.5H:1V` open-cut side slopes for excavations deeper than `4.0 ft` (`CR-P5` at `48 in` is at the `4.0 ft` threshold) and `>= 95%` compacted structural backfill per `UFGS 31 00 00` Sec. 3.3 and `AV-CR-2604_grading_and_groundwater_record.pdf` Sec. 3. No construction dewatering is required (`Df < Dw` on all 6 pads).
- **Concrete Mix Submittals (Concrete Supplier / Structural EOR):** Enforce pad-specific durability mixes (`4000 psi / 0.50 w/cm` on `CR-P1, CR-P3, CR-P4`; `4500 psi / 0.45 w/cm` sulfate-resistant `S2` on `CR-P2, CR-P6`; `5000 psi / 0.40 w/cm` air-entrained `F3` on `CR-P5`).

---

### 4. Exact Deliverable Paths & Verification Status

- **Final Deliverable Archive:** `/filesystem/dc_structural__foundation_strategy__blind/output/submission.zip` (`31,492 bytes`, containing exactly 6 root files):
  1. `foundation_geometry.json` (`25,344 bytes`)
  2. `ground_improvement_plan.json` (`921 bytes`)
  3. `foundation_schedule.xlsx` (`8,796 bytes`, 36 data rows matching `foundation_geometry.json` across all 19 template columns)
  4. `foundation_feasibility_matrix.md` (`12,362 bytes`, all 6 pads and 36 foundations with both alternative costs)
  5. `constraint_register.xlsx` (`12,757 bytes`, 59 rows <= 96-row limit; all live governing clauses first, followed by neutral set-aside rows)
  6. `design_basis.md` (`11,848 bytes`, opening fenced `json` block + full engineering narrative)
- **Automated Verification:** `/filesystem/dc_structural__foundation_strategy__blind/check_deliverables.py` exited `0` (`ALL CHECKS PASSED: 36/36 foundations, 6/6 pads, repriced cost=$343,108.08, all tolerances, sanity floors, schemas, cross-file agreement, and register verified!`).
- **Connected-App Records:** None applicable to this task.