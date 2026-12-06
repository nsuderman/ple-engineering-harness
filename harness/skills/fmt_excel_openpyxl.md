# Format Micro-Skill: Excel Workbooks (`openpyxl`)

Use this checklist whenever `/tmp/_ple_vault/CONTRACT.json` or `TASK_SPEC.md` requires `.xlsx` or `.xlsm` workbooks:

1. **Clean Workbook & Sheet Construction:**
   - Create workbook: `wb = openpyxl.Workbook()`, remove or rename default `"Sheet"` so NO blank stray `"Sheet"` remains unless explicitly requested.
   - Match required sheet names, key labels, and column headers **character-for-character** against `TASK_SPEC.md` / `CONTRACT.json`.
2. **Data Integrity & Real Engineering Numbers:**
   - Write real numeric Python values (`float`/`int`), not formatted strings where numeric cells are expected, and include Excel formulas where formulas are specified.
   - Ensure distinct subsystems, zones, or scenarios write their own computed results — NEVER duplicate identical workbooks across separate systems.
   - **Atomic register rows:** when a register table has separate `value` and `units` columns, record one requirement, one scalar value, and one unit per row — never pack multiple numbers or clauses with semicolons into one cell (`"310000; 2.85"`), or automated requirement matchers will mark those rows unregistered.
   - **Cross-deliverable consistency:** programmatically verify that reported quantities (forces, shears, reactions, capacities, dimensions, totals, limits) agree across all schedules, drawings, calculations, and reports within stated tolerances.
   - Check sums, operating points, totals, and units (`kW`, `BTU/h`, `GPM`, `USD`, `lbf`, etc.) programmatically right after building.
3. **Mandatory Round-Trip Verification:**
   ```python
   wb_chk = openpyxl.load_workbook(xlsx_path, data_only=False)
   assert set(required_sheets).issubset(wb_chk.sheetnames)
   for sname in wb_chk.sheetnames:
     ws = wb_chk[sname]
     assert ws.max_row >= min_expected_rows
   ```
   Confirm `max_row`, `max_column`, headers, totals, and zero `#REF!`/`#VALUE!`/`NaN` cells before returning.
