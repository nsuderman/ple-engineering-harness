# Format Micro-Skill: CSV Registers, Reports & ZIP Packaging

Use this checklist whenever `/tmp/_ple_vault/CONTRACT.json` or `TASK_SPEC.md` requires `.csv`, `.md`/`.pdf`/`.docx`, or `.zip` deliverables:

1. **CSV Registers & Tables (`csv`):**
   - Match column names verbatim from `TASK_SPEC.md` / `CONTRACT.json`.
   - Include EVERY required constraint, addendum rule, component, or clause row (never output a 1–2 row stub when dozens of governing items apply!).
   - **Atomic register rows:** when separate value and unit columns exist, split compound clauses into one requirement, one scalar value, and one unit per row — never semicolon-pack multiple numbers into one cell.
   - Verify with `csv.DictReader`: exact header match, expected minimum row count, zero empty required cells, and cross-deliverable numerical agreement across archive members (quantities, totals, limits, and governing citations match schedules, drawings, and reports within stated tolerances).
2. **Engineering Basis / Reports (`.md` / `.pdf` / `.docx`):**
   - Provide substantial quantitative engineering documentation sourced from `results.json` and `vault_truth.md`: methodology, ambient/design inputs with units, hard constraint compliance table, trade-off/optimization rationale (`O'`), and explicit list of superseded vs. governing `#status/active` authority documents (`CONFLICTS.md`).
   - Do NOT stop at a 300-byte outline; confirm actual word/section completeness.
3. **Archive Packaging (`zipfile`):**
   - Build atomically with `zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED)` including ONLY valid, non-empty required members at the exact internal archive paths specified in `TASK_SPEC.md`.
   - Exclude hidden/marker/junk files (never include `.keep`, `.DS_Store`, `__pycache__`, or 0-byte placeholders).
   - Re-open with `zipfile.ZipFile(zip_path, "r")`, print `[(i.filename, i.file_size) for i in zf.infolist()]`, and assert every required member is present with `file_size > 0` and distinct hashes for distinct subsystems.
4. **JSON Records (`.json`):**
   - Check exact key names, nesting depth, and value types (`isinstance(..., dict)` vs `list` vs scalar `int`/`float`/`str`/`bool`) against `CONTRACT.json` / `TASK_SPEC.md` so a scalar value never replaces a keyed per-item mapping (or vice versa).
