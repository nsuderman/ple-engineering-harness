# PLE Engineering Harness

[![License: Apache-2.0](https://img.shields.io/badge/License-Apache--2.0-blue.svg)](LICENSE)
[![Model](https://img.shields.io/badge/Model-google--cloud%2Fgemini--4--neon-4285F4.svg)](submission.yaml)
[![Dev Mean](https://img.shields.io/badge/Dev%20Mean-0.582%20(29%2F29%20scored)-10b981.svg)](#benchmark-results)
[![Mean Cost](https://img.shields.io/badge/Mean%20Cost-%249.55%2Ftask%20(1.90x%20lower)-f59e0b.svg)](#benchmark-results)

A model-agnostic, task-agnostic single-agent engineering harness (`v2.0.2`) for **Physical-Engineering's Last Exam (PLEBench)** built on `taskbridge.py`. It pairs a stdlib-only knowledge vault and Turn-0 water-fill requirement extractor inside the isolated task container with heavy format-generic verification (`ifcopenshell` 3D BVH clash detection, `ForensicVerifier`, PyMuPDF/Pillow vision rendering, `python-docx` generation) inside the serve container.

> **Companion Visual Writeup:** [writeup-review branch](https://github.com/nsuderman/ple-engineering-harness/tree/writeup-review)

- **Fair-play & portability:** Zero task-name detection, zero grader inspection, zero hardcoded task values, single declared `google-cloud/gemini-4-neon` model across all calls, and pure function tools running inside the task container.

---

## Benchmark Results

Evaluated on the full **29-task official PLEBench dev set** (`kit` v1):

| Configuration | Mean Score | Median | Min – Max | Scored / Crashes | Mean Cost / Task | Total Cost | Median Runtime |
|---|---:|---:|---:|---|---:|---:|---:|
| **PLE Harness `v2.0.2` (`google-cloud/gemini-4-neon`)** | **0.5824 (0.582)** | **0.527** | `0.210 – 1.000` | **29/29 · 0 crashes · 0 zeros** | **$9.55** | $277.08 | 56.4 min |
| PLE Harness `v1.0.0` (`google-cloud/gemini-4-neon`) | 0.5428 (0.543) | 0.429 | `0.212 – 1.000` | 29/29 · 0 crashes · 0 zeros | **$5.97** | $173.08 | 30.7 min |
| Official `#1` Baseline (`gemini-4-neon`) | 0.525 | — | — | — | $18.13 | — | — |
| **PLE Harness (`grok-4.7`, cross-model)** | 0.434 | 0.307 | — | 29/29 | $4.22 | $122.26 | 32.9 min |
| Stage 1 Prize Floor | 0.138 | — | — | — | — | — | — |

- **`+0.057`** higher mean score than the official `#1` Gemini 4 Neon baseline (`0.5824` vs. `0.525`) at **`1.90×` lower cost** (`$9.55` vs. `$18.13` mean per task; `$8.85` median, `58.8 min` mean runtime), and **`+0.040`** (`+0.0396`) over our `v1.0.0` sweep (`0.5428`).
- **`4.22×`** above the `0.138` Stage 1 prize floor.
- Score distribution on Neon `v2.0.2`: **`16/29 >= 0.50`**, **`7/29 >= 0.80`**, **`3/29 = 1.000`**, **`0` crashes**, **`0` zeros**.

### Breakdown by Engineering Domain (29 Tasks)

| Domain | Tasks | Neon v2.0.2 Mean | Neon v2.0.2 Mean Cost | Neon v1.0.0 | Grok-4.7 Mean |
|---|---:|---:|---:|---:|---:|
| Civil | 9 | **0.654** | $8.26 | 0.485 | 0.487 |
| Mechanical | 7 | **0.621** | $8.17 | 0.600 | 0.581 |
| Electrical | 9 | 0.616 | $10.96 | **0.678** | 0.361 |
| Structural | 4 | **0.278** | $11.73 | 0.269 | 0.223 |

### Breakdown by Grading Mode (29 Tasks)

| Grading Mode | Tasks | Neon v2.0.2 Mean | Neon v2.0.2 Mean Cost | Neon v1.0.0 | Grok-4.7 Mean |
|---|---:|---:|---:|---:|---:|
| `rubric` | 14 | **0.661** | $6.90 | 0.559 | 0.440 |
| `checks-judge` | 3 | **0.643** | $12.07 | 0.458 | 0.448 |
| `checks` | 12 | 0.475 | $12.02 | **0.545** | 0.424 |

### Visual Overview

![Architecture Diagram](https://raw.githubusercontent.com/nsuderman/ple-engineering-harness/writeup-review/figures/fig1_architecture_kaggle.png)

![Cost-Score Pareto Frontier](https://raw.githubusercontent.com/nsuderman/ple-engineering-harness/writeup-review/figures/fig2_pareto_kaggle.png)

![29-Task Score Breakdown](https://raw.githubusercontent.com/nsuderman/ple-engineering-harness/writeup-review/figures/fig3_breakdown_kaggle.png)

---

## Architecture & Key Engineering Mechanisms

```mermaid
flowchart LR
  subgraph SC["Serve Container (2 CPU, 4 GB, read-only root)"]
    direction TB
    S["serve.py (lean orchestration loop)"]
    LLM["harness/llm.py (Chat Completions + Responses API, cache control)"]
    IMG["harness/images.py (PyMuPDF/Pillow transient vision + crops)"]
    DOCX["harness/docx_writer.py (Markdown -> .docx builder)"]
    CHK["harness/checker.py + verifier.py + deliverables.py (3D BVH IFC & forensic checks)"]
    REV["harness/review.py + stop_rule.py + guardrails.py (PE Review & single-gate controls)"]
    KEEP["harness/keeper.py + safety_net.py (regression restore + .zip build)"]
    S --- LLM
    S --- IMG
    S --- DOCX
    S --- CHK
    S --- REV
    S --- KEEP
  end

  MG["Model Gateway (google-cloud/gemini-4-neon via HTTPS)"]

  subgraph TC["Task Container (isolated workspace /app)"]
    direction TB
    V["/tmp/_ple_vault/ (fulltext index, conflicts, decisions, REQUIREMENTS.md)"]
    CD["check_deliverables.py + domain scripts"]
    MCP["Task MCP App Servers (grouped by app family)"]
  end

  SC <-->|"HTTPS (model endpoint only)"| MG
  SC <-->|"TaskBridge WebSocket (taskbridge.py)"| TC
```

The serve container isolates heavy document and CAD libraries (`Pillow`, `PyMuPDF`, `python-docx`, `ifcopenshell`) so verification and multimodal rendering work even on minimal task images. Inside the task container, zero-dependency stdlib helpers index inputs and check deliverables under `/tmp` without polluting graded workspace folders.

1. **Turn-0 Document Vault, Full-Text Index, Water-Fill Req Extractor & CAD PDF Detection (`fulltext.py`, `readers.py`, `vault.py`, `reqsweep.py`):**
   - Automatically builds a Turn-0 dossier, conflict/decision graph (`CONFLICTS.md`, `DECISIONS.md`), water-fill normative requirement sweep (`REQUIREMENTS.md`), and zero-truncation searchable store under `/tmp/_ple_vault/fulltext/` spanning PDF, DOCX, XLSX/XLS, DXF, EML, ICS, PPTX, STEP/IFC, FreeCAD (`.fcstd`), HTML, and plain text.
   - Detects vector/CAD drawing PDFs at Turn 0 and lists unindexed binary assets in `NOT_INDEXED.txt` so the agent knows which sheets require visual inspection.
   - Provides `clause_search` (keyword/phrase/regex + document outlines) and `vault_search` / `vault_tag` with active vs. superseded status preservation.
2. **Multimodal Vision, Word Authoring & Generic MCP File Hydration (`images.py`, `docx_writer.py`, `serve.py`):**
   - `view_image` renders images and PDF pages (with fractional `[x0, y0, x1, y1]` region cropping) in the serve container and injects the rendered crop into a **transient next-turn user message only**, keeping long-horizon text history compact and cache-friendly.
   - `write_docx` compiles structured Markdown (tables, headings, formulas, lists) into clean `.docx` deliverables while retaining the editable Markdown source.
   - Recursive `_hydrate_mcp_args()` resolves `@file_base64:<path>` and `@file_text:<path>` placeholders at dispatch time, preventing multi-minute base64 streaming timeouts on large binary MCP uploads.
3. **3-Layer Defense-in-Depth & Format-Generic QA (`checker.py`, `verifier.py`, `deliverables.py`, `skills/`):**
   - Runs `check_deliverables.py`, format-generic checks, and an independent `ForensicVerifier` (`verifier.py`) tailored to physical-engineering deliverables:
     - **IFC 3D geometry & schema (`ifcopenshell`):** EXPRESS schema rules plus `ifcopenshell.geom` **full-model 3D BVH clash detection** (`IfcFlowSegment` overlaps `> 2 mm`, zero-gap touching against walls/equipment, and equipment-wall contact checks).
     - **JSON / ZIP / Office / Python / Placeholders:** JSON value-type schema checks, ZIP and Office XML container integrity, standalone `.py` local-import validation, scenario equilibrium checks, and `TODO`/stub placeholder scanning.
     - **On-demand format checklists (`harness/skills/`):** `fmt_ifc_ifcopenshell`, `fmt_dxf_ezdxf`, `fmt_excel_openpyxl`, and `fmt_csv_md_zip`.
4. **PE Review, Scoped Memo Discipline & Single-Gate Finish Controls (`guardrails.py`, `review.py`):**
   - Discovers MCP app servers and groups them by app family in the prompt catalog; enforces `PE Review`, scoped memo epistemic/disposition checks (grounded uncertainty & no premature sign-off without supporting calculations), and one-time single-gate nudges (`unread_apps_refusal`, `unread_docs_refusal`, `thin_final_refusal`) without trapping active solves (`FINISH_GRACE_TURNS=0`).
5. **Prefix-Cache Preservation, Timeout Recovery, `Keeper` & Exit `safety_net` (`llm.py`, `keeper.py`, `safety_net.py`):**
   - Avoids destructive message-history rewrites while provider prefix-cache hits are active, fixes hosted compaction edge cases, steps down `no_think=True` and caps consecutive `APITimeoutError` retries, and retries transient `content_filter` or 400 errors automatically.
   - Snapshots last-passing and content high-water-mark deliverables in `/tmp/_ple_keep/` (`keeper.py`), restoring on accidental regression, and builds or refreshes required `.zip` deliverables at exit (`safety_net.py`).

---

## Repository Structure

| Path | Responsibility |
|---|---|
| `submission.yaml` | Competition manifest (`google-cloud/gemini-4-neon`, `HARNESS_MODE=lean`, `HARNESS_EFFORT=high`, `COMPACT_AT_TOKENS=120000`) |
| `requirements.txt` | Serve-container dependencies (`openai`, `websockets`, `pillow`, `pymupdf`, `python-docx`, `ifcopenshell`, `pytest`) |
| `serve.py` | Main TaskBridge serve entrypoint, tool dispatch, context management, and exit lifecycle |
| `taskbridge.py` | Upstream TaskBridge WebSocket protocol client, HTTP `Relay`, and `MCPClient` |
| `artifacts/` | Official exported 29/29 dev-set artifacts (`manifest.json` + per-task deliverables/trajectories) |
| `harness/agents.py` | Lean system prompt templates, grouped MCP app catalog, and Turn-0 environment formatting |
| `harness/config.py` | Effort profiles (`low`/`medium`/`high`/`max`), runtime defaults, and env overrides |
| `harness/llm.py` | Streaming client (Chat Completions + Responses API), prefix-cache preservation, loop cutoff, retries, and `400` auto-remedies |
| `harness/tools.py` | Function-tool schemas, AST syntax/import/placeholder checks on Python writes, and output spillover |
| `harness/fulltext.py` | Turn-0 full-text extraction (`/tmp/_ple_vault/fulltext/`) and `clause_search` |
| `harness/readers.py` | Stdlib readers for `.eml`, `.ics`, `.pptx`, `.fcstd`, `.step`/`.ifc`, `.dxf`, `.xls`, HTML, and text formats |
| `harness/vault.py` | Turn-0 metadata/conflict graph (`CONFLICTS.md`, `DECISIONS.md`, CAD PDF flags, `vault_search`, `vault_tag`) |
| `harness/reqsweep.py` | Turn-0 sweep of normative requirement clauses (`REQUIREMENTS.md`) and register coverage tracking |
| `harness/images.py` | `view_image` renderer/cropper with transient single-turn image injection |
| `harness/docx_writer.py` | `write_docx` Markdown-to-Word builder in the serve container |
| `harness/checker.py` | `check_deliverables.py` runner plus 3D BVH IFC collision, JSON schema, Office/ZIP, and placeholder checks |
| `harness/deliverables.py` | Programmatic deliverable integrity inspection, fingerprints, JSON schema validation, and pre-finish checks |
| `harness/keeper.py` | Tracks last passing deliverables (`/tmp/_ple_keep/good`) and content peak (`/tmp/_ple_keep/peak`) |
| `harness/verifier.py` | Independent `ForensicVerifier` deliverable audit and scoped memo epistemic/disposition checks |
| `harness/review.py` | Digest builder, `PE Review`, requirements gap review, progress boards, `DoneRule`, and `CheckCoverage` |
| `harness/stop_rule.py` | `ProgressStop` token ceiling, stale-build nudges, and rebuild lock |
| `harness/guardrails.py` | Prompt deliverable discovery, unread-doc/app/thin-final single gates, and anti-loop/anti-delete guards |
| `harness/safety_net.py` | Builds or refreshes `.zip` deliverables at finish/exit from staged files when missing or stale |
| `harness/skills.py` & `harness/skills/` | On-demand format checklists (`fmt_ifc_ifcopenshell.md`, `fmt_dxf_ezdxf.md`, `fmt_excel_openpyxl.md`, `fmt_csv_md_zip.md`) |
| `harness/telemetry.py` | Structured JSONL event stream (`/tmp/_ple_vault/harness_events.jsonl`) |

---

## Configuration (`submission.yaml` & Runtime Env)

Defaults in [`submission.yaml`](submission.yaml) and [`harness/config.py`](harness/config.py):

| Variable | Submitted / Default | Description |
|---|---|---|
| `HARNESS_MODE` | `lean` | Lean single-agent mode (unified tool loop, Turn-0 dossier, format checks, single-gate finish controls) |
| `HARNESS_EFFORT` | `high` | Reasoning/output profile (`low`, `medium`, `high`, `max`). `high` sets `max_output_tokens=32000`, `max_turns=85` |
| `COMPACT_AT_TOKENS` | `120000` (`submission.yaml`; `96000` fallback) | Prompt token threshold triggering context compaction |
| `MAX_OUTPUT_TOKENS` | `32000` (`high`) | Maximum completion tokens per turn (clamped to remaining context window) |
| `MAX_REASONING_CHARS` | `24000` (`high`) | Reasoning-char guard before retrying with lighter thinking |
| `STOP_RULE` | `progress` | Stops on `DoneRule`, `TOKEN_CEILING`, or model completion rather than a fixed turn ceiling |
| `TOKEN_CEILING` | `12000000` | Total prompt + completion token ceiling (`0` disables) |
| `BOARD_EVERY` / `REQ_REVIEW` | `10` / `1` | Periodic progress board cadence (`0` disables) and requirements gap review toggle |
| `FINISH_GRACE_TURNS` | `0` | Prevents shallow progress boards from force-stopping active iterative solves |

---

## Verification & Reproduction

From the PLEBench competition kit directory (`ple/`):

```bash
# Validate dev artifacts against manifest.json
uv run python -m kit artifacts ../ple-harness

# Full submission check (manifest, files, Docker build, model probe, smoke, MCP, artifacts)
uv run python -m kit check ../ple-harness --env-file local.env

# Run individual or full dev-set evaluations
uv run python eval/run.py ../ple-harness --env-file local.env --tasks <task-id>
```

---

## License

Licensed under the **Apache License, Version 2.0** — see [`LICENSE`](LICENSE) for full terms and upstream `taskbridge.py` attribution.
