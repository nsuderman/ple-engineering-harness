## Cattail Run Data Campus (AV-CR-2604) — Phase 1 Foundation Strategy Determination

The Phase 1 foundation package for all six building pads (`CR-P1` through `CR-P6`, 36 foundations total) has been optimised, independently verified against every governing geotechnical, structural, durability, ground-improvement, and pricing criterion (`check_deliverables.py` exit `0`), and packaged into **`/filesystem/dc_structural__foundation_strategy__blind/output/submission.zip`** (`32,548 bytes`).

### Campus Programme Decision & Optimal Cost
- **Total Optimal Campus Programme Cost:** **`$426,139.45`** (independently repriced from `AV-CR-2604_bid_schedule_Rev1.xlsx` and `Kettleridge_Ground_Systems_budget_proposal.pdf`: `$426,139.46`, verified optimal across all `2^6 = 64` campus combinations)
- **Rigs Mobilised:** **`2` rigs** (`$80,000.00` lump-sum mobilisation at `$40,000/rig`, max `2 pads/rig` per `KGS-26-0917` Sec. 4):
  - **`RIG-1`:** `CR-P1`, `CR-P2`
  - **`RIG-2`:** `CR-P4`, `CR-P6`
- **Improved Pads (`IMPROVED_SPREAD`):** `CR-P1`, `CR-P2`, `CR-P4`, `CR-P6` (`1` production ASTM D1143 modulus load test at `$9,500/EA` per improved pad per `KGS-26-0917` Sec. 5)
- **Unimproved Pads (`SPREAD`):** `CR-P3`, `CR-P5`
- **Uniform Bearing Depth:** **`48 in (4.00 ft)`** across all six pads — satisfies the **`42 in`** minimum frost-protection depth (`Loudoun_County_AHJ_amendment_letter_LC-BD-26-0774` Amendment 3; governing `1981–2010` NCEI 100-year AFI = `556 °F-days` at `USC00444909 LINCOLN, VA`, superseding the `1951–1980` value of `416 °F-days` per `RFI-007`) while remaining at the `4.0 ft` vertical-excavation threshold (`AV-CR-2604_grading_and_groundwater_record` Sec. 3), eliminating `1.5H:1V` open-cut side slopes and construction dewatering (`0 days` campus-wide, since stabilised GWT ranges from `8.0` to `21.0 ft`).

### Per-Pad Summary & Alternatives Comparison

| Pad | Building | Occupancy (`BoD Rev. 3` Sec. 2) | `FS_BC` (`UFC 3-220-01` Table 2-3) | Exposure / `f'c` / `w/cm` | Decision | Optimal `Df` (in) | Pad Governing Constraint | Spread-Only Cost (USD) | Improved Direct Cost (USD) |
|---|---|---|---:|---|---|---:|---|---:|---:|
| `CR-P1` | Data Hall 1 | Light Industrial, Public | `3.5` | `S1, F1, W1, C1` / `4,000 psi` / `0.50` | `IMPROVED_SPREAD` | `48` | `BEARING` | `$241,694.14` | `$81,034.40` |
| `CR-P2` | Data Hall 2 | Light Industrial, Public | `3.5` | `S2, F1, W1, C1` / `4,500 psi` / `0.45` | `IMPROVED_SPREAD` | `48` | `BEARING` | `$251,502.74` | `$87,035.76` |
| `CR-P3` | Electrical Yard | Light Industrial, Public | `3.5` | `S0, F1, W1, C1` / `4,000 psi` / `0.50` | `SPREAD` | `48` | `BEARING` | `$31,764.67` | `$42,630.27` |
| `CR-P4` | Admin / Ops | Apartments, Office | `3.0` | `S1, F1, W1, C1` / `4,000 psi` / `0.50` | `IMPROVED_SPREAD` | `48` | `SETTLEMENT` | `$57,478.72` | `$44,337.57` |
| `CR-P5` | Logistics Warehouse | Warehouse | `2.5` | `S0, F3, W1, C1` / `5,000 psi` / `0.40` | `SPREAD` | `48` | `BEARING` | `$17,568.14` | `$27,749.74` |
| `CR-P6` | Data Hall 3 | Light Industrial, Public | `3.5` | `S2, F1, W1, C1` / `4,500 psi` / `0.45` | `IMPROVED_SPREAD` | `48` | `BEARING` | `$200,519.77` | `$84,398.91` |

- **Optimisation Rationale:** Across all `2^6 = 64` campus combinations, improving Data Halls 1–3 (`CR-P1`, `CR-P2`, `CR-P6`) saves `$116,121–$164,467` per pad and requires `ceil(3/2) = 2` rigs (`$80,000`). Assigning `CR-P4` to the unused fourth slot on `RIG-2` saves an additional `$13,141.15` at `$0` marginal mobilisation cost. Keeping `CR-P3` and `CR-P5` on shallow spread footings saves `$10,865.60` and `$10,181.60`, respectively, and avoids a third rig (`+$40,000`).

### Key Governing Citations & Verified Limits
- **Stratigraphy & Boring Reconciliation:** All 12 boring logs (`B-101A` through `B-106B`) and `AV-CR-2604_column_grid.dxf` (`STA 0.0, 24.0, 44.0, 60.0, 72.0, 77.0 ft`) reconciled 1:1; stratum parameters and submerged unit weight (`gamma' = gamma - 62.4 pcf`) from `AV-CR-2604_Geotechnical_Data_Report_Rev2` **Sec. 2**, boring stratigraphy in **Sec. 3**, and linear interpolation rounded to `0.1 ft` in **Sec. 4**.
- **Bearing Capacity & Groundwater:** Conservative minimum of Brinch Hansen (`UFC 3-220-20` Table 5-8), Vesic (`Table 5-2` / `EM 1110-1-1905` Table 4-1), and Meyerhof (`Table 5-6`) with `Fig. 5-6` groundwater correction (`UFC 3-220-01` Para 2-4.7.1, `RFI-021`). Presumptive bearing values prohibited (`UFC 3-220-01` **Para 2-4.5.2 (1806.2)**, `LC-BD-26-0774` Amendment 4, `RFI-009`).
- **Settlement & Angular Distortion:** `0.25 ft` layered elastic compression to `max(4B, 40 ft)` (`2V:1H`, `RFI-019`) and `FHWA GEC 13` Ch. 5 Eq. 5-11..5-14 two-layer RAP settlement (`ns = 10.0`, `Ra >= 0.33`, `d = 30 in`, min clear spacing `1.0 ft`, `8 <= H_p <= 25 ft`, `q_g <= 18,000 psf`, pad-specific as-tested `k_g = 140–230 pci`). All 36 foundations satisfy `s_tot <= 1.00 in`, and all 30 adjacent bays satisfy angular distortion `<= 1/500 (0.002 rad)` (`UFC 3-220-01` Para 2-4.7.1), including the `5.0 ft` bay `F5–W1`.
- **Shear-Wall Stability (`W1`):** All 6 shear-wall footings satisfy sliding `FS >= 2.0` (`0.6D + W`, `delta = 2/3 phi'`, `<= 0.5 Pp`, `UFC 3-220-01` Para 2-4.6.3 & `EM 1110-2-2502` Para 3-8/4-15), middle-third eccentricity `e <= L/6` (`D + L + W`, `UFC 3-220-20` Sec. 5-2.3), and wind uplift `FS >= 1.5` (`UPLIFT_W`, `UFC 3-220-20` Sec. 5-8 Fig. 5-41).
- **Structural Concrete, Durability & Earthwork:**
  - Load combinations: `UFC 3-301-01` **Para 2-4.3 (Sec 1605)** and `AV-CR-2604_load_combination_memo` Sec. 2–3 (`1.2D + 1.6L`, `0.6D + W`, `D + L`, `D + L + W`; `EM 1110-2-2104` Table 3-1 RCHS load factors excluded).
  - Reinforced concrete strength design: `UFC 3-301-01` **Para 2-7 (IBC Ch 19)** and `EM 1110-2-2104` **Para 3.3.1, 3.4.1, 4.1 & 5.1** (ACI 318 shear `phi_v = 0.75`, flexure `phi_f = 0.90`, Grade 60 `fy = 60,000 psi`, `d = h - 4 in`).
  - Minimum reinforcement: `AV-CR-2604_Basis_of_Design_Structural_Rev3` Sec. 3 (`rho >= 0.0018` total in each direction) governs over the `0.0015` total thick-footing (`h > 36 in`) minimum of `UFC 3-220-01` **Para 2-4.7.7 (1808.8.7)** and `UFC 3-301-01` **Para 2-6.1 (1808.8.2.1)** (`1/2` to `2/3` of total reinforcement in each face, min `#4 @ <= 12 in` o.c.).
  - Concrete durability & earthwork: `AV-CR-2604_Basis_of_Design_Structural_Rev3` **Sec. 2** occupancy and `F1/F3`, `W1`, `C1` exposure assignments, `EM 1110-2-2000` Table 2-2 (`SO4` exposure from `AV-CR-2604_laboratory_test_summary.xlsx`), `UFGS 03 30 00` **Para 2.5.2.2 (`F3`), 2.5.2.3 (`C1`, max `0.30%` Cl-), 2.5.2.4 (`S1/S2`), and 2.5.2.6 (`W1`)**, and `UFGS 31 00 00` Para 3.4.5 & 3.5.2.
- **Set-Aside Documents (documented in `design_basis.md`, excluded from live register):** `UFC 3-220-01N (2005)`, `UFC 3-220-10N (2005)`, `BoD Structural Rev. 1`, `Geotechnical Addendum 1`, `FHWA GEC 6 (Bridges)`, `Adjacent Parcel Report (Broadview Commons 2023)`, `NOAA NCEI AFI 1951–1980`, and `EM 1110-2-2104` Table 3-1 hydraulic load factors.

### Deliverable Package
- **Archive:** `/filesystem/dc_structural__foundation_strategy__blind/output/submission.zip` (`32,548 bytes`) containing at the archive root:
  1. `foundation_geometry.json` (`25,074 bytes`)
  2. `ground_improvement_plan.json` (`919 bytes`)
  3. `foundation_schedule.xlsx` (`8,768 bytes`, 36 unique rows matching the owner's template headers and `foundation_geometry.json` 1:1 across all 19 columns)
  4. `foundation_feasibility_matrix.md` (`10,908 bytes`)
  5. `constraint_register.xlsx` (`14,164 bytes`, 65 atomic live active rows — every document verified to exist in `project/`, zero superseded citations)
  6. `design_basis.md` (opening fenced `json` block + complete engineering narrative)