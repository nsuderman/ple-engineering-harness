# Building A2 — Lateral Force Resisting System Delegated Package Summary

## 1. Executive Determination

The delegated wind lateral package for **Building A2 at the Northern Divide Data Campus (Lewis and Clark County, Montana)** is complete, independently verified, cost-optimized, and packaged at **`/filesystem/final_batch4__structural_task5_wind_diaphragm_shear__blind/output/submission.zip`** (`68,412 bytes`, containing all five required deliverable files).

Every wind scenario (`W01`–`W12`, Allowable Stress Design basis **`0.6W`** for strength/drift and **`0.6D + 0.6W`** for precast panel stability per `EOR-NDDC-A2-S01 Rev 2 §3.3, §5.8`) meets all acceptance criteria under the required **`DIAPH-MT 1.0`** semi-rigid orthotropic Q4 finite-element procedure (`EOR-NDDC-A2-S01 Rev 2 §9`, `NDDC-AHJ-014 §3`):

- **Total Installed Package Cost:** **`$203,833.73`** (`$106,166.27` below the `$310,000.00` cap in `OBD-NDDC-A2 §4.7`)
- **Distinct Roof Deck Types:** **`4`** (`D22-36/4-2`, `D22-36/4-4`, `D22-36/7-4`, `D18-36/9-5` — satisfies `<= 4` cap in `OBD-NDDC-A2 §4.6`)
- **Maximum Roof Deck Shear DCR (ASD):** **`0.931`** (`<= 1.000`)
- **Maximum Chord / Collector Axial DCR (ASD):** **`0.596`** (`<= 1.000`)
- **Maximum Relative Diaphragm Deflection (ASD):** **`0.3806 in`** (X-axis) and **`0.5408 in`** (Y-axis), both **`<= 0.5500 in`** (`OBD-NDDC-A2 §4.4`, `EOR-NDDC-A2-S01 §8.2`)
- **Maximum Precast Pier Drift (ASD):** **`0.0409 in`** (`<= h/400 = 0.8400 in`, `EOR-NDDC-A2-S01 §8.3`)
- **Maximum Panel Base Shear (`B1`) DCR (ASD):** **`0.980`** (`<= 1.000` across all 63 panels; zero violations against `1.40 kip/ft` per `KRS-CN §3.1–3.2`)
- **Mesh Convergence (`L2` vs `L3`, Wall Line `W` in `W01`):** **`0.17%`** (`<= 5.0%` per `EOR-NDDC-A2-S01 §9.7`)
- **Global Force Equilibrium Residual (All 12 Scenarios):** **`< 1e-6 kips`** in X and Y axes
- **Verification Example VE-1 (`EOR-NDDC-A2-S01 §9.8`):** Exact agreement on every published metric.

---

## 2. Governing Design Criteria, Library Standards & Resolved Conflicts

| Parameter / Issue | Governing Value | Governing Source(s) | Superseded / Non-Governing Source(s) |
|---|---|---|---|
| Code & Wind Basis | **2021 IBC / ASCE 7-16**, Risk Category **III**, Exposure **C**, `V = 115 mph`, `Kd = 0.85` | `NDDC-AHJ-014 §1–2`; `EOR-NDDC-A2-S01 Rev 2 §3.1, §4.1`; `UFC 3-301-01 Table 2-2` | `EOR-NDDC-A2-S01 Rev 0` (superseded: RC II, 105 mph) |
| Topographic Factor `Kzt` | **`1.19`** (uniform across roof) | `TS-2026-02 §4`; `EOR-NDDC-A2-S01 Rev 2 §4.3` | `EOR-NDDC-A2-S01 Rev 0` (`1.00`); `HallB_Lateral_Study_2023` (Building A1) |
| Ground Elevation Factor `Ke` | **`0.8671`** (`zg = 3,940.0 ft` NAVD 88) | `ALTA-2025-77 §1`; `EOR-NDDC-A2-S01 Rev 2 §4.4` | Default `Ke = 1.00` |
| Velocity Pressures | **`q_h(28 ft) = 28.75 psf`**, **`q_p(31 ft) = 29.36 psf`**, **`q_p(36 ft) = 30.29 psf`** | `EOR-NDDC-A2-S01 Rev 2 §4.2`; `WT-2026-07 §6.1` | — |
| As-Built Plan & Roof Deck Area | `240 ft x 180 ft` gross less **`60 ft x 40 ft`** NE generator yard notch and **`40 ft x 30 ft`** mechanical well = **`39,600 sf`** net deck | `A-101 Rev C`; `S-201 Rev C`; `NDDC-A2_Federated_Model_2026.ifc` | `A-101 Rev A` (superseded clean rectangle) |
| North Mechanical Screen Wall | Panels **`N108–N111`** (`x = 96 to 168 ft`), solid precast **`top_z = 36.0 ft`** (`8.0 ft` parapet cantilever above `h = 28.0 ft`) | `SR-2026-118 §5.1–5.3`; `NDDC-A2_Federated_Model_2026.ifc` | `PC-S01` (2024 schedule showing `31.0 ft`); `A-301 Rev C` |
| Field Opening in Panel `S14` | `8 ft x 10 ft` field opening leaves **`S14-P1 = 2.5 ft`** effective pier (`1.5 ft` leg dropped `< 2.0 ft` minimum); **`73`** total effective piers across **`63`** panels | `NDDC-A2_Federated_Model_2026.ifc`; `EOR-NDDC-A2-S01 Rev 2 §5.3–5.4` | `PC-S01` (2024); `PC-S02 Rev 1` (superseded) |
| Zone `Z22` 4-ft Span Stiffness | **`G'_used = 1.15 * G'_6ft`** (`17.8 * 1.15 = 20.47 kip/in`, strength unchanged at `980 / 2.35 = 417.02 plf`), `EAy = 17,400 kip/ft` | `CDS-B36 Note 2, Note 4`; `SJ-201 Note 2`; `EOR-NDDC-A2-S01 Rev 2 §7.2–7.3` | Unadjusted 6-ft span `G'` |
| Diaphragm Deflection & Library Standards | **`0.55 in`** relative diaphragm deflection limit governs strictly over `UFC 3-301-01 Table 2-1` (verified pp. 34–35: wall finish framing `L/600` to `L/120`); `29 CFR 1926.704/757` governs construction erection only | `OBD-NDDC-A2 §4.4`; `EOR-NDDC-A2-S01 Rev 2 §8.2`; `UFC 3-301-01 Table 2-1 & 2-2` | `EOR-NDDC-A2-S01 Rev 0` (`L/360`) |
| Analysis Method & Mesh Level | **`DIAPH-MT 1.0`** semi-rigid orthotropic Q4 FEA, **Level `L2`** (`H = 5.0 ft`, `1,584` elements, `1,682` nodes) | `EOR-NDDC-A2-S01 Rev 2 §9`; `NDDC-AHJ-014 §3` | Flexible/rigid approximations (`HallB_Lateral_Study_2023`) |

---

## 3. Verification Benchmark (`VE-1`), Convergence & Sensitivity

- **Verification Example `VE-1` (`EOR-NDDC-A2-S01 Rev 2 §9.8`):** `240` Q4 elements / `273` nodes (target `240/273`), applied resultant `Fy = 20.00 kips` (`20.00`), wall reactions `10.00 / 10.00 kips` (`10.00 / 10.00`), max unit shear `185.23 plf` (`185.2`), max chord bar force `2.57 kips` (`2.57`), max Y displacement `0.1669 in` (`0.1669`) — **EXACT MATCH**.
- **Mesh Convergence (`EOR-NDDC-A2-S01 Rev 2 §9.7`):**
  - `L1` (`10.0 ft`, `396` elements): max unit shear `551.38 plf`, `W01` Wall Line `W` reaction `48.383 kips`
  - `L2` (`5.0 ft`, `1,584` elements): max unit shear `784.10 plf`, `W01` Wall Line `W` reaction `48.543 kips`
  - `L3` (`2.5 ft`, `6,336` elements): max unit shear `1,034.40 plf`, `W01` Wall Line `W` reaction `48.624 kips`
  - `L2` vs `L3` key reaction difference = **`0.17%`** (`<= 5.0%` PASS).
- **Sensitivity Checks:** Both uniform `Z22` smeared `EAy = 13,920 kip/ft` (`max reaction diff = 0.0109 kips`, `max drift diff = 0.00151 in`, `max B1 DCR = 0.980`) and reversed `E2` windward normal (`max deck DCR = 0.880`, `max drift = (0.3711, 0.5442) in`, `max B1 DCR = 0.998`) pass all hard constraints.

---

## 4. Final Structural Design, Governing Wall Loads & Installed Cost

- **Roof Steel Deck (`39,600 sf`, 4 types, `$139,744.00`):**
  - `D22-36/4-2` (`$3.05/sf`, `S_ASD = 417.02 plf`, `G' = 17.8 kip/in`, `Z22 G'_used = 20.47 kip/in`): `Z11, Z13, Z22, Z23, Z31, Z42`
  - `D22-36/4-4` (`$3.40/sf`, `S_ASD = 527.66 plf`, `G' = 22.4 kip/in`): `Z32, Z41`
  - `D22-36/7-4` (`$3.85/sf`, `S_ASD = 761.70 plf`, `G' = 35.1 kip/in`): `Z21, Z33, Z43`
  - `D18-36/9-5` (`$5.72/sf`, `S_ASD = 1,791.49 plf`, `G' = 63.5 kip/in`): `Z12`
- **Chords & Collectors (`12` lines, `1,300 ft`, `$18,404.73`):**
  - `PL3x3/8` (`3.83 lb/ft`, `$2.85/lb`): `C-S, C-N1, C-N2, C-E, C-W, K-N2, K-E2, O-S, O-N, O-W, O-E` (`1,260 ft`, `$13,753.53`)
  - `PL12x1` (`40.80 lb/ft`, `$2.85/lb`): `C-E2` (`40 ft`, `$4,651.20`) — stiffens the re-entrant generator-yard boundary to keep Y-axis diaphragm deflection within `0.55 in` at minimal installed cost.
- **Governing Wind Scenarios & Peak ASD Shear Wall Reactions:**
  - `S`: **`W07`** (`33.88 kips`) | `E`: **`W05`** (`19.78 kips`) | `N2`: **`W08`** (`26.34 kips`)
  - `E2`: **`W01`** (`47.24 kips`) | `N1`: **`W07`** (`22.35 kips`) | `W`: **`W01`** (`48.54 kips`)
- **Precast Panel Connections (`63` Panels, `73` Effective Piers):**
  - Type `E1` Deck-to-Panel Embeds (`4.20 kips` ASD, `<= 8 ft` o.c., `>= 2`/panel): **`141` ea** @ `$185.00/ea` = **`$26,085.00`**
  - Type `B1` Panel Base Shear (`1.40 kip/ft` ASD): all 63 panels pass (`max DCR = 0.980`; included in panel price)
  - Type `T1` Base Tie-Down Assemblies (`88 kips` ASD uplift, `0.6D + 0.6W` on gross panel area): **`8` panels** @ `$2,450.00/panel` = **`$19,600.00`**
- **Total Package Installed Cost:** **`$203,833.73`** (`$139,744.00` deck + `$18,404.73` chords/collectors + `$26,085.00` E1 embeds + `$19,600.00` T1 tie-downs; **`$106,166.27`** below the `$310,000.00` cap).

---

## 5. Delivered Package & Verification Status

All five deliverables are verified inside **`/filesystem/final_batch4__structural_task5_wind_diaphragm_shear__blind/output/submission.zip`** (`68,412 bytes`):
1. **`lateral_schedule.xlsx`** (`23,552 bytes`) — 9 worksheets matching template schemas verbatim (`DeckZones` 12 rows, `ChordSchedule` 12 rows, `Piers` 73 rows, `ShearWalls` 72 rows, `Diaphragm` 216 rows, `Chords` 144 rows, `Drift` 24 rows, `Convergence` 3 rows, `Cost` 7 rows).
2. **`diaphragm_plan.dxf`** (`110,839 bytes`) — Feet (`$INSUNITS = 2`), all 7 `Spec 01 33 00 §1.7` layers populated, `TRANSVERSE` (`W01`) and `LONGITUDINAL` (`W03`) wind plans with explicit `ASD` notes and all zone/chord/reaction/quarter-point shear callouts numerically cross-checked against `lateral_schedule.xlsx`.
3. **`constraint_register.xlsx`** (`11,945 bytes`) — Sheet `Register` with `99` active-document rows (`<= 150` cap, 1 active doc/row, `<= 3` clauses/row, `<= 8` numeric tokens/row, zero superseded/Hall B citations, 100% verbatim-verified against active corpus fulltext).
4. **`calculations.pdf`** (`19,538 bytes`) — 5-page `8.5 x 11 in` portrait calculation package covering all `EOR-NDDC-A2-S01 §11.1` required sections.
5. **`design_basis.md`** (`10,102 bytes`) — Exact `Spec 01 33 00 §1.6` Tables 1 and 2, compliance summary, and complete document conflict resolution prose.

Independent verification (`check_deliverables.py`) passes all schema, benchmark (`VE-1`), equilibrium, re-analysis, convergence, cross-deliverable numerical agreement, and verbatim corpus-citation checks with exit code `0`. No blockers remain.