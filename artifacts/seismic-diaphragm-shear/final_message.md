# Building B — Seismic Diaphragm & Precast Shear Wall Delegated Design Summary

## 1. Determination & Selected Lateral System

- **Selected Seismic Force-Resisting System (SFRS):** **Intermediate Precast Shear Walls** (`intermediate_precast`) per **ASCE/SEI 7-22 Table 12.2-1 Row A.6**, **UFC 3-301-01 Table 3-1**, **ACI 318-19 Sections 18.2.1.6 & 18.5**, and **2024 IBC Section 1905.3**.
- **Design Format:** **LRFD (Strength Design)** applied consistently throughout all loads, capacities, calculations, drawings, and schedules (`SDC-02` Rev 2 Section 9).
- **Diaphragm Design Method:** **ASCE/SEI 7-22 Sections 12.10.1 & 12.10.2** (Traditional Diaphragm Design), analyzed per **DAP-2 Rev 1** Stage A (precast panel-and-joint matrix, verified against VP-1) and Stage B (4 ft × 4 ft orthotropic Q4 roof diaphragm FEM with explicit openings `RO-1` and `RO-2`, three-idealization envelope).
- **Total Installed Lateral Scope Cost:** **$329,573.20** against the **$395,000.00** capital budget cap (`PROC-114` Rev 2) — **$65,426.80 under budget** with all safety, capacity, drift, anchorage, and erection bracing requirements satisfied.

---

## 2. Governing Seismic Parameters & Code Basis

| Parameter | Value | Governing Source |
|---|---|---|
| Building Code | 2024 IBC (MT ARM 24.301.131), ASCE/SEI 7-22, ACI 318-19, AISI S310 | `SDC-02` Rev 2 Sec 1 |
| Risk Category & $I_e$ | **Risk Category III**, **$I_e = 1.25$** (911 emergency comms tenant) | `OBD-CDDC-B` Sec 1.4; `SDC-02` Rev 2 Sec 2; ASCE 7-22 Table 1.5-2 |
| Site Class | **Site Class D** ($V_{s,100} = 905\text{ ft/s}$) | `GEO-2026-071` Sec 4 |
| Spectral Accelerations | **$S_{DS} = 0.44\text{ g}$**, **$S_{D1} = 0.24\text{ g}$** ($S_S = 0.49$, $S_1 = 0.13$) | `USGS_ASCE7-22_RiskCatIII_SiteClassD_46.6832_-111.9756.json` |
| Seismic Design Category | **SDC D** (governed by $S_{D1} = 0.24 \ge 0.20$) | ASCE/SEI 7-22 Sec 11.6 Table 11.6-2 |
| SFRS Factors | **$R = 4$**, **$C_d = 4$**, **$\Omega_0 = 2.5$**, **$\Omega_{0,\text{collector}} = 2.0$**, $h_n = 28.0\text{ ft} \le 40\text{ ft}$ | ASCE/SEI 7-22 Table 12.2-1 Row A.6 & Fn b; `SDC-02` Sec 4 |
| Period & $C_s$ | $T_a = 0.2435\text{ s}$, **$C_s = 0.13750$**, $F_{px}/W_{px} = 0.13750$ | ASCE/SEI 7-22 Sec 12.8.1.1 & Sec 12.10.1.1 |
| Effective Seismic Weight $W$ | **2,092.61 kips** (Phase 1); **2,108.61 kips** (Phase 2 envelope, +16 kips RTUs) | `SDC-02` Sec 3; `M-601` Rev 3; `OBD-CDDC-B` Sec 2.2 |
| Seismic Base Shear $V$ | **287.73 kips** (Phase 1); **289.93 kips** (Phase 2 envelope) | ASCE/SEI 7-22 Eq 12.8-1 |
| Diaphragm Weights $W_{px}$ | $W_{px,X} = \mathbf{1,321.50\text{ kips}}$ ($F_{px,X} = 181.71\text{ kips}$, $w_{px,X} = 1,009.5\text{ plf}$); $W_{px,Y} = \mathbf{1,521.71\text{ kips}}$ ($F_{px,Y} = 209.24\text{ kips}$, $w_{px,Y} = 871.8\text{ plf}$) | `DAP-2` Rev 1; `FEMA P-2192-V1` Sec 7.6.1 |
| Parapet Lever Action | $h_{\text{trib}} = 31^2 / 56 = \mathbf{17.1607\text{ ft}}$; parapet transfer = **316.07 plf** | `FEMA P-2192-V1` Sec 7.6.1 Step 1 |
| Wall Anchorage ($F_p$) | $L_f = 180 / 240\text{ ft} \Rightarrow \mathbf{k_a = 2.0}$; $F_p = 0.2 k_a I_e W_p = 0.500 W_p = \mathbf{858.04\text{ plf}}$ (5.15 kips/anchor @ 6 ft o.c.) | ASCE/SEI 7-22 Sec 12.11.2.1; `UFC 3-301-01` Sec 3-6.4 Fig 3-1 |

---

## 3. Verification & Key Engineering Results

- **VP-1 Verification (`DAP-2` Appendix A):** Exact agreement on all 6 benchmark metrics — $k_{\text{seg}} = 1279.40\text{ kip/in}$ (target `1279.4`), joint 1 = `0.2630` (target `0.2630`), joint 2 = `0.2527` (target `0.2527`), base moment 1 = `88.91 kip-in/kip` (target `88.91`), axial 1 = `0.2630` (target `0.2630`), isolated $k_{\text{seg},0} = 769.20\text{ kip/in}$ (target `769.2`).
- **Global Equilibrium:** Verified across all 12 seismic load cases (`S01`–`S12`, 100/30 orthogonal + ±5% accidental torsion, max $A_x = 1.074$) with exact reaction-to-applied-load balance.
- **Deck Attachment Zones (`Z1`–`Z12`, 39,200 sf net):**
  - `Z1`: **P5** ($v_u = 939.0\text{ plf} \le \phi S_n = 1008.0\text{ plf}$, DCR = `0.932`, OK)
  - `Z4`, `Z8`, `Z9`, `Z12`: **P4** ($\phi S_n = 804.0\text{ plf}$, all DCR $\le 0.90$, OK)
  - `Z2`, `Z5`, `Z10`, `Z11`: **P3** ($\phi S_n = 648.0\text{ plf}$, all DCR $\le 0.75$, OK)
  - `Z3`: **P2** ($\phi S_n = 456.0\text{ plf}$, DCR $\le 0.77$, OK)
  - `Z6`, `Z7`: **P1** ($\phi S_n = 330.0\text{ plf}$, all DCR $\le 0.71$, OK)
- **Wall Lines (As-Built Geometry per `RFI-041`, `ERL-2026-08`, `PCS-014` Rev B, & Laser Scan `ScanB_2026-08-07_interior.ply`):**
  - **Wall S** (7 piers, 164.5 ft solid; `D-3` = 15.5 ft, `D-4` shifted +1.5 ft): Max $F_x = \mathbf{144.2\text{ kips}}$, `JC1` × 2/joint, `BA1`, `WA1` @ 6 ft o.c., subdiaphragm 60 ft × 120 ft (AR = 2.0 $\le 2.5$).
  - **Wall N** (2 segments, 236.0 ft solid; `L-2` = 16 ft): Max $F_x = \mathbf{151.1\text{ kips}}$, `JC1` × 1/joint, `BA1`, `WA1` @ 6 ft o.c., subdiaphragm 60 ft × 120 ft (AR = 2.0 $\le 2.5$).
  - **Wall W** (3 piers, 132.0 ft solid; `EY-1` = 44 ft): Max $F_x = \mathbf{148.2\text{ kips}}$, `JC1` × 2/joint, `BA1`, `WA1` @ 6 ft o.c., subdiaphragm 60 ft × 90 ft (AR = 1.5 $\le 2.5$).
  - **Wall E** (3 segments, 162.0 ft solid): Max $F_x = \mathbf{157.4\text{ kips}}$, `JC1` × 1/joint, `BA1`, `WA1` @ 6 ft o.c., subdiaphragm 60 ft × 90 ft (AR = 1.5 $\le 2.5$).
- **Erection Bracing (`ERC-07` & `29 CFR 1926.704(b)`):** Minimum **12.0 kips** per brace, maximum **20.0 ft** spacing along wall (min 2 braces per panel).

---

## 4. Conflicts Resolved

1. **Risk Category:** **Risk Category III ($I_e = 1.25$)** per `OBD-CDDC-B` Sec 1.4 & `SDC-02` Rev 2 Sec 2; supersedes schematic cover sheet (RC II), `USGS_ASCE7-22_RiskCatII_*`, and Building A (`SM-2019-04`).
2. **Geotechnical & Ground Motion:** **Site Class D, ASCE/SEI 7-22** per `GEO-2026-071` Sec 4 & `USGS_ASCE7-22_RiskCatIII_SiteClassD_*`; supersedes `GEO-2019-118` (Parcel 4B, Site Class C, SUPERSEDED) and ASCE 7-16 USGS file.
3. **Roof Plan & RTUs:** **`A-101` Rev 3**, **`S-201` Rev 2**, **`M-601` Rev 3** (6 Phase-1 RTUs = 45 kips, `RO-1` 60×40 ft, `RO-2` 80×20 ft, plus 16-kip Phase-2 envelope per `OBD-CDDC-B` Sec 2.2); supersedes `A-101` Rev 1 (SUPERSEDED).
4. **As-Built Wall Openings:** **`RFI-041`** directs delegated design to use erected geometry (`ERL-2026-08`, `PCS-014` Rev B, `ScanB_2026-08-07_interior.ply` registered via `CDDC-SV-2026-041` to 0.0044 ft max residual) over `PC-101`/`PC-301` detailed positions.
5. **Wind vs. Seismic:** Seismic governs (`SDC-02` Rev 2 & `WM-2026-09`).

---

## 5. Deliverable Files Produced

All five required deliverables are packaged at the root of **`/filesystem/final_batch4__structural_task6_seismic_diaphragm_shear__blind/output/submission.zip`** (no enclosing folder) and verified by `check_deliverables.py` (exit 0, zero failures):

- `/filesystem/final_batch4__structural_task6_seismic_diaphragm_shear__blind/output/submission.zip`
  - `design_record.json`
  - `diaphragm_plan.dxf`
  - `seismic_calculations.xlsx`
  - `constraint_register.xlsx`
  - `design_basis.md`