### Senior PE Peer-Review Verification

- **`wire_schedule.csv` (`B-01..B-06, B-10, B-18` voltage):** **Not a gap** — `P-4210_connected_load_schedule.xlsx` explicitly specifies `system voltage (V) = 208` and `phases = 1` for all eight circuits (`B-01..B-06, B-10, B-18`), and `NSA-WR EDS-26 Rev 4 §5.2` confirms verbatim that *"there are no [120 V line-to-neutral] circuits in this scope, all single-phase branch circuits being 208 V line-to-line, two-wire."* Accordingly, `system_voltage_v = 208`, `phases = 1`, `ccc = 2`, and single-phase factor `k = 2` are exact.

---

### Final Verified Submission Summary

- **Deliverable Archive:** `/filesystem/electrical__lv_cable_sizing__blind/output/submission.zip` (`34,149 bytes`, 5 top-level files — `wire_schedule.csv`, `E-621_wire_schedule.dxf`, `calc_book.xlsx`, `design_basis.md`, `constraint_register.xlsx`).
- **Global Optimum Installed Cost:** **`$150,510.40`** (`$96,833.30` material + `$53,677.10` labour; independent recomputation = `$150,510.40`; `40,888 ft` total conductor length with `6%` campus quantity break `-$5,956.05`; `$52,505.84` savings vs equivalent all-copper design).
- **Key Hard Gates Verified (`check_deliverables.py` exit `0`):**
  - **Codes of Record:** NFPA 70-2023 & IBC-2024 (adopted by `UFC 1-200-01 Ch. 2` & `G-001`; most stringent active criterion governs per `EDS-26 Rev 4 §1.1`; `EDS-26 Rev 2`, `E-601 Rev A`, `Meridian Cable MC-BW-2025`, and power-limited fire-alarm sheet `E-401` excluded).
  - **Standardisation (`> #1 AWG`):** Exactly **5 sizes** (`4/0, 300 kcmil, 400 kcmil, 500 kcmil, 600 kcmil`).
  - **Voltage Drop (from `T-1` secondary lugs, fixed nominal taps, no transformer reset):** All feeder chains `<= 3.0%` (max `LP-1` = `2.770%`, `ATS-1` = `2.777%`), all branch/equipment circuits `<= 3.0%` own and `<= 5.0%` cumulative (max `B-17` = `4.928%`), and fire pump `F-03` = `1.339% <= 5.0%` at `96 A` FLA and `3.20% <= 15.0%` at `543 A` LRA.
  - **Duct Banks (`E-619`, Neher-McGrath, `27.45 °C` earth, `0.60 K·m/W` thermal backfill, `0.55 K·m/W` encasement, `100%` LF):** `DB-1` assigns `SE-1` (`6 × 500 kcmil CU`, `2000 A` bus ampacity) to `D1, D2, D3, D5, D9, D10` and `F-10` (`2 × 500 kcmil AL`) to `D4, D8` (`D11, D12` reserved, worst-case mutual-heating rise = `27.588 K`); `DB-2` assigns `F-05` (`3 × 600 kcmil AL`) to `E1, E2, E3` (`E4` reserved).
  - **Roof Cable Tray `CT-R1` (`46 °C`, `1030 W/m²` solar, `18` CCC):** Total cable OD sum = `12.206 in <= 16.20 in` (`90%` of `18 in` usable width).
  - **EGC & Raceways:** All 32 circuits satisfy `NFPA 70 Table 250.122`, `250.122(A)` (`B-08` capped at `#8 CU`), `250.122(B)` proportional upsizing, `<= 40%` fill, Cascadia reference trade sizes, and jam ratio outside `[2.8, 3.2]`.
  - **Constraint Register (`constraint_register.xlsx`):** 69 atomic, single-document, single-clause requirement rows traced to active project authorities.