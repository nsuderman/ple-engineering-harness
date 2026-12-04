# Step 2 Skill: Parallel Raw Data Ingestion (`ingest`)

Goal: Parse all raw data files (`.csv`, `.xlsx`, `.xlsm`, `.dxf`, `.pdf` tables) quickly in parallel into ONE verified, unit-labeled `inputs.json`.

## Required Exit Artifact
Write and execute `build_inputs.py` so `<project_dir>/inputs.json` (> 20 bytes, valid JSON) exists with unit labels and source citations on every field.

## Execution Pattern
1. **Fan out first (`parallel_workers`):** Group independent raw files listed in `/tmp/_ple_vault/CONTRACT.json` (`raw_data_sources`) into 2–3 concurrent `extractor` sub-agents (`role="extractor"`, `no_think=True`).
   - Tell each sub-agent exact input file paths, what headers/units/quality flags to inspect, and exact JSON filename to save inside `$SUB_DIR`.
   - Remind workers to ONLY import installed packages (`csv`, `json`, `openpyxl`, `ezdxf`, `pdfplumber`, `pypdf` — never missing packages like `pandas`).
2. **Handle messy data flags defensively:** Telemetry/weather CSVs and schedules frequently include non-numeric quality suffixes (e.g. `85s`, `M`, `*`, `T`, blanks). Parse numeric tokens cleanly with regex/try-except helpers instead of bare `float(x)`.
3. **Never grind solo on throwaway scripts:** Do NOT write `extract_*.py` files one by one in the workspace. Combine verified `$SUB_DIR` outputs (plus any lightweight Python transforms) in ONE `build_inputs.py`, run `python3 build_inputs.py`, verify key counts/units, and advance to `solve`.
