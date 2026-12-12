### Final Submittal Summary — Building 4410 Division 26 Project Specifications & Electrical Design Basis

The final Division 26 project specifications and electrical design basis workbook for the new **Company Operations Facility, Building 4410, Fort Calder** (Army design-bid-build, Contract `W912XX-27-C-0418`) have been finalized, rebuilt from `/filesystem/final_batch4__electrical_task8_electrical_specs__blind/build_deliverables.py`, independently verified with **0 failures** by `/filesystem/final_batch4__electrical_task8_electrical_specs__blind/check_deliverables.py`, and packaged at:

**`/filesystem/final_batch4__electrical_task8_electrical_specs__blind/output/submission.zip`** (`152,952 bytes`, `7` archive members).

---

### 1. Deliverable Package Contents

| Archive Member | Size (Bytes) | Contents & Verification Status |
|---|---:|---|
| `design_basis.xlsx` | 22,473 | 7 sheets: `Sections` (6 rows), `Feeders` (17 rows), `ShortCircuit` (11 rows), `Photometric` (36 rows), `StepLoad` (2 rows / all 10 loads), `Register` (59 unique binding rows), `Findings` (8 document/model defect findings) |
| `specs/26 05 73.docx` | 5,599 | `SECTION 26 05 73 — POWER SYSTEM STUDIES` (`08/23`, 79 paragraphs) |
| `specs/26 20 00.docx` | 30,516 | `SECTION 26 20 00 — INTERIOR DISTRIBUTION SYSTEM` (`05/25, CHG 2: 02/26`, 716 paragraphs) |
| `specs/26 24 13.docx` | 15,400 | `SECTION 26 24 13 — SWITCHBOARDS` (`08/21`, 414 paragraphs) |
| `specs/26 32 15.docx` | 46,565 | `SECTION 26 32 15 — ENGINE-GENERATOR SET, STATIONARY (STANDBY)` (`02/26`, 1,021 paragraphs) |
| `specs/26 36 23.docx` | 13,494 | `SECTION 26 36 23 — AUTOMATIC TRANSFER SWITCHES` (`02/26`, 270 paragraphs) |
| `specs/26 51 00.docx` | 19,667 | `SECTION 26 51 00 — INTERIOR LIGHTING` (`05/20, CHG 2: 11/21`, 418 paragraphs) |

Per **SOW W912XX-27-C-0418 §3.9**, only the **6 Division 26 sections** assigned to this task order are delivered; `26 05 48`, `26 08 00`, `26 41 00`, and `26 56 00` are delivered under Task Order 0003 and remain active cross-reference targets in the project manual.

---

### 2. Peer-Review Dispositions & Verification Against Source Criteria

Every item raised in the senior PE review was verified directly against the governing source files and resolved in `build_deliverables.py` and `check_deliverables.py`:

1. **Restored `<OLG>` / `<OLI>` Ordered Lists Across All 6 UFGS Sections:** Added complete `<OLG>` / `<OLI>` tree traversal in `build_deliverables.py`, restoring all literal `a., b., c.` list items under `26 36 23` `1.3 OPERATION AND MAINTENANCE MANUAL`, `1.3.1 Additions to Operation and Maintenance Manuals`, `1.3.2 Spare Parts`, `1.4.2 Automatic Transfer Switch Drawings`, and across `26 20 00`, `26 24 13`, `26 32 15`, and `26 51 00`.
2. **`StepLoad` — Exact 10 Loads from `M-601` (`GSB-01 Rev 1`):** Corrected `compute_stepload()` to explicitly list all **10** exact tags from `M-601` sheet `'Generator transfer loads'` (adding `RECEPT-HE1` and using exact tag `EF-1-4`):
   - **Step 1:** `EGRESS-LTG, FIRE-ALARM, COMM-MNS, ELEV-CTRL, CHWP-1, CHWP-2, EF-1-4, RECEPT-HE1` (all 4 Article 700 `ATS-L` loads + 4 Article 702 optional standby loads, permitted in Step 1 per `GSB-01 §5b` to achieve the minimum 2-step target of `GSB-01 §6`) -> `step_kva_start = 177.8 kVA`, `running_pre_kva = 0.0 kVA`, **`voltage_dip_pct = 10.22%`** (`<= 15%`), **`recovery_s = 1.42 s`** (`<= 3.0 s`).
   - **Step 2:** `AHU-1, AHU-2` -> `step_kva_start = 189.0 kVA`, `running_pre_kva = 92.0 kVA`, **`voltage_dip_pct = 10.25%`** (`<= 15%`), **`recovery_s = 1.42 s`** (`<= 3.0 s`).
   - Total running load = `144.0 kVA × 0.8 PF = 115.2 kW <= 150.0 kW` standby rating (`GEN-1`, `GSB-01 §5d`).
3. **`26 05 73` Renovation Boilerplate Removed (`SOW §1.1`):** Removed `NETA MTS`, `NFPA 70B`, `Field Examination Plan`, `Field Examination`, and `System Verifier` existing-facility text (Building 4410 is Army new construction, no renovation). All `G` submittals carry `G, AE` per `SOW Table 2`, and `System Analyzer` requires `minimum of 5 years` PE experience (`SOW §3.5`).
4. **`26 51 00` California Standards Removed (`SOW §1.1`, `IES-26 §1.3`):** Removed `CEC Title 20` and `CEC Title 24` (inland Georgia Army facility; no state/local electrical amendments apply).
5. **`26 36 23` Salt-Spray Standard Removed & `BP/IS` Verified (`IES-26 §§1.4, 10.6`, `OPR Rev B §5.5`):** Removed `ASTM B117` (inland site, no salt-spray/corrosive areas). Retained bypass-isolation switch explicitly clarified as `By-Pass/Isolation Switch (BP/IS) (ATS-L Only); G, DO` (`ATS-L` 100 A Art. 700 requires bypass-isolation; `ATS-E` 260 A Art. 702 does not).
6. **`26 20 00` & `26 32 15` Out-of-Scope Standards & Clauses Removed:** Removed `NEMA TC 14` (RTRC conduit, not among EMT/RMC/PVC Sch 40/LFMC permitted by `IES-26 §§4.4–4.5`), `NFPA 780` (lightning protection belongs to `26 41 00`), `UL 198M` (updated to `UL 248-8` in `26 24 13`), `AEIC CS8`/medium-voltage testing, and `ASME B16.1/B16.3/B16.5/B16.11/B31.3` / heat-exchanger / cooling-tower / remote-radiator / day-tank / aviation-fuel clauses from `26 32 15`.
7. **`26 24 13` Cross-Reference to `Section 26 08 00` (Verified Mandatory — Not a Gap):** `SOW §3.9` explicitly mandates retaining cross-references to the four Task Order 0003 Division 26 project manual sections (`26 05 48`, `26 08 00`, `26 41 00`, `26 56 00`).
8. **`Feeders` `GEN-ATSE` Ampacity Basis (Verified Compliant — Not a Gap):** `FDB-01 Rev 1 §5` defines allowable ampacity as `N × (75 °C ampacity from column 5 of CDS-7)` with no ambient derating factor, and `GEN-ATSE` runs underground in PVC Schedule 40 duct bank (`1 × 4/0 Cu = 230 A >= 208 A`).
9. **`Register` Expanded to 59 Unique Binding Requirements:** Added `IES-26 §§1.3–1.4` (inland/no salt-spray, `97 °F / 36 °C` cooling DB, `38 °C` max ambient, `18 °F / -8 °C` heating DB, no state/local amendments), `OPR Rev B §4.3` (conditioned Electrical Room 118 `<= 85 °F`), `G-001` (occupancy/type/38,400 sf/facility exclusions), `S-001` (SDC D, `SS=1.02 g`, `S1=0.38 g`, `SDS=0.72 g`, `SD1=0.44 g`, `115 mph` wind, `60 ohm-m` soil, GEN-1 pad/snubbers), and `UP-4410 Rev 2` (metering/demarcation), with zero duplicate entries verified programmatically.

---

### 3. Core Design Basis Verification Summary

- **`Feeders` (17 active IFC feeders, `FDB-01 Rev 1`, `CDS-7`, `RDS-1`, `IES-26 §§4.1–4.7`):** Copper `XHHW-2` at 75 °C, PF = 0.90, 5-conductor fill `<= 40.0%`, VD `<= 3.0%` normal / `<= 2.0%` emergency, IFC routed lengths (`H2A-REVB` DEMOLISH excluded). Key selections: `MSB` `6×4/0` in `4 in` PVC (`251.5 ft`, `1.475%` VD, `12.73%` fill); `LE1` upsized `1.25 -> 1.5 in` EMT with `1×#1 AWG` (`16.0 ft`, `0.168%` VD, `37.67%` fill); `GEN-ATSL` `1×#4 AWG` in `1.5 in` PVC (`117.0 ft`, `1.447%` VD, `19.63%` fill).
- **`ShortCircuit` (11 buses, `UP-4410 Rev 2` 1000 kVA `5.75%` + `SCB-01 Rev 1` + `UFC 3-520-01 §3-2`):** Fully rated minimum SCCR tiers (no series ratings): `18 kA` (`MSB` `17.517 kA`, `H1A` `15.568 kA`, `ATS-E` `15.538 kA`, `HE1` `14.560 kA`); `14 kA` (`HM1` `11.458 kA`, `ATS-L` `11.033 kA`, `H2A` `10.541 kA`); `10 kA` (`LP1A` `7.058 kA`, `LP2A` `4.819 kA`, `LC1` `3.058 kA`, `LE1` `2.976 kA`).
- **`Photometric` (36 IFC spaces, `PCB-01 Rev 1`, `L1`–`L5.ies`, `LLF = 0.81`, `1 ft` grid):** 36/36 spaces compliant on maintained illuminance (±10%) and uniformity; whole-building LPD = **`0.2556 W/ft²`** (`9,815 W / 38,400 ft² <= 0.285 W/ft²`, `IES-26 §11.7`).
- **`Findings` (8 items):** Documents IFC `LE1` conduit undersizing (`FND-001`), superseded `H2A-REVB` conduit in Rev C IFC (`FND-002`), IFC interior lighting LPD/under-lit/over-lit defects (`FND-003`), uncoordinated `E-601 Rev C` 35% feeder schedule (`FND-004`), `E-701` `LP2A` `< 15%` spare ampacity (`FND-005`), `E-701` panelboard empty pole spaces & phase unbalance (`FND-006`), `DD-03`/`UP-4410 Rev 2` fault current increase over `SCB-01 Table 2` (`FND-007`), and superseded/other-agency document exclusions (`FND-008`).
- **Automated Verification (`check_deliverables.py`):** **Exit code 0 — `ALL CHECKS PASSED: 0 FAILURES`**.