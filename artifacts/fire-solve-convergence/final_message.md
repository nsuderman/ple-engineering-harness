### Determination & Signed Disposition (`10/10/2025`)

**Disposition:** **REJECT** steady-solve Attempt 3 (`borrego` SLURM Job `41304`) and **STOP** Mulshi Simulation Labs Pvt Ltd from starting a fourth steady-solve attempt on **CFDME-2025-041** (Ocotillo Additive Structures, WUI Wildfire Exposure, Phase 1). All three contractor recommendations in `log.solve_20251009_attempt3.txt` (reducing velocity under-relaxation from `0.30` to `0.20`, tightening GAMG pressure tolerance to `1.0e-8`, or loosening `residualControl` to `Ux = 1.0e-3` and `p = 1.0e-4` to harvest a cycle-averaged initial condition) are **rejected**. **Authorize** an immediate clean rebuild to transient multi-region conjugate-heat-transfer (CHT) Large-Eddy Simulation (LES) in `fireFoam` (OpenFOAM v2312) on the `11,214,862`-cell production mesh (`OAS-WUI-01_revC`).

**Deliverable written and verified on disk:**
- `/filesystem/CFDME-2025-041_transient_solve_disposition_revA.docx` (`57,085` bytes, 10 pages, 12 tables, on The CFD ME letterhead with Authorizing PE block for **Gordon Selby, PE, Arizona PE #48213**, Technical Reviewer block for **Marguerite Falk, PE, Arizona PE #42798**, dated **10/10/2025**, and verbatim firm stamp boundary language: *"CFD thermal analysis only. Fire-resistance rating certified separately by others."*)
- Connected app check: Mail (`0` emails) and Calendar (`0` events) were queried; all governing project records resided under `/filesystem`.

---

### 1. Residual Plateau Diagnosis, Plume Puffing Mode & Non-Existence of a Steady Solution

- **What the plateau is:** In Attempt 3 (`log.solve_20251009_attempt3.txt`), residuals decayed smoothly through iteration `400`, then locked into a periodic limit-cycle plateau from iteration `400` through `800`: `Ux` initial residual oscillated between `3.24e-4` and `7.83e-4` (dimensionless), `p` between `2.02e-5` and `2.86e-5` (dimensionless), and `T` between `8.02e-5` and `1.28e-4` (dimensionless), unaffected by loosening `residualControl` at iterations `500` and `700`. Plume-centreline Probe 0 at `(1.50, 0.00, 8.00) m` oscillated coherently (`1157.4 K` to `1259.1 K`, `Uz = 4.49 m/s` to `6.24 m/s`). This is **not** numerical stalling; it is the physical buoyant-plume puffing instability (periodic necking and toroidal vortex shedding at the plume base).
- **Expected vs. observed puffing frequency and period (`D = 3.00 m`, `CFDME_Modeling_Standards_Fire_rev4.pdf §4`, Cetegen–Ahmed correlation $f = 1.5\,D^{-1/2}\text{ Hz}$):**
  - **Expected:** $f = \mathbf{0.87\text{ Hz}}$ (exact `0.8660 Hz`), period $T = \mathbf{1.15\text{ s}}$ (exact `1.1547 s`).
  - **Observed (Attempt 3 autocorrelation):** period $T = \mathbf{1.15\text{ s}}$, corresponding frequency $f = \mathbf{0.87\text{ Hz}}$ (exact `0.8696 Hz`).
  - **Closeness as a percentage:** **`0.41 %` difference** (**`99.59 %` agreement**) against the unrounded exact Cetegen–Ahmed formula (`0.00 %` difference at two decimals against the rounded `1.15 s` / `0.87 Hz` standard values).
- **Does a steady solution exist?** **No.** Per `CFDME_Modeling_Standards_Fire_rev4.pdf §4` (*"No time-invariant resolution"*), buoyant fire plumes oscillate continuously and **no time-invariant flow field exists** that any relaxation or residual-tolerance schedule can converge to. Across the SOW §3.1 wind speeds (`5.0 m/s`, `8.0 m/s`, `12.0 m/s`) at `D = 3.00 m` ($\sqrt{g D} = 5.42\text{ m/s}$), the Froude numbers are `Fr = 0.92, 1.47, 2.21` (dimensionless), placing the entire matrix in the mixed-convection wildfire regime (`§2`), which mandates transient wind-forced buoyancy-reacting LES in `fireFoam` (`§3–§5`).

---

### 2. Standards Conformance of the Delivered Setup & Required Corrections

Audited against `CFDME_Modeling_Standards_Fire_rev4.pdf` (rev 4, effective `08/15/2025`), `CFDME_QA_Verification_Standard_rev3.pdf` (rev 3, effective `07/01/2025`), and `CFDME-2025-041-SOW-01` (signed `10/08/2025`):

| Subsystem / Clause | Delivered Status | Required Standard-Conforming Setting |
| :--- | :--- | :--- |
| **Solver & loop (`§3.1`, `§4`)** | **Non-conforming** (`fireFoam` forced into steady SIMPLE loop) | Retain `fireFoam` v2312; run transient PIMPLE/LES with adaptive CFL (`maxCo = 0.90`, `maxDeltaT = 0.01 s`). |
| **Turbulence (`§5`)** | **Non-conforming / prohibited** (`RAS kEpsilon`) | Switch to `simulationType LES` with **WALE** (preferred for wall-loaded thermal domains) or **Dynamic Smagorinsky** (Germano–Lilly, `2 × dx` test filter), LES wall functions, and post-startup `y+` check. |
| **Radiation (`§3.4`, App. A)** | **Non-conforming** (`fvDOM` 32 rays with single-band `greyMeanCombustion`) | Retain `fvDOM` S4-equivalent angular quadrature; switch to **2-band** `wideBandAbsorptionEmission` split at `2.5 μm` (`1200 K` to `1700 K`) + cavity radiation (`ε = 0.90` concrete, `0.25` galvanized steel). |
| **Combustion (`§3.3`)** | **Non-conforming** (`EDC` solved every 5 outer iterations) | Retain `EDC` (`Cgamma = 2.1377`, `Cnum = 0.4083`, `v2005`, 5-species `C7H16` surrogate, `4.463e7 J/kg`); solve chemistry **every transient time step** and verify `30.1 MW` (`10,040 kW/m × 3.00 m`) HRR. |
| **Multi-region CHT (`§6`)** | **Non-conforming** (single-region fluid-only solve) | Enable 5-region CHT (`atmosphere`, `50 mm` `outerLeaf`, `205 mm` open `cavity` with `fvDOM`, `50 mm` `innerLeaf`, discrete `3.8 mm` galvanized steel `ties` at `600 mm` o.c., `25 mm` embedment, perfect thermal contact). |
| **Thermophysics (`§3.5`, App. A)** | **Partial** (fluid conforming; solid properties absent) | Retain fluid `hePsiThermo` / `reactingMixture` / `sutherland` / `janaf` / `perfectGas` (`308.15 K` / `35.00 °C`). Add solid properties: concrete `k = 1.4 W/(m·K)`, `ρ = 2200 kg/m³`, `c_p = 900 J/(kg·K)`; steel ties `k = 45 W/(m·K)`, `ρ = 7850 kg/m³`, `c_p = 490 J/(kg·K)` (temperature-dependent where tabulated). |
| **Wind inlet (`§3.2`)** | **Partial** (ABL velocity conforming; RANS `k`/`epsilon` fields non-conforming) | Retain `atmBoundaryLayerInletVelocity` profile; replace RANS `k`/`epsilon` inlet fields with LES-consistent turbulence BCs and parameterize across all 6 SOW cases. |
| **Time control (`§4`)** | **Non-conforming** (9 differing entries; file says `endTime 2000`, run stopped at `800`) | Replace with the authorized `controlDict` below. |
| **Archived DWA template & schemes (`§7`)** | **Non-conforming / prohibited** (`OAS_case_setup_from_DWA.txt`, `rhoSimpleFoam`/`kOmegaSST`, `steadyState`, first-order upwind) | Quarantine and prohibit reuse per `§7`; use second-order transient LES schemes (`backward` time; `Gauss linear` / `limitedLinear` advection). |
| **Geometry of record (`SOW §2, §8`)** | **Conforming** (`OAS-WUI-01_revC` active) | Keep `OAS-WUI-01_revC` (`305 mm` double-wythe wall); do **not** remesh to `OAS-WUI-01_revD` (`+610 mm` parapet) without a signed Change Order. |

---

### 3. Authorized Time-Control Block & Comparison Against Mulshi's Delivered `controlDict`

- **Governing reference dictionary:** `Firm/Standards/Reference_Cases/fireFoam_transient_controlDict.txt` governs every case-specific ceiling and default left open by `CFDME_Modeling_Standards_Fire_rev4.pdf §4`: **`maxDeltaT = 0.01 s`**, initial **`deltaT = 0.001 s`**, **`startFrom latestTime`**, and **`writePrecision 8`**.
- **Largest allowed `writeInterval` (to 4 decimals):** **`0.0461 s`** (exact upper bound $T/25 = 1.154701\text{ s}/25 = 0.046188\text{ s}$; nearest 4-decimal rounding `0.0462 s` yields `24.99` samples/cycle, whereas `0.0461 s` strictly satisfies $\ge 25$ samples/cycle at `25.05` samples/cycle; from rounded $T = 1.15\text{ s}$, $1.15\text{ s}/25 = 0.0460\text{ s}$). Supersedes reference `0.1000 s` (`11.55` samples/cycle).
- **Shortest allowed `endTime` (to 2 decimals):** **`31.10 s`** (`8.00 s` initial-transient clearance per `three_grid_study_outputs.txt` and `Phase 1 Report rev B §5.3` + `23.094 s` for `20` exact puffing cycles = `31.094 s` exact / `31.09 s` rounded; `31.10 s` guarantees `20.005 ≥ 20` full cycles post-startup; `31.00 s` if using rounded `1.15 s`).

**All 9 differing entries (Mulshi's delivered `Case/system/controlDict` vs. Authorized):**
1. `startFrom`: `startTime` → **`latestTime`**
2. `endTime`: `2000` (outer iterations; Attempt 3 terminated at `800`) → **`31.10`** (`31.10 s` physical simulated time; exact `31.09 s`)
3. `deltaT`: `0.01` (`0.01 s` fixed pseudo-step) → **`0.001`** (`0.001 s` initial step)
4. `adjustTimeStep`: `no` → **`yes`**
5. `maxCo`: `(absent)` → **`0.9`** (`0.90` dimensionless)
6. `maxDeltaT`: `(absent)` → **`0.01`** (`0.01 s`, from `fireFoam_transient_controlDict.txt`)
7. `writeControl`: `timeStep` → **`adjustableRunTime`**
8. `writeInterval`: `100` (`100` time steps) → **`0.0461`** (`0.0461 s`)
9. `writePrecision`: `6` (significant digits) → **`8`** (significant digits)

*(Unchanged 8 entries: `application fireFoam`, `startTime 0` [`0.00 s`], `stopAt endTime`, `purgeWrite 0`, `writeFormat ascii`, `writeCompression off`, `timeFormat general`, `runTimeModifiable true`.)*

---

### 4. Mesh Used in Attempt 3, Verification Coverage vs. Gaps & Carry-Forward Settings

- **Mesh used in Attempt 3:** Production 5-region CHT mesh (`Case/constant/polyMesh`, `borrego/41287`, `log.snappyHexMesh_20251009.txt`, `3 h 12 min` on `32 cores`, geometry `OAS-WUI-01_revC`): **`11,214,862` cells**, `33,782,116` faces, `12,168,244` points, domain `120.0 m × 120.0 m × 40.0 m` (`5.7228e5 m³`), 5 `cellZones` (`atmosphere` `9,872,108`, `outerLeaf` `582,214`, `cavity` `212,486`, `innerLeaf` `460,872`, `ties` `87,182`), 6 coupled `faceZones`, min cell volume `3.02e-6 m³` (equivalent edge `0.0145 m`), min face area `4.88e-4 m²`.
- **What verification COVERS:** Direct `checkMesh` pass on the production mesh (`Mesh OK`, max non-orthogonality `58.34° ≤ 65°`, max skewness `2.14 ≤ 4.0`, max AR `8.42`, max openness `3.14e-16`), plume resolution index **`D*/dx = 3.76 m / 0.50 m = 7.52`** (`7.5`, inside `[5.0, 10.0]` per `QA Verification Standard rev 3 §5.1`), and geometric tie/leaf refinement topology (`level 5/6/7`).
- **What verification DOES NOT COVER:** (1) Post-solve **Pope resolved-TKE** (`≥ 80 %`) on the production mesh (`84 %` was measured solely on the `11,196,000`-cell fluid-only study mesh at `z = 60.0 m`); (2) mesh sensitivity of **solid leaves, open cavity convection/radiation, and `3.8 mm` steel ties** (never modeled in the three-grid study); (3) post-startup near-wall **`y+`** (`Fire Std rev 4 §5`); (4) domain-top truncation sensitivity (`40.0 m` vs. `60.0 m`); and (5) actual production-mesh transient `dt_avg` and `Co_max`. *(Roache/Richardson GCI is intentionally excluded per `QA Std rev 3 §4 & §6`.)*
- **What carries forward (including wind inlet defining settings):** The `11,214,862`-cell production mesh (`OAS-WUI-01_revC`), `fireFoam` v2312 binary, fluid thermophysics (`308.15 K`), `EDC` 5-species mechanism (reconfigured to solve every time step), `fvDOM` 32-ray angular framework (upgraded to 2 bands at `2.5 μm` + cavity radiation), the 5 plume probes (plus a `0.75 D* = 2.82 m` Pope TKE probe and tie/unexposed-face monitors), and the **`atmBoundaryLayerInletVelocity`** velocity inlet settings:
  - `Uref = 8.0 m/s` (Case 3.1-B; matrix: `5.0 m/s`, `8.0 m/s`, `12.0 m/s`), `Zref = 6.10 m` (`6.096 m`), `z0 = 0.03 m`, `d = 0.00 m`, `flowDir = (cos 240°, sin 240°, 0)` (matrix: `240°` and `270°`), with RANS `k`/`epsilon` inlet fields replaced by LES-consistent turbulence BCs.

---

### 5. Cost Projection, Falk Basis Audit, Courant Implications & Attempt 3 Consumption

- **Falk projection basis wall clock (`three_grid_study_outputs.txt` fine grid: `40.00 s` in `5 h 45 min` = `6.96 sim s/h` / `8.625 min/sim s`):**
  - **One authorized case (`31.10 s` / exact `31.09 s`):** **`4 h 28 min`** (`4 h 27 min` at `31.00 s`; `3 h 19 min` for the `23.09 s` post-startup window alone).
  - **Full SOW §3.1 6-case matrix (`2` directions × `3` speeds; `270°` is already inside SOW §3.1):** **`26 h 49 min`** (`26 h 44 min` at `31.00 s`).
- **Can the Falk basis (`20251009_Falk_runtime_projection_basis.eml`) be met? NO:**
  - **Fixed mesh — NOT MET:** Study mesh (`11,196,000` cells, fluid-only, `z = 60.0 m`, min cell volume `1.936e-3 m³`) ≠ production mesh (`11,214,862` cells, 5-region CHT, `z = 40.0 m`, min cell volume `3.02e-6 m³` — `641.1×` smaller volume, `8.62×` smaller edge).
  - **Fixed solver stack — NOT MET:** Production adds 5-region CHT, cavity `fvDOM`, and 2-band `fvDOM`.
  - **Fixed core count — NOT MET:** Fine-grid study logged `borrego + cloud burst` with **no recorded core count**.
  - **Rate from actual production grid (no cross-grid transfer) — NOT MET:** No transient run exists on the production mesh.
  - **Per-case × SOW count (6 cases, no restart discount) — MET** (with CFL caveat at `12.0 m/s`), **Solver wall clock only — MET**, **Labeled as projection under stated assumptions — MET**.
- **Time step & Courant margin implications — and value of the figure:** The fine-grid study ran at `dt_avg = 0.0022 s` (`4.55×` below `maxDeltaT = 0.01 s`), `mean Co = 0.47`, and **`max Co = 0.90` against `maxCo = 0.90` — zero (`0.00`) Courant margin**. Because the solve is strictly CFL-governed with zero headroom, moving onto a mesh with `8.62×` smaller minimum cell edge (`0.0145 m` vs. `0.1246 m`) adjacent to the exposed wall and cavity ties will force smaller `dt` on top of extra CHT and 2-band radiation work per step. Therefore, **`4 h 28 min` / `26 h 49 min` is worth ONLY an optimistic lower bound (a floor)** — not a defensible schedule or budget estimate. A short transient pilot on the actual production mesh at a fixed, logged core count is required before committing Sprint 2 schedule and remaining cloud-burst funds (`$4,100` remaining of `$6,200` budgeted).
- **Attempt 3 consumption vs. one authorized case & downstream usability:**
  - **Consumed (`borrego` Job `41304`):** **`6 h 41 min`** wall clock on **`64 cores`** (4 nodes), **`424.3 CPU-h`** (`26.73 node-hours`), **`3.14 GiB/rank`** peak RSS (`201.0 GiB` aggregate) for `800` unconverged steady iterations.
  - **Comparison:** **`2 h 13 min` more** (`+49.5 %`, **`1.49×`–`1.50×`**) than one projected authorized case (`4 h 28 min`), and `0 h 56 min` (`1.16×`) more than the `40.00 s` fine-grid study (`5 h 45 min`).
  - **Downstream usability:** **Zero solution fields or restart files are usable downstream.** Discard all Attempt 3 `U, p, h, T, k, epsilon`, species, and radiation fields — do **not** use them as an LES initial condition or cite any Attempt 3 outputs in Phase 1 Report rev B. Only the non-field diagnostic proof (`1.15 s` puffing mode, clean 64-rank decomposition, `3.14 GiB/rank` memory check) and the pre-existing conforming setup elements carry forward.