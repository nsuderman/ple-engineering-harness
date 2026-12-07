# Process Cooling Water (PCW) Cleaning, Flushing, and Passivation — Tull Creek Data Hall Final Engineering Summary

## 1. Explicit Determination & Recommendation

The eight tie-in-bounded Process Cooling Water (PCW) circuits (`C1`–`C8`) at the Tull Creek Data Hall can be hydrostatically tested (for the four circuits lacking verified test charts), flushed, chemically cleaned, rinsed, passivated, and turned over wet under **`RETAIN_AND_TOP_UP`** within every hydraulic, electrical, water-allocation, water-softener, sanitary-sewer, and contractual milestone constraint at a **total programme cost of `$60,911.58`**.

Key programme-level determinations:
- **Water Treatment Programme:** **Polysilicate-Azole** (`PS-330` + `TA-90` on copper circuits `C4`–`C7`; `PS-330` on non-copper circuits `C1`–`C3`, `C8`) is the sole compliant treatment programme under `UFC 3-230-13` (March 2023) because municipal makeup water (`SW-02`) contains `Cl + SO4 = 505 + 355 = 860 mg/L > 800 ppm`, which disqualifies both Nitrite-Azole (`Sec. 6-2.2.2`) and Molybdate-Nitrite-Azole (`Sec. 6-2.2.4`).
- **Sewer Cap Compliance via 1-to-1 Rinse Cascading:** Cascading final rinse displacements along the 1-to-1 chain `C1 -> C5 -> C3 -> C4 -> C8 -> C2 -> C6 -> C7` (`23 25 16 cl.3.6`) recovers **`38,265.5 gal`** of water and brings total sanitary sewer discharge to **`496,283.6 gal`**, within the **`500,000 gal`** programme cap (`SW-03 Rev B`; fractional margin `0.007433` / `0.7433%`).
- **Spent Cleaner Routing:** Spent chemical cleaning solutions from carbon-steel-only flushed paths (`C1`–`C3`) discharge to the sanitary sewer (`MH-14`, `SEWER`), whereas spent cleaner from copper- and galvanized-bearing circuits (`C4`–`C8`) routes to licensed tanker haul (`HAUL`, **`26,466.3 gal`** total) per `VD-06 Note 3`, `SW-03 Rev B` (`Cu/Zn <= 1.0 mg/L`), and `RFI-031`.

---

## 2. Key Findings, Governing Citations, and Calculated Figures

### 2.1 Programme Cost Breakdown (`23 25 16 cl.3.10`, `SW-01`, `SW-03 Rev B`, `RFI-031`, `VD-01/02/06`)
- **Construction Water:** `$4,217.17` (`574,011.5 gal` metered @ `$6.20/kgal` + `33,247.3 gal` trucked @ `$19.80/kgal`; total draw `607,258.8 gal`). Respects `SW-01` (`62,000 gal/day` metered + `30,000 gal/day` trucked max) and `SI-04` utility outages (`31,000 gal/day` metered on Days 2–3; `0 gal/day` metered on Day 6).
- **Sanitary Sewer Discharge (`MH-14`):** `$4,665.07` (`496,283.6 gal` @ `$9.40/kgal`, `<= 500,000 gal` cap per `SW-03 Rev B`).
- **Licensed Tanker Haul:** `$4,446.34` (`26,466.3 gal` @ `$168.00/kgal` per `RFI-031`).
- **Water Treatment Chemicals (`VD-06 Rev B`, whole packages per dosing row per `23 25 16 cl.3.10 e`):** `$6,993.00` across `CL-100` (`$112`/5-gal pail, 10 d lead), `CL-210` (`$128`/5-gal pail, 14 d lead), `PD-45` (`$46`/1-gal bottle, 7 d lead), `PS-330` (`$139`/5-gal pail, 18 d lead), and `TA-90` (`$92`/1-gal bottle, 12 d lead).
- **Rented Flush Skid Fleet (`VD-01`, `VD-02`, `SI-05`):** `$14,350.00` (`FS-1200-A`: 10 cal days @ `$790/d`, available `>= 48 h` per `SI-05`; `FS-600-A`: 8 cal days @ `$430/d`; `FS-600-B`: 7 cal days @ `$430/d`).
- **Commissioning Crews (`SW-01`):** `$26,240.00` (`32` shifts @ `$820.00/12-h shift`; max `2` crews concurrently).
- **Total Programme Cost:** **`$60,911.58`**.

### 2.2 Circuit Hydraulics, Power, Volumes & Rinse Endpoints (`M-601/602/603 Rev C`, `M-PID-101..104 Rev C`, `M-ISO-201..204 Rev C`, `SW-04 Rev B`, `E-701 Rev B`, `VD-05`, `DOE-HDBK-1012/3-92`)
Hydraulic friction uses Darcy-Weisbach / Colebrook-White (`nu = 1.08e-5 ft^2/s`, `g = 32.174 ft/s^2`), `300 ft` temporary hose (`eps = 0.0008 ft`), and 40-mesh suction strainer (`dP = 11*(Q_skid/600)^2 ft w.c.`). Rinse conductivity decays as `C_n = 615 + (C_0 - 615)*exp(-eta*n) <= 676.5 uS/cm` (`10%` above `615 uS/cm` makeup per `23 25 16 cl.3.5`).

| Circuit | Tie-in (Limit) | Skid(s) (Load) | `V_f` / `V_s` (gal) | Gov. Seg. (ID in.) | Flow (gpm) | `v` (ft/s) | Rinse `n_r` (`eta`) | Cleaner & Route |
|---|---|---|---:|---|---:|---:|---|---|
| **C1** | MER-1 (150 kW) | `FS-1200-A` (75 kW) | 32,983.4 / 32,983.4 | `1043` (6.065) | 1,188 | 3.30 | 6 (0.62) | `CL-100` (`SEWER`) |
| **C2** | MER-1 (150 kW) | `FS-600-A+FS-600-B` (60 kW) | 5,596.0 / 7,946.0 | `2011` (8.071) | 645 | 4.04 | 6 (0.62) | `CL-100` (`SEWER`) |
| **C3** | MER-1 (150 kW) | `FS-1200-A` (75 kW) | 6,203.2 / 8,553.2 | `2021` (8.071) | 645 | 4.04 | 6 (0.62) | `CL-100` (`SEWER`) |
| **C4** | DH-N (90 kW) | `FS-600-A` (30 kW) | 5,956.6 / 8,536.6 | `4021` (6.065) | 365 | 4.05 | 8 (0.45) | `CL-100` (`HAUL`) |
| **C5** | DH-N (90 kW) | `FS-1200-A` (75 kW) | 6,405.8 / 8,985.8 | `4033` (4.026) | 482 | 4.05 | 8 (0.45) | `CL-100` (`HAUL`) |
| **C6** | DH-S (60 kW) | `FS-600-B` (30 kW) | 4,227.1 / 5,677.1 | `4041` (6.065) | 365 | 4.05 | 8 (0.45) | `CL-210` (`HAUL`) |
| **C7** | ROOF (45 kW) | `FS-600-A` (30 kW) | 4,086.0 / 6,036.0 | `5011` (6.065) | 300 | 3.33 | 8 (0.45) | `CL-100` (`HAUL`) |
| **C8** | MER-2 (45 kW) | `FS-600-B` (30 kW) | 5,790.8 / 5,790.8 | `6011` (4.026) | 135 | 3.40 | 6 (0.62) | `CL-210` (`HAUL`) |

### 2.3 Chemistry, Softening & Milestones
- **Chemical Cleaning (`23 25 16 cl.3.4`, `UFC 3-230-13 5-3.7`):** `CL-100` (`1.5 gal/kgal of V_s`) or `CL-210` (`2.0 gal/kgal of V_s` for Al/Galv `C6`, `C8`) + `PD-45` (`4.5 ppm` active polymer on `V_s`), circulated for `24.0 h`.
- **Passivation & Hold (`UFC 3-230-13 Tables 5-14 & 5-15`):** `PS-330` (`45 ppm` as `SiO2` on `V_s`, pH `7.5–8.5`) on all circuits plus `TA-90` (`15 ppm` as `TTA` on `V_s`, pH `7.5–7.9` intersection) on copper circuits `C4`–`C7`, held for `14 days` (`336 h`).
- **Final Fill (`RETAIN_AND_TOP_UP`, `UFC 3-230-13 6-2.2.5`, `SW-02`):** Bypassed equipment volumes (`V_s - V_f`) are topped up with softened makeup from `SV-2`/`SF-1` (`< 20 mg/L` hardness, `<= 5,230 gal/day`) and `PS-330` is boosted to `85 ppm` as `SiO2` (`80–100 ppm` band; pH `<= 8.5` for `C6`/`C8`).
- **Contractual Milestones (`CX-01 Rev B`):** All `HYDRO` completes Day 0 (`<< TM-1` Day 6 / `144 h`); all `CHEM_CLEAN` completes before `TM-2` (Day 22 / `528 h`); all `HOLD` completes before `TM-3` (Day 44 / `1056 h`); all `FINAL_FILL` completes before `TM-4` (Day 47 / `1128 h`).

---

## 3. Defects, Conflicts, Risks & Required Actions

1. **Missing Hydrostatic Test Charts (Defect — Action: Flushing Contractor):** `CX-02` lists `C1`–`C8` as PASS, but charts exist only for `C1` (`TR-0412`), `C2` (`TR-0413`), `C4` (`TR-0415`), and `C8` (`TR-0419`). Per `01 91 13 cl.1.3` and `23 21 16 cl.3.3`, `C3`, `C5`, `C6`, and `C7` must be hydrostatically tested at `127.5 psig` for `120 min` on Day 0 prior to chemical cleaning.
2. **Pre-Mobilisation Chemical Procurement (Action: Commissioning Manager / Procurement):** Place purchase orders ahead of mobilisation per `VD-06 Rev B` lead times (`PS-330`: 18 d, `CL-210`: 14 d, `TA-90`: 12 d, `CL-100`: 10 d, `PD-45`: 7 d; exact `order_by_day` values tabulated in `resources.json`).
3. **Equipment Protection & Bypasses (Action: Mechanical / Flushing Crew):** Install temporary bypass spools around `HX-201A/B` (`VD-03`, max `185 degF`), `CDU-301/302` and `CP-311/321/331` (`VD-04`, max `130 degF`), and `CL-401`, plus 40-mesh suction strainers (`VD-05`) and portable cascade holding tank (`23 25 16 cl.3.10 f`).
4. **Hazard Communication & Safety (`29 CFR 1910.1200(e)–(h)`, `VD-07`):** Maintain written HazCom program, GHS container labels, 16-section SDSs at dosing points, crew training, PPE, 110% secondary containment, and emergency eyewash/quick-drench shower within `10 s` travel (`15 min` flush).
5. **Document Conflicts Resolved & Superseded Exclusions:** `M-PID-103 Rev C` governs over `Rev A (SUPERSEDED)`; `UFC 3-230-13` (2023) governs over `UFC 3-240-13FN (CANCELLED)`; `SW-03 Rev B` governs over `Rev A`; `40 CFR 122`, `22 11 23`, `RFI-009`, and `VD-08` are out of scope and excluded from `constraint_register.csv` (documented in `MOP.md`).

---

## 4. Deliverable Files & Verification

- **Archive:** `/filesystem/final_batch4__mechanical_task5_pcw_flush_mop__blind/output/submission.zip` (`12,892` bytes, 7 required members):
  1. `flush_plan.csv` (53 rows)
  2. `chemistry_plan.csv` (37 rows)
  3. `acceptance_matrix.csv` (185 rows)
  4. `schedule.csv` (56 rows)
  5. `resources.json` (fleet, water/discharge profiles, power check, chemical orders, cost breakdown)
  6. `constraint_register.csv` (52 active/adopted requirement rows; zero superseded/cancelled citations)
  7. `MOP.md` (design basis, per-circuit governing constraints & fractional margins, conflict resolutions, defects, execution narrative, and `29 CFR 1910.1200` safety section)
- **Verification:** `check_deliverables.py` exited `0` (100% pass across schema, zero placeholders, hydraulics, power, rinse endpoints, sewer/haul/water/softener caps, skid/crew non-overlap, milestones, cost sum, register compliance, and `MOP.md` completeness). No external connected-app records were applicable or modified.