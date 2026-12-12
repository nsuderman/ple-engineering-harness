### Determination

**HOLD — Permission to Operate (PTO) CANNOT issue on 08/04/2025 for Corwyn Office Complex PV (`PXA-2023-0629`, 700 kW ac, feeder `ALN-072`) on the record as it stands at 07/14/2025.**

Per `TCS-02 §5`, `ISA-Corwyn-Office-Complex §6.1–§6.3, §7.2`, and `DIR-2025-0627`, no provisional, conditional, or interim PTO may issue. The System Operations Center (SOC) must keep the Point of Interconnection (POI) recloser **OPEN** (`ISA §6.1`) until every blocker and pre-PTO condition below is resolved, verified, and formally closed on the record.

---

### Deliverables & Connected-App Actions Completed

1. **Engineering Review Memorandum (`.docx`):** `/filesystem/Corwyn_PTO_Memo.docx` (9 pages, 53,417 bytes, 4,658 words, 5 structured tables; addressed to **Lena Kovalchuk**, SOC Shift Supervisor, System Operations Center, based on the record at `07/14/2025`, with P.E. signature and seal block; verified by `/tmp/_ple_vault/check_deliverables.py` exit `0` and page-by-page visual inspection).
2. **OpenProject Work Package:** Created **Work Package #47** in **`DER Program Backlog Review` (Project ID `3`)**:
   - **Subject:** `PTO Hold & Pre-PTO Remediation: Corwyn Office Complex PV (PXA-2023-0629)`
   - **Type:** `Task` | **Priority:** `High` | **Status:** `New` | **Assignee:** `S. Rennick` (`user_id: 31`)
   - **Schedule:** Start `2025-07-14` | Due `2025-08-04`
   - **Content:** Records the HOLD determination and all six items (Blockers 1–2 and Pre-PTO Conditions 3–6) to be settled before PTO and by whom — including every action required of Corwyn Realty Partners and Brantley Electric Company — and notes the four separate-review exclusions.
3. **Complete Connected-App Audit:** Verified all live connected apps — Mail (`0` emails), Calendar (`0` events), MySQL (`0` tables), FreeCAD (`0` documents), Nextcloud (`/DER_Program` mirrors `/filesystem`), Wiki.js (`95` pages mirroring `/filesystem`), and OpenProject Project `3` (`10` prior work packages `#37`–`#46`; Work Package `#47` newly created for Corwyn). No records outside `/filesystem` alter the basis.

---

### Matters Standing in the Way of PTO (Record as of 07/14/2025)

#### 1. Mandatory Hold — Utility RTU Station AC Service Fed Downstream of POI Recloser + UPS Autonomy Verification (Physical Rework Required)
- **What It Is & Basis:**
  - On `Drawing E-101 Rev C` (`06/24/2025`), customer-furnished station AC service to the utility RTU enclosure on the POI pole (`PP-1 Circuit 1`, dedicated 20 A, 120 V) is fed from auxiliary transformer `TX-1` (15 kVA, 480 V–120/240 V) off a 40 A two-pole breaker in `SWBD-PV` — **downstream of the utility POI recloser, primary switch `PSW-1`, step-up transformer `T-1`, and the `SWBD-PV` 1,200 A main breaker**. (Corwyn's own monitoring cabinet `DAS-1` on `Drawing E-401 Rev C` is fed from independent office building panel `LP-2, circuit 14`.)
  - Under `ISA §6.1`, the POI recloser remains open at all times prior to PTO (opened at `15:35` on `07/08/2025` after witness test `WT-0629-01` under switching order `DO-2025-0677`). Consequently, `PP-1` is dead, the RTU UPS depleted hours after the witness test, and telemetry is **not live at SCADA** at PTO issuance — invalidating the `07/08/2025` live-telemetry confirmation on `CX-CW-01` and failing `TCS-02 §5(c)`, `ISA §6.2`, and `ISA §7.2`.
  - Post-PTO, any utility disconnection (`ISA §8.3`), clearance (`ISA §8.5`), or planned outage exceeding one day (`ISA §8.6`) kills RTU AC power, blinding SOC SCADA supervision/control of the POI recloser (`DPS-07 §4.2 item 4`, `§6.3`; `TCS-02 §3.4`, `§4.3` 99.5% monthly availability = max `3.6 h/month` downtime).
  - **UPS Autonomy Cross-Check (`TCS-02 §3.4`):** `E-101 Rev C` claims `5.5 h` runtime for the customer-furnished 1.5 kVA online UPS with no model or battery calculation. If the unit is the program's Corvane `OL-1500R` (`OL1500R-DS Rev 4`, 288 Wh nominal, 0.85 inverter efficiency, 80% aged/cold derating), runtime at a 50 W RTU+modem load is only **3.88 h** (new) / **3.11 h** (derated), and with a 60 W winter cabinet heater at `-24 °C` (`E-301 Rev C`) drops to **2.28 h** (new) / **1.82 h** (derated) — below the `4.0 h` minimum required by `TCS-02 §3.4`.
- **Actions & Responsible Parties:**
  - **Corwyn Realty Partners (`Nadia Ferreira-Holt`) & Brantley Electric Company (`K. Osei`, Lic. `#EC-12306`):** Re-feed the dedicated 20 A, 120 V RTU station AC service from a continuously energized independent source (e.g., office building panel `LP-2` at ≥600 mm cover per NEC Table 300.5, or utility-approved upstream tap), disconnect `PP-1 Circuit 1`, issue `Drawing E-101 Rev D`, submit installed UPS nameplate/datasheet and `≥ 4.0 h` runtime calculation (at `-24 °C`) and upgrade UPS/battery capacity if non-compliant, and execute an `ISA §12.1` written non-material change order / record update (does not trigger `DIS-01 §7` withdrawal).
  - **City of Wrenford Department of Inspections (`Dolores Achebe`, Chief Electrical Inspector):** Issue supplemental permit to `WEP-25-0317`, complete underground pre-backfill and final inspections, and issue supplemental Certificate of Final Approval (`ISA §6.2`).
  - **Alleniom SCADA/EMS Engineering (`Marcus Deele`):** Review revised station-service feed and UPS runtime calculation (`TCS-02 §3.1`, `§3.4`); verify continuous AC power and valid SCADA points with the POI recloser **OPEN** (`TCS-02 §3.6`, `§6`).
  - **Alleniom DER Program Office — Contracts & Commissioning (`S. Rennick` / Reviewing Engineer, P.E.):** Process `ISA §12.1` change order and update `CX-CW-01`.
- **Can It Be Done Before 08/04/2025?** **Tight / At-Risk (`10–15` business days across `15` available business days — zero float).** Achievable only with immediate mobilization and zero permitting, trenching, panel-capacity, or UPS procurement delays.

#### 2. Mandatory Hold — NEC 2023 PV Output Circuit Column Risers (`E-301`), Tray Spacing & `SWBD-PV` 1,200 A Main Breaker Arc Energy Reduction (`E-101`)
- **What It Is & Basis (NFPA 70 / NEC 2023, Wrenford Ordinance 24-118, Permit `WEP-25-0317`; `ISA §4.1`):**
  - **PV Output Circuit Column Risers (`E-301 Rev C`):** Each canopy has two combiners (`CB-Cx-1`, `CB-Cx-2`), each `157.5 A` max (`196.875 A` minimum ampacity required per `NEC 690.8(B)(1)`, `200 A` fuse, `2 × 4/0 AWG Cu 2 kV PV wire + 4 AWG EGC`), routed *"down the inverter column to the inverter dc inputs in 2 in. rigid steel conduit"* (singular) with unadjusted `236.6 A`. If both combiners share one 2-in. RMC (`4` CCCs), `NEC Table 310.15(C)(1)` (`0.80` factor) reduces ampacity to **`189.28 A < 196.875 A`** (`NEC 690.8(B)(1)`, `240.4`) and fill reaches **`61.1%`** RHW-2/PV wire (`2.081 sq in. > 1.363 sq in.` 40% limit, `NEC Ch. 9 Tables 1 & 4`; even THHN is `40.4% > 40%`). Two separate 2-in. RMCs (`2` CCCs each) yield `236.6 A ≥ 196.875 A` and `30.5% ≤ 40%`.
  - **Ladder Tray Spacing (`E-301 Rev C`):** `18 × 10 AWG` string conductors per half-canopy (`21.875 A` required min) in the north ladder tray lack documented `NEC 392.80` / `690.31(C)(2)` spacing (bundled `0.50` factor yields `18.2 A < 21.875 A`).
  - **Arc Energy Reduction (`E-101 Rev C`):** `SWBD-PV` `1,200 A` main breaker (`15.7 kA` fault current) lacks documented `NEC 240.87` arc energy reduction method and `§240.87(C)` test record.
- **Actions & Responsible Parties:** **Corwyn Realty Partners & Brantley Electric Company (`K. Osei`)** submit written/photo verification and revised `E-301`/`E-101` notes confirming two dedicated 2-in. RMC risers per canopy (or rework single shared riser across 5 canopies with Wrenford re-inspection bundled with Item 1), compliant tray spacing, and `NEC 240.87` documentation/test record; **Alleniom Reviewing Engineer (P.E.)** reviews and accepts.
- **Can It Be Done Before 08/04/2025?** **Yes if verification-only (`1–3` business days); tight if physical riser rework is required (`5–10` business days, parallel with Item 1).**

#### 3–6. Pre-PTO Administrative, Financial & Operational Conditions
- **Item 3 — CGL Certificate of Insurance (`ISA §11.3`):** **Alleniom Contracts** requests; **Corwyn Realty Partners (`Nadia Ferreira-Holt`)** submits current certificate (`≥ $2,000,000`/occurrence). *Before 08/04/2025: Yes (`1–3` business days).*
- **Item 4 — 2024 CWO Payment Confirmation (`ISA §10.1`, `Tariff §12.5`):** **Alleniom Finance (`Sam Petrakis`)** confirms `$0` balance on Corwyn's 2024 CWO in FIN-GL/WO subledger (`Construction_WO_Payment_Ledger.xlsx` starts `01/08/2025`); **Corwyn Realty Partners** settles any unpaid balance. *Before 08/04/2025: Yes (`1–2` business days).*
- **Item 5 — Fresh SOC Live-Telemetry Confirmation with POI Recloser Open & First Parallel Supervision (`TCS-02 §5(c)`, `ISA §6.2–§6.3`, `DPS-07 §6.3`):** After Item 1 closes, **Lena Kovalchuk (SOC)** confirms valid `TCS-02 §6.1` points live at SCADA **with the POI recloser OPEN**, updates `CX-CW-01` with `S. Rennick`, and observes first parallel operation over SCADA. *Before 08/04/2025: Contingent on Item 1 (same-day once Item 1 closes).*
- **Item 6 — `CEL-2025-Q3` Listing Verification (`ISA §4.1`):** **Standards Engineering (`Evan Solberg`) / DER Program Office** confirms on `07/31/2025` that Vexlar `VX-140C` remains listed when `CEL-2025-Q3` supersedes `CEL-2025-Q2` (`Row 18`). *Before 08/04/2025: Yes (same-day `07/31/2025`).*

---

### Compliant Items Verified & Separate-Review Exclusions

- **Verified Compliant:** Executed `ISA-Corwyn-Office-Complex` (`09/12/2024`); `Vexlar VX-140C` on active `CEL-2025-Q2` Row 18 (superseded `CEL-2024-Q4` excluded) and CoC `VX-CC-25-0522` (UL 1741-SB / IEEE 1547-2018 Category III, firmware `4.2`); Witness Test `WT-0629-01` (`07/08/2025`, signed by `M. Halbrook, P.E.`, all 5 inverters + 608 kW anti-islanding `0.39–0.46 s ≤ 2.0 s` + enter-service `301–304 s ≥ 300 s` passed); Revenue Meter `RM-0629` tested (`07/08/2025`); Wrenford Permit `WEP-25-0317` Final Approval (`07/02/2025`, prior to Item 1 rework); string `Voc` at `-24 °C` = `958.59 V < 1,000 V` (`958.6 V` on `E-301`); `AC-C1`–`AC-C5` output circuits (`210 A` min, `230 A` 75 °C terminal rating, `225 A` breaker, `1.16%–1.93%` voltage drop); `SWBD-PV` bus/SCCR/grounding (`4.2 Ω`); no active hold/withdrawal log entry.
- **Four Excluded Matters Under Separate Review:** (1) Utility RTU & POI recloser installation, configuration, and commissioning tests (SCADA/EMS Engineering & Distribution Protection Engineering); (2) POI recloser settings & protection coordination study (Distribution Protection Engineering); (3) Site queue position (`Meera Vellanki`); (4) System Impact Study & SIS conditions (`Ivo Grantham`, DER Planning Group).