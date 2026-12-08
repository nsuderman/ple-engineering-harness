# Built Like an Engineering Office: A Lean, Self-Verifying Harness for Physical Engineering

## Submission Metadata
- **Declared Model (`submission.yaml`):** `google-cloud/gemini-4-neon` (`HARNESS_EFFORT: "high"`, `COMPACT_AT_TOKENS: "120000"`)
- **GitHub Repository:** `https://github.com/nsuderman/ple-engineering-harness`
- **40-Char Commit SHA (`git rev-parse HEAD`):** `f35f6be72d8ed1a49ac7da39e1b65e351ae0dcf8`
- **Media Gallery Images:** `cover_kaggle.png` · `fig1_architecture_kaggle.png` · `fig2_pareto_kaggle.png` · `fig3_breakdown_kaggle.png`

---

## Summary

A frontier LLM dropped cold into a 40-file physical-engineering folder acts like a talented junior engineer working without an office QA process. It rarely fails on the core equations—instead, it misses a late revision buried in an email, ships a 3D IFC model with a sub-millimeter pipe clash, overwrites a working script late in the run, or burns tokens across fragmented subagents. In PLE, failing even one hard rule drops the optimization score to **zero** (`0.4 p + 0.6 G O'`, where `G = 0`).

I built a **single-agent harness** (`~11.3k` lines of custom Python; `12.8k` total including upstream `taskbridge.py`, zero task-specific rules) modeled after how a real engineering office works—enforcing four practical habits:
1. **Upfront project intake (Turn 0):** Extract full text from every PDF, Word doc, spreadsheet, CAD drawing, email, and connected app before designing anything.
2. **Live physical QA on real deliverables:** Run full 3D IFC geometry checks, JSON schema/type checks, register checks, and placeholder scans inside the isolated serve container whenever output files change—even when the task image lacks CAD libraries.
3. **Prefix-cache discipline:** Rewriting older messages forces the model API to re-read everything at full price. Leaving history untouched while cache hits are active sustains **75–89% cache hit rates** and cuts token spend roughly `3×`.
4. **Protect passing work until exit:** Snapshot the last passing package (`Keeper`), verify completeness against the prompt before exit (`review.py`, `guardrails.py`), and automatically build missing `.zip` archives on exit (`safety_net.py`).

Across all **29 public dev tasks**, this harness on **`google-cloud/gemini-4-neon`** scored **`0.543` mean** (`$5.97/task`, `$173.08` total, `30.7 min` median, **0 crashes, 0 zeros**)—outperforming the `#1` official Neon benchmark (`0.525 @ $18.13/task`) at **`3.04×` lower cost** and clearing the `0.138` prize floor by **`3.93×`**. On **`grok-4.7`**, the exact same harness scored **`0.434` (`$4.22/task`, 29/29 dev, 0 zeros)** vs. the official Grok baseline of **`0.302` (`$8.01/task`)** (**`+44%` score at `47%` lower cost**).

---

## 1. How the Harness Works

*[Upload `fig1_architecture_kaggle.png` — Two-Container Architecture (Serve Container vs. Isolated Task Container) — to Kaggle Media Gallery and embed here]*

Rather than splitting work across multiple subagents, one continuous agent runs inside `serve.py` across **two isolated containers** over `TaskBridge`: heavy CAD/BIM, PDF rendering, and `.docx` libraries (`ifcopenshell`, `PyMuPDF`, `python-docx`, `Pillow`, `pytest`) stay inside the serve container (`2 CPU`, `4 GB` RAM, read-only root), while lightweight stdlib intake and verification scripts keep the graded `/app/` workspace clean.

- **Turn-0 Project Vault (`vault.py`, `fulltext.py`, `readers.py`, `reqsweep.py`):** Before Turn 1, stdlib extractors pull full text from PDFs, `.docx`, `.xlsx/.xls`, `.dxf`, `.eml`, `.ics`, `.pptx`, `.step/.ifc`, and FreeCAD files into `/tmp/_ple_vault/`. They generate a project dossier (`DOSSIER.md`), flag vector CAD PDFs requiring visual inspection, group 300+ connected MCP app tools by app family (`mail`, `Nextcloud`, `Wiki.js`, `Redmine`), extract normative rules (`shall`, `must`, numeric limits) into `REQUIREMENTS.md`, and index everything for `clause_search` and `vault_search` (preserving active vs. superseded status).
- **1-Turn Transient Vision & Word Authoring (`images.py`, `docx_writer.py`):** `view_image` renders images and PDF drawing zoom crops (`region=[x0,y0,x1,y1]`) inside the serve container and attaches the rendered picture to **the next turn only**, keeping conversation history lean and text-only. `write_docx` builds structured `.docx` deliverables from Markdown while keeping an editable Markdown source.
- **Live Physical QA (`checker.py`, `deliverables.py`):** Whenever deliverables change, the harness executes the task's `check_deliverables.py` alongside automatic format-generic checks: full IFC4 EXPRESS rule validation (`express_rules=True`), 3D mesh BVH clash detection (falling back to serve-side `ifcopenshell` when missing in the task container), semicolon-packed cell checks, recursive JSON key/value-type checks (`_json_shape` catching scalar vs. `dict` mismatches), standalone Python import validation, and placeholder scans (`TODO`, empty files, tiny stubs).
- **Advisory Boards & Pre-Finish Gates (`review.py`, `stop_rule.py`, `guardrails.py`):** Every 10 turns (and prior to finish), tool-free checks compare files on disk against prompt requirements (`progress_board`, `CheckCoverage`, `RegisterCoverage`). Pre-finish gates block premature exit once if unread active files or unvisited MCP app families were skipped, or if a non-trivial final summary is thin (`< 1,200` chars). `ProgressStop` uses a `12M`-token ceiling rather than a brittle turn cap, while `guardrails.py` blocks toggle loops and file-shrinking rewrites.
- **Snapshots & Safe Exit (`keeper.py`, `safety_net.py`):** `Keeper` saves passing deliverable snapshots (`/tmp/_ple_keep/good`) and largest-content states (`/tmp/_ple_keep/peak`). On late regressions, exit cleanup restores the passing package and refreshes stale or missing `.zip` deliverables.

---

## 2. What Broke and How I Fixed It

Every improvement came directly from failure-log postmortems—running low-cost fuzzing on local Qwen first, then validating targeted fixes on `grok-4.7`, `gpt-6-astra`, `gemini-3.8-flash`, and `gemini-4-neon`.

### 1. One Simple Loop Beat Multi-Agent Pipelines
- **Controlled ablation (`heat-rejection-life-cycle-cost` on Qwen 4 FP8):**
  - **Legacy multi-agent workflow** (contract → draft → refine → LLM auditors): **`0.193`**, 96 min, **6.16M input tokens** (a turn-49 LLM audit burned 2.7M tokens without rebuilding deliverables).
  - **Early single-agent (`lean` v1)** without an early build nudge and with 48k compaction: **`0.000`**, 46 min, 3.71M tokens (spent 58 turns reading and never built deliverables).
  - **Single-agent + turn-20 `BUILD NOW` nudge + 96k compaction (`lean` v2):** **`0.243`**, **38 min**, **3.06M tokens** — higher score in half the tokens and `2.5×` less wall time.
- **Outcome:** Deleting `~3,800` lines (`~21%`) of multi-agent, checkpoint, and auditor-subagent scaffolding simplified the harness while lifting Grok mean scores by `+0.025`.

### 2. Real 3D Clash Checking Took Offset MEP Routing From `0.000` to `0.981`
Models frequently generated Python scripts that passed their own math checks while silently failing the grader's 3D geometry rules for **`0.000`**:
1. **Hidden schema bugs:** `ifcopenshell.open()` accepted files the grader rejected (`ERR_VALIDATE`). Enabling `ifcopenshell.validate(..., express_rules=True)` caught `1,390` missing-context entities and `302` 2D-curve violations (`IfcArbitraryClosedProfileDef.WR1`) live mid-run.
2. **Sub-millimeter pipe and wall overlaps:** A `>2 mm` bounding-box check initially caught 14 tray clashes on `data-hall-mep-routing-offset`, yet `0.5–1.0 mm` pipe overlaps, a corner wall overlap (`Wall-05 × Wall-04`), and a `0 mm` proxy touch (`TERMINATION-CRAH-04 × CHW-006`) still zeroed runs.
3. **Full-model 3D mesh BVH (`610b8b3`):** Running exact 3D BVH collision checks (`ifcopenshell.geom.tree().clash_collision_many`) across every solid product—including `0 mm` equipment/wall touches—caught those geometry defects live with zero false positives on known passing models (`0.928` and `1.000`).
- **Results:**
  - `data-hall-mep-routing`: Neon **`0.000 → 0.921`** (`18.5m`, `$2.75`); Grok **`0.935`**.
  - `data-hall-mep-routing-offset`: Neon **`0.949`** (`$3.65`); `gpt-6-astra` **`0.000 → 0.964`** (`25.7m`, cleared 14 live busway clashes); `grok-4.7` **`0.000 → 0.981`**.

### 3. Don't Break the Prompt Cache
Trimming earlier tool outputs mid-run looks tidy, but mutating prefix messages invalidates the provider's prompt cache and forces full-price re-ingestion (`~9–20×` higher input cost per turn). Skipping trims while cache hits (`>= 50%` over `20k+` tokens) are active and scaling `chars / 4` compaction triggers by reported provider `prompt_tokens` sustains **75–89% cache hit rates**, cutting Neon cost from `$18.13/task` to **`$5.97/task`**.

### 4. Pre-Finish Gates & Schema Checks
- **Stopping one turn too soon (`DoneRule`):** Hard-stopping runs 6 grace turns after `DoneRule` scored **`1.000`** on `data-center-site-model` and `backfeed-energization-reply`, but cut Neon off at Turn 37 on `heat-rejection` right before optimization (**`0.000`**). Making `DoneRule` advisory (`FINISH_GRACE_TURNS=0`) lifted Neon to **`0.364`** (`0.386` with `28/28` families earlier).
- **MCP app grouping & finish gate:** When tasks expose `300+` flat `apps__*` tools across mail, Nextcloud, Wiki.js, and Redmine, models missed unindexed apps (`0` mail/Nextcloud calls on `permission-to-operate-memo`, `0.068`). Grouping the catalog by app family and adding a single-shot `unread_apps_refusal()` gate pushed Neon to **`0.727`** (`+0.659`).
- **Short final answers & JSON types:** Refusing tiny final summaries (`< 1,200` chars) expanded Neon's `backfeed` final reply from `641` to `9,274` chars (`1.000` final). Flagging semicolon-packed Excel cells and validating recursive JSON value types (`_json_shape`) rescued `seismic-diaphragm-shear` from **`0.000`** (`ERR_EXEC`) to **`0.234`** (Grok) / **`0.212`** (Neon).

### What Didn't Work (Reverted)
- **Fixed turn limits on fast models:** An 85-turn cap stopped `gemini-3.8-flash` in `8.5` minutes with a turn-14 placeholder (`0.000`) → replaced with token ceilings.
- **Strict rebuild locks without backups:** Pausing reads without snapshots forced Qwen to overwrite working outputs with 100-byte stubs (`0.193 → 0.000`) → replaced with `Keeper` snapshots and shrink guards.
- **Aggressive register-coverage finish gate:** Refusing finish on every uncited document pushed Grok on `wind-diaphragm-shear` to pad `constraint_register.xlsx` with 14 irrelevant OSHA erection distractors (`29 CFR 1926.757`), dropping precision `1.000 → 0.667` and score `0.183 → 0.141` → immediately reverted before locking for Neon.

---

## 3. Results and Cost

*[Upload `fig2_pareto_kaggle.png` (Score vs. Cost Pareto Frontier) and `fig3_breakdown_kaggle.png` (Figure 3 — The Harness Effect) to Kaggle Media Gallery and embed here]*

| System / Baseline | Model | Eval Split | Mean Score | Cost / Task | Notes |
|---|---|---|---|---|---|
| **Final Entry (This Harness)** | **`google-cloud/gemini-4-neon`** | **29 public dev (29/29 scored)** | **`0.543`** | **`$5.97`** | **`3.04×` cheaper than #1; 0 crashes, 0 zeros; 3× `1.000`, 8× `>= 0.80`** |
| Official Benchmark #1 | Gemini 4 Neon (`hermes`) | 56 hidden test (`ple-bench.com`) | 0.525 | $18.13 | Published baseline |
| Official Benchmark #2 | Claude Opus 5.5 (`openhands`) | 56 hidden test (`ple-bench.com`) | 0.486 | $14.87 | Published baseline |
| Official Benchmark #3 | Gemini 4 Carbon (`agy`) | 56 hidden test (`ple-bench.com`) | 0.468 | $7.16 | Published baseline |
| **Cross-Model Validation** | **`grok-4.7`** | **29 public dev (29/29 scored)** | **`0.434`** | **`$4.22`** | **`+44%` score at `47%` lower cost vs. official Grok baseline** |
| Official Baseline | Grok 4.7 (`pi`) | 56 hidden test (`ple-bench.com`) | 0.302 | $8.01 | Published baseline |
| Official Baseline | Gemini 3.8 Flash (`openhands`) | 56 hidden test (`ple-bench.com`) | 0.282 | $3.21 | Published baseline |
| Stage 2 Prize Floor | — | 56 hidden test (`ple-bench.com`) | 0.138 | — | Minimum qualifying score (`3.93×` below this Neon entry) |

*Note: Submitted runs (`29/29`, `0` crashes, `0` zeros) are measured on the official 29-task public dev set; published baselines reflect the 56-task hidden test leaderboard on `ple-bench.com`.*

### 29-Task Breakdown by Domain & Grading Mode

| Slice | Count | Neon Mean | Neon Avg Cost | Grok 4.7 Mean | Neon vs. Grok |
|---|---:|---:|---:|---:|---:|
| **Electrical engineering** | 9 | **0.678** | $7.26 | 0.361 | **+0.317** |
| **Mechanical engineering** | 7 | **0.600** | $4.50 | 0.581 | **+0.019** |
| **Civil engineering** | 9 | **0.485** | $4.92 | 0.487 | -0.003 |
| **Structural engineering** | 4 | **0.269** | $7.98 | 0.223 | **+0.047** |
| Grading: `rubric` | 14 | **0.559** | $4.93 | 0.440 | **+0.119** |
| Grading: `checks` | 12 | **0.545** | $6.61 | 0.424 | **+0.120** |
| Grading: `checks-judge` | 3 | **0.458** | $8.28 | 0.448 | **+0.011** |
| **All 29 Public Dev Tasks** | **29** | **0.543** (`med 0.429`) | **$5.97** (`$173.08` total) | **0.434** (`med 0.307`) | **+0.109** |

Remaining headroom sits mainly in dense structural `checks` packages (`0.212–0.314` when a single hard constraint forces `G=0` and caps the total score at `<= 0.40`, even with strong continuous optimization).

---

## 4. Clean Code & Reproducibility

- **Repository layout:** `submission.yaml`, `serve.py`, `taskbridge.py`, pinned `requirements.txt` (including `ifcopenshell==0.8.4.post1` and `pytest==9.2.0` required at runtime by `ifcopenshell.validate`), modular `harness/` helpers, 4 deliverable format skills (`harness/skills/`), and all 29 exported dev-set `artifacts/`.
- **Fair play & zero task leakage:** Every Python file and committed artifact in the repository contains zero task-name branching, zero hardcoded domain values, zero grader inspection, and zero API keys or private endpoints; all LLM calls use only the declared `MODEL_NAME` (`google-cloud/gemini-4-neon`).
- **Reproduce & verify locally (from `ple/`):**
  ```bash
  uv run python -m kit validate ../ple-harness
  uv run python -m kit artifacts ../ple-harness
  uv run python -m kit check ../ple-harness --env-file local.env
  uv run python eval/run.py ../ple-harness --env-file local.env
  ```
