# Step 1 Skill: Contract & Authority Extraction (`contract`)

Goal: Lock the exact deliverable schema, governing override rules, hard constraints, and objective BEFORE writing code or running long explorations.

## Required Exit Artifact
Write `/tmp/_ple_vault/CONTRACT.json` with `write_file` containing valid JSON:
```json
{
  "deliverables": [
    {
      "path": "/exact/required/output/path",
      "format": "zip|dxf|xlsx|csv|md|pdf|docx|json",
      "members": ["member_or_sheet_or_layer_names"],
      "required_columns_or_keys": ["exact_headers_or_row_tags"],
      "notes": "verbatim formatting, rounding, or completeness constraints"
    }
  ],
  "governing_overrides": [
    {
      "topic": "parameter or rule",
      "superseded": "[[old_doc]] value",
      "governing": "[[new_doc]] exact value/rule"
    }
  ],
  "hard_constraints": [
    {
      "id": "C1",
      "metric": "quantity being bounded",
      "limit": "exact bound + operator",
      "units": "SI or IP unit",
      "source": "[[doc_id]]"
    }
  ],
  "objective": {
    "name": "primary optimization metric",
    "direction": "minimize|maximize",
    "units": "unit"
  },
  "raw_data_sources": ["relative/path/to/csv_xlsx_dxf_or_pdf"]
}
```

## Rules
1. Read `/tmp/_ple_vault/TASK_SPEC.md`, `/tmp/_ple_vault/CONFLICTS.md`, and `/tmp/_ple_vault/vault_truth.md` verbatim.
2. Never cite `#status/superseded` or cancelled files as governing authority.
3. Keep Step 1 focused (target 1–3 turns): once `/tmp/_ple_vault/CONTRACT.json` is written, move directly to parallel data ingestion (`inputs.json`).
