### Formal Disposition — CFDME-2025-041 (Dated 10/10/2025)

**Disposition:** **REJECTED — DO NOT PROCEED WITH STEADY-SOLVE ATTEMPT 4.**  
Mulshi Simulation Labs' third steady-solve attempt (`log.solve_20251009_attempt3.txt`, SLURM Job `41304`) is formally rejected, along with all three operator recommendations (reducing velocity under-relaxation to `0.2`, tightening GAMG pressure tolerance to `1e-8`, or loosening outer residual controls to accept a cycle-averaged steady field). The case is redirected to a compliant **transient Large-Eddy Simulation (LES)** in `fireFoam` under the authorized parameters below.

**Deliverable written & verified:**  
`/filesystem/CFDME-2025-041_transient_solve_disposition_revA.docx` (Word technical note on `THE CFD ME` letterhead, dated `10/10/2025`, with authorizing PE stamp block for **Gordon Selby, PE — AZ PE #48213**, reviewer concurrence block for **Marguerite Falk, PE — AZ PE #42798**, and verbatim stamp boundary language: *"CFD thermal analysis only. Fire-resistance rating certified separately by others."*).

---

### 1. Residual Plateau, Plume Puffing Physics & Steady-State Existence
- **What the plateau is:** Not numerical stalling or pressure-solver noise, but the **deterministic, physical periodic puffing instability** of the $3.00\text{ m}$ buoyant reacting fire plume. Between outer iterations 400 and 800, $U_x$ initial residuals locked into a periodic band ($3.24 \times 10^{-4}$ to $7.83 \times 10^{-4}$) and $p$ initial residuals locked into $2.02 \times 10^{-5}$ to $2.86 \times 10^{-5}$, while plume-centreline Probe 0 at $(1.50, 0.00, 8.00)\text{ m}$ oscillated by $\sim 40.00\text{ K}$ peak-to-peak in $T$ and $\sim 2.40\text{ m/s}$ peak-to-peak in $U_z$.
- **Expected vs. observed frequency & period (Cetegen–Ahmed correlation, `CFDME_Modeling_Standards_Fire_rev4` §4, $D = 3.00\text{ m}$):**
  - **Expected:** $f = 1.5 \cdot D^{-1/2} = \mathbf{0.87\text{ Hz}}$ (exact $0.866025\text{ Hz}$); $T = 1/f = \mathbf{1.15\text{ s}}$ (exact $1.154701\text{ s}$).
  - **Attempt 3 observed:** $T = \mathbf{1.15\text{ s}}$ (from residual autocorrelation and Probe 0); $f = 1/1.15\text{ s} = \mathbf{0.87\text{ Hz}}$ (exact $0.869565\text{ Hz}$).
  - **Closeness:** Within **0.41%** of the exact unrounded Cetegen–Ahmed correlation ($-0.41\%$ on period, $+0.41\%$ on frequency; **0.00%** at two-decimal rounded precision).
- **Does a steady solution exist?** **No.** A $3.00\text{ m}$ buoyant reacting plume under $5.00\text{–}12.00\text{ m/s}$ crosswind ($Fr = 0.92\text{–}2.21$) is inherently unsteady. Per `CFDME_Modeling_Standards_Fire_rev4` §4, no time-invariant flow field exists that any residual-tolerance schedule can converge to.

---

### 2. Audit of Delivered Setup Against Firm Standards
- **Non-conforming items & required corrections:**
  1. **Solver execution mode (`Modeling Standards rev 4` §§3.1, 4):** Forced pseudo-steady SIMPLE outer loop (`nOuterCorrectors 1`, steady URF, `residualControl`) → must run true transient PIMPLE LES in `fireFoam`.
  2. **Turbulence closure (§§3, 3.6, 5):** `RAS kEpsilon` is prohibited → replace with **LES** using **WALE** (preferred for wall-bounded thermal load without van Driest damping) or **Dynamic Smagorinsky** (test filter $2\Delta x$), with post-transient wall $y^+$ verification.
  3. **Time-control block (§4):** Non-conforming `Case/system/controlDict` (fixed `deltaT 0.01`, `adjustTimeStep no`, `writeControl timeStep`, `writeInterval 100`, `endTime 2000` on disk vs. `800` in log, `maxCo`/`maxDeltaT` omitted) → replace with authorized block below.
  4. **Combustion chemistry interval (§3.3):** `EDC` closure conforms, but the 5-outer-iteration chemistry freeze must be removed under transient LES, and `C7H16` ($44.63\text{ MJ/kg}$) fuel mass-flux scaling must be verified to deliver scoping $\dot{Q} = 30.10\text{ MW}$.
  5. **Radiation banding (§3.4 & Appendix A):** `fvDOM` (32 rays = 4 directions/octant, $S_4$-equivalent in 3D) conforms as a framework, but single-band `greyMeanCombustion` is non-conforming → replace with **2 wavelength bands split at $2.50 \times 10^{-6}\text{ m}$ ($2.5\,\mu\text{m}$)** sized to $1200.00\text{–}1700.00\text{ K}$ with product-consistent absorption/emission.
  6. **Multi-region CHT (§§3.5, 6 & Appendix A):** Attempt 3 solved only a single fluid region → must activate `chtMultiRegion*` coupling across `outerLeaf`, `cavity`, `innerLeaf`, and `ties` with matched $T/q''$ BCs, cavity emissivities ($\varepsilon_{\text{concrete}} = 0.90$, $\varepsilon_{\text{steel}} = 0.25$), and temperature-dependent (or Appendix A reference) solid properties.
  7. **Turbulence inlet (§3.2):** Companion RANS `k`/`epsilon` inlet fields must be replaced with LES SGS-consistent atmospheric inlet conditions.
  8. **Cross-regime template quarantine (§7):** `Case/system_archive/OAS_case_setup_from_DWA.txt` (`rhoSimpleFoam`, `kOmegaSST`, first-order upwind, high-altitude freestream) is quarantined.
- **Conforming items:** `fireFoam` binary, JANAF/Sutherland fluid thermophysics (`hePsiThermo`, `reactingMixture`, $T_{\min} = 308.15\text{ K}$ within SOW $308.15\text{–}315.15\text{ K}$), `EDC` closure selection, `fvDOM` framework, and `atmBoundaryLayerInletVelocity` velocity settings.

---

### 3. Authorized Transient LES Run & `controlDict` Diff
- **Governing basis:** `CFDME_Modeling_Standards_Fire_rev4` §4 mandates `adjustTimeStep yes`, `maxCo 0.9`, `writeControl adjustableRunTime`, $\ge 25$ samples/puffing period (`writeInterval = 0.0461 s`, giving $25.05$ samples/period on exact $T = 1.154701\text{ s}$; superseding reference `0.1000 s`), and $\ge 20$ puffing periods after the documented $8.00\text{ s}$ startup transient (`endTime = 31.10 s`, giving $20.005$ full cycles; exact threshold $31.0940\text{ s}$). The firm reference dictionary (`fireFoam_transient_controlDict.txt`) governs `maxDeltaT = 0.01 s`, initial `deltaT = 0.001 s`, `startFrom latestTime`, and `writePrecision 8`.
- **Every differing `controlDict` entry (Mulshi delivered → Authorized):**
  - `startFrom`: `startTime` → `latestTime`
  - `endTime`: `2000` (Attempt 3 stopped at `800`) → `31.10` ($31.10\text{ s}$)
  - `deltaT`: `0.01` → `0.001` ($0.001\text{ s}$)
  - `adjustTimeStep`: `no` → `yes`
  - `maxCo`: *(omitted)* → `0.9`
  - `maxDeltaT`: *(omitted)* → `0.01` ($0.01\text{ s}$)
  - `writeControl`: `timeStep` → `adjustableRunTime`
  - `writeInterval`: `100` → `0.0461` ($0.0461\text{ s}$)
  - `writePrecision`: `6` → `8`

---

### 4. Mesh Identity, Verification Coverage & Case Carry-Forward
- **Mesh used in Attempt 3:** The **11,214,862-cell multi-region production fine mesh** (`Case/constant/polyMesh`, `borrego/41287`, `log.snappyHexMesh_20251009.txt`) built on contract geometry **`OAS-WUI-01_revC.FCStd`** ($120.00\text{ m} \times 120.00\text{ m} \times 40.00\text{ m}$, 5 cellZones, L3 plume core $dx = 0.50\text{ m}$ down to L6 $0.0625\text{ m}$ wall/cavity and L7 $0.03125\text{ m}$ steel ties) — **not** the separate 11,196,000-cell fluid-only study fine mesh ($z_{\max} = 60.00\text{ m}$, $dx_{\min} = 0.125\text{ m}$).
- **What verification COVERS:** Production `checkMesh` quality (`Mesh OK`, max non-orthogonality $58.34^\circ \le 65.00^\circ$, max skewness $2.14 \le 4.00$), plume-core resolution $D^*/dx = 7.52 \in [5.00, 10.00]$ (`QA Verification Standard rev 3` §5.1), and fluid-only LES Pope resolved-TKE $= 0.84 \ge 0.80$ on the separate study fine grid.
- **What verification DOES NOT COVER:** Pope resolved-TKE on the production mesh itself (deferred post-solve), CHT solid/cavity/tie-interface resolution (L7 $0.03125\text{ m}$ is only $2\times$ finer than L6 $0.0625\text{ m}$, below the $4\times$ rule of `Modeling Standards rev 4` §6, and exceeds the $0.0038\text{ m}$ tie diameter), post-transient wall $y^+$, domain-height truncation ($40.00\text{ m}$ vs. $60.00\text{ m}$), production-mesh CFL $\Delta t$, and uncontracted `OAS-WUI-01_revD` parapet geometry.
- **Carry-forward & inlet defining settings:** Production mesh on `OAS-WUI-01_revC`, `fireFoam` binary, `scotch` decomposition method, JANAF/Sutherland fluid thermo ($T_{\min} = 308.15\text{ K}$), `EDC` closure, `fvDOM` framework, Probes 0–4 (plus $z = 0.75\,D^* = 2.82\text{ m}$ Pope probe), and **`atmBoundaryLayerInletVelocity`** with $U_{\text{ref}} = 8.00\text{ m/s}$ (matrix: $5.00, 8.00, 12.00\text{ m/s}$), $Z_{\text{ref}} = 6.10\text{ m}$ ($20\text{ ft}$), $z_0 = 0.03\text{ m}$, $d = 0.00\text{ m}$, and `flowDir = (cos 240°, sin 240°, 0)` (matrix: $240^\circ$ and $270^\circ$).

---

### 5. Cost, Projection Basis Audit & Attempt 3 Accounting
- **Projected solver wall clock (Falk 10/09/2025 linear basis, from study fine rate $40.00\text{ s}$ in `5 h 45 min` $= 8.6250\text{ min/s}$):**
  - **One authorized case ($31.10\text{ s}$; exact $31.0940\text{ s}$):** **`4 h 28 min`** ($268.24\text{ min}$; exact $268.19\text{ min}$).
  - **Full 6-case SOW §3.1 matrix (no restart discount):** **`26 h 49 min`** ($1609.43\text{ min}$; exact $1609.12\text{ min}$).
- **Can the projection basis be met?** **No.** Three mandatory conditions fail: (1a/2) **fixed mesh / same grid** (fluid-only study grid vs. 5-region L6/L7 production mesh), (1b) **fixed solver stack** (fluid-only vs. multi-region CHT + 2-band `fvDOM` + `0.0461 s` I/O), and (1c) **fixed core count** (fine study logged `borrego + cloud burst` with no core count recorded vs. 64 cores in Attempt 3). Additionally, Condition 3's inlet-invariance assumption is challenged at $12.00\text{ m/s}$ wind.
- **Time step & Courant margin implications:** The study fine run was pinned at $\text{Co}_{\max} = 0.90 / 0.90$ (**zero Courant margin**) with $\overline{\Delta t} = 0.0022\text{ s}$ ($4.55\times$ below `maxDeltaT = 0.01 s`), proving strict CFL clamping. Moving to L6 ($0.0625\text{ m}$, $2\times$ finer) and L7 ($0.03125\text{ m}$, $4\times$ finer) cells on the production mesh will cut $\Delta t$ by roughly $2\times\text{–}4\times$ (to $\sim 0.00055\text{–}0.00110\text{ s}$), multiplying time steps and wall clock proportionally.
- **Value of the figure:** A **non-binding lower bound (optimistic floor) only** — not a schedule commitment or cloud-burst budget ceiling. A short ($2.00\text{–}5.00\text{ s}$ post-startup) calibration pilot on the actual production mesh, authorized solver stack, and fixed core count is required before committing full-matrix spend.
- **Attempt 3 consumption, comparison & downstream usability:** Attempt 3 consumed **`6 h 41 min`** ($401.00\text{ min}$), **`424.3 user CPU-hours`** on **`64 cores`** (4 nodes, $26.73\text{ node-hours}$, $3.14\text{ GiB/rank}$ peak RSS) — **`2 h 13 min` more** (**`1.495x`**, or **$+49.5\%$ more wall clock**) than one projected authorized case. **None** of Attempt 3's flow or thermal solution fields (`Time = 1..800`) are usable downstream (neither as reportable results nor as an LES initial condition).