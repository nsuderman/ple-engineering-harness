# Building A2 — Lateral Package Determination & Final Engineering Summary

The complete delegated lateral design package for **Building A2 (Northern Divide Data Campus, Lewis and Clark County, Montana)** has been designed, verified against the criteria's VE-1 benchmark and L1/L2/L3 mesh convergence tests, cost-optimized under all governing constraints, independently re-analyzed, forensically audited against every active drawing, schedule, and peer-review comment, and packaged to **`/filesystem/final_batch4__structural_task5_wind_diaphragm_shear__blind/output/submission.zip`**.

All reported design quantities are **Allowable Stress Design (ASD, `0.6W` for wind effects; `0.6D + 0.6W` for panel overturning stability)** evaluated at the governing **Level L2 (`H = 5.0 ft`, 1,584 elements)** semi-rigid `DIAPH-MT 1.0` mesh per `EOR-NDDC-A2-S01 Rev 2` Sec 3.3 and Sec 9.7.

---

## 1. Peer-Review Fixes Completed & Verified

1. **`constraint_register.xlsx` (`SJ-201 | Note 1`):** Verified verbatim against `SJ-201_Joist_and_Girder_Schedule.xlsx` (*"Joists run north-south at 5 ft 0 in on centre throughout; the deck therefore spans east-west between joists at 6 ft 0 in"*). Split into two atomic rows with zero internal numeric contradiction:
   - `SJ-201 | Note 1 | Typical north-south joist spacing on centre | 5 | ft | All zones except Z22`
   - `SJ-201 | Note 1 | Typical east-west roof deck span between joists | 6 | ft | All zones except Z22`
2. **`lateral_schedule.xlsx` (`ChordSchedule` vs `Cost` reconciliation):** Eliminated the `$0.01` banker's rounding discrepancy on the two 30 ft `PL3x3/8` opening collectors (`O-W` and `O-E`, exact `30 * $10.9155 = $327.465`) by writing exact 4-decimal unrounded line costs in `ChordSchedule`. `sum(ChordSchedule PL3x3/8) = $13,753.5300` now matches `Cost` (`1,260 ft * $10.9155/ft = $13,753.5300`) and total `ChordSchedule = $18,404.7300` matches `Cost` to `< $0.0001`, enforced programmatically in `check_deliverables.py`.

---

## 2. Governing Design Basis & Wind Load Parameters

| Parameter | Governing Value | Governing Citation |
| --- | --- | --- |
| Governing Code & Load Standard | 2021 IBC (Montana ARM 24.301.131); ASCE/SEI 7-16 | `NDDC-AHJ-014` Sec 1 |
| Risk Category / Exposure / $V$ / $K_d$ | Risk Category III, Exposure C, $V = 115\text{ mph}$, $K_d = 0.85$ | `NDDC-AHJ-014` Sec 2 |
| Topographic Factor $K_{zt}$ | `1.19` (all elevations, all azimuths, no height reduction) | `TS-2026-02` Sec 4; `EOR-NDDC-A2-S01 Rev 2` Sec 4.3 |
| Site Elevation $z_g$ & Ground Elevation Factor $K_e$ | $z_g = 3940.0\text{ ft}$ NAVD 88 $\Rightarrow K_e = e^{-0.0000362 \times 3940.0} = 0.867077$ | `ALTA-2025-77` Sec 1; `EOR-NDDC-A2-S01 Rev 2` Sec 4.4 |
| Roof Deck Bearing Height $h$ & $q_h$ | $h = 28.00\text{ ft}$, $K_z(28) = 0.96809$, $q_h = 28.746\text{ psf}$ (strength) / $17.247\text{ psf}$ (ASD) | `SR-2026-118` Sec 3; `EOR-NDDC-A2-S01 Rev 2` Sec 4.2 |
| Typical Parapet Top ($31.00\text{ ft}$) | $K_z(31) = 0.98906$, $q_p(31) = 29.368\text{ psf}$ (cantilever ratio $29.50/28.00 = 1.0536$) | `SR-2026-118` Sec 4; `EOR-NDDC-A2-S01 Rev 2` Sec 6.3–6.4 |
| North Screen Wall Top ($36.00\text{ ft}$, `N108–N111`) | $K_z(36) = 1.02069$, $q_p(36) = 30.308\text{ psf}$ (solid 8.0 ft parapet, ratio $32.00/28.00 = 1.1429$) | `SR-2026-118` Sec 5.2–5.3; `NDDC-A2_Federated_Model_2026.ifc` |
| As-Built Plan Area & Building Grid | $240\text{ ft} \times 180\text{ ft}$ less $60\text{ ft}\times 40\text{ ft}$ NE generator yard notch and $40\text{ ft}\times 30\text{ ft}$ mechanical well = **39,600 sf**; grids `A`–`G` ($X = 0, 40, 80, 120, 160, 200, 240\text{ ft}$) and `1`–`6` ($Y = 0, 40, 80, 120, 160, 180\text{ ft}$) | `NDDC-A2_Federated_Model_2026.ifc`; `A-101 Rev C`; `S-201 Rev C` |
| As-Built Panels & Active Piers | **63 precast wall panels**, **73 active shear wall piers** (field-cut opening `S14-O1` leaves 2.5 ft west leg retained and 1.5 ft east leg neglected per Sec 5.4 $< 2.0\text{ ft}$) | `NDDC-A2_Federated_Model_2026.ifc`; `EOR-NDDC-A2-S01 Rev 2` Sec 5.3–5.4 |
| Analysis Method & Mesh Level | Semi-rigid `DIAPH-MT 1.0` FEM at **Level L2 (`H = 5.0 ft`)**, $\Omega_d = 2.35$, ASD `0.6W` | `NDDC-AHJ-014` Sec 3; `CDS-B36` Note 2; `EOR-NDDC-A2-S01 Rev 2` Sec 9 |

---

## 3. Solver Verification, Mesh Convergence & Global Equilibrium

* **Verification Example VE-1 (`EOR-NDDC-A2-S01 Rev 2` Sec 9.8):** Exact agreement (`240` elements, `273` nodes, applied $F_Y = 20.000\text{ kips}$, $R_W = R_E = 10.000\text{ kips}$, largest unit shear $= 185.23\text{ plf}$ vs. `185.2 plf`, largest chord force $= 2.571\text{ kips}$ vs. `2.57 kips`, largest Y displacement $= 0.1669\text{ in}$ vs. `0.1669 in`).
* **Mesh Convergence (`EOR-NDDC-A2-S01 Rev 2` Sec 9.7):**
  * **L1 (`H = 10.0 ft`, 396 elements):** $R_W(\text{W01}) = 45.580\text{ kips}$, max corner shear $= 513.87\text{ plf}$, max deflection $= 0.5370\text{ in}$.
  * **L2 (`H = 5.0 ft`, 1,584 elements — Production):** $R_W(\text{W01}) = 45.771\text{ kips}$, max corner shear $= 567.85\text{ plf}$, max deflection $= 0.5440\text{ in}$.
  * **L3 (`H = 2.5 ft`, 6,336 elements):** $R_W(\text{W01}) = 45.866\text{ kips}$, max corner shear $= 636.93\text{ plf}$, max deflection $= 0.5478\text{ in}$.
  * Relative change in $R_W(\text{W01})$ from L2 to L3 is **`0.21% <= 5.0%`** (**PASS**).
* **Global Equilibrium:** $\sum F_{\text{applied}} - \sum R_{\text{piers}} < 10^{-11}\text{ kips}$ in both X and Y across all 12 wind scenarios (`W01`–`W12`).

---

## 4. Optimized Lateral Design & Compliance Summary (All 22 Hard Constraints Passed)

* **Total Installed Package Cost:** **`$207,949.73`** ($\le \$310,000.00$ cap per `OBD-NDDC-A2` Sec 4.7):
  * **Roof Deck (39,600 sf, 4 distinct deck types $\le 4$ per `OBD-NDDC-A2` Sec 4.6):** **`$138,960.00`**
    * `D20-36/4-2` ($G' = 26.5\text{ kip/in}$, cap $587.23\text{ plf}$, `$3.48/sf`): `Z13` — 3,600 sf (`$12,528.00`)
    * `D22-36/4-2` ($G' = 17.8\text{ kip/in}$, cap $417.02\text{ plf}$, `$3.05/sf`; in `Z22` $G' = 1.15 \times 17.8 = 20.47\text{ kip/in}$ with unadjusted cap $417.02\text{ plf}$ per `CDS-B36` Note 4 & `EOR Rev 2` Sec 7.3): `Z11, Z22, Z23` — 10,200 sf (`$31,110.00`)
    * `D22-36/4-4` ($G' = 22.8\text{ kip/in}$, cap $629.79\text{ plf}$, `$3.34/sf`): `Z21, Z31, Z42` — 10,800 sf (`$36,072.00`)
    * `D22-36/7-4` ($G' = 32.6\text{ kip/in}$, cap $842.55\text{ plf}$, `$3.95/sf`): `Z12, Z32, Z33, Z41, Z43` — 15,000 sf (`$59,250.00`)
    * Peak deck shear DCR: **`0.889`** $\le 1.00$ (**PASS**).
  * **Chords & Collectors (12 lines, 1,300 ft, ASTM A572 Gr 50 @ `$2.85/lb`):** **`$18,404.73`**
    * `PL12x1` (`$116.28/ft`): `C-E2` (40 ft along re-entrant notch wall `E2`) = `$4,651.20`
    * `PL3x3/8` (`$10.9155/ft`): 11 remaining lines (`C-S, C-N1, C-N2, C-E, C-W, K-N2, K-E2, O-S, O-N, O-W, O-E`, 1,260 ft total) = `$13,753.53`
    * Peak chord/collector DCR: **`0.512`** $\le 1.00$ (**PASS**).
  * **Type E1 Deck-to-Panel Embeds (`KRS-CN` Sec 2.1–2.4):** **141 embeds** @ `$185` = **`$26,085.00`** (exact minimum satisfying $4.20\text{ k/embed}$, $\le 8\text{ ft}$ o.c., $\ge 2$/panel; 0 excess).
  * **Type B1 Panel Base Shear (`KRS-CN` Sec 3.1–3.2):** All 63 panels $\le 1.40\text{ kip/ft}$; governing panel `E201` peak $V_{\text{ASD}} = 13.78\text{ kips} \le 14.00\text{ kips}$ (**DCR = `0.985` $\le 1.00$ — PASS**).
  * **Type T1 Panel Base Tie-Downs (`KRS-CN` Sec 4.1–4.3 & `EOR Rev 2` Sec 5.8):** **10 panels** (`N201, N202, N204, E201, E202, E203, E204, N110, N112, W15`) @ `$2,450` = **`$24,500.00`**; max uplift $T = 29.30\text{ kips} \le 88.0\text{ kips}$ (**DCR = `0.333` — PASS**; 0 excess).
  * **Serviceability Limits:** Max relative diaphragm deflection **`0.5440 in <= 0.55 in`** (`OBD-NDDC-A2` Sec 4.4 & `EOR Rev 2` Sec 8.2; L3 $= 0.5478\text{ in}$); max pier drift **`0.0411 in <= 0.84 in`** ($h/400$, `EOR Rev 2` Sec 8.3).
* **Governing Wind Scenario per Wall Line:** `S: W07`, `E: W05`, `N1: W07`, `W: W01`, `N2: W03`, `E2: W01`.

---

## 5. Document Conflict Resolutions

1. **2024 Rectangular Drawings (`A-101 Rev A`, `PC-S01`) vs. 2026 As-Built Model (`NDDC-A2_Federated_Model_2026.ifc`, `A-101 Rev C`, `S-201 Rev C`):** Adopted the 39,600 sf as-built plan with the $60\text{ ft}\times 40\text{ ft}$ NE generator yard notch and $40\text{ ft}\times 30\text{ ft}$ mechanical well on grids `A`–`G` and `1`–`6`.
2. **As-Built Field-Cut Opening `S14-O1` (`PC-S01` / `PC-S02 Rev 2` vs. 2026 IFC):** Modeled `S14-O1` ($s = 194.5\text{–}202.5\text{ ft}$ in `S14`), retaining the 2.5 ft west leg (`S14-P1`) and neglecting the 1.5 ft east leg ($< 2.0\text{ ft}$ per `EOR Rev 2` Sec 5.4).
3. **North Mechanical Screen Wall (`PC-S01` / `PC-S02 Rev 1` vs. `SR-2026-118` Sec 5.2 & 2026 IFC):** Modeled panels `N108–N111` as solid precast extending to `36.00 ft` ($q_p(36) = 30.308\text{ psf}$, 8.0 ft parapet cantilever).
4. **Superseded Criteria & Wind Parameters (`EOR Rev 0`, 2024 Pre-Application Memo vs. `EOR Rev 2`, `NDDC-AHJ-014`, `TS-2026-02`, `ALTA-2025-77`):** Used `EOR Rev 2`, $V = 115\text{ mph}$ (Risk Cat III), $K_{zt} = 1.19$, and $K_e = 0.867077$ (not $1.0$).
5. **Out-of-Scope Campus Study (`HallB_Lateral_Study_2023` — Building A1):** Excluded entirely from design and from `constraint_register.xlsx`; used semi-rigid `DIAPH-MT 1.0` per `NDDC-AHJ-014` Sec 3.
6. **Zone `Z22` 4 ft Joist Span (`SJ-201` Note 2 & `CDS-B36` Note 4 vs. `EOR Rev 2` Sec 7.3):** Applied `1.15x` multiplier to $G'$ only; retained unadjusted `CDS-B36` ASD shear strength.

---

## 6. Delivered Package & Independent Verification

All five required files are packaged inside **`/filesystem/final_batch4__structural_task5_wind_diaphragm_shear__blind/output/submission.zip`** (65,264 bytes) and verified with `check_deliverables.py` (**exit 0, ALL CHECKS PASSED**):

1. **`lateral_schedule.xlsx`** (23,403 bytes) — All 9 required worksheets (`DeckZones`, `ChordSchedule`, `Piers`, `ShearWalls`, `Diaphragm`, `Chords`, `Drift`, `Convergence`, `Cost`) matching exact template headers, zero blank/`TBD`/`N/A` cells, exact 1:1 agreement with independent `DIAPH-MT 1.0` re-analysis across all 12 scenarios, and exact cross-sheet cost reconciliation (`DeckZones` = `$138,960.00`, `ChordSchedule` = `$18,404.73`, `Cost` total = `$207,949.73`).
2. **`diaphragm_plan.dxf`** (106,124 bytes) — Plan view drawing in feet (`$INSUNITS=2`) using strictly the 7 required `Spec 01 33 00` Sec 1.7 layers (`S-DIAP-SHEAR`, `S-DIAP-ZONE`, `S-WALL-REAC`, `S-CHRD`, `S-COLL`, `S-ANNO-TEXT`, `S-GRID`), drawn on the exact `S-201 Rev C` / `A-101 Rev C` building grid (`A`–`G` at `X = 0..240 ft` by `40 ft`, `1`–`6` at `Y = 0, 40, 80, 120, 160, 180 ft`), with **100% of all `TEXT` annotations strictly on `S-ANNO-TEXT`**, template placeholder removed, showing both **`TRANSVERSE`** and **`LONGITUDINAL`** plan views and stating **`ASD (0.6W)`** on its face.
3. **`constraint_register.xlsx`** (11,788 bytes) — Sheet `Register` with 99 verified atomic rows ($\le 150$), covering all 12 core active project documents plus `UFC 3-301-01`, single document per row, $\le 3$ clauses and $\le 8$ numbers per row, zero superseded or Building A1 citations, and verbatim clause/value verification against the active corpus.
4. **`calculations.pdf`** (18,086 bytes) — Portrait $8.5\text{ in} \times 11\text{ in}$ calculation package with explicit **ASD (`0.6W`)** notice on page 1, VE-1 verification, L1/L2/L3 convergence, all 7 `EOR-NDDC-A2-S01 Rev 2` Sec 11.1 sections, and full numeric agreement with `lateral_schedule.xlsx`.
5. **`design_basis.md`** (7,740 bytes) — Design basis narrative containing the exact two Markdown tables required by `Spec 01 33 00` Sec 1.6 (`| item | value | source |` with all 9 required keys and `| line | governing scenario |` for all 6 wall lines) plus prose resolution of every document conflict.