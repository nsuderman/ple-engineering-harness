# Step 2 Skill: Draft the Complete Package First (`draft`)

Goal: get every required deliverable onto disk in its final format, early, even if some values are
still preliminary. A complete package with estimated values scores. A perfect calculation with no
package scores zero.

## Exit artifact
Every expected deliverable exists, parses, and passes the format checks in `check_deliverables.py`.
Its hard-requirement checks may still fail on preliminary values; the next steps fix those.

## How
1. Write `<project_dir>/build_deliverables.py`, which reads `<project_dir>/results.json` (create a first
   version from best current values: criteria defaults, a quick hand calculation, the obvious choice)
   and writes every deliverable in the exact schema of CONTRACT.json: names, members, sheets, layers,
   headers, row tags.
2. Run it with `bash` right away, then run `python3 check_deliverables.py`. Fix format failures now.
   The harness also runs the checker and shows you the result.
3. Build the register / design-basis deliverables from `/tmp/_ple_vault/REQUIREMENTS.csv`. Every row
   cites a document and a clause.
4. Do not stop to perfect numbers here. Mark the values you still need to verify in `/tmp/_ple_vault/DRAFT.md`
   and do them in the next step.
5. With several independent file families, you may split the work with `parallel_workers` (`engineer`
   role, one family each). Integrate their builders into the one `build_deliverables.py`.

## Discipline
- Never edit `build_deliverables.py` without running it.
- No 0-byte files, placeholder text, or identical copies across distinct units/plants.
