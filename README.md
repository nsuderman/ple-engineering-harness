# PLE Engineering Harness

A model-agnostic, task-agnostic agent harness for **Physical-Engineering's Last Exam (PLE)** built on top of `taskbridge.py`. It connects to the evaluation task container over WebSocket and talks to any declared `google-cloud/<id>` model (or OpenAI-compatible local/hosted endpoint for development) using `MODEL_BASE_URL`, `MODEL_API_KEY`, and `MODEL_NAME`.

- **Fair-play & portability:** No task-name detection, no grader inspection, no hardcoded task values, single declared model across all auxiliary calls, and pure function tools running inside the task container.

## Architecture

```
+-----------------------------------------------------------------------------+
| Serve Container (2 CPU, 4 GB, read-only root)                               |
|                                                                             |
|  serve.py (orchestration loop)                                              |
|   ├── llm.py           Streaming Chat Completions + Responses API, cache    |
|   │                    breakpoints, 400 remedies, retries, loop guards      |
|   ├── images.py        PDF/image rendering, downscaling & region crops      |
|   ├── docx_writer.py   Markdown -> .docx builder (python-docx)              |
|   ├── checker.py       Local IFC schema/geometry validation fallback        |
|   ├── review.py        Requirements digest, progress boards & check coverage|
|   ├── stop_rule.py     Token ceiling & deliverable-staleness stop rule      |
|   ├── guardrails.py    Deliverable discovery & single-gate tool policy      |
|   └── keeper.py / safety_net.py   Content regression guard & exit packaging |
+--------------------------+------------------------------+-------------------+
                           | HTTPS (model endpoint only)  | TaskBridge WS
                           v                              v
                   Model Gateway              +-------------------------------+
                                              | Task Container (isolated)     |
                                              |  - Full-text store & clause   |
                                              |    index (/tmp/_ple_vault/)   |
                                              |  - Normative req sweep        |
                                              |  - check_deliverables.py      |
                                              |  - Format & content checks    |
                                              |  - Task MCP app servers       |
                                              +-------------------------------+
```

The serve container hosts heavy document/CAD libraries (`Pillow`, `PyMuPDF`, `python-docx`, `ifcopenshell`) so validation and rendering never fail when a task container lacks them. Inside the task container, lightweight stdlib-only scripts build the full-text index, sweep requirements, digest deliverables, and package archives.

## Module Map

| Path | Responsibility |
|---|---|
| `serve.py` | Main TaskBridge entrypoint, tool dispatch, context compaction, and exit lifecycle |
| `taskbridge.py` | Upstream TaskBridge WebSocket protocol client and session manager |
| `harness/config.py` | Effort profiles (`low`/`medium`/`high`/`max`), `HARNESS_MODE` defaults, and env overrides |
| `harness/llm.py` | Streaming client (Chat Completions + Responses API), prefix-cache preservation, loop cutoff, retries, and `400` auto-remedies |
| `harness/tools.py` | Function-tool schemas, AST syntax/placeholder checks on Python writes, and output spillover |
| `harness/fulltext.py` | Turn-0 full-text extraction (`/tmp/_ple_vault/fulltext/`) and `clause_search` (keyword/phrase/regex + outlines) |
| `harness/readers.py` | Stdlib readers for `.eml`, `.ics`, `.pptx`, `.fcstd`, `.step`/`.ifc`, `.dxf`, `.xls`, HTML, and text formats |
| `harness/reqsweep.py` | Turn-0 sweep of normative requirement clauses (`REQUIREMENTS.md`) and register coverage tracking |
| `harness/images.py` | `view_image` renderer/cropper with transient per-turn image attachment (keeps text-only history lean) |
| `harness/docx_writer.py` | `write_docx` Markdown-to-Word builder with retained editable Markdown source |
| `harness/checker.py` | `check_deliverables.py` runner plus format-generic validation (IFC EXPRESS + geometry, JSON, ZIP/Office, placeholders) |
| `harness/keeper.py` | Tracks last passing deliverables (`/tmp/_ple_keep/good`) and content high-water mark (`/tmp/_ple_keep/peak`), restoring at exit on regression |
| `harness/review.py` | Digest builder, requirements gap review, progress boards, `DoneRule`, and `CheckCoverage` |
| `harness/stop_rule.py` | `ProgressStop`: token ceiling, stale-build nudges, inline-calculation nudges, and rebuild lock |
| `harness/guardrails.py` | Prompt deliverable discovery, baseline tracking, focus/build/rebuild locks, and anti-loop/anti-delete guards |
| `harness/safety_net.py` | Builds or refreshes `.zip` deliverables at finish/exit from staged files when missing, invalid, or stale |
| `harness/skills.py` / `harness/skills/` | On-demand workflow and format checklists (`fmt_ifc_ifcopenshell`, `fmt_dxf_ezdxf`, `fmt_excel_openpyxl`, `fmt_csv_md_zip`) |
| `harness/vault.py` | Turn-0 metadata/conflict graph (`CONFLICTS.md`, `DECISIONS.md`, `vault_search`, `vault_tag`) and optional cluster briefs |
| `harness/workflow.py` | 4-step workflow tracker (`contract` → `draft` → `refine` → `audit_fix`) and `calc`/`document` mode routing |
| `harness/auditor.py` / `harness/subagents.py` | Multi-agent independent auditors and isolated parallel worker sub-agents (used when `HARNESS_MODE=full`) |
| `harness/telemetry.py` | Structured JSONL event stream (`/tmp/_ple_vault/harness_events.jsonl`) |

## Key Capabilities

- **Full-Text Multi-Format Indexing & `clause_search`:** Indexes readable project documents (PDF, DOCX, XLSX/XLS, DXF, EML, ICS, PPTX, STEP/IFC, FreeCAD, and plain text) without arbitrary truncation, preserving active vs. superseded status and nearest clause/table headings. Unindexed binaries and images are listed in `NOT_INDEXED.txt`.
- **Normative Requirement Sweep:** Scans active documents at Turn 0 for normative clauses carrying numeric limits/equations (`/tmp/_ple_vault/REQUIREMENTS.md`) and checks register deliverables for uncited documents and clauses.
- **Multimodal Vision & Word Authoring:** `view_image` renders images and PDF pages (with fractional `region` zooming) into a transient user message on the next turn only; `write_docx` generates clean `.docx` deliverables from Markdown in the serve container.
- **Format-Generic Validation:** After every `check_deliverables.py` run (or standalone if none exists), validates `.ifc` (schema EXPRESS rules + `ifcopenshell.geom` shape building, falling back to the serve container if the task container lacks `ifcopenshell`), `.json`, Office/`.zip` archives, and placeholder/empty deliverables.
- **MCP App Progress & Workspace Hygiene:** Connected-app (`mcp_call` / direct MCP) calls count toward progress so app-heavy tasks do not false-stall. On document/MCP/folder-graded tasks, `check_deliverables.py` and scaffolding stay under `/tmp` to keep graded directories clean.
- **Cache-Aware Context & Exit Protection:** Preserves prefix-cache hit rates by skipping destructive history trims while provider cache hits are active, preserves `Keeper` passing snapshots before `finish()` summarizes deliverables, and runs the exit `.zip` `safety_net`.

## Configuration (`submission.yaml` `env:`)

| Variable | Default (`lean` / `full`) | Description |
|---|---|---|
| `HARNESS_MODE` | `full` (`lean` recommended for frontier models) | `lean` runs a single agent with `clause_search`, `checker`, `ProgressStop`, `Keeper`, `review`, and `safety_net` (skipping vault briefs, subagents, and multi-agent audit rounds). |
| `HARNESS_EFFORT` | `high` | Reasoning/output profile (`low`, `medium`, `high`, `max`). `medium` and `high` default to `32000` max output tokens. |
| `COMPACT_AT_TOKENS` | `96000` (`lean`) / `150000` (`full`) | Prompt token threshold for compaction; raise for large-window frontier models. |
| `MAX_OUTPUT_TOKENS` | `32000` | Max completion tokens per call (clamped to remaining context window). |
| `MAX_REASONING_CHARS` | `24000` (`high`) | Reasoning-char guard before retrying with lighter thinking (`0` disables on frontier models). |
| `STOP_RULE` | `progress` (`lean`) / `turns` (`full`) | `progress` stops on `DoneRule`, `TOKEN_CEILING`, or model completion rather than a fixed turn count. |
| `TOKEN_CEILING` | `12000000` | Total prompt + completion token ceiling (`0` disables). |
| `BOARD_EVERY` / `REQ_REVIEW` | `10` / `1` (`lean`) | Periodic progress board cadence (`0` disables) and deliverable requirements review toggle. |

## Verification

From the competition kit directory (`ple/`):

```bash
uv run python -m kit check ../ple-harness --env-file local.env
uv run python eval/run.py ../ple-harness --env-file local.env --tasks <task-id>
```
