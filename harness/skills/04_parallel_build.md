# Step 4 Skill: Parallel Deliverable Generation (`build`)

Goal: Produce every exact deliverable file required by `/tmp/_ple_vault/CONTRACT.json` and `/tmp/_ple_vault/TASK_SPEC.md` cleanly from `results.json` with time left to audit and refine.

## Required Exit Artifact
Execute `<project_dir>/build_deliverables.py` so every expected path on disk (such as `output/submission.zip` or required standalone files) is populated, non-empty, and up-to-date.

## Parallel Builder Pattern
When multiple deliverable families exist (for example: CAD drawings + spreadsheets + constraint registers/reports):
1. Spawn 2–3 concurrent `engineer` sub-agents (`parallel_workers`, `role="engineer"`, `no_think=True`), splitting by file family (e.g., Worker A builds & round-trip validates CAD `.dxf` files in `$SUB_DIR`; Worker B builds & validates `.xlsx` workbooks in `$SUB_DIR`; Worker C builds constraint `.csv` + engineering basis `.md` in `$SUB_DIR`).
2. Each `engineer` worker automatically gets format-specific checklists (`ezdxf`, `openpyxl`, `csv/md/zip`) and MUST open its own generated files back in Python inside `$SUB_DIR` to verify exact layers, row tags, sheets, headers, and distinct values before returning.
3. Architect writes `build_deliverables.py` (incorporating or invoking tested `$SUB_DIR` builders), **immediately runs `python3 build_deliverables.py` via `bash`**, and inspects outputs.

## Strict Discipline
- NEVER modify `build_deliverables.py` repeatedly without executing it via `bash`.
- NEVER leave 0-byte files, hidden `.keep` markers, placeholder text, or identical copy-pasted files across distinct units/plants inside archives.
