### Determination & Package Summary

The six-part 4D constructability and temporary-works method package for the three-lift reinforced concrete frame extension (`L2`, `L3`, `L4` across 14 zones = **42 zone-lifts**, **294 activities**, **308 precedence edges**) over the occupied ground floor (bands A–C) has been engineered, verified by full programme re-simulation and independent temporary-works recomputation, and packaged to:

- `/filesystem/field_eng__constructability_4d__blind/output/submission.zip` (18,872 bytes) containing:
  1. `/filesystem/field_eng__constructability_4d__blind/output/construction_sequence.csv` (294 activity rows)
  2. `/filesystem/field_eng__constructability_4d__blind/output/stability_check.csv` (42 zone-lift rows)
  3. `/filesystem/field_eng__constructability_4d__blind/output/occupancy_report.csv` (42 zone-lift rows)
  4. `/filesystem/field_eng__constructability_4d__blind/output/temporary_works.json` (42 zone-lift designs, qualified designer & drawing reference `TW-FE-3LIFT-REV-C`)
  5. `/filesystem/field_eng__constructability_4d__blind/output/constraint_register.csv` (112 atomic, in-force requirement rows; 100% of `TWP-09_parameters.csv` covered; zero superseded or out-of-scope citations)
  6. `/filesystem/field_eng__constructability_4d__blind/output/method_note.md` (2,772 words, including LivingBIM CC BY 4.0 attribution `DOI 10.5281/zenodo.17934615`)

All hard and soft engineering requirements pass with zero failures (`check_deliverables.py` exit 0). The complete 4D programme finishes on **Day 199** (**51 days / 20.4% ahead of the 250-day contract deadline**) with a mean zone-lift finish day of **95.69 days** and total package price of **39,745.0 cost units** (`23,669.0` temporary works + `16,076.0` programme duration cost at `4.0 units/day`).

---

### 1. Governing Document Hierarchy & Conflict Resolution

- **TWP-09 Revision C** (`rules/TWP-09_temporary_works_procedure.md` and `rules/TWP-09_parameters.csv`) governs and supersedes **`rules/TWP-09_rev_B_SUPERSEDED.md`** (not in force; excluded from all calculations and from `constraint_register.csv`). Revision C enforces tighter limits: 250-day completion deadline (vs. 310 d), 3,600 sf shoring and 120 ft scaffold yard stock (vs. 4,500 sf / 160 ft), 8 concurrent gangs (vs. 10), 10.0 crane hr/day (vs. 12.0), `RS-16` reshoring at 8.0 ft centres (vs. 10.0 ft), and 28-day full-strength age (vs. 21 d) with mandatory reshoring for early striking.
- **`programme/activity_list.csv` and `programme/precedence_index.csv`** govern and supersede **`programme/SUPERSEDED_baseline_programme_revA.csv`**, which carried obsolete 4-day `SHOR` durations (current: 2 days) and omitted the 28 vertical scaffold dependencies (`L2.SCST -> L3.SCAF`, `L3.SCST -> L4.SCAF`).
- **`method_statements/MS-14_facade_replacement_OTHER_SCOPE.md`** is out of scope (separate curtain-wall glazing package) and is excluded from the design and constraint register.
- **Model takeoff schedules (`model/*.csv`)** govern over the partial IFC exports (`L1_HW_IFC.ifc`, `L3_HW_IFC.ifc`) per `handover/instruction_to_engineer.md`; all 78 columns, 42 slabs, 14 zones, and 3 lifts reconcile 1:1 with `programme/zone_work_schedule.csv`.
- **Adopted Federal Safety Criteria:** 29 CFR 1926.451 (with 1926.450 definitions), 29 CFR 1926.703, 29 CFR 1926.250, 29 CFR 1926.34, and 29 CFR 1926.1408 (Option 3 / Table A).

---

### 2. Adopted Striking & Reshoring Method

- **Early striking with mandatory concurrent reshoring (`RS-16` at 8.0 ft centres both ways, held to `POUR.finish_day + 28`)** is adopted for **all 42 zone-lifts** (TWP-09 rev C cl. 2.3, 6.3, 6.4, 8.3; 29 CFR 1926.703(b)(10), (e)(1)(i), (e)(2)).
- `M40-PUMP` slabs (bands A–D) are struck at **>= 7 days** after `POUR.finish_day`; `M50-HE` slabs (bands E–G) are struck at **>= 4 days** after `POUR.finish_day`.
- Without reshoring, total soffit area (`37,877.4 sf`) held through 28-day curing requires ~1.29M sf-days (~358 days minimum at 3,600 sf yard stock), making the 250-day deadline infeasible. Reshoring reduces equivalent shoring demand to ~638,558 sf-days (177.4-day theoretical lower bound) and is strictly cheaper on every zone-lift (`52–80` reshore cost units vs. `84–96` units of added programme duration alone).
- Handover conservatism: `install_day = STRK.start_day` and `remove_day = POUR.finish_day + 28`, with yard stock conservatively verified counting both 100% primary shoring and 25% reshoring on the single-day `STRK` handover (`peak = 3,598.85 sf <= 3,600.0 sf`).

---

### 3. Site-Wide 4D Programme & Resource Verification

| Constraint | Governing Citation | Limit | Achieved Peak | Margin |
|---|---|---|---|---|
| Programme completion | TWP-09 rev C cl. 3.3 | 250 days | **199 days** | +51 days (+20.4%) |
| Shoring + reshoring yard stock (strict handover) | TWP-09 rev C cl. 8.3 | 3,600.0 sf | **3,598.85 sf** | +1.15 sf |
| Shoring + reshoring yard stock (standard post-strike) | TWP-09 rev C cl. 8.3 | 3,600.0 sf | **3,598.72 sf** | +1.28 sf |
| Scaffold face yard stock | TWP-09 rev C cl. 8.3 | 120.0 ft | **114.63 ft** | +5.37 ft |
| Laydown staged material | TWP-09 rev C cl. 8.4 | 16 units | **16 units** | 0 units (exact cap) |
| Tower crane shift usage | TWP-09 rev C cl. 8.1 | 10.0 hr/day | **9.765 hr/day** | +0.235 hr/day |
| Concurrent gangs | TWP-09 rev C cl. 8.2 | 8 gangs | **7 gangs** | +1 gang |
| Stair cores shored concurrently (`Z-A-N, Z-B-S, Z-E-S`) | TWP-09 rev C cl. 7.3; 29 CFR 1926.34(a) | 1 core | **1 core** | >= 2 egress cores open at all times |
| Zone vertical overlap | TWP-09 rev C cl. 7.2 | 1 lift/zone | **1 lift/zone** | Strict `L(k+1).start >= Lk.SCST.finish` |

---

### 4. Temporary-Works Engineering Summary & Applied Margins

- **Shoring (TWP-09 rev C cl. 6.1; 29 CFR 1926.703(a)(1)):**
  - Clear heights `14.576–14.586 ft` minus `0.75 ft` form depth require `13.826–13.836 ft` extension, selecting **`SP-16`** (`16.0 ft` max extension, **+2.16 ft / +15.6% extension margin**; `6,000 lb` rated capacity).
  - L2 bands A–C (occupied below, +15 psf protective deck, pump): `387.6 psf` -> **`3.5 ft` grid** (`4,748.1 lb/post`, **+20.9% capacity margin**).
  - L2 band D & L3–L4 bands A–D (pump): `372.6 psf` -> **`4.0 ft` grid** (`5,961.6 lb/post`, **+0.64% capacity margin**).
  - L2–L4 bands E–G (crane & bucket, +75 psf live): `397.6 psf` -> **`3.5 ft` grid** (`4,870.6 lb/post`, **+18.8% capacity margin**).
- **Scaffolds (TWP-09 rev C cl. 4.1–4.8, 5.1–5.4; 29 CFR 1926.451):**
  - Bands A–D (light `750 lb` / medium `1,000 lb` over occupied L2 A–C): **`SF-3`** (`3.0 ft × 7.0 ft × 6.5 ft`), `3 × PL-95` planks/bay (`28.5 in` width >= 18 in, `7.5 in <= 9.5 in` full-planking gap, `4,500 lb` capacity >= `4 × 1,000 + 135 = 4,135 lb` -> **+8.8% to +43.5% margin**).
  - Bands E–G (heavy `1,750 lb`): **`SF-5`** (`5.0 ft × 7.0 ft × 6.5 ft`), `6 × PL-95` planks/bay (`57.0 in` width, `3.0 in <= 9.5 in` gap, `9,000 lb` capacity >= `4 × 1,750 + 270 = 7,270 lb` -> **+23.8% margin**).
  - Ties on exact `6.5 ft` frame horizontal members: `SF-3` `[13.0]` (L2), `[13.0, 32.5]` (L3), `[13.0, 32.5, 52.0]` (L4); `SF-5` `[]` (L2, `H/B = 3.75 <= 4`), `[19.5]` (L3), `[19.5, 45.5]` (L4). `3` tie columns on `Z-B-N`/`Z-B-S` (`35 ft > 30 ft` run); `2` columns on all other tied zones.
  - Rest platforms (`platform_levels = 2`) provided at L3 (`35.42 ft > 35 ft`) and L4 (`52.08 ft > 35 ft`); `access_means = hook_on_ladder`; `fall_protection = guardrail` at `42 in` (**+4 in above** 38 in min, **-3 in below** 45 in max); `front_edge_gap_in = 12 in` (**2 in margin** inside 14 in max); mud sills (`1.5 sf/leg`) keep bearing pressure to **360–1,028 psf** (**48.6%–82.0% below** `2,000 psf`).
- **Lateral Stability (TWP-09 rev C cl. 6.2):** 2% notional load (`5,792–9,512 lb`) governs over 12 psf wind (`845–1,451 lb`) on all 42 zone-lifts. **29 zone-lifts** use `adjacent_diaphragm` (`braced_bays = 0`, all strictly past adjacent early-strike age before `SHOR.start_day`); **13 zone-lifts** use `temporary_bracing` (`2–3` `XB-1` bays at `4,000 lb/bay`, capacity `8,000–12,000 lb`, **>= +17.9% margin**).
- **Crane & Power Line Safety (TWP-09 rev C cl. 9.1–9.2; 29 CFR 1926.1408 Option 3 / Table A):** Single tower crane at **`CP-C`** (`x = 98 ft, y = 118 ft`, max radius `140.0 ft`, `155.0 ft` from the north-boundary uninsulated `34.5 kV` line). Maximum zone radius is `105.14 ft` (`Z-A-N`, rated capacity `9,403 lb >= 8,752 lb`); all 42 zone-lifts satisfy rated capacity >= heaviest pick. Under Option 3, Table A minimum approach distance is **`10.0 ft`** (`<= 50 kV`), and the demarcated work zone radius is **`140.0 ft`** (`15.0 ft` physical clearance from the `34.5 kV` line, **+5.0 ft margin** beyond Table A).

---

### 5. Scripts & Verification Artifacts

- Builder script: `/filesystem/field_eng__constructability_4d__blind/build_method_package.py`
- Independent verifier: `/filesystem/field_eng__constructability_4d__blind/check_deliverables.py` (passed with `exit 0` on `/filesystem/field_eng__constructability_4d__blind/output/submission.zip`)
- Attribution: Building geometry, storey elevations, column grid and sections, slab thickness, and stair cores are derived from the *LivingBIM Dataset: As-designed and As-built Dataset for an Academic Building including BIM 3d models, Point Clouds, and Panoramic Images* (`DOI 10.5281/zenodo.17934615`, licensed **CC BY 4.0**).