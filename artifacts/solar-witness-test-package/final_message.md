All relevant connected communication, case-tracking, wiki, database, calendar, and document-store apps (`mail`, `calendar`, `mysql`, `nextcloud`, `openproject`, and `wiki_js`) were thoroughly audited; `freecad` (3D CAD authoring) and `stirrup` (code execution helper) hold no commissioning records, emails, tickets, or correspondence affecting this determination.

### Final Verified Summary (Record Status as of 07/14/2025)

1. **Batch Scope (5 In Scope / 1 Out of Scope):**
   - **IN SCOPE (5):** Cravenwood High School Array (860 kW), Darnwick Elementary School Array (640 kW), Holcott Public Library Array (510 kW), Lockmere Middle School Array (720 kW), and Marden Falls Water Reclamation Facility Array (980 kW).
   - **OUT OF SCOPE (1):** **Tresbay Community Center Array** (560 kW, `PXA-2025-0061`) — withdrawn on **`07/09/2025`** per OpenProject Case **WP #45**.

2. **Current CEL (`CEL-2025-Q2`, effective `04/30/2025`) Carriage Calls (`ENG-PRC-014 Rev 3 §3 & §4.1`):**
   - **CARRIED (2 — Waiver Eligible; waiver disposition reserved strictly to Standards Engineering — Evan Solberg):**
     - **Cravenwood High School Array** (`4 × Solmery Power SM-215K-3P` = 860 kW, `PXA-2024-0779`): **CARRIED** (`CEL-2025-Q2`, Sheet `Inverters`, **Row 6**, `UL 1741-SB`, eff. `11/18/2024`). Telemetry **Pending** (`TCS-02 §5`).
     - **Marden Falls Water Reclamation Facility Array** (`4 × Solmery Power SM-245K-3P` = 980 kW): **CARRIED** (`CEL-2025-Q2`, Sheet `Inverters`, **Row 7**, `UL 1741-SB`, eff. `01/27/2025`). Telemetry **Pass — Live at SOC** (`TCS-02 §5`).
   - **NOT CARRIED (3 — Waiver Ineligible; On-Site Witness Test Required Prior to PTO per `ENG-PRC-014 Rev 3 §3, §4.2, §4.3`):**
     - **Darnwick Elementary School Array** (`Arvexa PV-750`, 640 kW): **NOT CARRIED** (absent from `CEL-2025-Q2` and superseded `CEL-2024-Q4`; Wiki Comment #13). Telemetry **Pending** (`TCS-02 §5`). **OpenProject WP #47** (Relation #8).
     - **Holcott Public Library Array** (`Selvix SV-720`, 510 kW): **NOT CARRIED** (removed from `CEL-2025-Q2` on `04/30/2025`; was superseded `CEL-2024-Q4` **Row 29**; Checklist Footnote 1 confers zero eligibility; Wiki Comment #12). Telemetry **Pending** (`TCS-02 §5`). **OpenProject WP #48** (Relation #9).
     - **Lockmere Middle School Array** (`Selvix SV-720` actually installed via post-submission on-site substitution per **Commissioning Wiki Comment #15** by Evan Solberg; Rev 0 checklist shows `4 × Torvane Electric TE-180K`, 720 kW, `PXA-2024-0793`): **NOT CARRIED** (removed `04/30/2025`; pre-swap checklist Section 2/3 tests invalidated). Telemetry **Pass — Live** (`RTU-LKM-171-04`, `TKT-25-04188`; re-verify per-block SCADA mapping post-swap per `TCS-02 §6.1`). **OpenProject WP #49** (Relation #10).

3. **SOC Release List as of `07/14/2025`:**
   - **Immediate SOC PTO release on the `07/14/2025` record as-is:** **NONE (0 arrays)** — no signed Standards Engineering waiver disposition or signed witness-test disposition exists on file (`ENG-PRC-014 Rev 3 §4.3`).
   - **Sole array ready for immediate SOC PTO release request upon Standards Engineering signing its written waiver disposition:** **Marden Falls Water Reclamation Facility Array (980 kW)** (carried on `CEL-2025-Q2` Row 7 + live verified utility RTU/SCADA telemetry per `TCS-02 §5`).

4. **Deliverable & Case-Tracking Artifacts Verified:**
   - **Nextcloud Document Store:** `/DER_Program/Commissioning/Municipal/Municipal_Witness_Test_Package.docx` (`63,336` bytes, verified via `apps__nextcloud_mcp_get_file_info`).
   - **Local Filesystem:** `/filesystem/Commissioning/Municipal/Municipal_Witness_Test_Package.docx` and `/filesystem/Municipal_Witness_Test_Package.docx` (`63,336` bytes; `/tmp/_ple_vault/check_deliverables.py` exited `0`, all checks passed).
   - **OpenProject (Project 3 — `DER Program Backlog Review`):** Scheduling items **WP #47** (Darnwick), **WP #48** (Holcott), and **WP #49** (Lockmere) logged and linked to **WP #45** (Relations #8, #9, #10); batch determination recorded on **WP #45** (`activity_id: 63`); and **WP #45 Closed** (`status_id: 12`, `done_ratio: 100`) after verifying 1:1 agreement with the package.