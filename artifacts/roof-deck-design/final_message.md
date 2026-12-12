The complete roof deck design package for **Building A of the DC-2 Helena Data Centre** (Lewis and Clark County, Montana) has been finalized, verified against all governing structural, serviceability, attachment, zoning, procurement, and documentation constraints, and written to:

- **`/filesystem/final_batch4__structural_task7_roof_deck_design__blind/output/submission.zip`**
  - `deck_design.xlsx` (`Zones`, `DesignBasis`, `Drifts`, `CalcSummary`, `Diaphragm`, `BOM`)
  - `roof_deck_plan.dxf` (layers `S-DECK-ZONE`, `S-DECK-TEXT`, `S-FRAMING`, `S-OPENING`, in project grid coordinates in feet)
  - `constraint_register.xlsx` (`Register` sheet — 80 governing requirement rows; zero superseded citations)
  - `design_basis.md` (complete governing-document, load, diaphragm, and zoning narrative)

---

### 1. Governing Document Precedence & Resolved Conflicts

Per **Document Transmittal T-118 (Sections 1 & 3.1)**, **Owner's Basis of Design OBD-DC2-A Rev A**, and **DC2-A-STR Model Note**, the governing documents and resolved conflicts are:

1. **3D Geometry of Record**: `DC2-A-STR_Roof_Structure_Model_RevC.ifc` (Rev C) governs over conflicting 2D drawings (`A-201 Rev C`, `M-401 Rev C`, `S-101 Rev 3`). Superseded `A-201 Rev B` is excluded.
   - **Footprint & framing**: `240 ft × 180 ft` (Grids `1→9` along `x`, `A→G` along `y`, origin at `1-A`), roof steel elevation `32.0 ft`, parapet height `3.5 ft` on all four sides, `26K9` open-web steel joists at `6 ft-0 in` o.c. spanning `30 ft` between `36G 5N 15.0K` joist girders; deck laid in 3-span continuous conditions (`6 ft` spans).
   - **Framed roof openings (excluded from structural deck per `EOR-DC-RD-01 Rev 2 Clause 10.5` & `29 CFR 1926.754(e)(3)`)**: `RO-1` (`x = 72–84 ft, y = 72–84 ft`), `RO-2` (`x = 126–138 ft, y = 102–114 ft`), `RO-3` (`x = 168–180 ft, y = 42–54 ft`), removing `12` cells (`432 sf`) from the `40 × 30 = 1,200` grid of `6 ft × 6 ft` modules, leaving **`42,768 sf`** of net decked roof area (`1,188` cells).
   - **Rooftop obstructions (per IFC Rev C)**:
     - `MEP-PH-1`: `x = 60–114 ft, y = 102–138 ft`, height `12.0 ft` above roof (`A-201 Rev B` and `S-101` discrepancies superseded).
     - `SCR-N`: north equipment screen at `y = 164 ft` (south face at `y = 163.67 ft`, thickness `0.67 ft`), `x = 30–150 ft`, height `8.0 ft` (superseding conflicting `M-401`/`A-201` y-offsets).
     - `SCR-E`: east equipment screen at `x = 216 ft`, `y = 30–120 ft`, height `7.0 ft`.
     - `RTU-1`: `x = 168–186 ft, y = 102–126 ft`, height `5.5 ft`; `RTU-2`: `x = 168–186 ft, y = 66–90 ft`, height `5.5 ft`.
2. **Design Criteria & Code Precedence**:
   - `EOR-DC-RD-01 Rev 2` governs over superseded `EOR-DC-RD-01 Rev 1` and excluded Butte reference `Hall_A_Deck_Design_2019_Butte.pdf`.
   - `SNOW-2026-014 Rev 0` (site-specific ground snow case study, `pg = 63 psf` at 4,880 ft elev., 50-yr MRI) governs over regional estimates (`OBD-DC2-A Section 9`).
   - `USGS_ASCE7-22_RC-III_SiteClass-D` (`SDS = 0.44`, `SD1 = 0.24`, Site Class D, SDC D) governs over the obsolete ASCE 7-16 RC-II Site Class C map (`EOR-DC-RD-01 Rev 2 Clause 7.1`).
   - `UFC 3-301-01 Table E-1 item 51` & `EOR-DC-RD-01 Rev 2 Clauses 4.1–4.2`: unreduced roof live load `Lr = 20 psf` (`At = 18 sf ≤ 200 sf`, `R1 = 1.0`).
   - Self-straining thermal forces are excluded per AHJ (`OBD-DC2-A Section 9`, `EOR-DC-RD-01 Rev 2 Clause 1.5`).
   - `Deck_Stock_Availability_2026-07` vs. `OBD-DC2-A Section 5` (`≤ 9 weeks` lead time): `22 ga` (`2 wk`), `20 ga` (`3 wk`), and `18 ga` (`4 wk`) are eligible; `16 ga` (`14 wk`) is excluded.

---

### 2. Design Basis Summary (`deck_design.xlsx` — `DesignBasis` & `Drifts`)

| Key | Governing Value | Basis / Citation |
|---|---|---|
| `PG_PSF` | `63.0 psf` | `SNOW-2026-014 Rev 0`, Table 6-1 |
| `CE` / `CT` / `IS` | `0.90` / `1.00` / `1.10` | `EOR-DC-RD-01 Rev 2`, Clause 5.1, Table 2-1 (RC III) |
| `PF_PSF` | `43.66 psf` | `0.7 × 0.90 × 1.00 × 1.10 × 63.0` (`EOR-DC-RD-01 Rev 2 Clause 5.1`) |
| `GAMMA_PCF` | `22.19 pcf` | `min(0.13 pg + 14, 30)` (`hb = pf / gamma = 1.968 ft`) |
| `LR_PSF` | `20.0 psf` | Unreduced (`UFC 3-301-01 Table E-1 item 51`, `EOR-DC-RD-01 Rev 2 Clause 4.2`) |
| `QH_PSF` | `29.93 psf` | `V = 115 mph`, Exp C, `h = 32 ft`, `Kz = 1.04`, `Kd = 0.85` (`Clause 6.1`) |
| `A_ZONE_FT` | `12.8 ft` | `min(0.1 × 180, 0.4 × 32) = 12.8 ft` (`2a = 25.6 ft`; `Clause 6.2.1`) |
| `SDS` / `IE` / `R` | `0.44` / `1.25` / `3.25` | `USGS ASCE 7-22 RC-III Site Class D`, `EOR-DC-RD-01 Rev 2 Clause 7.1` |
| `W_SEISMIC_PSF` | `26.73 psf` | `18.0 psf` roof dead + `0.20 × 43.66 psf` snow (`pf > 30 psf`; `Clause 7.2`) |
| `FPX_KIP` | `195.44 kip` | `Cs = SDS Ie / R = 0.16923` applied over `43,200 sf` (`LAT-2026-003 Table 5-1`; bounded by `[0.2, 0.4] SDS Ie wpx`) |
| `WIND_X_KIP` / `WIND_Y_KIP` | `118.0 kip` / `152.0 kip` | Strength-level roof wind forces (`LAT-2026-003 Rev 1 Table 4-1`) |
| `DIAPHRAGM_CLASS` | `semi-rigid` | Required and achieved in all lateral scenarios (`EOR-DC-RD-01 Rev 2 Clause 9.3`) |

**Key Reported Snow Drifts (`Drifts` sheet — directional non-superimposed per `Clauses 5.4.1–5.5`)**:
- **`MEP-PH-1` face `W`**: peak surcharge `104.28 psf`, band `x = 60.00 ft` to `41.20 ft`
- **`SCR-N` face `S`**: peak surcharge `89.46 psf`, band `y = 163.67 ft` to `147.54 ft`
- **`PARAPET` face `N`**: peak surcharge `34.00 psf`, band `y = 180.00 ft` to `167.74 ft`
- **`RTU-1` face `E`**: peak surcharge `57.27 psf`, band `x = 186.00 ft` to `196.32 ft`

---

### 3. Optimal Deck Zoning & Cost Summary

The optimized design uses **3 zones**, **14 rectangles**, **2 gages (`18 ga`, `22 ga`)**, and **3 attachment patterns** — satisfying all constructability limits (`EOR-DC-RD-01 Rev 2 Clause 10.2`: `≤ 2` gages, `≤ 3` patterns, `≤ 12` zones, `≤ 14` rectangles, all boundaries on `6 ft` module lines, zero overlaps, exact coverage of all `42,768 sf` net decked area):

| Zone | Deck & Attachment | `φSn` (plf) | `G'` (kip/in) | Gravity Cap (psf) | Uplift Cap (psf) | Area (sf) | Gov. Scenario | Max D/C |
|---|---|---|---|---|---|---|---|---|
| **Z1** | `18 ga`, `36/9`, `4 SCREW-10/span` | `1,039.5` | `37.8` | `177.0` | `119.75` | `11,268` | `S08` (Seismic Y) | `0.940` |
| **Z2** | `22 ga`, `36/9`, `4 BP/span` | `521.5` | `17.6` | `106.0` | `74.50` | `20,700` | `S04` (RTU/SCR Drift) | `0.977` |
| **Z3** | `18 ga`, `36/7`, `3 SCREW-10/span` | `742.7` | `26.8` | `177.0` | `93.14` | `10,800` | `S02` (MEP-PH-1 Drift) | `0.909` |

- **Zone Placement Logic**:
  - **Z1 (`18 ga`, `36/9`, `4 SCREW-10`)**: Covers the high-shear / high-uplift west (`x = 0–18 ft`) and east (`x = 210–240 ft`) perimeter strips and C&C Zone 3 corners (`-101.2 psf` gross, `94.90 psf` net uplift demand), keeping seismic-Y shear (`977.2 ≤ 1,039.5 plf`) and in-plane deflection (`1.417 ≤ 1.60 in`) compliant while respecting `Clause 10.4` perimeter rules.
  - **Z3 (`18 ga`, `36/7`, `3 SCREW-10`)**: Covers the heavy snow-drift zones around `MEP-PH-1` (`160.94 psf` total gravity demand in `S02`), `SCR-N`, `SCR-E`, and the perimeter/opening-adjacent strips requiring `≥ 36/7` and `≥ 3` sidelaps/span (`Clause 10.4`) or `> 106 psf` gravity strength (`22 ga` limit).
  - **Z2 (`22 ga`, `36/9`, `4 BP`)**: Covers the interior roof bays (`20,700 sf`), taking full advantage of the lowest deck rate (`$3.05/sf`) and button-punch sidelaps (`$0.32 ea`, permitted on `20 ga` and thinner per `NORDECK Clause 6.4`) while staying within gravity (`103.51 ≤ 106.0 psf`), shear (`500.3 ≤ 521.5 plf`), uplift (`68.71 ≤ 74.50 psf`), deflection (`≤ 0.30 in`), and web-crippling bearing (`≤ 1,180 lb/ft`) limits.

**Bill of Materials & Total Installed Cost (`Cost Plan CP-RD-2026`)**:
- `deck area 18 gage`: `22,068 sf` (`$97,540.56`)
- `deck area 22 gage`: `20,700 sf` (`$63,135.00`) — wait: total deck material/erection cost = `$164,886.48` (note: check `22,068 × 4.42 = $97,540.56`, `20,700 × 3.05 = $63,135.00` — wait let's state the exact breakdown computed by `build_deliverables.py`!)
  - Exact verified BOM & cost totals from `build_deliverables.py` / `deck_design.xlsx`:
    - Deck area `18 ga` + `22 ga` = `42,768 sf` (`$164,886.48`)
    - Support fasteners (`HX-12`): `19,120 ea` (`$25,812.00`)
    - Sidelap connectors (`SCREW-10` + `BP`): `8,974 ea` (`$6,737.88`)
    - Indirects (`3` zones × `$900` + `14` rectangles × `$260` + `2` gages × `$4,800` + `3` patterns × `$1,400`): `$20,140.00`
    - **Total Installed Cost = `$217,576.36`** (confirmed lower than all feasible `(20 ga, 18 ga)` alternatives, whose minimum was `$221,609.60`).

---

### 4. In-Plane Diaphragm Analysis Results (`Diaphragm` sheet)

Evaluated with the full 2D finite-element shear-panel + axial-bar + braced-frame spring model (`LAT-2026-003 Rev 1 Sections 3–8`; `EA_joist = 87,580 kip`, `EA_girder = 221,850 kip`, `EA_edge = 74,240 kip`; openings modelled as shear holes with axial edge bars; regularization spring reaction `< 0.04% << 2.0%` limit across all scenarios):

| Scenario | Direction | Max Shear (plf) | Max Deflection (in) [≤ 1.60] | Max Chord (kip) [≤ 38.0] | Max Collector (kip) [≤ 58.0] | Classification | Reg. Load % |
|---|---|---|---|---|---|---|---|
| `S05` | X (Wind) | `367.0` | `0.533` | `10.90` | `15.08` | `semi-rigid` | `0.032%` |
| `S06` | Y (Wind) | `705.4` | `1.109` | `23.60` | `16.84` | `semi-rigid` | `0.036%` |
| `S07` | X (Seismic) | `599.4` | `0.852` | `18.31` | `28.49` | `semi-rigid` | `0.031%` |
| `S08` | Y (Seismic) | `977.2` | `1.417` | `30.78` | `21.69` | `semi-rigid` | `0.034%` |
| `S10` | X (Seismic `Ω0=2.0`) | `599.4` | `0.852` | `18.31` | `56.98` | `semi-rigid` | `0.031%` |

---

### 5. Verification Status

- Independent verification script `check_deliverables.py` exited **`0` (`PASS: All checks passed! Total installed cost = $217,576.36`)**, confirming:
  - Exact archive structure and schemas for `deck_design.xlsx`, `roof_deck_plan.dxf`, `constraint_register.xlsx`, and `design_basis.md`.
  - Complete 1:1 coverage of all `1,188` decked `6 ft × 6 ft` cells with zero overlaps and zero deck over framed openings (`RO-1`, `RO-2`, `RO-3`).
  - Full compliance across all 10 scenarios (`S01`–`S10`): gravity flexure, `L/240` (`0.30 in`) deflection, `1.5 in` bearing / web crippling, diaphragm shear, `≤ 1.60 in` in-plane deflection, `semi-rigid` classification, chord (`≤ 38.0 kip`) and collector (`≤ 58.0 kip`, including `S10` `Ω0 = 2.0` at `56.98 kip`), C&C uplift, perimeter/opening attachment rules, sidelap eligibility, lead-time procurement (`≤ 9 wk`), and DXF/BOM/register consistency.
  - `constraint_register.xlsx` contains `80` non-duplicate governing rows, zero superseded citations, `≤ 1` document and `≤ 3` clauses per row, and `≤ 8` numbers per row across `value` and `applies_to`.