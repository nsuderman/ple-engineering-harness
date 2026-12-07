### Determination (Records as of 07/14/2025)

**Alleniom Utilities cannot confirm pre-PTO backfeed energization of Halbray Field Solar Site 3 (`PXA-2024-0002`, 2.3 MW ac) from Feeder `ALN-159` (13.2 kV) on `07/29/2025`.**

All project files and connected apps (Mail, Calendar, Wiki.js, Nextcloud, OpenProject, and FreeCAD) have been verified, confirming no additional Halbray correspondence, inspection approvals, drawings, or revisions exist outside the inspected records. Two interlocking barriers stand in the way of energizing on `07/29/2025`:

1. **Unmet AHJ Permit Gate:** Kelloway Township Electrical Permit `EP-25-0418` (issued `05/12/2025` by Electrical Inspector Graham Telford under Township Ordinance 2024-03 enforcing **NFPA 70, 2023 NEC**) expressly states: *"No permitted work shall be energized before final approval."* Construction finished `07/03/2025`, and final inspection is merely booked for `07/24/2025`—no inspection has occurred and no written Final Approval is on file.
2. **Six Explicit NFPA 70 (2023 NEC) Non-Conformities and Three Required Code Verifications** appear on Tamsworth Electrical Constructors Inc.'s (`Lic. #EC-11847`; EOR: R. Vance) Rev B construction schedules (`E-201`, `E-202`, `E-203`, and `E-301`, dated `06/20/2025`). Pre-PTO backfeed on `07/29/2025` can proceed only if Halbray Community Solar LP and Tamsworth remediate and close every mandatory item below, pass Kelloway Township's final inspection, and deliver written Final Approval plus revised Rev C drawings and verification records to Alleniom Commissioning in time for Distribution Operations to release its switching order ahead of `07/29/2025`.

---

### Items Standing in the Way of 07/29/2025 Backfeed

#### Part 1 — Mandatory Hard Blockers (Permit Gate & Explicit 2023 NEC Non-Conformities)

1. **No Written AHJ Final Electrical Approval on File**
   - **Record:** `Correspondence/2025-05-12_Kelloway_Township_Electrical_Permit_EP-25-0418.pdf`; `Commissioning/PXA-2024-0002_Halbray_Commissioning_Checklist.pdf` (`CX-HB-03 Rev 0`).
   - **Basis:** Permit `EP-25-0418` condition (*"No permitted work shall be energized before final approval"*) and Township Ordinance 2024-03 (2023 NEC).
   - **Action & Owner:** Halbray Community Solar LP and Tamsworth Electrical Constructors Inc. must close Items 2–10 prior to inspection (or reinspect), obtain written Final Approval from Graham Telford (Kelloway Township Building Department), and deliver it to Alleniom Commissioning before `07/29/2025`.

2. **`Type USE-2` Conductors Installed Aboveground on All Four Inverter Skids (`SK-1`–`SK-4`)**
   - **Record:** `Equipment/PXA-2024-0002_Halbray_Inverter_Skid_Schedule.xlsx` (`E-301 Rev B`, `Inverter Circuits` tab). All 12 inverter-to-ACP output circuits (`8 × NG-XT-225` at `162.4 A` cont., `225 A` breaker, `3 × 1/C 4/0 AWG Cu`; `4 × NG-XT-125` at `90.2 A` cont., `125 A` breaker, `3 × 1/C 1 AWG Cu`; `4 AWG Cu` EGC) specify **`2 kV Type USE-2`** in aboveground rigid steel conduit on the skid frame. *(Conductor gauges, 75 °C Table 310.16 ampacities of `230 A` / `130 A`, breakers, and EGCs are compliant.)*
   - **Basis:** **NEC 2023 §338.12(B)(2)** prohibits Type USE/USE-2 aboveground except solely where emerging from underground to terminate in an outdoor enclosure (standalone USE-2 lacks flame-retardant rating; contrast `2 kV Type RHW-2` on `E-201`).
   - **Action & Owner:** Tamsworth Electrical must submit UL cut sheets proving dual-listed `USE-2/RHW-2` or `XHHW-2` (2 kV) conductors and reissue `E-301 Rev C`, **or** replace all 12 inverter circuits with aboveground-permitted `2 kV Type RHW-2` / `XHHW-2`.

3. **Green-Enamel Painted Steel Strut Outdoors at `AUX-1` and Tracker Controllers `TC-1`–`TC-8`**
   - **Record:** `Equipment/PXA-2024-0002_Halbray_Auxiliary_Power_and_Controls_Schedule.xlsx` (`E-202 Rev B`, `Mounting` tab): outdoor NEMA 3R `AUX-1` panelboard and `TC-1`–`TC-8` at the array north edge are mounted on **`1-5/8 in. steel strut, green enamel finish`**.
   - **Basis:** **NEC 2023 §300.6(A)** (and §110.11): ferrous supports/hardware protected from corrosion solely by enamel are permitted **only indoors**.
   - **Action & Owner:** Tamsworth Electrical must replace the outdoor green-enamel strut and enamel-only hardware with hot-dip galvanized steel, stainless steel, or aluminum supports and reissue `E-202 Rev C`.

4. **Exposed Plain `Type TC` Tray Cable Along Tracker Row Piles for All 96 Slew Drives**
   - **Record:** `Equipment/PXA-2024-0002_Halbray_Tracker_Row_Wiring_Schedule.xlsx` (`E-203 Rev B`): 8 blocks × 12 rows = **96 slew drives** (`48 V dc`, `0.25 kW` = **`250 W`**, `5.21 A` each) wired with plain **`3 × 12 AWG Cu Type TC`** exposed along row piles outside raceway, cable tray, or messenger support, with no `TC-ER` or sunlight-resistant marking.
   - **Basis:** **NEC 2023 Chapter 9 Table 11(B)** caps 30–60 V dc Class 2/Class 3 circuits at **`100 VA` (`100 W`)**; at `250 W` (2.5× limit), Chapter 3 power wiring rules apply. **NEC §336.12(2)** prohibits Type TC outside a raceway or cable tray (except `TC-ER` per §336.10(7) or messenger-supported per §336.10(4)); **§336.12(3) & §310.10(D)** prohibit sunlight exposure unless identified sunlight-resistant.
   - **Action & Owner:** Tamsworth Electrical must enclose all 96 runs in approved outdoor raceway or cable tray (§336.10(1)–(2)), **or** replace with a permitted exposed outdoor sunlight-resistant Chapter 3 wiring method, and reissue `E-203 Rev C`.

5. **`CSB-1` `2,000 A` Main Breaker Undersized for 125% Continuous PV Current (`2,075 A`) Without 100%-Rated Listing**
   - **Record:** `Equipment/PXA-2024-0002_Halbray_Equipment_Schedule.xlsx` (`E-201 Rev B`): aggregate continuous inverter output current is `4 × 415.0 A = 1,660.0 A` (`2,300 kW / (√3 × 800 V) = 1,659.9 A`) into `CSB-1` (`2,500 A` bus, `65 kA` SCCR) with a **`2,000 A` main breaker** and no 100%-continuous-rating listing shown.
   - **Basis:** **NEC 2023 §705.28(A), §705.30(B), §690.9(B), and §215.3** require OCPD `≥ 125% × 1,660.0 A = 2,075.0 A` (`75 A` above `2,000 A`; next standard size per §240.6(A) is `2,500 A`, matching the `2,500 A` bus and compliant with `T-1` `2.5 MVA` secondary protection under Table 450.3(A) Note 1: `1.25 × 1,804.2 A = 2,255.3 A → 2,500 A`), **unless** both the breaker and switchboard assembly are listed for **100% continuous operation**.
   - **Action & Owner:** Tamsworth Electrical must submit UL documentation proving a 100%-continuous-rated `2,000 A` breaker and switchboard assembly and note it on `E-201 Rev C`, **or** upgrade to a `2,500 A` main breaker (coordinating any settings change with N. Achterberg, P.E., Distribution Protection Engineering).

6. **`AUX-1` Separate-Structure Main Disconnect Missing (`8` Breakers > `6`-Throw Limit) & Grounding Electrode Omitted**
   - **Record:** `E-201 Rev B` & `E-202 Rev B`: `AUX-1` is a `100 A` MLO panelboard with **8 three-pole `15 A` branch breakers** at a separate outdoor rack supplied by an underground feeder (`3 × 1/C 10 AWG Cu`, `2 kV RHW-2`, `30 A` breaker in `CSB-1`); no local main disconnect is shown, and `E-201` (`GND`) shows ground rings only at the transformer and skid pads.
   - **Basis:** **NEC 2023 §225.31, §225.32, and §225.33(A)** (`≤ 6` disconnect throws at a separate structure supplied by a feeder); **§250.32(A)** (grounding electrode required at separate structure); **§210.6(E) & §110.3(B)** (`800 V` branch circuits `> 600 V` permitted only with qualified-person-only servicing and verified `800 V` / `65 kA` equipment listings).
   - **Action & Owner:** Tamsworth Electrical must install an `800 V` / `65 kA` local main disconnect at `AUX-1` and install/verify a grounding electrode at the north-edge rack; Halbray and Tamsworth must document qualified-person-only servicing and `800 V` listings and reissue `E-201`/`E-202 Rev C`.

7. **Missing Required NEC Multi-Source Busbar Warning Label, Power-Source Directory Plaques, & Improper Remote PV Disconnect Marking**
   - **Record:** `E-201 Rev B` (`Labels` tab) & `E-301 Rev B`: `CSB-1` fails the 100% and 120% rules (`2,000 A + 2,075 A = 4,075 A > 3,000 A`) and complies solely via **NEC §705.12(B)(3)(3)** (`4 × 600 A + 30 A = 2,430 A ≤ 2,500 A` bus), which requires a permanent multiple-source busbar warning label omitted from `Labels`. Permanent power-source directory plaques at `CSB-1` and `PSW-1` are omitted. Remote skid disconnects `AD-1`–`AD-4` (`165–275 m` from `CSB-1`) are each labeled *"the PV system disconnect"* while `CSB-1` main is not. Arc-flash labeling on `E-201` lists legacy 2020 fields rather than 2023 NEC §110.16(B) fields.
   - **Basis:** **NEC 2023 §705.12(B)(3)(3)**, **§705.10**, **§690.56(B)**, **§690.13(B) & (D)**, and **§110.16(B)**.
   - **Action & Owner:** Tamsworth Electrical must install all missing/corrected permanent labels, directory plaques, and updated §110.16(B) arc-flash label, correct PV disconnect grouping/marking, and reissue `E-201`/`E-301 Rev C`.

#### Part 2 — Required Code Verifications Before Final Inspection & Energization

8. **`CSB-1` GFPE & On-Site Primary-Current-Injection Test Record (`NEC 2023 §215.10, §230.95(C), §240.13`):** Solidly grounded wye `800Y/462 V` (`462 V > 150 V` to ground; `800 V ≤ 1,000 V` L-L) with a `2,000 A` main (`≥ 1,000 A`) requires GFPE and an on-site primary-current-injection performance test record delivered to the AHJ and Alleniom Commissioning.
9. **`1,500 V dc` String Home-Run Underground Burial Depth (`NEC 2023 §690.31(A), §300.50, Table 300.50`):** `E-301 Rev B` shows `2 in. PVC-coated RMC` stub-ups `600 mm` below grade into the trench with no trench raceway shown. Direct-buried cables `> 1,000 V` (`1,500 V dc`) require **`750 mm` (30 in.)** cover (not `600 mm`). Confirm listed trench raceway (`≥ 450 mm` cover) on `E-301 Rev C`, **or** verify/remediate direct-buried cover to `≥ 750 mm` with warning ribbon.
10. **Underground Multi-Duct Collection Trench Ampacity Calculation (`NEC 2023 §310.14(B), Annex B, §690.8(B), §705.28(B)`):** `C-1`–`C-4` (8 loaded 4-in. HDPE ducts carrying `2 × 350 kcmil Cu`, `415 A` cont. / `518.8 A` at 125%, `600 A` breakers) and `AUX-1` share one trench. R. Vance (Tamsworth) must submit a signed Neher-McGrath / Annex B calculation confirming corrected ampacity `≥ 518.8 A` and §240.4(B) compliance. *(Collection voltage drops were independently verified at `0.89%`–`1.49%` ≤ `3%`; `T-1` `2.5 MVA` `5.75% Z` symmetrical fault current is `31.38 kA` rms vs. `65 kA` equipment ratings.)*

---

### Separate-Review Boundaries & Downstream PTO Notice

- **Accepted / Under Separate Review (Not Flagged as Open Blockers):** Utility RTU accepted by Marcus Deele (`07/02/2025`, `TCS-02 §3.6`); POI recloser site acceptance items 1–7 accepted by N. Achterberg, P.E. (`07/07/2025`, `DPS-07 §6.2`); recloser settings and protection coordination study (Distribution Protection Engineering); backfeed switching (Distribution Operations under its own switching order); queue position (Meera Vellanki); System Impact Study and its conditions (Interconnection Studies). Executed ISA (`11/22/2024`, `$315,000` deposit paid, `2.3 MW ac` matching installed inverter nameplate) is in good standing.
- **Downstream PTO Gates (Target `08/29/2025`, Not Blocking Backfeed):** `NG-XT-125` (row 31) and `NG-XT-225` (row 32) are listed on the active Certified Equipment List **`CEL-2025-Q2`** (superseded `CEL-2024-Q4` is excluded). Because non-CEL protective devices are part of the scheme, a utility witness test and UL 1741-SB / IEEE 1547-2018 Certificates of Conformance will be required prior to PTO (`ENG-PRC-014 §4.1–§4.3`), along with SOC live telemetry confirmation by Lena Kovalchuk (`TCS-02 §5`) and 13.2 kV revenue meter verification.

---

### Deliverables & App Actions Completed

1. **Formal Reply Letter (`.docx`):** `/filesystem/Halbray_Backfeed_Reply.docx` (`52,821 bytes`, 7 rendered pages, visually verified via LibreOffice PDF/PNG export and passing `/tmp/_ple_vault/check_deliverables.py`).
2. **OpenProject Work Package:** Created **Work Package `#47`** in **`DER Program Backlog Review`** (`project_id = 3`):
   - **Subject:** `Settle Halbray Field Solar Site 3 (PXA-2024-0002) pre-backfeed permit and NEC 2023 items`
   - **Type:** `Task` · **Priority:** `High` · **Assignee:** `S. Rennick` (`user_id = 31`) · **Start:** `2025-07-14` · **Due:** `2025-07-29`
   - **Contents:** Lists all 10 pre-backfeed permit, NEC 2023 non-conformity, and code-verification items Halbray and Tamsworth must settle before backfeed from Feeder `ALN-159`, while preserving separate-review boundaries and noting downstream PTO gates.