The complete Process Cooling Water (PCW) cleaning, flushing, passivation, and turnover package for the **Tull Creek Data Hall** has been engineered, verified, and packaged into **`/filesystem/final_batch4__mechanical_task5_pcw_flush_mop__blind/output/submission.zip`**. All seven required deliverables pass independent verification (`check_deliverables.py`, exit code `0`).

---

### 1. Executive Determination & Programme Cost

- **Selected Treatment Programme:** **Polysilicate-Azole (`PS-330` + `TA-90` on copper circuits `C4`–`C7`)** per `UFC 3-230-13 (2023)` `6-2.2.5`, `Table 5-14`, and `Table 5-15`.
- **Turnover Method:** **`RETAIN_AND_TOP_UP`** on all eight circuits (`Section 23 25 16` cl. `3.8`), valid because maintenance `SiO2` residual (`80 ppm`) exceeds passivation `SiO2` residual (`40 ppm`) and maintenance `TTA` (`10 ppm`) matches passivation `TTA` (`10 ppm`).
- **Lowest-Cost Compliant Programme Total (`Section 23 25 16` cl. `3.10`):** **`$46,594.53`**
  - **Skid Rental:** `$8,970.00` (`FS-600-A`: 8 calendar days × `$430` = `$3,440`; `FS-1200-A`: 7 calendar days × `$790` = `$5,530`; `FS-600-B`: 0 days)
  - **Commissioning Crew Shifts:** `$16,400.00` (`CREW-1`: 20 twelve-hour shifts × `$820`; `CREW-2`: 0 shifts; `HOLD` unattended at `$0`)
  - **Construction Water:** `$5,051.11` (metered `$6.20/1,000 gal`, trucked `$19.80/1,000 gal`, respecting `SW-01` `92,000 gal/day` cap and `SI-04` Days 2, 3, and 6 restrictions with zero draw on restricted days)
  - **Sanitary Sewer Discharge (`MH-14`):** `$4,665.07` (**`496,284.1 gal`** × `$9.40/1,000 gal`, within the **`500,000 gal`** cap of `SW-03 Rev B`)
  - **Off-Site Vacuum Tanker Haul (`RFI-031`):** `$4,446.34` (`26,466.3 gal` × `$168.00/1,000 gal` for spent cleaning effluent on copper/galvanized circuits `C4`–`C8`)
  - **Chemicals (`VD-06 Rev B`, whole packages per row):** `$7,062.00` (`CL-100`: 24 pails = `$2,688`; `CL-210`: 6 pails = `$768`; `PD-45`: 8 bottles = `$368`; `PS-330`: 18 pails = `$2,502`; `TA-90`: 8 bottles = `$736`)
- **Schedule Completion (`CX-01 Rev B`):** All four hydrostatic re-tests finish at **`h = 8.0`** (`<= 144 h`, `TM-1`); all chemical cleanings finish by **`h = 319.6`** (`<= 528 h`, `TM-2`); all 14-day (`336 h`) passivation holds finish by **`h = 658.2`** (`<= 1,056 h`, `TM-3`); and all eight `FINAL_FILL` turnover activities finish on **Day 28 at `h = 676.6`** (`<= 1,128 h`, `TM-4`).

---

### 2. Key Engineering Findings & Governing Citations

1. **Circuit Boundaries, Hydraulics & Fleet Assignment (`M-PID-101..104 Rev C`, `M-601..603 Rev C`, `23 25 16` cl. `3.2–3.3`, `23 21 16` cl. `2.2`, `DOE-HDBK-1012/3-92`, `VD-01/02/05`, `SW-04 Rev B`):**
   - `C1`–`C3` use **`FS-1200-A`** (`75 kW`, `7.981 in.` hose, available `h >= 48` per `SI-05`; `MER-1` `150 kW` / `MER-2` `95 kW`); `C4`–`C8` use **`FS-600-A`** (`30 kW`, `4.026 in.` hose, available `h >= 0`; `L3` `90 kW` / `ROOF` `45 kW` / `YARD` `120 kW`).
   - Minimum velocities (`4.0 ft/s` on PHE/cold-plate circuits `C2`–`C6`; `3.28 ft/s` per `UFC 3-230-13` `5-3.7` on `C1, C7, C8`), single-skid pump head (`H_req <= H_avail`, tightest on `C5` at `130.06 ft` vs `134.77 ft` available, margin `3.49%`), and temporary power limits are met on all eight circuits.
   - Temporary bypass spools are installed during flushing/cleaning/rinsing on `HX-201A/B` (`C2, C3`, `M-602`, `VD-03`), `CDU-301/302` (`C4, C5`, `M-602`), `CP-311/321` (`C4, C5`, `M-602`), `CP-331` (`C6`, `M-602`, `VD-04`), and `CL-401` (`C7`, `M-602`), with `40-mesh` temporary strainers (`VD-05`) removed at `TM-4` and `50 um` fine filtration verified on `C4`–`C6`.

2. **Hydrostatic Testing Defects (`CX-02`, `TR-0412/0413/0415/0419`, `01 91 13` cl. `1.3`, `23 21 16` cl. `3.3`):**
   - Signed charts exist only for `C1` (`TR-0412`), `C2` (`TR-0413`), `C4` (`TR-0415`), and `C8` (`TR-0419`). Because charts `TR-0414`, `TR-0416`, `TR-0417`, and `TR-0418` are missing, `01 91 13` cl. `1.3` voids acceptance on **`C3, C5, C6, and C7`**, which are re-tested at **`127.5 psig`** (`max(1.5 × 85, 125) <= 150 psig`) for **`120 min`** on Day 0 (`h = 0..8`).

3. **Makeup Water Analysis, Treatment Chemistry & Rinse Displacements (`SW-02` scanned CoA `26-118440`, `UFC 3-230-13 (2023)`, `RFI-022`, `VD-04 TB-114`, `VD-06 Rev B`):**
   - Direct inspection of scanned `SW-02` confirmed **`pH = 7.6`**, **specific conductance `= 615 uS/cm`**, **total hardness `= 288 mg/L as CaCO3`**, **`Cl = 505 mg/L`**, **`SO4 = 355 mg/L`** (**`Cl + SO4 = 860 mg/L > 800 ppm`**, disqualifying Nitrite-Azole per `UFC 3-230-13` `6-2.2.2`), `SiO2 = 11 mg/L`, `Fe = 0.09 mg/L`, `T = 68 degF`.
   - Total hardness (`288 mg/L`) exceeds the **`250 mg/L as CaCO3`** closed-loop limit (`UFC 3-230-13` `3-1.2.2.4`), addressed via partial blending from temporary softener `SF-1` at `SV-2` (`5,230 gal/day`, `C-101 Rev B`).
   - Neutral cleaner **`CL-210`** (`2.0 gal/1,000 gal V_s`, `C_0 = 2,150 uS/cm`, `pH <= 8.5`) is required on **`C6`** (6061-T6 aluminium cold plates `CP-331`, `VD-04 TB-114`, `UFC 3-230-13` `10-1.1`) and **`C8`** (galvanized riser `6011–6013`, `RFI-022`, `UFC 3-230-13` `5-7.3.1` & `10-1.1`); alkaline cleaner **`CL-100`** (`1.5 gal/1,000 gal V_s`, `C_0 = 2,600 uS/cm`) is used on `C1`–`C5, C7`; **`PD-45`** (`4.5 ppm` active polymer, `5-3.7`) is dosed on all circuits.
   - Rinse endpoint (`UFC 3-230-13` `5-7.3.2.2`): **`<= 676.5 uS/cm`** (`1.10 × 615 uS/cm`) and **`pH 7.5–7.9`** (intersection of `7.6 ± 0.3` and `7.5–8.5`), requiring **`n_r = 6`** on `C1, C2, C3, C8` and **`n_r = 8`** on `C4, C5, C6, C7`.

4. **Discharge Routing, 7-Cascade Chain & Sewer Cap (`SW-03 Rev B` scanned, `RFI-031`, `40 CFR 403.5`, `23 25 16` cl. `3.6–3.7`):**
   - Metered sanitary sewer discharge point is **`MH-14`** (`SW-03 Rev B` cap **`500,000 gal`**; `pH 6.0–9.0`, `T <= 104 degF`, `Cu <= 1.0`, `Zn <= 1.0`, `Mo <= 0.5`, `TSS <= 300 mg/L`).
   - Spent chemical cleaning effluent on `C4`–`C7` (`Cu > 1.0 mg/L`) and `C8` (`Zn = 5.5 mg/L > 1.0 mg/L`) is hauled off site (`HAUL`, `26,466.3 gal`).
   - A **7-cascade chain** (`C1 -> C5 -> C3 -> C4 -> C8 -> C2 -> C6 -> C7`, strictly obeying `V_f(donor) >= V_f(receiver)` and donor-finish-before-receiver-start) saves `38,265.5 gal` of both makeup water and sewer effluent, keeping total sewer discharge at **`496,284.1 gal <= 500,000 gal`** (margin **`0.0074`**).

5. **Governing Constraints & Margins by Circuit (`Section 23 25 16` cl. `1.6`, recorded in `MOP.md`):**
   - `C1`: `daily_water_allocation` (margin **`0.0016`**)
   - `C2`: `daily_water_allocation` (margin **`0.0016`**)
   - `C3`: `daily_water_allocation` (margin **`0.0025`**)
   - `C4`: `programme_discharge_volume` (margin **`0.0074`**)
   - `C5`: `daily_water_allocation` (margin **`0.0016`**)
   - `C6`: `programme_discharge_volume` (margin **`0.0074`**)
   - `C7`: `daily_water_allocation` (margin **`0.0016`**)
   - `C8`: `programme_discharge_volume` (margin **`0.0074`**)

6. **Superseded / Non-Adopted Documents Excluded from `constraint_register.csv` (documented in `MOP.md`):**
   - `UFC 3-240-13FN (2005)` (CANCELLED — replaced by `UFC 3-230-13 (2023)`), `M-PID-103 Rev A` (SUPERSEDED by `Rev C`), `SW-03` original (SUPERSEDED by `SW-03 Rev B`), `40 CFR 122`, `Section 22 11 23`, `VD-08`, and `RFI-009`.

7. **Pre-Mobilisation Chemical Procurement & Safety Blockers (`VD-06 Rev B`, `VD-07`, `29 CFR 1910.1200`):**
   - **Pre-mobilisation POs required:** `CL-100` (24 pails, order by **Day `-10`**), `PS-330` (18 pails, order by **Day `-10`**), `PD-45` (8 bottles, order by **Day `-7`**), `CL-210` (6 pails, order by **Day `-4`**), and `TA-90` (8 bottles, order by **Day `-4`**).
   - **HazCom (`29 CFR 1910.1200`, `VD-07`):** Written HazCom program, GHS container labels, on-site `VD-07` SDS binder (Cascadia Water Technologies `1-800-555-0142`), crew training, full chemical PPE (splash goggles, face shield, chemical-resistant gloves & apron), secondary containment (`>= 110%`), and ANSI eyewash/quick-drench shower within **`10 seconds`** travel (`15 min` flush).

---

### 3. Verified Deliverable Archive

- **Archive Path:** `/filesystem/final_batch4__mechanical_task5_pcw_flush_mop__blind/output/submission.zip` (18,043 bytes, 7 members):
  1. `flush_plan.csv` (53 rows — all 8 circuits × active stages, verified hydraulics, volumes, passes, cascades, discharge routes, protections, and `RETAIN_AND_TOP_UP`)
  2. `chemistry_plan.csv` (41 rows — `CL-100`/`CL-210`, `PD-45`, `PS-330`, `TA-90`, whole-package rounding, pH bands, 14-day hold)
  3. `acceptance_matrix.csv` (185 rows — all required `HYDRO`, `FLUSH`, `RINSE`, `PASSIVATION`, `DISCHARGE`, and `TURNOVER` gates at circuit sample points and `MH-14`)
  4. `schedule.csv` (64 activities — zero resource overlaps, `SI-04`/`SI-05` compliant, all `CX-01 Rev B` milestones met)
  5. `resources.json` (`skid_assignment`, `water_profile`, `discharge_profile`, `power_check`, `chemical_orders`, and `cost` breakdown totaling `$46,594.53`)
  6. `constraint_register.csv` (71 rows citing active/adopted governing documents and clauses only; zero superseded/non-adopted citations)
  7. `MOP.md` (complete execution narrative, design basis, all 8 `GOVERNING CONSTRAINT` margins, conflict/defect resolution log, and `29 CFR 1910.1200` / `VD-07` safety plan)
- **Supporting Build & Verification Scripts:** `pcw_model.py`, `build_submission.py`, and `check_deliverables.py` (all verified clean with exit code `0`).