### Determination

**HOLD — Permission to Operate (PTO) CANNOT issue on 08/04/2025** for **Corwyn Office Complex PV (`PXA-2023-0629`, Feeder `ALN-072`, 700 kW ac / 841.5 kW dc, 2400 Corwyn Parkway, Wrenford, Alleron 04WR)** on the project record as it stands at **07/14/2025**.

Lena Kovalchuk (SOC Shift Supervisor, System Operations Center) should hold PTO until all three record obstacles documented below are corrected, inspected where required, and verified in writing. Between `07/14/2025` and Corwyn Realty Partners' requested date of `08/04/2025` there are **21 calendar days (15 business days)**; curing the primary electrical-topology obstacle (customer RTU station-service rework, City of Wrenford electrical permit and inspections, UPS battery verification, and SOC live-telemetry re-confirmation) requires an estimated **11–19 business days** and is **tight and unassured** before `08/04/2025`.

---

### Deliverables Completed & Verified

1. **Engineering Memorandum (`.docx`)**: `/filesystem/Corwyn_PTO_Memo.docx` (`Memo No. DER-PTO-2025-0629-01`, 9 pages, 55,655 bytes), addressed to Lena Kovalchuk (SOC Shift Supervisor) with formal signature/seal block for the DER Program Office Reviewing Engineer (P.E.) and SOC hold-acknowledgment block. Visually verified page-by-page via LibreOffice PDF/PNG export and passed `/tmp/_ple_vault/check_deliverables.py` (exit code `0`).
2. **OpenProject Work Package**: Opened **one** work package — **Work Package #47** — in Project `3` (**DER Program Backlog Review**, `der-backlog-review`), verified by live read-back (`total = 11` work packages in project; exactly 1 for Corwyn):
   - **Subject**: `PXA-2023-0629 Corwyn Office Complex PV — Hold PTO Pending RTU Station Service & Pre-PTO Closeout`
   - **Type / Priority / Status / Assignee**: `Task` / `High` / `New` / `S. Rennick` (`user_id = 31`, Commissioning Coordinator of record on `CX-CW-01` and `WT-0629-01`)
   - **Dates**: `2025-07-14` to `2025-08-04`
   - **Recorded Scope**: HOLD determination, four excluded matters, all three record obstacles and two pre-PTO administrative confirmations, governing citations, pre-`08/04/2025` feasibility, and every responsible party (Corwyn Realty Partners / Nadia Ferreira-Holt, Brantley Electric Company / K. Osei, City of Wrenford Dept. of Inspections / Dolores Achebe, Alleniom SCADA/EMS Engineering / Marcus Deele, Standards Engineering / Evan Solberg, Commissioning Coordinator / S. Rennick, SOC / Lena Kovalchuk, and Payments / Sam Petrakis).
3. **Complete Record & Connected-App Verification**: Confirmed across all 95 vault documents (`NOT_INDEXED.txt` empty; all 19 files mentioning Corwyn / `0629` / `ALN-072` / Wrenford / Brantley / Osei / Ferreira / `VX-140C` / Ardenne reviewed) and all live connected apps (Mail, Calendar, MySQL, Nextcloud, OpenProject, Wiki.js, and FreeCAD — 0 documents in FreeCAD) that no additional record alters these conclusions.

---

### Explicit Scope Exclusions (Four Matters Under Separate Review — Not Addressed)

1. Installation, configuration, and commissioning tests of the Company's RTU and POI recloser at the site (`SCADA/EMS Engineering` and `Distribution Protection Engineering`);
2. POI recloser settings and the protection coordination study behind them (`Distribution Protection Engineering`, outside these records);
3. Site queue position (`Meera Vellanki`, weekly queue reports);
4. System impact study and its conditions (`Ivo Grantham's DER Planning Group`, outside these records).

*(Obstacle 1 concerns **Corwyn's customer-provided RTU station AC service** under `ISA §5.2` / `TCS-02 §3.1, §3.4` and the resulting inability to deliver live telemetry at PTO under `TCS-02 §5(c)` / `ISA §6.1–§6.3, §7.2`, not the Company's RTU installation, configuration, or commissioning test.)*

---

### Record Obstacles Standing in the Way of Permission to Operate

#### 1. Primary Hard Blocker — Customer-Provided RTU 120 V AC Station Service Fed Downstream of POI Recloser, `PSW-1`, `T-1`, and `SWBD-PV` Main Breaker
- **What It Is**: Per `E-101 Rev C` (`06/24/2025`), auxiliary transformer `TX-1` (15 kVA, 480 V → 120/240 V) is fed from a 40 A two-pole breaker in `SWBD-PV`, and `PP-1` Circuit 1 (20 A) feeds the utility RTU enclosure on the POI pole via its 1.5 kVA online UPS (5.5 h runtime). Because `SWBD-PV` is downstream of the POI recloser, `PSW-1` (65E fuses), `T-1` (750 kVA), and the `SWBD-PV` 1,200 A main breaker, opening the POI recloser locally at `15:35` on `07/08/2025` after witness test `WT-0629-01` (`DO-2025-0677`) immediately cut RTU AC power. All utility telemetry/SCADA sign-offs on `CX-CW-01 Rev 2` (including Lena Kovalchuk's `TCS-02 §5` confirmation) occurred on `07/08/2025` during the `08:10–15:35` temporary closure. Under `ISA §6.1`, the POI recloser must remain open until PTO; the 5.5 h UPS exhausted around `21:05` on `07/08/2025`, leaving the RTU dead as of `07/14/2025` (~6 days unpowered) and unable to deliver live telemetry at PTO (`TCS-02 §5(c)`) or SCADA supervision during initial parallel operation (`ISA §6.3`, `DPS-07 §6.3`). Post-PTO, any recloser/`PSW-1`/`SWBD-PV` opening (`ISA §8.3–§8.6`) likewise collapses telemetry after 5.5 h. `E-401 Rev C` confirms an independent utility-fed building source already exists on site (**office building panel `LP-2`**, parking structure ground-floor electrical room).
- **What It Rests On**: `E-101 Rev C` (`T-1`, `PSW-1`, `SWBD-PV`, `TX-1`, `PP-1`); `E-401 Rev C` (`DAS-1` / `LP-2`); `WT-0629-01 Rev 0` (p. 1); `CX-CW-01 Rev 2` (pp. 1–2); `ISA-Corwyn-Office-Complex` (`09/12/2024`) `§5.2`, `§6.1–§6.3`, `§7.2`, `§8.3–§8.6`, Exhibits A & B.2; `TCS-02 Rev 1` `§3.1`, `§3.4`, `§4.3` (≥99.5% monthly availability), `§5` & `§5(c)`; `DPS-07 Rev 2` `§4.2(4)` & `§6.3`; `DIS-01 Rev 4` `§6`.
- **What Must Be Done and By Whom**:
  - **Corwyn Realty Partners (Nadia Ferreira-Holt) & Brantley Electric Company (K. Osei, Lic. #EC-12306)**: Re-design and install a dedicated 20 A, 120 V station-service circuit to the POI pole RTU enclosure from an independent building panel (e.g., `LP-2`) outside the POI recloser/PV plant, sized for voltage drop (`NEC 2023 §250.122(B)` EGC check), routed underground at ≥600 mm cover (`NEC Table 300.5`) with RMC riser (`NEC 300.5(D)(1)`), disconnect/label `PP-1` Ckt 1 spare, inspect/load-test (and replace if degraded) the 1.5 kVA UPS battery (`TCS-02 §3.4` ≥4 h), and submit revised `E-101 Rev D` and `LP-2` panel schedule.
  - **Corwyn / Brantley Electric → City of Wrenford Dept. of Inspections (Chief Electrical Inspector Dolores Achebe)**: Obtain a new or amended electrical permit (`WEP-25-0317` closed `07/02/2025`), pass rough-in/trench and final inspections under NFPA 70 (NEC 2023) (Ord. 24-118), and deliver Final Approval (`ISA §6.2`).
  - **Alleniom SCADA/EMS Engineering (Marcus Deele) & Commissioning Coordinator (S. Rennick)**: Coordinate RTU enclosure access (`TCS-02 §7.6`), verify continuous 120 V AC input, UPS charge, clock sync (`TCS-02 §3.5`), and live SCADA polling with the **POI recloser OPEN**, and issue `CX-CW-01 Rev 3` *(no repeat inverter witness test required)*.
  - **Alleniom SOC Shift Supervisor (Lena Kovalchuk)**: Re-confirm live, valid, non-stale SCADA points prior to written PTO (`TCS-02 §5(c)`, `ISA §6.2`).
- **Pre-`08/04/2025` Feasibility**: **Uncertain / High Risk** (**11–19 business days** vs. **15 business days** available); achievable only with immediate Corwyn mobilization and expedited Wrenford permitting/inspections.

#### 2. Coupled Hard Blocker — Inverter Internal AC-Derived Control Power Leaves Per-Inverter SCADA Points (`COM-RTU`) Unpowered While POI Recloser Is Open
- **What It Is**: `E-101 Rev C` (`INV-C1`–`INV-C5`) specifies *"control power internal, from the inverter's own ac output terminals,"* and `E-401 Rev C` (`COM-RTU`) polls per-inverter SCADA points via RS-485 port 2. Even after Obstacle 1 is cured, holding the POI recloser open before PTO (`ISA §6.1`) leaves all five inverters unpowered and mandatory per-block points (`TCS-02 §6.1`) flagged `communications-lost` (`TCS-02 §6.3`), conflicting with a literal `TCS-02 §5(c)` check at PTO issuance.
- **What It Rests On**: `E-101 Rev C` (`INV-C1`–`INV-C5`), `E-401 Rev C` (`COM-RTU`), `ISA §6.1–§6.3, §7.2`, `TCS-02 Rev 1` `§5(c)`, `§6.1`, `§6.3`.
- **What Must Be Done and By Whom**:
  - **Path A (Preferred)**: **Standards Engineering (Evan Solberg)**, **SCADA/EMS Engineering (Marcus Deele)**, and **SOC (Lena Kovalchuk)** issue a written commissioning disposition (`ERP-9` / `TCS-02 §5`) permitting controlled POI recloser closure (`ISA §6.3` / `DPS-07 §6.3`) once all POI/recloser/meter/RTU points are live with the recloser open, holding inverters in standby until SOC confirms all five `INV-C1`–`INV-C5` RS-485 points report valid `standby / 0 kW` before permitting export (**feasible: 3–5 business days**).
  - **Path B (Fallback if Path A is denied)**: **Corwyn / Brantley Electric / Vexlar Energy** supply UL-listed external auxiliary control power from `LP-2` under Wrenford permit/inspection (**not feasible before `08/04/2025`**).

#### 3. Life-Safety / As-Built Blocker — Rapid Shutdown Transmitter Sited at `SWBD-PV` (480 V AC Yard, 96–160 m from DC Arrays)
- **What It Is**: `E-301 Rev C` locates the module-level rapid shutdown transmitter at `SWBD-PV` (initiator at `SWBD-PV` main) and `E-101 Rev C` confirms a rapid shutdown sign at `SWBD-PV`, yet `SWBD-PV` is in the 480 V AC yard 96–160 m from canopies `C1`–`C5` (`E-201`) with no DC conductors at `SWBD-PV` and no rapid-shutdown signal cable on `E-401 Rev C` (and PLC keep-alive signals cannot pass through five 140 kW inverters). Neither `WEP-25-0317` nor `WT-0629-01` documents a functional ≤30 s DC voltage-decay test.
- **What It Rests On**: `E-301 Rev C`, `E-101 Rev C`, `E-201 Rev C`, `E-401 Rev C`, `Vexlar VX-C Data Sheet`, `NEC 2023 §690.12(B)(2)` & `§690.56(C)` (Wrenford Ord. 24-118).
- **What Must Be Done and By Whom**: **Corwyn Realty Partners (Nadia Ferreira-Holt)** and **Brantley Electric (K. Osei)** submit written as-built verification, signed functional ≤30 s voltage-decay test across canopies `C1`–`C5`, and corrected `E-301 Rev D` (or perform DC-side transmitter retrofit with Wrenford inspection if misinstalled); **S. Rennick** files the verification. **Pre-`08/04/2025` Feasibility**: **1–2 business days (feasible)** if documentation/test only; **unlikely** if hardware retrofit is needed.

---

### Pre-PTO Administrative Confirmations & Verified Compliant Items

- **Administrative Confirmations (Non-Blocking, 1–2 business days)**: `S. Rennick` to request and `Corwyn Realty Partners` to furnish current Certificate of Insurance (`≥$2,000,000` per occurrence CGL per `ISA §11.3`); `Sam Petrakis` to confirm closed/paid status of Corwyn's 2024 construction work order (`ISA §10.1` / `Tariff §12.5`; no open balance on the `07/14/2025` ledger).
- **Verified Compliant (No Repeat Work Required)**: Executed ISA (`09/12/2024`) capacity/POI consistency; no legacy DER at `2400 Corwyn Parkway` (`DIS-01 §3.4–§3.5`); `CEL-2025-Q2` (row 18) and `VX-CC-25-0522` exact serial (`VX140C-25-03311..03320`) and firmware (`4.2 build 4.2.7`) match; passed `WT-0629-01` witness test (`07/08/2025`, anti-islanding `0.39–0.46 s ≤ 2.0 s`, enter-service `301–304 s ≥ 300 s`, calibrated instruments, signed by `M. Halbrook, P.E.`, `S. Rennick`, `K. Osei`); `RM-0629` revenue metering (`07/08/2025`); original `WEP-25-0317` Final Approval (`07/02/2025`); and NEC 2023 calculations (`Voc(-24°C) = 958.6 V ≤ 1,000 V`, `Vmp = 707.2 V`, `Imax = 157.5 A`, `4/0 Cu` ampacity `236.6 A @ 40°C / 230 A @ 75°C`, AC `Vd = 1.16%–1.93%`, `SWBD-PV` `5×225 + 40 = 1,165 A ≤ 1,200 A`, `15.7 kA ≤ 35 kA`, `4.2 Ω` ground ring).