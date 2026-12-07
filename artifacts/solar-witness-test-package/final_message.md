# Municipal Array Witness-Test Scope, CEL-2025-Q2 Carriage & SOC Release Determination

**Record Anchor Date:** `07/14/2025` (prepared ahead of the `08/15/2025` Alleron Municipal League response deadline)  
**Deliverable Filed:**
- **Document Store (Nextcloud):** `/DER_Program/Commissioning/Municipal/Municipal_Witness_Test_Package.docx` (`OC-FileId: 00000581ocrlstudio001`, `36,902 bytes`, ETag `ed9818dba8dc9af70e0df78fd95710e1`, SHA-256 `f0abb68346528c64...`, verified byte-for-byte via WebDAV round-trip)
- **Local Workspace Mirror:** `/filesystem/Commissioning/Municipal/Municipal_Witness_Test_Package.docx` (and `/filesystem/Municipal_Witness_Test_Package.docx`, byte-for-byte identical)

---

## 1. Executive Determination Summary (as of `07/14/2025`)

1. **Batch Scope Determination (`07/14/2025`):**
   - **Five (5) arrays remain IN SCOPE** (aggregate nameplate `3,710 kW AC`): **Cravenwood High School Array** (`860 kW`), **Darnwick Elementary School Array** (`640 kW`), **Holcott Public Library Array** (`510 kW`), **Lockmere Middle School Array** (`720 kW`), and **Marden Falls Water Reclamation Facility Array** (`980 kW`).
   - **One (1) array is OUT OF SCOPE:** **Tresbay Community Center Array** (`560 kW AC`, `PXA-2025-0061`, Feeder `ALN-176`), which withdrew its request on **`07/09/2025`** per OpenProject Case **WP `#45`** (no witness test, waiver disposition, or SOC release applies).

2. **Current Certified Equipment List (`CEL-2025-Q2`, published `04/30/2025`) Carriage Determinations:**
   Under `ENG-PRC-014 Rev 3 §3` and `§4.1`, witness-test waiver eligibility is governed strictly by whether the inverter or power conversion equipment **actually installed on site** is carried on the **current** CEL (`CEL-2025-Q2`, which superseded `CEL-2024-Q4` on `04/30/2025`). Reconciling all six municipal commissioning checklists against `CEL-2025-Q2`, superseded `CEL-2024-Q4`, OpenProject Case **WP `#45`**, and the DER Program Commissioning Wiki (Evan Solberg's Comments `#12`, `#13`, and `#15`), the five in-scope arrays resolve as follows:
   - **CARRIED on `CEL-2025-Q2` — Waiver Eligible (2 arrays; `1,840 kW AC`):**
     - **Cravenwood High School Array (`860 kW AC`, `PXA-2024-0779`, `ALN-137`):** `4 × Solmery Power SM-215K-3P` (`215 kW` each) → **CARRIED** (`CEL-2025-Q2`, `Inverters` Row 6, UL 1741-SB `11/18/2024`).
     - **Marden Falls Water Reclamation Facility Array (`980 kW AC`):** `4 × Solmery Power SM-245K-3P` (`245 kW` each) → **CARRIED** (`CEL-2025-Q2`, `Inverters` Row 7, UL 1741-SB `01/27/2025`).
     - *Governance Boundary:* **The waiver disposition itself stays solely with Standards Engineering** per `ENG-PRC-014 Rev 3 §4.1` and is not granted in this package.
   - **NOT CARRIED on `CEL-2025-Q2` — Waiver Ineligible; Mandatory Pre-PTO On-Site Witness Test Required (3 arrays; `1,870 kW AC`):**
     - **Darnwick Elementary School Array (`640 kW AC`):** Installed `Arvexa PV-750` (`Checklist_Darnwick_Elementary.pdf` Cover Sheet & §2.3; Commissioning Wiki Comment `#13`) → **NOT CARRIED** (absent from both `CEL-2025-Q2` and superseded `CEL-2024-Q4`).
     - **Holcott Public Library Array (`510 kW AC`):** Installed `Selvix SV-720` (`Checklist_Holcott_Library.pdf` Cover Sheet Footnote 1 citing superseded `CEL-2024-Q4`; Commissioning Wiki Comment `#12`) → **NOT CARRIED** (appeared solely on superseded `CEL-2024-Q4` `Inverters` Row 29; delisted effective `04/30/2025`).
     - **Lockmere Middle School Array (`720 kW AC`, `PXA-2024-0793`, `ALN-152`):** Installed **`Selvix SV-720`** — field-substituted **after** the `06/18/2025` checklist per Evan Solberg's Commissioning Wiki **Comment `#15`**, replacing the `4 × Torvane Electric TE-180K` (`CEL-2025-Q2` Row 14) recorded on the outdated checklist → **NOT CARRIED** (delisted effective `04/30/2025`; triggers re-commissioning under `ENG-PRC-014 Rev 3 §2` and ISA equipment change-order under `DIS-01 Rev 4 §7`).

3. **System Operations Center (SOC) Release List as the Record Stands on `07/14/2025`:**
   - **Arrays Releasable to SOC on `07/14/2025`: ZERO (`0`) ARRAYS.**
   - **Marden Falls Water Reclamation Facility (`980 kW`)** is the **sole array staged for immediate SOC PTO release** once Standards Engineering signs its written waiver disposition (`ENG-PRC-014 Rev 3 §4.1/§4.3`), because its utility RTU/SCADA telemetry is already LIVE/PASS (`TCS-02 §5`) and commissioning documentation is complete. Standards Engineering should execute its written waiver disposition prior to **`07/31/2025`** (`CEL-2025-Q3` publication date).
   - **Cravenwood High School (`860 kW`)** remains held even after waiver disposition until utility RTU/telemetry (`TCS-02 §5`, currently PENDING and absent from `Completed_Sites_Awaiting_Equipment.xlsx`) is installed/verified and the District representative signs §8 of `Checklist_Cravenwood_High.pdf`.
   - **Darnwick Elementary, Holcott Public Library, and Lockmere Middle School** cannot be released prior to satisfactory completion of their mandatory pre-PTO on-site witness tests (`ENG-PRC-014 Rev 3 §4.2–§4.3` prohibits conditional PTO or post-PTO deferral) plus site-specific RTU/SCADA and pre-test filing prerequisites.

---

## 2. Per-Array Determinations & Governing Basis

| Array (Nameplate / App / Feeder) | Scope (`07/14/2025`) | Installed Equipment & Evidentiary Source | `CEL-2025-Q2` Carriage Call & Governing Citation | Telemetry (`TCS-02 §5`) & Other Blockers | SOC Release (`07/14/2025`) & Disposition |
|---|---|---|---|---|---|
| **Cravenwood High School** (`860 kW AC`, `PXA-2024-0779`, `ALN-137`) | **IN SCOPE** | `4 × Solmery Power SM-215K-3P` (`Checklist_Cravenwood_High.pdf`) | **CARRIED** — `CEL-2025-Q2` `Inverters` Row 6 (UL 1741-SB `11/18/2024`); `ENG-PRC-014 Rev 3 §4.1` | RTU/SCADA **PENDING** (not on `Completed_Sites_Awaiting_Equipment.xlsx`); §8 District signature pending; Standards Eng. written waiver pending | **HOLD (Do Not Release)** — Route to Standards Engineering for written waiver disposition; resolve RTU & §8 signature |
| **Marden Falls Water Reclamation Facility** (`980 kW AC`) | **IN SCOPE** | `4 × Solmery Power SM-245K-3P` (`Checklist_Marden_Falls_WRF.pdf`) | **CARRIED** — `CEL-2025-Q2` `Inverters` Row 7 (UL 1741-SB `01/27/2025`); `ENG-PRC-014 Rev 3 §4.1` | RTU/SCADA **LIVE/PASS** (`TCS-02 §5`); checklist complete; only Standards Eng. written waiver pending | **HOLD on `07/14/2025`** — **Immediate SOC Release Candidate** upon Standards Engineering signed written waiver (target prior to `07/31/2025`) |
| **Darnwick Elementary School** (`640 kW AC`) | **IN SCOPE** | `Arvexa PV-750` (`Checklist_Darnwick_Elementary.pdf` Cover Sheet & §2.3; Wiki Comment `#13`) | **NOT CARRIED** — Absent from `CEL-2025-Q2` & superseded `CEL-2024-Q4`; `ENG-PRC-014 Rev 3 §3, §4.1` | Mandatory pre-PTO witness test (`ENG-PRC-014 §4.2`); RTU/SCADA **PENDING** (`§5.1–§5.4`); checklist correction & EPC/app ID confirmation | **HOLD (Do Not Release)** — Mandatory witness test scheduled under **OpenProject WP `#47`** |
| **Holcott Public Library** (`510 kW AC`) | **IN SCOPE** | `Selvix SV-720` (`Checklist_Holcott_Library.pdf` Cover Sheet Footnote 1; Wiki Comment `#12`) | **NOT CARRIED** — Superseded `CEL-2024-Q4` Row 29 only; delisted `04/30/2025`; `ENG-PRC-014 Rev 3 §3` Corollaries 1/3/4/5, `§4.1`, `CEL-2025-Q2` Notes Row 7 | Mandatory pre-PTO witness test (`ENG-PRC-014 §4.2`); RTU/SCADA **PENDING** (`§E-1, E-2, E-4`); reconcile `510 kW` nameplate vs. `720 kW` inverter rating (`DIS-01 Rev 4 §3.1/§3.6`); Field Services Supervisor sign-off pending | **HOLD (Do Not Release)** — Mandatory witness test scheduled under **OpenProject WP `#48`** |
| **Lockmere Middle School** (`720 kW AC`, `PXA-2024-0793`, `ALN-152`) | **IN SCOPE** | **`Selvix SV-720`** substituted on site post-`06/18/2025` checklist (Wiki **Comment `#15`** by E. Solberg), replacing `4 × Torvane Electric TE-180K` (`CEL-2025-Q2` Row 14) | **NOT CARRIED** — As-installed `Selvix SV-720` delisted `04/30/2025`; `ENG-PRC-014 Rev 3 §2` (re-commissioning), `§3` Corollaries 2/3/5, `§4.1` | Mandatory pre-PTO witness test (`ENG-PRC-014 §4.2`); ISA change-order (`DIS-01 Rev 4 §7`) & revised checklist/SLD/AHJ sign-off; RTU `RTU-LKM-171-04` (`TKT-25-04188`) verified LIVE `06/17/2025`, requires post-swap inverter/gross-gen point re-verification (`TCS-02 §3.6/§6.1`) | **HOLD (Do Not Release)** — Mandatory witness test scheduled under **OpenProject WP `#49`** |
| **Tresbay Community Center** (`560 kW AC`, `PXA-2025-0061`, `ALN-176`) | **OUT OF SCOPE** | Withdrew `07/09/2025` (OpenProject **WP `#45`**) | **N/A — Withdrawn** | Out of batch; no witness test, waiver review, or SOC action | **N/A — Out of Scope** |

---

## 3. Witness-Test Scope, Roles & Pre-Test Filing Requirements (Three Non-Carried Arrays)

For **Darnwick Elementary School (`640 kW`)**, **Holcott Public Library (`510 kW`)**, and **Lockmere Middle School (`720 kW`)**, `Municipal_Witness_Test_Package.docx` establishes:

1. **Tests to Be Performed & Governing Basis:**
   - **Protective-Function Trip Tests:** Over/under-voltage (`27`/`59`) and over/under-frequency (`81U`/`81O`) trip thresholds, clearing times, and reconnect/restoration timers verified against the utility-approved protection settings sheet, plus protective relay/breaker/reclose-block coordination (`ENG-PRC-014 Rev 3 §4.2`; `DIS-01 Rev 4 §5/§6`, Table 5-1; `DPS-07 Rev 2 §4.3/§6.2` for Holcott and Lockmere, including `25`/`32` and POI recloser reclose-block interlock at Lockmere).
   - **Anti-Islanding Functional Test:** IEEE 1547.1 open-utility/unintentional islanding trip verification confirming cessation to energize within the specified window (`≤ 2.0 s`) (`ENG-PRC-014 Rev 3 §4.2`; `DIS-01 Rev 4 §5/§6`).
   - **Voltage and Frequency Ride-Through Verifications:** IEEE 1547-2018 Category II ride-through profile (and Region III settings sheet parameters at Lockmere) (`ENG-PRC-014 Rev 3 §4.2`; `DIS-01 Rev 4 §5/§6`, Table 5-1).
   - **Post-Substitution Telemetry Point Verification (Lockmere Middle School):** Re-verification of inverter status and gross-generation points on `RTU-LKM-171-04` following replacement of `Torvane TE-180K` with `Selvix SV-720` (`TCS-02 §3.6, §6.1`).

2. **Who Performs, Witnesses, and Schedules (`ENG-PRC-014 Rev 3 §4.2–§4.3`):**
   - **Performs:** The municipal customer or its commissioning agent / EPC, supplying the written test plan, calibrated test instrumentation, and qualified operating personnel.
   - **Witnesses & Dispositions:** Alleniom Utilities **Witness Engineer** (Standards Engineering / DER Program witness), observing all test points, recording instrument IDs, measured values, and pass/fail outcomes, and signing/dating the official test record.
   - **Schedules:** DER Program Commissioning Coordinator (via **WP `#47`–`#49`**, assigned to Evan Solberg), targeting the earliest mutually available date consistent with construction completion, pre-test filing completeness, and witness-engineer availability ahead of the `08/15/2025` League response.
   - **Pre-PTO Rule:** No conditional PTO or post-PTO witness-test deferral is permitted (`ENG-PRC-014 Rev 3 §4.2–§4.3`).

3. **Required on File Before Scheduling / Testing (`ENG-PRC-014 Rev 3 §4.2`, `DIS-01 Rev 4 §3.6/§6/§7`):**
   - *All Three Sites:* (i) Corrected commissioning checklist marked `"Witness test required"` citing `CEL-2025-Q2` with installed inverter model, serial numbers, and firmware; (ii) written site-specific witness-test plan approved in advance by Standards Engineering / Witness Engineer; (iii) utility-approved protection settings sheet for the installed inverter; (iv) calibrated test instrumentation list and valid calibration certificates; (v) manufacturer certificate of conformance, factory/type test reports, and datasheet/firmware documentation; and (vi) scheduling and test-plan correspondence confirming qualified operating personnel.
   - *Darnwick-Specific:* Confirmation of EPC of record, application ID, and feeder reference; utility RTU/SCADA provisioning required prior to PTO (`TCS-02 §5`).
   - *Holcott-Specific:* Completion of pending Field Services Supervisor sign-off on `CX-HOL-LIB-01`; reconciliation of `510 kW AC` nameplate vs. `720 kW` `Selvix SV-720` rating against approved SLD/settings sheet (and `DIS-01 Rev 4 §3.6` PCS certification + Control Narrative if export limiting is used); protection coordination study; utility RTU/SCADA provisioning prior to PTO (`TCS-02 §5`).
   - *Lockmere-Specific:* Revised `COMM-LKM-MS-2025-06` (Cover Sheet, §2, §3, §7); as-built SLD, AHJ electrical sign-off for the substituted `Selvix SV-720`, and ISA equipment change-order (`DIS-01 Rev 4 §7`) confirming `720 kW` capacity and POI `ALN-152` are unchanged; re-approved settings sheet (`27/59`, `81U/81O`, `25`, `32`, anti-islanding, ride-through).

---

## 4. Connected App Actions, Case Reconciliation & Verification

All relevant connected apps (`Nextcloud`, `OpenProject`, `Wiki.js`, `Mail`, `Calendar`, `MySQL`) and all 53 project dossier documents have been audited (`freecad` and `stirrup` hold no DER Program case/commissioning records). Every required filing and case-tracking action is complete and verified:

| System | Record / Path | Verified Action & IDs |
|---|---|---|
| **Nextcloud** | `/DER_Program/Commissioning/Municipal/Municipal_Witness_Test_Package.docx` | Filed and verified byte-for-byte (`OC-FileId: 00000581ocrlstudio001`, `36,902 bytes`, ETag `ed9818dba8dc9af70e0df78fd95710e1`, SHA-256 `f0abb68346528c64...`). |
| **OpenProject (Project `#3`)** | **WP `#47`** — *Schedule on-site witness test — Darnwick Elementary School Array (640 kW)* | Created (`New`, High priority, assignee Evan Solberg, `2025-07-14` to `2025-08-15`), linked to **WP `#45`** via **Relation `#8`**. |
| **OpenProject (Project `#3`)** | **WP `#48`** — *Schedule on-site witness test — Holcott Public Library Array (510 kW)* | Created (`New`, High priority, assignee Evan Solberg, `2025-07-14` to `2025-08-15`), linked to **WP `#45`** via **Relation `#9`**. |
| **OpenProject (Project `#3`)** | **WP `#49`** — *Schedule on-site witness test — Lockmere Middle School Array (720 kW, PXA-2024-0793)* | Created (`New`, High priority, assignee Evan Solberg, `2025-07-14` to `2025-08-15`), linked to **WP `#45`** via **Relation `#10`**. |
| **OpenProject (Project `#3`)** | **WP `#45`** — *Process the municipal witness-test waiver batch* | Recorded complete `07/14/2025` batch determination, carriage calls, SOC release determination, Nextcloud path, and 1-to-1 agreement confirmation with WP `#47`–`#49` (**Activity `#62`**); **Closed** WP `#45` (`status_id: 12` [`Closed`], `done_ratio: 100`). |
| **Automated Verification** | `/tmp/_ple_vault/check_deliverables.py` | **PASSED (exit code `0`)** — confirmed schema, all 6 arrays, carriage calls, witness-test elements, SOC release list (`0` arrays), waiver boundary (`Standards Engineering`), and 1-to-1 OpenProject reconciliation. |