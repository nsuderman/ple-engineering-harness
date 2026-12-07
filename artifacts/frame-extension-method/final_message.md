### Executive Determination

The complete 4D constructability and temporary-works method package for the three-lift reinforced concrete frame extension (`L2`, `L3`, `L4` across 14 zones = **42 zone-lifts**, **294 activities**) over the occupied ground floor has been engineered, optimized, verified against every governing technical and regulatory constraint, and packaged into **`/filesystem/field_eng__constructability_4d__blind/output/submission.zip`**.

All 42 zone-lifts satisfy every hard engineering, regulatory, workspace, resource, crane-clearance, and register requirement with **zero failures** (`check_deliverables.py` exit code 0):
- **Programme Completion:** Day **195** from day 0 (contract deadline **250 days**, TWP-09 cl. 3.3 — **55 days** of schedule float).
- **Final Reshore Removal (Full 28-Day Strength):** Day **214** (`<= 250 days`).
- **Average Zone-Lift Finish Day:** **93.55 days** (sum of finish days = **3,929 days**).
- **Combined Package Cost (TWP-09 cl. 10.1–10.2):** **41,140 units** (**25,424** temporary-works units + **15,716** programme-duration units at 4 units/day).
- **Lateral Stability:** **32 / 42** zone-lifts utilize completed same-level `adjacent_diaphragm` slabs (past early-strike age and completed strike before adjacent shoring begins) and **10 / 42** utilize `XB-1` `temporary_bracing`; all 42 pass (`verdict = pass`).

---

### 1. Governing Document Precedence & Conflict Resolution

Where the issued corpus disagrees with itself, authority is resolved strictly as follows:
1. **Governing Procedure:** **`TWP-09` Revision C** (`rules/TWP-09_temporary_works_procedure.md` and `rules/TWP-09_parameters.csv`) governs over **`TWP-09` Revision B** (`rules/TWP-09_rev_B_SUPERSEDED.md`), which is superseded and excluded from all design calculations and citations.
2. **Governing Programme Inputs:** **`programme/activity_list.csv`**, **`programme/precedence_index.csv`**, and **`programme/zone_work_schedule.csv`** govern over **`programme/SUPERSEDED_baseline_programme_revA.csv`**, which is superseded and excluded.
3. **Out-of-Scope Exclusion:** **`method_statements/MS-14_facade_replacement_OTHER_SCOPE.md`** pertains to an unrelated east-elevation facade replacement scope and is excluded from the package and register.
4. **Adopted Statutory Criteria (TWP-09 Rev C):**
   - `29 CFR 1926.451` — *Scaffolds, general requirements* (with definitions per `29 CFR 1926.450`)
   - `29 CFR 1926.703` — *Requirements for cast-in-place concrete*
   - `29 CFR 1926.250` — *General requirements for storage*
   - `29 CFR 1926.34` — *Means of egress*
   - `29 CFR 1926.1408` — *Power line safety (up to 350 kV) — equipment operations*

---

### 2. Striking and Reshoring Strategy

An early-strike-with-concurrent-reshoring strategy (TWP-09 cl. 6.3–6.4; `29 CFR 1926.703(b)(10)`, `(e)(1)(i)`, `(e)(2)`) is adopted across all 42 zone-lifts:
- **Why Unreshored 28-Day Striking Is Infeasible:** Holding primary shoring and perimeter scaffolding for full 28-day strength across all 42 zone-lifts exceeds the site yard shoring limit (`3,600 sf` -> minimum theoretical duration ~353 days), scaffold face limit (`120 ft` -> ~280 days), and stair-core egress serialization (`<= 1` core shored -> ~300 days), making the 250-day contract completion date (TWP-09 cl. 3.3) physically unattainable.
- **Adopted Method:**
  - **Pumped Zones (`M40-PUMP`, bands A–D, 24 zone-lifts):** Primary forms and shores are struck at **7 days** after `POUR` finish (`STRK`), with concurrent installation of `RS-16` reshores at **8.0 ft × 8.0 ft** centres (`25%` of soffit area charged to yard stock, TWP-09 cl. 8.3).
  - **Crane-and-Bucket Zones (`M50-HE`, bands E–G, 18 zone-lifts):** Primary forms and shores are struck at **4 days** after `POUR` finish (`STRK`), with concurrent `RS-16` reshoring at **8.0 ft × 8.0 ft** centres.
  - **Reshore Removal:** All reshores remain in place until full 28-day concrete strength (`POUR finish + 28 days`, `29 CFR 1926.703(e)(2)`). Even conservatively charging `125%` soffit area (`100%` primary + `25%` reshoring) on every `STRK` transition day, peak shoring stock stays at **3,595.1 sf <= 3,600.0 sf**.

---

### 3. Temporary-Works Design Summary & Governing Zone Constraints

#### A. Shoring & Reshoring (TWP-09 cl. 6.1, 6.4; `29 CFR 1926.703`)
- **Required Extension:** `clear_height_ft - 0.75 ft` = **13.826 ft** (`L2`, `L4`) and **13.836 ft** (`L3`). This eliminates `SP-09` (9 ft) and `SP-13` (13 ft), governing selection of **`SP-16`** (`max_extension = 16.0 ft`, `rated_capacity = 6,000 lb`, `cost = 5 units/post`).
- **Design Load Cases & Optimal Grids (`posts = ceil(Lx/s) × ceil(Ly/s)`):**
  - **Occupied Ground Floor (`L2`, bands A–C, 6 zone-lifts):** `self_weight + 10 psf form + 50 psf pump live + 15 psf protective deck = 387.6 psf` -> `SP-16` at **3.5 ft** spacing -> **4,748.1 lb/post** (`<= 6,000 lb`, **20.9%** capacity margin).
  - **Unoccupied Pumped Zones (`L2` band D; `L3–L4` bands A–D, 18 zone-lifts):** `self_weight + 10 psf + 50 psf = 372.6 psf` -> `SP-16` at **4.0 ft** spacing -> **5,961.6 lb/post** (`<= 6,000 lb`, **0.64%** capacity margin).
  - **Crane-and-Bucket Zones (`L2–L4`, bands E–G, 18 zone-lifts):** `self_weight + 10 psf + 75 psf bucket live = 397.6 psf` -> `SP-16` at **3.5 ft** spacing -> **4,870.6 lb/post** (`<= 6,000 lb`, **18.8%** capacity margin).
- **Reshoring:** `RS-16` (`16.0 ft`, `6,000 lb`, `4 units/post`) at **8.0 ft × 8.0 ft** centres (`ceil(Lx/8) × ceil(Ly/8)` posts per zone-lift).

#### B. Access Scaffolds (TWP-09 cl. 4–5; `29 CFR 1926.451`)
- **Duty Classes & Systems:**
  - **Light Duty (`750 lb/bay`, 18 zone-lifts — unoccupied bands A–D):** `SF-3` (`3.0 ft` wide, `7.0 ft` bay, `6.5 ft` frame lift), **3** `PL-95` planks/bay (`28.5 in` wide `>= 18 in`, remaining upright gap `7.5 in <= 9.5 in` per `1926.451(b)(1)(ii)`, `platform_capacity = 4,500 lb >= 4 × 750 = 3,000 lb`).
  - **Medium Duty (`1,000 lb/bay`, 6 zone-lifts — occupied `L2` bands A–C):** `SF-3`, **3** `PL-95` planks/bay (`28.5 in` wide, `4,500 lb >= 4 × 1,000 = 4,000 lb`).
  - **Heavy Duty (`1,750 lb/bay`, 18 zone-lifts — bucket bands E–G):** `SF-5` (`5.0 ft` wide, `7.0 ft` bay, `6.5 ft` frame lift), **6** `PL-95` planks/bay (`57.0 in` wide, remaining upright gap `3.0 in <= 9.5 in` per `1926.451(b)(1)(ii)`, `platform_capacity = 9,000 lb >= 4 × 1,750 = 7,000 lb`).
- **Heights, Rest Platforms & Guardrails:**
  - `L2` (`18.75 ft <= 35 ft`): `3` frame lifts, `1` platform level.
  - `L3` (`35.42 ft > 35 ft`): `6` frame lifts, `2` platform levels (working + rest platform per TWP-09 cl. 4.6 / `1926.451(e)(2)(iii)`).
  - `L4` (`52.08 ft > 35 ft`): `9` frame lifts, `2` platform levels.
  - **Fall Protection & Access:** `guardrail` at **42 in** (`38–45 in`, TWP-09 cl. 4.7 / `1926.451(g)(4)(ii)`), `front_edge_gap_in = 12 in <= 14 in` (`front_edge_guardrail = no`), `guardrails = (bays + 2) × platform_levels`, `access_means = hook_on_ladder`.
- **Wall Ties (TWP-09 cl. 4.4 / `1926.451(c)(1)(ii)`):**
  - `SF-3` (`4:1 = 12.0 ft`, `20 ft` vertical repeat, `<= 30 ft` horizontal): `L2` `[13.0]`, `L3` `[13.0, 32.5]`, `L4` `[13.0, 32.5, 52.0]` ft.
  - `SF-5` (`4:1 = 20.0 ft`, `26 ft` vertical repeat, `<= 30 ft` horizontal): `L2` `[]` (`H/B = 3.75 <= 4.0`), `L3` `[19.5]`, `L4` `[19.5, 45.5]` ft.
- **Bearing Pressure (TWP-09 cl. 4.5 / `1926.451(c)(2)`):** Mudsills (`mudsill = yes`) on all 42 zone-lifts; maximum bearing pressure **1,541.0 psf <= 2,000.0 psf** (23.0% margin).

#### C. Lateral Stability (TWP-09 cl. 6.2)
- Demand equals `max(12 psf × wind_exposed_sf, 0.02 × w_shor × area_sf)` (ranging from **6,025.63 lb** to **11,012.70 lb**).
- **32 zone-lifts** transfer lateral load to an adjacent same-level completed slab diaphragm (`adjacent_diaphragm`, `braced_bays = 0`, `capacity_lb = 100,000.0 lb`) whose early-strike age and strike activity both complete strictly before the subject zone's `SHOR` starts.
- **10 zone-lifts** use `XB-1` cross-bracing (`4,000 lb/bay`, 2 to 3 braced bays, capacity `8,000–12,000 lb >= demand_lb`).

#### D. Tower Crane & 34.5 kV Power Line Safety (TWP-09 cl. 8.1, 9.1–9.2; `29 CFR 1926.1408`)
- **Single Standing Position:** **`CP-C`** (`x = 98.0 ft`, `y = 118.0 ft`, `max_radius = 140.0 ft`, `distance_to_power_line = 155.0 ft`) is the unique standing position capable of reaching all 14 zones within working radius and rated capacity.
- **Governing Pick Margins:**
  - Farthest zone `Z-A-N`: radius **105.14 ft**, rated capacity **9,403.2 lb** vs. heaviest pick **8,752 lb** (+7.4% margin).
  - Heaviest pick `Z-D-N`: radius **78.55 ft**, rated capacity **16,114.4 lb** vs. heaviest pick **13,674 lb** (+17.8% margin).
- **Overhead 34.5 kV Line Clearance:** Option 3 (`encroachment_option = option3`) per TWP-09 cl. 9.2 and `29 CFR 1926.1408(a)(2)(iii)` / Table A (`up to 50 kV` -> **`min_approach_ft = 10.0 ft`**). Demarcated work-zone radius is set to **`demarcated_radius_ft = 135.0 ft`** (`105.14 <= 135.0 <= 140.0 <= 145.0`), maintaining **20.0 ft** actual clearance from the 34.5 kV line (double the Table A minimum).

---

### 4. Re-Simulated Site-Wide 4D Resource & Constraint Peaks

| Site-Wide Constraint | Governing Clause | Peak Utilized | Hard Limit | Margin / Status |
|---|---|---|---|---|
| Programme completion | TWP-09 cl. 3.3 | Day **195** | Day **250** | **55 days** float — PASS |
| Last reshore removal (28d) | TWP-09 cl. 6.4 / `1926.703(e)(2)` | Day **214** | Day **250** | **36 days** float — PASS |
| Daily tower crane hours | TWP-09 cl. 8.1 | **9.73 hr/day** | **10.0 hr/day** | 0.27 hr/day — PASS |
| Concurrent gangs | TWP-09 cl. 8.2 | **7 gangs** | **8 gangs** | 1 gang — PASS |
| Yard shoring + reshoring stock | TWP-09 cl. 8.3 | **3,595.1 sf** (incl. 125% STRK day) | **3,600.0 sf** | 4.9 sf — PASS |
| Yard scaffold face stock | TWP-09 cl. 8.3 | **106.8 ft** | **120.0 ft** | 13.2 ft — PASS |
| Site laydown staging | TWP-09 cl. 8.4 | **15 units** | **16 units** | 1 unit — PASS |
| Stair cores shored concurrently | TWP-09 cl. 7.3 / `1926.34(a),(c)` | **1 core** | **1 core** | Exact cap — PASS |
| Vertical zone non-overlap | TWP-09 cl. 7.2 | **0 overlaps** | **0 overlaps** | Strict — PASS |
| Precedence edges (308 links) | TWP-09 cl. 3.1 | **308 / 308** satisfied | **308 / 308** | Exact — PASS |

---

### 5. Deliverable Files & Verification

All six deliverables were generated deterministically by `/filesystem/field_eng__constructability_4d__blind/build_submission.py`, verified with zero failures by `/filesystem/field_eng__constructability_4d__blind/check_deliverables.py`, and packaged into the final graded archive:

- **Final Submission Archive:** `/filesystem/field_eng__constructability_4d__blind/output/submission.zip` (16,506 bytes, 6 members)
  1. `/filesystem/field_eng__constructability_4d__blind/output/construction_sequence.csv` — 294 activity rows (all issued activities, exact durations, workspace volumes, 0–195 day span)
  2. `/filesystem/field_eng__constructability_4d__blind/output/stability_check.csv` — 42 zone-lift rows (32 `adjacent_diaphragm`, 10 `temporary_bracing`, 100% `pass`)
  3. `/filesystem/field_eng__constructability_4d__blind/output/occupancy_report.csv` — 42 zone-lift rows (exact day, crane-hour, and laydown agreement with `construction_sequence.csv`)
  4. `/filesystem/field_eng__constructability_4d__blind/output/temporary_works.json` — Complete design record naming qualified designer, drawing reference, and all 42 zone-lift `shoring`, `reshore`, `scaffold`, `bracing`, and `crane` specifications
  5. `/filesystem/field_eng__constructability_4d__blind/output/constraint_register.csv` — 95 atomic rows covering all 31 `TWP-09_parameters.csv` entries verbatim plus all binding `TWP-09` Rev C and `29 CFR 1926.34 / .250 / .451 / .703 / .1408` clauses, with explicit zone-lift bindings and zero superseded, out-of-scope, or non-existent citations
  6. `/filesystem/field_eng__constructability_4d__blind/output/method_note.md` — 1,385-word engineering method note addressing document precedence, striking/reshoring method, governing zone constraints, engineering margins, and the required LivingBIM CC BY 4.0 attribution (`DOI 10.5281/zenodo.17934615`).

*Attribution: Building geometry, storey elevations, column grid and sections, slab thickness, and stair cores are derived from the LivingBIM Dataset: As-designed and As-built Dataset for an Academic Building including BIM 3d models, Point Clouds, and Panoramic Images (DOI 10.5281/zenodo.17934615), licensed under CC BY 4.0.*