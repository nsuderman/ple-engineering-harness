### Determination & Executive Summary

The complete electrical device takeoff and priced bill of materials for **Meridian Data Center — Phase 1, Data Hall 1 (`ec_0205_d100`)** has been completed, verified against all project drawings, specifications, addenda, reference UFC standards (including direct verification of `UFC 3-520-01` §3-6.1 / §3-6.1.2a, `UFC 3-600-01`, and `UFC 3-501-01`), catalogue data, and the project price list, and packaged into **`/filesystem/final_batch4__electrical_task17_ec_0205_d100__blind/output/submission.zip`**.

- **Total Scheduled Devices:** **242** devices across **15 active type marks** (`R8 = 0`, `F6 = 0`; 2 non-legend symbols on `E-232` and `E-233` carry **0** quantity and are logged as unresolved).
- **Work-Required Basket Total (sum of attribution rows in `bom.csv`):** **$17,933.05** (USD, priced strictly at `product_data/price_list_2026Q2.md` rates for the band earned by each item's work-required quantity per Clause `E-20`).
- **Purchase Order Total (`(PURCHASE)`/`(STOCK)` rows — work-required quantity + 5% Owner spare stock rounded up to whole cartons per `OPR.md` §4 and Clauses `E-18`/`E-19`):** **$21,116.30** (USD).
- **Automated Verification:** `python3 check_deliverables.py` exits `0` (**PASS**) across archive structure, exact CSV headers, all 23 criteria manual clauses (`E-01`–`E-22`, including `E-04b`), cross-file totals (`takeoff.csv` = `locations.csv` = `bom.csv`), price-band selection, whole-carton rounding, and minimum 5% spare stock constraints.

---

### 1. Exact Device Takeoff Summary (`takeoff.csv` & `locations.csv`)

Every drawn device symbol was decoded strictly from `drawings/E-001_symbol_legend_and_general_notes.png` (Convention `C2`), visually verified 1:1 across all 8 electrical plans (`E-201`–`E-204`, `E-211`, `E-231`–`E-233`) with zero double-counting across match lines (`C1`, `E-05`) or enlarged plan boundaries (`C7`, `E-08`), adjusted for `ADD-02` (`C6`, `E-07`), and supplemented with all undrawn keyed-note devices (`C5`, `E-06`).

| Type Mark | Description (`E-002`) | Total Qty | Condition Split | Sheets Counted From |
|---|---|---:|---|---|
| `R1` | RECEPTACLE, DUPLEX, 20 A, 125 V, WALL-MOUNTED | **51** | DAMP: 3, DRY-MASONRY: 19, DRY-STUD: 19, RATED-2HR: 10 | E-201: 7 *(net of -4 ADD-02)*, E-202: 14, E-203: 4, E-204: 4, E-231: 9, E-232: 7, E-233: 6 |
| `R2` | RECEPTACLE, QUADRAPLEX, 20 A, 125 V, WALL-MOUNTED | **8** | DRY-MASONRY: 2, DRY-STUD: 6 | E-201: 2 *(+2 ADD-02)*, E-232: 3, E-233: 3 |
| `R3` | RECEPTACLE, DUPLEX, GROUND-FAULT CIRCUIT INTERRUPTER, 20 A | **8** | DAMP: 1, DRY-STUD: 7 | E-231: 3, E-232: 3, E-233: 2 |
| `R4` | RECEPTACLE, DUPLEX, ISOLATED GROUND, 20 A, 125 V | **6** | IG: 6 | E-202: 4, E-233: 2 |
| `R5` | RECEPTACLE, DUPLEX, WEATHER-RESISTANT, WITH EXTRA-DUTY WHILE-IN-USE COVER | **32** | DAMP: 4, DRY-STUD: 28 | E-201: 20 *(4 drawn + 16 KN `<2>`)*, E-202: 8 *(KN `<2>`)*, E-203: 2 *(KN `<2>`)*, E-204: 2 *(KN `<2>`)* |
| `R6` | RECEPTACLE, DUPLEX, EMERGENCY BRANCH, 20 A, 125 V | **4** | EMERGENCY: 4 | E-201: 1, E-203: 1, E-231: 1, E-233: 1 |
| `R7` | BOX, OUTLET, FLOOR, TWO-GANG, IN ACCESS FLOOR | **6** | ACCESS-FLOOR: 6 | E-202: 5 *(KN `<3>`: PDU-01–05)*, E-204: 1 *(KN `<3>`: PDU-06)* |
| `R8` | RECEPTACLE, SINGLE, 50 A, 250 V, WALL-MOUNTED | **0** | — | None (0 instances; `C4`, `E-03`) |
| `J1` | BOX, JUNCTION, 100 MM SQUARE, CONCEALED | **38** | DAMP: 2, DRY-MASONRY: 18, DRY-STUD: 5, RATED-2HR: 13 | E-201: 11, E-202: 7, E-203: 7, E-204: 8, E-231: 4, E-232: 1 |
| `P1` | BOX, PULL, 300 X 300 X 150 MM, SURFACE | **7** | DAMP: 3, DRY-STUD: 3, RATED-2HR: 1 | E-201: 1, E-202: 1, E-203: 1, E-231: 2, E-232: 1, E-233: 1 |
| `F1` | APPLIANCE, NOTIFICATION, VISIBLE, WALL-MOUNTED | **12** | DRY-MASONRY: 8, DRY-STUD: 2, RATED-2HR: 2 | E-211: 12 *(8 KN `<1>` N/S column bays + 4 KN `<4>` exit doors)* |
| `F2` | APPLIANCE, NOTIFICATION, AUDIBLE-VISIBLE, WALL-MOUNTED | **4** | DAMP: 1, DRY-STUD: 1, RATED-2HR: 2 | E-211: 1, E-231: 2, E-233: 1 |
| `F3` | STATION, MANUAL, FIRE ALARM, WALL-MOUNTED | **3** | DRY-MASONRY: 1, DRY-STUD: 1, RATED-2HR: 1 | E-211: 2, E-233: 1 |
| `F4` | DETECTOR, SMOKE, PHOTOELECTRIC, CEILING-MOUNTED | **6** | CEILING: 6 | E-211: 6 |
| `F5` | DETECTOR, SMOKE, PHOTOELECTRIC, IN ACCESS FLOOR | **30** | ACCESS-FLOOR: 30 | E-211: 25, E-232: 2, E-233: 3 |
| `F6` | DETECTOR, SMOKE, PROJECTED BEAM, WALL-MOUNTED | **0** | — | None (0 instances; `C4`, `E-03`) |
| `D1` | DETECTOR, SMOKE, DUCT, FURNISHED UNDER DIVISION 23 | **27** | CEILING: 27 | E-211: 25, E-231: 1, E-232: 1 |
| **TOTAL** | | **242** | | **140 aggregated rows in `locations.csv`** |

---

### 2. Governing Issues, Keynotes, Unresolved Symbols & Condition Precedence

1. **Governing Issue & Addendum No. 02 (`C6`, `E-07`):**
   - Base IFC sheets are `Rev 1` (`2026-07-24`); `A-101`, `A-102`, `E-201`, and `M-101` are `Rev 2` (`2026-07-27`). `M-101` Rev 2 clouds 12 added in-row CRAH units (`<2>`), establishing the governing CRAH census at **28 units** (4 perimeter `CRAH-01`–`04` + 24 in-row `CRAH-A01`–`F04`) over the Rev 1 schedule count of 16.
   - **`addenda/ADD-02_addendum_two.md` (`2026-08-07`)** postdates all sheets and governs Item 02-1 in `E-201` grid bay `A1`: deletes the **4 clouded `R1` duplex receptacles** at `(3.36 m, 0.39 m)` [`DRY-MASONRY`], `(4.33 m, 1.78 m)` [`DRY-MASONRY`], `(4.33 m, 4.79 m)` [`RATED-2HR`], and `(4.33 m, 7.19 m)` [`RATED-2HR`], and adds **2 `R2` quadraplex receptacles** at the 1st and 2nd deleted positions from the south — `(3.36 m, 0.39 m)` and `(4.33 m, 1.78 m)`, both `DRY-MASONRY`.
2. **Sheet Keynotes (`C5`, `E-06`):**
   - **Keynote `<1>` (`E-201`–`E-204`, `E-211`):** 1 visible notification appliance (`F1`) per structural column bay on North and South walls = **8 × `F1`** on `E-211` (`A1`–`A4`, `D1`–`D4`, `DRY-MASONRY`).
   - **Keynote `<2>` (`E-201`–`E-204`; `UFC 3-520-01` §3-6.1.2a):** 1 weather-resistant receptacle (`R5`) within 7.6 m (25 ft) of each CRAH unit = **28 × `R5`** from `M-101` Rev 2 (`E-201`: 16, `E-202`: 8, `E-203`: 2, `E-204`: 2 per Match Line A `x = 14.4 m` and Match Line B `y = 14.4 m`), all `DRY-STUD` (keynote names no wall).
   - **Keynote `<3>` (`E-201`–`E-204`):** 1 access-floor box (`R7`) at each PDU = **6 × `R7`** from `E-101`/`A-601` (`E-202`: 5 for `PDU-01`–`05` below `y = 14.4 m`; `E-204`: 1 for `PDU-06` at `y = 16.99 m`), all `ACCESS-FLOOR`.
   - **Keynote `<4>` (`E-211`):** 1 visible notification appliance (`F1`) on the wall at each exit door = **4 × `F1`** on `E-211` for the 4 egress doors on `A-102` (`D-01` in `P3` bay `A1` → `RATED-2HR`; `D-02` in `P3` bay `D1` → `RATED-2HR`; `D-04` in `W-W` bay `A1` → `DRY-STUD`; `D-05` in `W-E` bay `B4` → `DRY-STUD`; `D-03` is non-egress).
3. **Unresolved Non-Legend Symbols (`C3`, `E-04`, `E-04b` — ZERO quantity carried):**
   - **Instance 1:** Sheet `E-232`, Enlarged View `PDU-2/7`, Grid Bay `A4`, approximate coordinates `(25.20 m, 5.28 m)` — square enclosing an inscribed diamond (absent from `E-001` legend).
   - **Instance 2:** Sheet `E-233`, Enlarged View `PDU-6/7`, Grid Bay `C4`, approximate coordinates `(25.20 m, 18.72 m)` — square enclosing an inscribed diamond (absent from `E-001` legend).
4. **Condition Precedence (`C8`, `E-11`):**
   - `E-002` branch/mounting takes first precedence (`R6` → `EMERGENCY`, `R4` → `IG`, `F4`/`D1` → `CEILING`, `R7`/`F5` → `ACCESS-FLOOR`), then `A-102` `DAMP` hatched zones (Entry Vestibule `x ∈ [0.00, 1.65] m, y ∈ [0.00, 8.00] m` and `CRAH-01`–`04` condensate aprons `[0.00, 2.40]`, `[8.40, 10.80]`, `[16.20, 18.60]`, `[24.60, 27.00] × [0.00, 1.50] m`), then nearest wall centreline among the 5 walls on `A-102` (`W-W`/`W-E` `P1` → `DRY-STUD`, `W-S`/`W-N` `P2` → `DRY-MASONRY`, `P3`/`P-R1` at `x = 1.65 m` → `RATED-2HR`).
5. **Specification, Catalogue & Reference Standard Compliance (`E-12`–`E-17`):**
   - **While-in-use extra-duty hood (`E-13`, `UFGS 26 20 00` §2.12.2 & §2.9 h):** `product_data/device_catalogue_2026.md` carries no while-in-use hood or gasketed wet-location plate; per brief convention, this omission is documented in `basis.md` and `register.csv` with no BOM line carried. Every `DAMP` receptacle and `R5` carries `DEV-GFCI-20` (UL listed `DAMP, WET, GFCI, WEATHER-RESISTANT`).
   - **Firestop & opposite-face separation (`E-14`, `07 84 00` §2.1, `UFC 3-520-01` §3-6.1 p. 30):** Every `RATED-2HR` box carries 1 × `ACC-FIRESTOP-PAD` (29 total); opposite-face outlet boxes must maintain 300 mm (12 in) minimum horizontal separation (no back-to-back installation).
   - **Mounting heights (`E-15`, `UFGS 26 20 00` §3.1.10, `E-002`):** 460 mm (18 in) AFF to device centre for `R1`–`R6`; all remaining `E-002` heights documented in `basis.md`.
   - **Division 23/26 interface (`D1`, `28 31 76` §1.3):** Furnished under Div 23; installed, wired, and interlocked under Div 26 via `INS-DUCT-DET` (27 EA).

---

### 3. Priced Bill of Materials Summary (`bom.csv`)

All 17 catalogue items fall within **Band 2** of `product_data/price_list_2026Q2.md` based on work-required quantities (`E-20`). Purchase quantities satisfy `ceil((req_qty * 1.05) / carton) * carton` (`E-18`, `E-19`).

| Line Item | Description | Req Qty | Unit Price ($) | Work Extended ($) | Carton | Purchased Qty | Purchase Extended ($) |
|---|---|---:|---:|---:|---:|---:|---:|
| `ACC-FIRESTOP-PAD` | PAD, FIRESTOP, INTUMESCENT, OUTLET BOX | 29 | 94.06 | 2,727.74 | 10 | 40 | 3,762.40 |
| `ACC-IG-CONDUCTOR` | CONDUCTOR, INSULATED EQUIPMENT GROUNDING, PER DEVICE | 6 | 3.36 | 20.16 | 10 | 10 | 33.60 |
| `APP-BS-120` | APPLIANCE, NOTIFICATION, BUZZER-STROBE, 120 V AC | 4 | 70.06 | 280.24 | 1 | 5 | 350.30 |
| `APP-PULL` | STATION, MANUAL, FIRE ALARM, DOUBLE ACTION | 3 | 81.06 | 243.18 | 1 | 4 | 324.24 |
| `APP-STROBE-120` | APPLIANCE, NOTIFICATION, STROBE, RED, 120 V AC | 12 | 299.44 | 3,593.28 | 1 | 13 | 3,892.72 |
| `BOX-4SQ-15` | BOX, OUTLET, 4 IN SQUARE, 1-1/2 IN DEEP, 1/2 IN KO | 154 | 1.99 | 306.46 | 25 | 175 | 348.25 |
| `BOX-FLOOR-2G` | BOX, FLOOR, RECESSED, STEEL, TWO-GANG | 6 | 104.36 | 626.16 | 1 | 7 | 730.52 |
| `BOX-MAS-4KO` | BOX, MASONRY, 3-1/2 IN DEEP, 4 KO | 48 | 22.02 | 1,056.96 | 25 | 75 | 1,651.50 |
| `BOX-PULL-12` | BOX, PULL, 12 X 12 X 6 IN, SCREW COVER | 7 | 34.75 | 243.25 | 1 | 8 | 278.00 |
| `CVR-4SQ-BLANK` | COVER, 4 IN SQUARE, FLAT BLANK | 38 | 0.81 | 30.78 | 10 | 40 | 32.40 |
| `DET-PHOTO` | DETECTOR, SMOKE, PHOTOELECTRIC, CEILING, WITH BASE | 6 | 116.39 | 698.34 | 1 | 7 | 814.73 |
| `DET-PHOTO-UF` | DETECTOR, SMOKE, PHOTOELECTRIC, ACCESS FLOOR, WITH BASE | 30 | 133.02 | 3,990.60 | 1 | 32 | 4,256.64 |
| `DEV-DUP-20` | RECEPTACLE, DUPLEX, 20 A 125 V, 5-20R, SPEC GRADE | 68 | 5.18 | 352.24 | 10 | 80 | 414.40 |
| `DEV-GFCI-20` | RECEPTACLE, DUPLEX, GFCI, 20 A 125 V, WEATHER-RESISTANT | 43 | 20.03 | 861.29 | 10 | 50 | 1,001.50 |
| `DEV-IG-20` | RECEPTACLE, DUPLEX, ISOLATED GROUND, 20 A 125 V, 5-20R | 6 | 24.25 | 145.50 | 10 | 10 | 242.50 |
| `INS-DUCT-DET` | INSTALLATION OF DUCT SMOKE DETECTOR FURNISHED UNDER DIV 23 | 27 | 98.15 | 2,650.05 | 1 | 29 | 2,846.35 |
| `RING-1G-58` | RING, PLASTER, 4 IN SQUARE, 5/8 IN RAISED, ONE DEVICE | 98 | 1.09 | 106.82 | 25 | 125 | 136.25 |
| **TOTAL** | | | | **$17,933.05** | | | **$21,116.30** |

---

### 4. Output Deliverable Paths

- **Final Deliverable Archive:** `/filesystem/final_batch4__electrical_task17_ec_0205_d100__blind/output/submission.zip` (`13,007 bytes`), containing exactly:
  - `takeoff.csv` (17 device type rows, 992 bytes)
  - `locations.csv` (140 aggregated grid-bay rows across 8 electrical sheets, 3,359 bytes)
  - `bom.csv` (100 rows: 83 attribution rows + 17 `(PURCHASE)`/`(STOCK)` rows, 9,364 bytes)
  - `register.csv` (all 23 clauses `E-01`–`E-22` including `E-04b`, 7,598 bytes)
  - `basis.md` (complete engineering basis of estimate, 19,468 bytes)
- **Saved Production & Verification Scripts:** `core/map_all.py`, `build_submission.py`, and `check_deliverables.py` (all verified passing with exit code `0`).