# Step 5 Skill: Independent Audit, Remediation & Final Verification (`audit_fix`)

Goal: Catch every silent schema, physics, authority, or reproducibility flaw via independent tool-using auditors, fix them cleanly, rebuild deliverables, and verify `PASS` before finishing.

## Procedure
1. **Confirm deliverables are freshly built:** If `solver.py` or `build_deliverables.py` was edited after deliverables were last generated, run them via `bash` FIRST.
2. **Run independent auditors:** Call `run_auditor()` (or inspect the automatically generated `/tmp/_ple_vault/AUDIT_REPORT.md` from `spec_and_schema` + `physics_and_math`).
3. **Remediate EVERY `CRITICAL` and `MAJOR` defect:**
   - Do not rationalize away a defect in prose — inspect the cited file, layer, sheet, column, constraint margin, or formula discrepancy.
   - Fix the root cause in `solver.py` and/or `build_deliverables.py` (or use `parallel_workers` for targeted rebuilds if multiple artifact types failed).
   - **Always execute** updated scripts via `bash` (`python3 solver.py && python3 build_deliverables.py`) so outputs on disk match your code changes.
4. **Confirm clean pass & record verification:**
   - Verify deliverables again (`run_auditor()` if round budget remains, else run a concise Python check opening every archive member/sheet/DXF layer/CSV header/markdown word count).
   - Record final verified summary in `/tmp/_ple_vault/DECISIONS.md` via `vault_tag` (`add_tags=["#verified"]`) and reply with exact deliverable paths and verified quantitative metrics.
