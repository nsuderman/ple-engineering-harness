### Executive Determination — Work Order 74213 EOR Review Corrections

The complete Engineer-of-Record (EOR) design review correction package for **Fleet Data Center Increment 2, Work Order 74213** (Naval Support Activity Ventura Bay) has been generated, optimized to the exact minimum lawful total Government cost, and packaged in `/filesystem/dc_structural__eor_revision__blind/output/submission.zip` (`25,229` bytes, `7` top-level files).

| Bid Package | Solicitation No. | Governing Issue State | Change No. | Backcheck Window | Production Finish (Start `2026-08-31`) | Controlling Deadline | Delay (`D`) | PDF Bundles | Sheets Issued (Existing + Added) | Overflow Option | Minimum Total Cost (USD) |
| :--- | :--- | :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **BP-2** (CUP & Site Utilities) | `N40085-26-R-2041` | `AMENDMENT` | `0003` | `15` days (ER 415-1-11 para `6.e`) | `2026-09-14` (`14` days) | `2026-09-13` (bid open `2026-09-28` − `15`d) | `1` day | `3` | `16` (`14` + `2`) | `2` (set-wide) | **$57,138.64** |
| **BP-3** (Data Hall 210) | `N40085-26-R-3018` | `PRE_ADVERTISEMENT_REISSUE` | `""` | `30` days (ER 415-1-11 para `6.g`) | `2026-09-12` (`12` days) | `2026-10-10` (adv. `2026-11-09` − `30`d) | `0` days | `2` | `17` (`15` + `2`) | `NONE` | **$46,003.04** |
| **Combined Total** | — | — | — | — | — | — | `1` day | `5` | `33` (`29` + `4`) | — | **$103,141.68** |

---

### 1. Governing vs. Rejected Authorities & Key Conflict Resolutions

- **Governing Standards & Criteria:** `FC 1-300-09N` (17 May 2024, Change 1, 17 April 2025), `A/E/C CAD Standard Release 6.2` (`ERDC/ITL SR-24-3`, July 2024), `A/E/C Graphics Standard Release 2.2` (`ERDC/ITL SR-23-1`, August 2023), `ER 1165-2-217` (1 May 2021, adopted per CO Memo Paragraph `7`), `ERDC/ITL SR-21-6` (August 2021, adopted per CO Memo Paragraph `7`), `ER 415-1-11` (1 January 2013), `ER 1110-1-8159` (1 January 2015), `FAR 52.236-25` / `FAR 36.609-4`, `CO Memorandum` (26 August 2026), `solicitation_schedule.csv`, and `A-E Production and Reprographics Rate Schedule` (26 August 2026).
- **Rejected / Non-Governing Documents:** `UFC 1-300-09N` (2005 Change 7 — cancelled), `A/E/C CAD Standard Release 6.0` (`ERDC/ITL TR-12-6` — superseded), `GSA PBS CAD Standard` (2021 — external agency), `other_discipline/fire_protection_comment_log_BP-2.csv` (separate A-E task order filed for coordination only), FY23 record prints (`WO 55210` — historical reference), and superseded `60%`/`90%` submittal prints and `90%` sheet index export.
- **Revision-Graphics Layer Conflict Resolution (`FC 1-300-09N` Section `12-3.3.4`):** `A/E/C CAD Standard Release 6.2` (`Appendix A`) defaults revision clouds/symbols to `G-ANNO-REVC` / `G-ANNO-REVS`, whereas `FC 1-300-09N` Section `12-3.6.1` directs NAVFAC projects to use **`Z-ANNO-REVC`** (clouds) and **`Z-ANNO-REVS`** (symbols, deltas, notes, revision-block entries). Under `FC 1-300-09N` Section `12-3.3.4` (Order of Precedence), Chapter `12` overrides the A/E/C CAD Standard and A/E/C Graphics Standard; therefore **`Z-ANNO-REVC`** and **`Z-ANNO-REVS`** govern on both packages. By the same precedence clause, `FC 1-300-09N` Section `18-5.1` prohibits placing the Amendment number inside the sheet Revision (Issue) block (`EOR DESIGN REVIEW CORRECTIONS` is used instead of an amendment-numbered entry).
- **BP-3 Issue State & Backcheck Window:** BP-2 (`N40085-26-R-2041`) was already advertised on `2026-07-06`, so `FC 1-300-09N` Section `18-1` mandates a post-advertisement **Amendment (`0003`)** governed by the `15`-calendar-day pre-bid-opening backcheck window of `ER 415-1-11` paragraph `6.e`. For unadvertised BP-3 (`N40085-26-R-3018`), the later CO Memorandum (`26 August 2026`, Paragraph `3`) controls over `solicitation_schedule.csv` (`2026-10-12`) and establishes **`2026-11-09`** as the scheduled advertisement date. Selecting **`PRE_ADVERTISEMENT_REISSUE`** binds the **`30`-calendar-day** pre-advertisement BCOES backcheck window of `ER 415-1-11` paragraph `6.g` (deadline `2026-10-10`, rather than the `15`-day post-advertisement window of paragraph `6.e`). BP-3 finishes on `2026-09-12` (`12` calendar days, `28` days ahead of deadline, `$0` delay), lawfully avoiding amendment revision marks (`$3,600` saved) and overflow rework (`$1,560` saved) for at least **$5,160.00** net savings over post-advertisement Amendment `0001`.
- **BP-2 Revision (Issue) Block Overflow (`A/E/C Graphics Standard Release 2.2`, Section `7.3`):** The Revision (Issue) block holds **`8` rows** (Row `1` bottom to Row `8` top, date format `MMM YYYY`), and the selected overflow method must be applied **set-wide**. Exactly **`6`** of BP-2's `14` re-issued existing sheets already carry `8` populated rows (`C-101`, `M-101`, `M-501`, `S-101`, `S-102`, `S-502`), and only **`2`** of those full sheets contain `3` or more drawing blocks (`M-501` with `3` blocks; `S-502` with `4` blocks). Applying **Overflow Option `2`** set-wide costs `2 × $880 = $1,760.00` (placing Mark `3` at Row `9` on the `6` full sheets), whereas **Option `1`** set-wide would cost `6 × $520 = $3,120.00`. Option `1` is rejected because it costs **$1,360.00** more.

---

### 2. Comment Dispositions, Transitive Sweeps, Added Sheets, & Cost Optimization

- **Void Markups (`10` of `34` comments — `5` per package; closed as `VOID` / `NOT_APPLICABLE`):**
  - *Out-of-discipline PE registration (`FAR 52.236-25`, `FC 1-300-09N` Section `2-5`):* `EOR-2-015` (M. Delacroix, Electrical PE on `M-301`), `EOR-3-016` (M. Delacroix, Electrical PE on `A-501`), `EOR-3-018` (P. Okonjo, Civil PE on `A-502`).
  - *Unregistered / unrostered authors (`FAR 52.236-25`):* `EOR-2-027` (K. Aoyama, Construction Representative, no PE), `EOR-2-017` (G. Halvorsen, unrostered), `EOR-3-022` (C. Ballantyne, unrostered).
  - *Superseded submittal files (`ERDC/ITL SR-21-6` Section `2`):* `EOR-2-021` (`74213_BP-2_S-102_90pct_SUPERSEDED.pdf`) and `EOR-3-012` (`74213_BP-3_T-501_60pct_SUPERSEDED.pdf`).
  - *Missing PDF annotation timestamps (`ERDC/ITL SR-21-6` Section `2`):* `EOR-2-019` (`S-501`) and `EOR-3-020` (`S-501`).
- **Previously Closed Elevated Comments (`2` comments; `ER 1165-2-217` para `5.9.1.2`):** `EOR-2-033` (`S-002`) and `EOR-3-036` (`A-301`) were closed at the `60%` review on `2026-03-27` with disagreement elevated and remain `VALID / NOT_APPLICABLE / CLOSED_ELEVATED` with no drawing edits.
- **Directive Red/Green Comments & Added Sheets (`14` comments):** All valid Red (Deletion) and Green (Addition) markups (`6` BP-2, `8` BP-3) are incorporated with full cross-discipline view-callout transitive sweeps (`EOR-2-004` on `S-502` view `3` transitively sweeps `S-301`, `S-102`, `M-101`, `M-401`, `M-501`, `M-502`, `E-101`, `E-501`; `EOR-3-004` on `S-501` view `4` sweeps `S-101`; `EOR-3-006` on `E-501` view `2` sweeps `E-102`). Four added sheets are numbered per `A/E/C CAD Standard Release 6.2` Sections `2.4.4`/`2.4.4.1` and `A/E/C Graphics Standard Release 2.2` Section `4.2.4`:
  - **BP-2:** `S-202` (`BRACED BAY FRAMING ELEVATIONS`, `EOR-2-025`) and `M-503` (`CHILLER PAD ANCHORAGE DETAILS`, `EOR-2-023`).
  - **BP-3:** `A-402` (`TELECOM ENTRANCE ROOM ENLARGED PLAN`, `EOR-3-024`) and `M-502` (`CONTAINMENT DUCT PENETRATION DETAILS`, `EOR-3-026`).
- **Optional Blue Comments (`8` comments; `ER 1165-2-217` para `5.8.5` & `ERDC/ITL SR-21-6` Section `2`):** Exact enumeration over all `2^4` subsets per package selects:
  - **BP-2:** Incorporate `EOR-2-013`, `EOR-2-029`, `EOR-2-031`; **NON-CONCUR** on **`EOR-2-011`** (`C-501` view `A` sweeps `C-301` and `C-101`; saves `$556.80`).
  - **BP-3:** Incorporate `EOR-3-028`, `EOR-3-032`, `EOR-3-034`; **NON-CONCUR** on **`EOR-3-030`** (`S-301` view `1` sweeps `S-102` and triggers a 3rd PDF bundle; saves `$4,924.64`).

---

### 3. Cost Ledgers, Delivery Bundling, Sheet Index Ordering, & Title-Block Defects

- **Exact Cost Ledgers (Verified to `$0.00` discrepancy):**
  - **BP-2:** Bundles (`3 × $4,800`) = `$14,400.00`; Existing sheets (`14 × $1,150` + markup area @ `$26/in²`) = `$19,678.64`; Added sheets (`2 × $6,400`) = `$12,800.00`; Revision marks (`14 × $240`) = `$3,360.00`; Overflow Option 2 (`2 × $880`) = `$1,760.00`; Non-concurrence (`1 × $2,400`) = `$2,400.00`; Solicitation extension (`D = 1`: `2,600(1) + 140(1)²`) = `$2,740.00`; **Total = `$57,138.64`**.
  - **BP-3:** Bundles (`2 × $4,800`) = `$9,600.00`; Existing sheets (`15 × $1,150` + markup area @ `$26/in²`) = `$21,203.04`; Added sheets (`2 × $6,400`) = `$12,800.00`; Revision marks = `$0.00`; Overflow = `$0.00`; Non-concurrence (`1 × $2,400`) = `$2,400.00`; Solicitation extension (`D = 0`) = `$0.00`; **Total = `$46,003.04`**.
- **PDF Bundling (`FC 1-300-09N` Sections `12-3.5.1`, `12-3.5.2.1`, `12-3.5.5`, `12-3.5.6`; `<= 50` MB, `<= 50` sheets, unbroken disciplines):**
  - **BP-2:** `74213Amend0003dwg1of3.pdf` (`GI, C-, E-`: `5` sheets, `35.2` MB), `74213Amend0003dwg2of3.pdf` (`S-`: `5` sheets, `38.3` MB), `74213Amend0003dwg3of3.pdf` (`M-`: `6` sheets, `46.0` MB).
  - **BP-3:** `74213dwg1of2.pdf` (`GI, A-`: `9` sheets, `45.5` MB), `74213dwg2of2.pdf` (`S-, M-, E-, T-`: `8` sheets, `45.7` MB).
- **Sheet Index Reordering (`A/E/C CAD Standard Release 6.2` Sections `2.4.2`, `2.4.4.2`):** Discipline sequences strictly follow Table `2-1` / `2-3`, and general notes/legends sheets precede other discipline sheets (`BP-2`: `M-003` before `M-001`/`M-002`, `E-004` before `E-001`/`E-002`; `BP-3`: `A-002` before `A-001`).
- **Title-Block Compliance Defects Requiring Correction Prior to Signing/Sealing (`FC 1-300-09N` Sections `3-1.5` & `12-4.1`):**
  - **BP-2:** `E-501` (`SEAL_DISCIPLINE_MISMATCH`: Electrical sheet sealed as Mechanical) and `S-301` (`CHK_EQUALS_DRW`: same initials in Checked By and Drawn By).
  - **BP-3:** `A-501` (`CHK_EQUALS_DES`: same initials in Checked By and Designed By) and `M-101` (`SEAL_DISCIPLINE_MISMATCH`: Mechanical sheet sealed as Structural).

---

### 4. Deliverable Files Verified on Disk

- **Final Archive:** `/filesystem/dc_structural__eor_revision__blind/output/submission.zip` (`25,229` bytes compressed, `53,617` bytes uncompressed, `7` top-level members; `check_deliverables.py` exited `0` with `0` failures, `0` verbatim overlaps at a strict 12-word window against all shipped standards/regulations, and 100% verified active-document clause citations):
  1. `disposition_register.csv` (`34` comment rows covering BP-2 and BP-3)
  2. `sheet_index.csv` (`56` total sheets: `31` BP-2, `25` BP-3)
  3. `revision_log.csv` (`33` issued sheet rows: `16` BP-2 Amendment `0003` with Overflow Option `2`, `17` BP-3 Pre-Advertisement Re-Issue with explicit no-revision-entry statement)
  4. `issue_plan.csv` (`33` bundled sheet rows across `3` BP-2 bundles and `2` BP-3 bundles)
  5. `continuation_sheet.md` (BP-2 Amendment `0003` Continuation Sheet formatted per `FC 1-300-09N` Figure `18-1` including Document `00 01 15` List of Drawings + BP-3 Pre-Advertisement Re-Issue statement)
  6. `constraint_register.xlsx` (`52` active-only atomic rows with explicit units and exact verified document/clause citations)
  7. `design_basis.md` (required fenced `json` block + evidence-backed narratives resolving the layer conflict, BP-3 issue state/backcheck window, BP-2 overflow option, void markups, cost optimization, and title-block audit)