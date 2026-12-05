# Step 1 Skill: Contract, Checker & Requirements Log (`contract`)

Goal: in a few turns, pin down exactly what must be delivered and which documents govern, and turn the
deliverable schema into an executable checker. Do not solve anything yet.

## Exit artifacts (all three)
1. `/tmp/_ple_vault/CONTRACT.json` (valid JSON, written with `write_file`):
```json
{
  "deliverables": [
    {"path": "/exact/output/path", "format": "zip|dxf|xlsx|csv|md|pdf|docx|json",
     "members": ["archive members / sheets / layers"],
     "required_columns_or_keys": ["exact headers, keys or row tags"],
     "notes": "verbatim format rules: units, number formatting, minimum rows, required sections"}
  ],
  "governing_overrides": [
    {"topic": "parameter or rule", "superseded": "[[old_doc]] value", "governing": "[[new_doc]] clause + value"}
  ],
  "hard_constraints": [
    {"id": "C1", "metric": "quantity", "limit": "bound + operator", "units": "unit", "source": "doc id + clause"}
  ],
  "objective": {"name": "metric", "direction": "minimize|maximize", "units": "unit"},
  "raw_data_sources": ["relative/path/to/data_files"]
}
```
2. `<project_dir>/check_deliverables.py`: a checker written from the deliverable schema in the task
   (not from your own design). It must check every expected file exists and parses, archive member
   names, sheet names, column headers, DXF layers / row tags / keys, required sections, minimum row
   counts, numbers stored as numbers and not text. It must also test every hard requirement the task
   states that can be measured from the deliverables (pass/fail gates, limits, clearances, coverage,
   counts), computed from the files with the task's own thresholds: a valid file that misses a stated
   requirement still scores 0. Read the written files back the way a reader would (geometry as a
   viewer computes it, cells as stored), never from values your builder stored beside them for
   the checker: those agree with the builder even when the file is wrong. Print one `FAIL: ...` line per problem and exit 1, or print
   `PASS` and exit 0. Standard library plus installed packages only. Keep it under a minute. The harness
   runs it automatically after every deliverable change and will not let you finish while it fails.
3. `/tmp/_ple_vault/REQUIREMENTS.csv`: the requirements log, with header
   `doc_id,clause,requirement,value,units,status,notes` (status = governing | superseded | conflict | info).
   Start it now with what the task and criteria documents state. Append a row every time you find
   a requirement later. Any register or design basis you deliver is built from this log, so each row
   needs the document and the clause it came from.

## How
- Read `/tmp/_ple_vault/TASK_SPEC.md`, `CONFLICTS.md` and `vault_truth.md`. The vault notes are
  excerpts. For any requirement use `clause_search` (full text of every document, with clause
  headings and pages) and `clause_search(doc=..., outline=true)` to see a document's clauses.
- Never cite superseded or cancelled documents as authority; record them as `superseded` rows.
- Target 2–4 turns. Writing the checker is not optional: it is what turns format mistakes into
  feedback instead of a zero score.
