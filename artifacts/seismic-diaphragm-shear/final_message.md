### Engineering Determination & Final Summary — Building B Lateral Load Path Design

The delegated lateral force-resisting design and analysis package for **Building B (Continental Divide Data Center, Lewis and Clark County, Montana)** is complete, verified against the project's **DAP-2 Rev 1** 2D finite-element semi-rigid diaphragm protocol across all 12 **SDC-02 Rev 2** load cases (`S01`–`S12`) plus a 20-case held-out robustness envelope, and packaged into:

- **`/filesystem/final_batch4__structural_task6_seismic_diaphragm_shear__blind/output/submission.zip`** (45,339 bytes), containing at archive root:
  1. `design_record.json` (14,078 bytes)
  2. `diaphragm_plan.dxf` (54,265 bytes; 288 entities; units in feet `$INSUNITS = 2`; all 7 required layers populated)
  3. `seismic_calculations.xlsx` (14,825 bytes; sheets `WEIGHTS`, `BASE_SHEAR`, `DIAPHRAGM_FORCES`, `WALL_FORCES`, `PARAPET_ANCHORAGE`, `CHORD_FORCES`)
  4. `constraint_register.xlsx` (12,478 bytes; sheet `CONSTRAINT REGISTER`; 75 atomic active governing requirements; zero superseded, Building A, or wind citations)
  5. `design_basis.md` (17,189 bytes; complete 9-section quantitative design basis narrative)

---

### 1. Governing Seismic Basis & Resolved Document Conflicts

- **Design Format:** **LRFD** (Strength Design) throughout (`SDC-02 Rev 2` Sec. 9).
- **Selected SFRS:** **Intermediate Precast Shear Walls (`intermediate_precast`)** per `ASCE/SEI 7-22` Table 12.2-1 Item A.4: **$R = 4$**, **$C_d = 4$**, **$\Omega_0 = 2.0$** (reduced from 2.5 per `ASCE/SEI 7-22` Table 12.2-1 **Footnote b** for a single-story structure with flexible/semi-rigid diaphragm), redundancy factor **$\rho = 1.0$** (`ASCE/SEI 7-22` Sec. 12.3.4.2), height limit **40 ft** in SDC D ($h_n = 28.0\text{ ft} \le 40.0\text{ ft}$).
- **Site & Seismic Parameters (`SDC-02 Rev 2`, `OBD-CDDC-B Rev 4`, `GEO-2026-071`, `USGS_ASCE7-22_RiskCatIII_SiteClassD`):**
  - Risk Category **III** ($I_e = 1.25$, County 911 tenant) — overrides schematic Risk Category II block on `A-101` and excludes `USGS_ASCE7-22_RiskCatII_SiteClassD` and `SM-2019-04` (Building A).
  - Site Class **D** ($V_{s,100} = 905\text{ ft/s}$, `GEO-2026-071` Sec. 3.1) — supersedes `GEO-2019-118` (Site Class C, Parcel 4B).
  - $S_{DS} = 0.44\text{ g}$, $S_{D1} = 0.24\text{ g}$, **SDC D**; $T_a = 0.020 \times 28.0^{0.75} = \mathbf{0.2434\text{ s}}$; **$C_s = 0.1375$**.
- **Effective Seismic Weight & Diaphragm Forces (`ASCE/SEI 7-22` Sec. 12.10.1 & 12.10.2, `PR-07`, `FEMA P-2192-V1` Ch. 7):**
  - $W_{\text{base}} = \mathbf{2,270.50\text{ kips}}$ ($V_{\text{base}} = \mathbf{312.19\text{ kips}}$); $W_{\text{future}} = \mathbf{2,286.50\text{ kips}}$ ($V_{\text{future}} = \mathbf{314.39\text{ kips}}$).
  - Diaphragm forces ($F_{px}/w_{px} = 0.1375$):
    - **E-W (X, 180 ft span):** Future Envelope $w_{px} = \mathbf{1,117.4\text{ plf}}$ ($F_{px} = \mathbf{201.1\text{ kips}}$) / Base $w_{px} = \mathbf{1,105.2\text{ plf}}$ ($F_{px} = \mathbf{198.9\text{ kips}}$).
    - **N-S (Y, 240 ft span):** Future Envelope $w_{px} = \mathbf{956.0\text{ plf}}$ ($F_{px} = \mathbf{229.4\text{ kips}}$) / Base $w_{px} = \mathbf{946.9\text{ plf}}$ ($F_{px} = \mathbf{227.2\text{ kips}}$).
  - Parapet cantilever transfer (`FEMA P-2192-V1` Sec. 7.6.1 Step 1): $h_{\text{trib}} = 31^2/(2 \times 28) = \mathbf{17.1607\text{ ft}}$, $W_p = \mathbf{1,716.07\text{ plf}}$ (parapet transfer = **316.07 plf** above simple-span mid-height).
  - Out-of-plane wall anchorage (`ASCE/SEI 7-22` Sec. 12.11.2.1 & 12.11.2.2.2): $k_a = 2.0$, nominal $F_p = \mathbf{858.04\text{ plf}}$ (`8.58 kips/anchor @ 10 ft`); with mandatory **1.4** steel-element amplification, $1.4 F_p = \mathbf{1,201.25\text{ plf}}$ (**12.012 kips/anchor @ 10 ft**).
- **Torsional Amplification $A_x$:** $A_x = 1.0000$ in all final-stage cases (`S01`–`S10`) and `S12`; max $A_x = \mathbf{1.3031}$ in erection case `S11`.
- **As-Built Geometry Overrides (`RFI-041`, `CDDC-SV-2026-041`, `ERL-2026-08`, `PCS-014`):** `D-3 = 15.5 ft`, `S-P5 = 14.5 ft`, `L-2 = 16.0 ft` at $X = 154\text{–}170\text{ ft}$, `EY-1 = 44.0 ft`.

---

### 2. Selected Design Configuration & Governing Checks

| Scope Element | Selected Specification | Governing Demand / Capacity | Max DCR |
|---|---|---|---|
| **SFRS** | `intermediate_precast` ($R=4, C_d=4, \Omega_0=2.0$) | $h_n = 28.0\text{ ft} \le 40.0\text{ ft}$ | 0.700 |
| **Deck Zones (`Z1`–`Z12`)** | `Z1:P5, Z2:P3, Z3:P3, Z4:P5, Z5:P4, Z6:P4, Z7:P2, Z8:P4, Z9:P4, Z10:P3, Z11:P4, Z12:P4` | Max $v_u = \mathbf{1,126.9\text{ plf}}$ vs. `P5` $\phi S_n = 1,195\text{ plf}$ | **0.943** |
| **Chords, Collectors & Drag Struts (20 lines)** | `C1` (`L4x4x3/8`, ASTM A36, $F_y = 36\text{ ksi}$, $A_g = 2.86\text{ in}^2$, $\phi P_n = \mathbf{92.66\text{ kips}}$) | Max axial = **56.61 kips** (`CH-S`; $\Omega_0 = 2.0$ applied to all collectors/drags/openings) | **0.611** |
| **Panel-to-Panel Vertical Joints** | `JC0` (isolated rocking/shear piers; `0` connectors/joint on all 4 walls) | Satisfies shear & overturning without vertical joint coupling | Compliant |
| **Wall Base Tie-Downs** | `BA2` ($\phi T_n = 66.0\text{ kips}$) on all 4 walls (`S`, `N`, `W`, `E`) | Max uplift = **53.40 kips** (South Wall) | **0.809** |
| **Out-of-Plane Wall Anchorage (Governing Wall Check)** | `WA2 @ 10 ft` ($\phi T_n = 13.95\text{ kips}$) on all 4 walls (`S`, `N`, `W`, `E`) | **1.4x steel demand = 12.012 kips** (nominal 8.58 kips, DCR 0.615) | **0.861** |
| **Subdiaphragm Aspect Ratio** | `60 ft / 30 ft = 2.0` (`ASCE/SEI 7-22` Sec. 12.11.2.2.1) | $2.00 \le 2.50$ | 0.800 |
| **Semi-Rigid Diaphragm Deflection** | DAP-2 Rev 1 2D FE | **3.595 in** (`S01`–`S12`) / **3.901 in** (20-case envelope) $\le 4.00\text{ in}$ | **0.899** |
| **Shear Wall In-Plane Drift** | $\Delta = C_d \delta_e / I_e$ | **0.190 in** $\le 5.04\text{ in}$ | **0.038** |
| **Erection Bracing (`ERC-07`)** | 2 braces/panel, capacity **12.0 kips**, max spacing **20.0 ft** | Complies with `29 CFR 1926.704` & `ERC-07 Rev 1` | Compliant |

---

### 3. Installed Cost Summary (`PROC-114 Rev 2`)

- **Total Installed Lateral Scope Cost:** **`$334,808.80`** vs. **`$395,000.00`** capital cap (**`$60,191.20` / 15.24% under budget**).
- **Cost Efficiency:** Saves **$22,330.00** vs. coupled `intermediate_precast` (`JC1`: `$357,138.80`) and **$255,790.00** vs. `special_precast` (`$4,120/panel` SFRS premium = `$333,720` + `JC3` connectors = `$590,598.80`, exceeding the cap by `$195,598.80`).

---

### 4. Verification Status

All automated checks in `check_deliverables.py` pass with exit code `0`, confirming 100% schema fidelity, independent DAP-2 FE feasibility across both 12-case and 20-case envelopes, exact cross-deliverable numerical consistency across all five files (including `T_a = 0.2434 s`, `max Ax = 1.3031` in `S11`, `rho = 1.0`, ASTM A36 `C1` $\phi P_n = 92.66\text{ kips}$, `1.4x` steel anchorage demand `12.012 kips`, consistent `governing_family` ranking, and Future Envelope + Base `w_px` on `diaphragm_plan.dxf`), complete DXF layer population and annotations, and 75 clean active citations in `constraint_register.xlsx`.