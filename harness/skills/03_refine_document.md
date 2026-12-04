# Step 3 Skill: Verify Every Claim (`refine`, document task)

Goal: make every statement in the draft traceable and correct, and complete any required app
actions.

## Exit artifact
`/tmp/_ple_vault/VERIFIED.md` with one line per claim (claim -> document + clause or app record ->
OK / FIXED), the deliverables updated, and `check_deliverables.py` passing.

## How
1. For each claim, number, date, name and requirement in the draft, confirm it with `clause_search`
   (full text, clause and page) or by reading the app record. Prefer the governing document; never
   cite superseded ones.
2. Look for what the draft misses: conflicts between documents, later revisions, conditions and
   exceptions. `clause_search` on the key terms of each section, with `include_superseded=true`, can
   reveal revisions.
3. Carry out the app actions listed in DRAFT.md, then read back the result to confirm it took effect.
4. Update the document, rerun `check_deliverables.py`, and record each claim in VERIFIED.md.
