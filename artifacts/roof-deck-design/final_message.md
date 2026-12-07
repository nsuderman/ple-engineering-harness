# DC-2 Helena Data Centre (Building A) — Roof Deck Design Final Summary

## Executive Determination

The NORDECK B-36 wide-rib steel roof deck design for Building A (`240 ft × 180 ft` footprint, 6 ft-0 in joist spacing, 3-span continuous condition) is complete, optimized, and independently verified across all ten design scenarios (`S01`–`S10`). The final deliverable package has been written to **`/filesystem/final_batch4__structural_task7_roof_deck_design__blind/output/submission.zip`**.

- **Selected Design:** **5 deck zones** across **14 axis-aligned rectangles** on the `6 ft × 6 ft` grid module, covering all `1,172` decked cells (`42,192 sf`) and excluding all `28` cells touched by framed roof openings `RO-1`, `RO-2`, and `RO-3` (`1,008 sf`), using **2 ex-stock deck gages** (`18 ga` and `22 ga`, 4-week and 2-week lead times within the 9-week procurement allowance; `16 ga` excluded at 14 weeks) and **3 attachment patterns** (`36/9 SCREW-10 ns=4`, `36/9 BP ns=4`, and `36/7 SCREW-10 ns=3`).
- **Installed Cost (`Cost_Plan_CP-RD-2026`):** **`$219,978.40`** (`$165,478.08` deck supply & erect + `$24,375.60` HX-12 support fasteners + `$8,184.48` sidelap connectors + `$21,940.00` indirect set-ups), saving `$11,759` relative to the initial `18/20 ga` baseline (`$231,737`).
- **Diaphragm Classification (`EOR-DC-RD-01` Rev 2, cl 9.3):** **`SEMI-RIGID`** (governing diaphragm-deflection-to-average-storey-drift ratio = `1.17 <= 2.0`).
- **Independent Verification (`check_deliverables.py`):** **PASS (`EXIT 0`, `FAILS = 0`, `WARNS = 0`)** across all gravity, snow drift, C&C uplift, 2D FEA lateral (both linear and polar torsional couples; gross and net `Fpx`; global equilibrium residual `< 1e-4`; regularisation spring share `<= 0.036% << 2%`), DXF geometry/layer/text-containment, BOM/cost reconciliation, and constraint-register rules (`128` active-only rows, `0` invalid rows).

---

## 1. Document Precedence & Conflict Resolution

| Topic | Governing Document | Superseded / Conflicting Sources Excluded | Engineering Resolution |
|---|---|---|---|
| **3D Geometry of Record** (openings, parapets, screens, enclosure, RTUs) | `DC2-A-STR_Roof_Structure_Model_RevC.ifc` (per `T-118` Notes & `DC2-A-STR_Model_Note.txt`) | `A-201 Rev B` (archived/superseded); 2D discrepancies in `A-201 Rev C`, `S-101 Rev 3`, `M-401 Rev C` | IFC Rev C governs: 3 framed openings (`RO-1`: `[96,108]×[48,60]`, `RO-2`: `[132,144]×[120,132]`, `RO-3`: `[180,210]×[60,84]`), continuous `3.5 ft` parapets on all 4 edges, `MEP-PH-1` (`[60,180]×[60,120]`, `h = 12.0 ft`, continuous deck underneath per `OBD-DC2-A` §3), `SCR-N` (`h = 10.0 ft`), `SCR-E` (`h = 8.0 ft`), and `RTU-1`–`RTU-12` (`h = 4.5–6.0 ft`). |
| **Structural Criteria** | `EOR-DC-RD-01` **Rev 2** (31 Jul 2026) | `EOR-DC-RD-01` **Rev 1** (15 May 2026, archived) | Rev 2 governs all load factors, drift rules, serviceability limits, attachment rules, and zoning limits. |
| **Ground Snow Load** | `SNOW-2026-014` Table 6-1 & `EOR-DC-RD-01` Rev 2 cl 2.2, 5.1 | Generic map values; `Hall_A_Deck_Design_2019_Butte.pdf` (different project) | Site-specific AHJ-approved `pg = 63 psf` (incorporating `Met_Station_Records_Canyon_Ferry.csv`), multiplied by RC-III `Is = 1.10`. |
| **Seismic Parameters** | `USGS_ASCE7-22_RC-III_SiteClass-D` (`SDS = 0.44`, `SD1 = 0.24`, `SDC = D`) | `USGS_ASCE7-16_RC-II_SiteClass-C` (2019 preliminary) | Risk Category III (`OBD-DC2-A` §1, `EOR-DC-RD-01` cl 2.1) and Site Class D govern. |
| **DoD Overlay & Roof Live Load** | `UFC 1-200-01` → `UFC 3-301-01` Table E-1, §2-4.5, ¶3-4.1, §1604.3.1 | Standard IBC live-load reduction | Unreduced `Lr = 20 psf` on deck (`At <= 200 sq ft` → `R1 = 1.0`); drift checks mandatory around rooftop obstructions. |
| **Procurement** | `OBD-DC2-A` §5 (`9 weeks` max) & `Deck_Stock_Availability_2026-07.xlsx` | `16 gage` mill order (`14 weeks`) | `16 ga` excluded; ex-stock `18 ga` (`4 wk`) and `22 ga` (`2 wk`) selected. |

---

## 2. Governing Design Basis & Benchmark Snow Drifts

### Design Basis (`deck_design.xlsx` → `DesignBasis`)

| Key | Value | Units | Governing Citation |
|---|---:|---|---|
| `PG_PSF` | `63` | psf | `SNOW-2026-014` Table 6-1; `EOR-DC-RD-01` Rev 2 cl 5.1 |
| `CE` / `CT` / `IS` | `0.90` / `1.00` / `1.10` | — | `EOR-DC-RD-01` Rev 2 cl 2.1, 5.1 |
| `PF_PSF` | `43.66` | psf | `EOR-DC-RD-01` Rev 2 cl 5.1 (`0.7 × 0.9 × 1.0 × 1.1 × 63`) |
| `GAMMA_PCF` / `hb` | `22.19` / `1.968` | pcf / ft | `EOR-DC-RD-01` Rev 2 cl 5.2–5.3 |
| `LR_PSF` | `20` | psf | `UFC 3-301-01` Table E-1; `EOR-DC-RD-01` Rev 2 cl 4.1–4.2 |
| `QH_PSF` / `A_ZONE_FT` | `29.93` / `12.8` | psf / ft | `EOR-DC-RD-01` Rev 2 cl 6.1, 6.2.1 (`V = 115 mph`, `Kz = 1.04`, `Kd = 0.85`) |
| `SDS` / `IE` / `R` | `0.44` / `1.25` / `3.25` | — | `USGS ASCE 7-22 RC-III Site Class D`; `EOR-DC-RD-01` Rev 2 cl 2.1, 7.1 |
| `W_SEISMIC_PSF` | `26.73` | psf | `EOR-DC-RD-01` Rev 2 cl 7.2 (`18.0 + 0.20 × 43.66`) |
| `FPX_KIP` | `195.43` | kip | `LAT-2026-003` §5.1 (`Cs = 0.16923 × 26.73 psf × 43,200 sf`) |
| `WIND_X_KIP` / `WIND_Y_KIP` | `118.0` / `152.0` | kip | `LAT-2026-003` Table 4-1 (strength level; Case 2 at 75% with `±0.15 L`) |
| `DIAPHRAGM_CLASS` | `SEMI-RIGID` | — | `EOR-DC-RD-01` Rev 2 cl 9.3 (`max ratio = 1.17 <= 2.0`) |

### Reported Snow Drifts (`deck_design.xlsx` → `Drifts`)

| Location | Face | Peak Surcharge (psf) | Band From (ft) | Band To (ft) | Drift Mechanism |
|---|---|---:|---:|---:|---|
| `MEP-PH-1` | `W` | `104.28` | `60.00` | `41.20` | Leeward (`lu = 120 ft`, `hd = 4.700 ft`, `w = 18.80 ft`) |
| `SCR-N` | `S` | `89.46` | `163.67` | `147.54` | Windward (`0.75 hd`, `lu = 163.67 ft`, `h = 10.0 ft`) |
| `PARAPET` | `N` | `34.00` | `179.33` | `170.82` | Parapet windward rule (`0.75 hd` capped at `hc = 1.532 ft`) |
| `RTU-1` | `E` | `60.96` | `30.00` | `41.61` | Windward (`0.75 hd`, `lu = 210 ft`, capped at `hc = 2.747 ft`) |

---

## 3. Diaphragm 2D FEA & Lateral Verification (`deck_design.xlsx` → `Diaphragm`)

Modelled per `LAT-2026-003` §6.3 & §7 (`40 × 6` shear panels with 5 cells in series per girder bay, zero-shear holes at `RO-1`/`RO-2`/`RO-3`, axial bars `EA_joist = 87,580 kip`, `EA_girder = 221,850 kip`, perimeter `L5×3-1/2×5/16` edge angle `EA = 74,240 kip`, 8 braced frames as `k/2` springs at column lines, and `1e-4 kip/in` regularisation springs carrying `<= 0.036%` of applied load).

| Scenario | Dir | Max Shear (plf) | Max Defl (in) | Chord Force (kip) | Collector Force (kip) | Defl / Avg Drift | Classification | Status (Limits: `1.60 in`, `38.0 kip`, `58.0 kip`) |
|---|---|---:|---:|---:|---:|---:|---|---|
| `S05` (Wind X) | `X` | `363.1` | `0.519` | `10.69` | `14.82` | `0.58` | `SEMI-RIGID` | PASS |
| `S06` (Wind Y) | `Y` | `703.9` | `1.088` | `25.51` | `16.65` | `1.17` | `SEMI-RIGID` | PASS |
| `S07` (Seismic X) | `X` | `608.6` | `0.836` | `17.48` | `28.50` | `0.52` | `SEMI-RIGID` | PASS |
| `S08` (Seismic Y) | `Y` | `964.2` | `1.396` | `33.43` | `22.21` | `1.04` | `SEMI-RIGID` | PASS (Polar: `q=974.8 <= 1,039.5`, `d=1.390`, `ch=33.28`) |
| `S10` (Seismic X, `Ω0 = 2.0`) | `X` | `608.6` | `0.836` | `17.48` | `57.00` | `0.52` | `SEMI-RIGID` | PASS (Polar: `col=57.08 <= 58.0 kip`) |

---

## 4. Deck Zoning, Performance Envelope & Bill of Materials

### Zone Summary (`deck_design.xlsx` → `Zones` & `CalcSummary`)

| Zone | Deck Spec | Area (sf) | Rects | Gov. Scenario | Shear D / C (plf) | Gravity D / C (psf) | Uplift D / C (psf) | Primary Driver |
|---|---|---:|---:|---|---:|---:|---:|---|
| `Z1` | `18 ga`, `36/9`, `SCREW-10`, `ns=4` | `6,696` | 3 | `S08` | `964.2 / 1,039.5` | `160.94 / 176.87` | `101.16 / 125.96` | Corner Zone 3 uplift (`101.2 psf`) & East wall `RO-3` shear into `BF-Y3/Y4` |
| `Z2` | `22 ga`, `36/9`, `BP`, `ns=4` | `4,608` | 1 | `S07` | `486.9 / 521.5` | `98.18 / 106.45` | `74.22 / 79.96` | South Zone 2 uplift & tuned `G' = 15.6` keeping `S10` Grid A collector `<= 58.0 kip` |
| `Z3` | `18 ga`, `36/7`, `SCREW-10`, `ns=3` | `20,160` | 8 | `S02` | `617.9 / 742.7` | `160.94 / 176.87` | `74.22 / 99.37` | `MEP-PH-1` / `SCR-N` / RTU drifts (`S02`, `S04`) & cl 10.4 opening/edge min |
| `Z4` | `22 ga`, `36/9`, `SCREW-10`, `ns=4` | `3,528` | 1 | `S04` | `584.5 / 694.4` | `103.51 / 106.45` | `74.22 / 79.96` | West Zone 2 uplift & `BF-Y1/Y2` shear at lower 22 ga cost outside `MEP-PH-1` W drift |
| `Z5` | `22 ga`, `36/7`, `SCREW-10`, `ns=3` | `7,200` | 1 | `S04` | `322.8 / 496.3` | `106.25 / 106.45` | `32.32 / 63.41` | Continuous `MEP-PH-1` core (`22 ga` step-down + cl 10.4 opening edge min) |

### Bill of Materials & Cost Breakdown (`deck_design.xlsx` → `BOM`)
- `deck area 18 gage`: **`26,856 sf`** (`$118,703.52` @ `$4.42/sf`)
- `deck area 22 gage`: **`15,336 sf`** (`$46,774.80` @ `$3.05/sf`)
- `support fasteners` (`HX-12`): **`18,056 ea`** (`$24,375.60` @ `$1.35/ea`)
- `sidelap connectors` (total): **`7,856 ea`** (`6,832 ea` `SCREW-10` @ `$1.15/ea` + `1,024 ea` `BP` @ `$0.32/ea` = `$8,184.48`)
- Indirect set-ups (`5` zones × `$900` + `14` rects × `$260` + `2` gages × `$4,800` + `3` patterns × `$1,400`): **`$21,940.00`**
- **Total Installed Cost:** **`$219,978.40`**

---

## 5. Output Files & Verification Artifacts

- **Primary Deliverable Archive:** `/filesystem/final_batch4__structural_task7_roof_deck_design__blind/output/submission.zip` (`29,936 bytes`) containing at archive root:
  1. `deck_design.xlsx` (`9,460 bytes`) — `Zones`, `DesignBasis`, `Drifts`, `CalcSummary`, `Diaphragm`, `BOM` matching template schemas verbatim.
  2. `roof_deck_plan.dxf` (`26,281 bytes`) — feet, project grid coordinates `[0,240] × [0,180]`, layers `S-DECK-ZONE` (14 closed `LWPOLYLINE`s), `S-DECK-TEXT` (5 `TEXT` labels inside zone rectangles), `S-FRAMING`, `S-OPENING`.
  3. `constraint_register.xlsx` (`11,217 bytes`) — `Register` sheet with `128` verified active-document requirements (`<= 150` rows, `0` superseded citations, `<= 1` document, `<= 3` clauses, `<= 8` numbers per row).
  4. `design_basis.md` (`11,412 bytes`) — full narrative documenting conflict resolution, snow/wind/seismic bases, FEA diaphragm analysis & classification, stiffness–collector trade-offs, per-zone drivers, and cost optimization.
- **Reproducible Build & Verification Scripts:** `scripts/analyze_roof.py`, `scripts/build_deliverables.py`, and `check_deliverables.py` (all checks passed with `EXIT 0`, `FAILS = 0`, `WARNS = 0`). No open blockers remain.