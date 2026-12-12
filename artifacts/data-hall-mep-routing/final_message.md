The coordinated IFC4 model for Data Hall `hall_seed000_d000` has been built, verified clash-free, and validated with `express_rules=True` (0 errors).

### 1. Deliverables
- **Self-contained builder script**: `output/solution.py` (uses `ifcopenshell==0.8.4` + `numpy` + stdlib only; all drawing data baked in as literals; no PNG reading; deterministic; CLI runtime ~2.0 s `< 300 s`; writes to `sys.argv[1]`, default `output/model.ifc`).
- **Coordinated IFC4 model**: `output/model.ifc` (276 `IfcProduct` solids, millimetre project units, 2D profile points only, spatial hierarchy `IfcProject -> IfcSite -> IfcBuilding -> IfcBuildingStorey`, `IfcDistributionSystem` assignments, and `Pset_DCM_*` property sets).
- **Drawing-note reconciliation log**: `output/reconciliation.json`.
- **Independent mechanical verifier**: `check_deliverables.py` (all 38 checks PASS).

---

### 2. Rebuilt Coordination Background (from Sheets `A-101`, `A-301`, `A-601`, `A-602`, `M-101`, `E-101`, `F-101`)
- **Room & slabs (`A-101`, `A-301`, `A-602`)**: `27000 × 21000 mm` hall (`45 × 35` tiles at `600 mm` pitch), structural slab top at `-900 mm`, `35 mm` raised access floor panel at `z = -35..0 mm` (`865 mm` clear plenum below panel), ceiling slab soffit at `+3600 mm`, and `200 mm` CMU perimeter walls.
- **Structural columns (`A-101`, `A-301` Note 4, `A-602`)**: 6 columns (`COL-A1..C2`, `600 × 600 × 3600 mm`, `z = 0..3600 mm`) at Grid `A/B/C` (`x = 8400, 16800, 25200 mm`) × Grid `1/2` (`y = 8400, 16800 mm`).
- **IT cabinets (`A-101`, `A-601`)**: 128 racks (`IfcFurniture` / `USERDEFINED` / `"Rack"`), `119 × C1` (`600 × 1200 × 2000 mm`) and `9 × N1` (`800 × 1200 × 2000 mm`), placed across Rows A–F (`22, 23, 18, 23, 22, 20` racks respectively) with footprint-centre facing rotations (`South = 180°` on Rows A, C, E; `North = 0°` on Rows B, D, F).
- **CRAHs (`A-601`, `M-101`)**: 22 `IfcUnitaryEquipment` (`AIRHANDLER`) units — 4 perimeter units (`CRAH-01..04`, `1200 × 900 × 2000 mm`, facing North, tiles `B01, P01, AC01, AQ01`) and 18 in-row units (`CRAH-A01..F03`, `600 × 1200 × 2000 mm`, 3 per row).
- **PDUs (`A-101` Note 8, `A-601`, `E-101`)**: 6 `IfcElectricDistributionBoard` (`DISTRIBUTIONBOARD`) units (`PDU-01..PDU-06`, `762 × 813 × 1959 mm`, `225 kVA`) with fronts flush to their served row (`AJ05/AJ14/AJ23` facing South; `AK10/AK19/AK28` facing North).
- **Cold-aisle containment (`A-301` Detail 3, `A-602`)**: `CAC-BC` (between Rows B & C, `y = 7200 mm`) and `CAC-DE` (between Rows D & E, `y = 12600 mm`), split at the cross aisle into 4 roof panels (`1400 W × 55.5 THK`, `z = 2000..2055.5 mm`) and 8 end doors (`60 × 2055.5 mm`).
- **Sprinklers (`F-101`, `A-301`)**: 79 `IfcFireSuppressionTerminal` (`SPRINKLER`) heads — 63 ceiling heads (deflector at `z = 3574.6 mm`, including heads relocated clear of `COL-B2` and `COL-C2`) and 16 in-aisle heads beneath the containment roofs (deflector at `z = 1890.0 mm`).

---

### 3. Coordinated MEP Routing & Verification Results
All three services enter at the West wall `(x = 0, y = 9900 mm)` (`E-101`, `M-101`) as straight axis-aligned segments serving shared hot-aisle corridors (`y = 4500, 9900, 15300 mm`), with branch endpoints trimmed by `half_width + 3 mm` at T-junctions to eliminate solid overlap:
- **Power Busway (`BW-1`, `128 × 147 mm`, `IfcCableSegment`/`BUSBARSEGMENT`)**: Overhead tier `z_center = 2950.0 mm` (`z = 2876.5..3023.5 mm`), 5 segments, total length **66.03 m**.
- **Telecom Cable Tray (`CT-1`, `683 × 127 mm`, `IfcCableCarrierSegment`/`CABLETRAYSEGMENT`)**: Under-floor plenum tier `z_center = -200.0 mm` (`z = -263.5..-136.5 mm`, permitted per `A-301` Note 3 and `A-602`), 5 segments, total length **66.55 m**.
- **Chilled-Water Pipe (`CHW-1`, DN100, bare OD `114.3 mm`, modelled at jacketed insulated OD `168.3 mm` per `M-101` Note 4, `IfcPipeSegment`/`RIGIDSEGMENT`)**: Overhead tier `z_center = 2750.0 mm` (`z = 2665.85..2834.15 mm`), 6 segments including South perimeter CRAH gallery branch at `y = 1500 mm`, total length **94.06 m**.

**Mechanical gate results (`python3 check_deliverables.py`):**
- **Schema gate**: `IFC4 express_rules=True` — **0 errors**.
- **Clash gate**: Full-model 3D AABB overlap check across all 276 products — **0 hard clashes (> 2.0 mm)**.
- **Connectivity gate**: Single connected network per service reaching `(0, 9900 mm)` (`dist = 5.0 mm`); **100.0%** row length coverage within `2500 mm` across all 6 rows for all 3 services (`>= 80%` required); CHW within **816.3 mm** of all 22 CRAHs (`<= 2500 mm` required).
- **Code compliance**: Overhead headroom **2666.0 mm** (`>= 2600 mm`); clearance below every ceiling sprinkler deflector **551.1 mm** (`>= 460 mm` and clear of 450 mm NFPA 13 obstruction zone); under-floor elevation **`[-263.5, -136.5] mm`** (within `[-900, -55] mm`); tray–busway separation **3013.0 mm** (`>= 300 mm`); **0** CHW intrusions into the `1800 mm` dedicated electrical space above PDUs; **0** runs wider than `1200 mm`; all 4 containment roofs protected by in-aisle sprinkler heads.