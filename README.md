# Built Like an Engineering Office: A Lean, Self-Verifying Harness for Physical Engineering

![Cover](figures/cover_kaggle.png)

## Submission Metadata
- **Declared Model (`submission.yaml`):** `google-cloud/gemini-4-neon` (`HARNESS_EFFORT: "high"`, `COMPACT_AT_TOKENS: "120000"`)
- **GitHub Repository:** `https://github.com/nsuderman/ple-engineering-harness`
- **40-Char Commit SHA (`git rev-parse HEAD`):** `f35f6be72d8ed1a49ac7da39e1b65e351ae0dcf8`
- **Media Gallery Images:** `cover_kaggle.png` · `fig1_architecture_kaggle.png` · `fig2_pareto_kaggle.png` · `fig3_breakdown_kaggle.png`

---

## Summary

When AI agents fail on physical engineering tasks, it's rarely because they can't do the math. It's usually because they miss a file buried in a project folder, overwrite a working script with a broken one, misread a 3D pipe clash by half a millimeter, or stop too early—and in PLE, breaking even one hard rule drops the whole optimization score to **zero** (`0.4 p + 0.6 G O'`, where `G = 0`).

We built a **single-agent harness** (~12.7k lines of Python, zero task-specific rules) around four practical habits:
1. **Read everything at the start:** Pull full text out of every PDF, Word doc, spreadsheet, CAD drawing, and email on Turn 0 so nothing gets skipped.
2. **Check the actual files, not just the model's word:** Run real IFC 3D geometry checks, Excel/CSV/JSON checks, and placeholder scans inside our serve container whenever deliverables change—even when the task container has no CAD libraries.
3. **Leave the prompt cache alone:** Editing older messages forces the API to re-read everything at full price. Keeping the prefix cache intact holds **75–89% cache hit rates** and cuts token spend by roughly 3×.
4. **Protect good work from late mistakes:** Save a snapshot of the last passing package (`Keeper`), compare deliverables against the prompt before finishing, and auto-build missing `.zip` files on exit.

Across all **29 public dev tasks**, our harness on **`google-cloud/gemini-4-neon`** scored **`0.543` mean** (`$5.97/task`, `$173.08` total, `30.7 min` median, **0 crashes, 0 zeros**) — beating the `#1` official Neon benchmark (`0.525 @ $18.13/task`) at **3.04× lower cost** and clearing the `0.138` prize floor by **3.93×**. On **`grok-4.7`**, the exact same harness scored **`0.434` (`$4.22/task`, 29/29 dev, 0 zeros)** vs. the official Grok baseline of **`0.302` (`$8.01/task`)** (**`+44%` score at `47%` lower cost**).

---

## 1. How the Harness Works

![Figure 1: Harness Architecture](figures/fig1_architecture_kaggle.png)

Instead of juggling multiple subagents, one main agent runs in `serve.py` with 10 clean tools inside the task container (`bash`, `read_file`, `write_file`, `edit_file`, `clause_search`, `vault_search`, `vault_tag`, `view_image`, `write_docx`, and local MCP tools). All heavy libraries (`ifcopenshell`, `PyMuPDF`, `python-docx`, `Pillow`) live inside our serve container (`2 CPU`, `4 GB` RAM) so even stripped-down task containers still get full 3D geometry checks and rendered drawing crops.

- **Turn-0 Full-Text Search & Requirement Sweep (`fulltext.py`, `readers.py`, `reqsweep.py`, `vault.py`):** Before Turn 1, small stdlib scripts pull full text from PDFs, `.docx`, `.xlsx/.xls`, `.dxf`, `.eml`, `.ics`, `.pptx`, `.step/.ifc`, and FreeCAD files into `/tmp/_ple_vault/`. They create a compact file catalog (`DOSSIER.md`), flag large/vector CAD PDFs that need visual inspection, group connected-app MCP tools by app name (`mail`, `nextcloud`, `wiki`, `redmine`, etc.), extract numbered rules (`shall`, `must`, limits) into `REQUIREMENTS.md`, and index everything for `clause_search`.
- **Viewing Drawings Without Bloating Memory (`images.py`, `docx_writer.py`):** `view_image` renders PDF pages and zoom crops (`region=[x0,y0,x1,y1]`) and attaches the image to **the next turn only**, keeping conversation history text-only. `write_docx` turns Markdown into clean `.docx` files and keeps an editable `.md` copy.
- **Checking Real Files Before Finishing (`checker.py`, `deliverables.py`):** Whenever deliverables change, the harness runs the model's `check_deliverables.py` plus its own format checks: full IFC4 EXPRESS rule validation (`express_rules=True`), 3D mesh BVH clash checks (falling back to the serve container if the task container lacks `ifcopenshell`), semicolon-packed spreadsheet cell checks, recursive JSON key/value-type checks (`_json_shape` catching scalar vs. `dict` mismatches), and placeholder scans (`TODO`, empty files, tiny stubs).
- **Keeping Runs on Track (`review.py`, `stop_rule.py`, `guardrails.py`):** Every 10 turns (and right before finish), a tool-free check compares what's on disk against the task prompt (`progress_board`, `CheckCoverage`, `RegisterCoverage`). Pre-finish gates refuse premature exits once if active files or connected MCP apps were missed or if the final written summary is under `1,200` chars. `ProgressStop` stops runs on a 12M-token ceiling rather than a fixed turn count, while `guardrails.py` blocks toggle loops and accidental file-shrinking rewrites.
- **Saving the Best Work (`keeper.py`, `safety_net.py`):** `Keeper` saves a snapshot every time checks pass (`/tmp/_ple_keep/good`) and tracks the largest content version (`/tmp/_ple_keep/peak`). If a late edit breaks or deletes files, exit cleanup restores the good copy, and `safety_net.py` packages staged output files into `.zip` if needed.

---

## 2. What Broke and How We Fixed It

Every major change came from reading real failure logs—running free fuzz tests on local Qwen first, then validating focused fixes on `grok-4.7`, `gpt-6-astra`, `gemini-3.8-flash`, and `gemini-4-neon`.

### 1. One Simple Loop Beat Multi-Agent Pipelines
- **What we tested (`heat-rejection-life-cycle-cost` on Qwen 4 FP8):**
  - **Old multi-agent workflow** (contract → draft → refine → auto-auditors): **`0.193`**, 96 min, **6.16M input tokens** (an extra LLM audit at turn 49 burned 2.7M tokens without rebuilding the files).
  - **Early single-agent (`lean` v1)** with no build nudge and 48k compaction: **`0.000`**, 46 min, 3.71M tokens (spent 58 turns reading and never wrote deliverables).
  - **Single-agent + turn-20 `BUILD NOW` nudge + 96k compaction (`lean` v2):** **`0.243`**, **38 min**, **3.06M tokens** — higher score in half the tokens and 2.5× less time.
- **Outcome:** We deleted ~3,800 lines of multi-agent, checkpoint, and auditor-subagent code, cutting the harness by 21% (`16,167 → 12,728` Python LOC) while improving Grok scores by `+0.025`.

### 2. Real 3D Clash Checking Took Offset MEP Routing From `0.000` to `0.981`
Models frequently wrote Python scripts that passed their own math checks while silently failing the grader's 3D geometry rules for **`0.000`**:
1. **Hidden schema bugs:** `ifcopenshell.open()` passed files that the grader rejected (`ERR_VALIDATE`). Turning on `ifcopenshell.validate(..., express_rules=True)` caught 1,390 missing-context entities and 302 2D-curve violations (`IfcArbitraryClosedProfileDef.WR1`) live during the run.
2. **Sub-millimeter pipe and wall overlaps:** Adding a `>2 mm` bounding-box check caught 14 tray clashes on `data-hall-mep-routing-offset`, but `0.5–1.0 mm` pipe overlaps, a corner wall overlap (`Wall-05 x Wall-04`), and a `0 mm` proxy touch (`TERMINATION-CRAH-04 x CHW-006`) still got the run zeroed.
3. **Full-model 3D mesh BVH (`610b8b3`):** Running exact 3D BVH clash detection (`ifcopenshell.geom.tree().clash_collision_many`) across every solid product—including `0 mm` equipment/pipe touches—caught all of those mistakes live with zero false alarms on known passing models (`0.928` and `1.000`).
- **Results:**
  - `data-hall-mep-routing`: Neon **`0.000` → `0.921`** (`18.5m`, `$2.75`); Grok **`0.935`**.
  - `data-hall-mep-routing-offset`: Neon **`0.949`** (`$3.65`); `gpt-6-astra` **`0.000` → `0.964`** (`25.7m`, cleared 14 live busway clashes); `grok-4.7` **`0.000` → `0.981`**.

### 3. Don't Break the Prompt Cache
Trimming older tool outputs mid-run looks helpful on paper, but editing earlier messages breaks the provider's prefix cache and makes the next turn re-send the entire prompt at full price (~9–20× higher cost). Skipping trims once cache hits (`>= 50%` over `20k+` tokens) are active and scaling our `chars / 4` compaction trigger by actual provider `prompt_tokens` holds **75–89% cache hit rates**, cutting Neon spend from `$18.13/task` to **`$5.97/task`**.

### 4. Pre-Finish Gates & Schema Checks
- **Stopping one turn too soon (`DoneRule`):** When `DoneRule` force-ended runs after 6 grace turns, Gemini 4 Neon scored **`1.000`** on `data-center-site-model` and `backfeed-energization-reply`, but got killed at Turn 37 on `heat-rejection` right before optimization (**`0.000`**). Making the signal advisory (`FINISH_GRACE_TURNS=0`) lifted Neon's score to **`0.364`** (and **`0.386`** with `28/28` families earlier).
- **Connected-app (MCP) grouping & finish gate:** When tasks expose 300+ flat `apps__*` tools across mail, Nextcloud, Wiki.js, and issue trackers, models overlooked unindexed apps (`0` mail/Nextcloud calls on `permission-to-operate-memo`, `0.068`). Grouping the prompt catalog by app and adding a once-only `unread_apps_refusal()` gate helped push Neon to **`0.727`** (`+0.659`).
- **Short final answers:** Refusing tiny final summaries (`< 1,200` chars) expanded Neon's `backfeed` final memo from `641` to `9,274` chars (`1.000` on final run).
- **JSON value-type & packed-cell checks:** Flagging semicolon-packed spreadsheet cells raised register precision; adding `_json_shape()` (`dict` vs. `list` vs. scalar) rescued `seismic-diaphragm-shear` from **`0.000`** (`ERR_EXEC` from a scalar vs. `dict` field) to **`0.234`** (Grok) / **`0.212`** (Neon).

### What Didn't Work (Reverted)
- **Fixed turn limits on fast models:** An 85-turn cap ended `gemini-3.8-flash` in **8.5 minutes** with a turn-14 placeholder (`0.000`) → replaced with token ceilings.
- **Strict rebuild locks without snapshots (`T-040`):** Pausing reads without backups forced Qwen to overwrite working deliverables with 100-byte stubs (`0.193 → 0.000`) → reverted in favor of `Keeper` snapshots + content-hash shrink guards.
- **Aggressive register-coverage finish gates:** Adding a finish refusal on uncited documents pushed Grok on `wind-diaphragm-shear` to stuff **14 irrelevant OSHA erection distractor rules** (`29 CFR 1926.757`) into `constraint_register.xlsx`, dropping precision from `1.000 → 0.667` and score from `0.183 → 0.141` → immediately reverted before locking for Neon (`0` crashes, `0` zeros).

---

## 3. Results and Cost

![Figure 2: Cost-Score Pareto Frontier](figures/fig2_pareto_kaggle.png)

![Figure 3: The Harness Effect — Published Ranges, Ablation Jumps, and Domain Gains](figures/fig3_breakdown_kaggle.png)

| System / Baseline | Model | Tasks Scored | Mean Score | Cost / Task | Notes |
|---|---|---|---|---|---|
| **Ours — Final Entry** | **`google-cloud/gemini-4-neon`** | **29 / 29** | **`0.543`** | **`$5.97`** | **`3.04×` cheaper than #1; 0 crashes, 0 zeros; 3× `1.000`, 8× `>= 0.80`** |
| Official Benchmark #1 | Gemini 4 Neon (`hermes`) | 29 / 56 | 0.525 | $18.13 | Published baseline |
| Official Benchmark #2 | Claude Opus 5.5 (`openhands`) | 29 / 56 | 0.486 | $14.87 | Published baseline |
| Official Benchmark #3 | Gemini 4 Carbon (`agy`) | 29 / 56 | 0.468 | $7.16 | Published baseline |
| **Ours — Cross-Model** | **`grok-4.7`** | **29 / 29** | **`0.434`** | **`$4.22`** | **`+44%` score at `47%` lower cost vs. official Grok baseline** |
| Official Baseline | Grok 4.7 (`pi`) | 29 / 56 | 0.302 | $8.01 | Published baseline |
| Official Baseline | Gemini 3.8 Flash (`openhands`) | 29 / 56 | 0.282 | $3.21 | Published baseline |
| Stage 2 Prize Floor | — | — | 0.138 | — | Minimum qualifying score (`3.93×` below our Neon entry) |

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

Remaining headroom is concentrated in dense structural `checks` packages (`0.212–0.314` when a single hard constraint misses `G=0` and caps the score at `<= 0.40`, even with strong continuous cost optimization).

---

## 4. Clean Code & Reproducibility

- **Clean layout:** `submission.yaml`, `serve.py`, pinned `requirements.txt` (including `ifcopenshell==0.8.4.post1` and `pytest==9.2.0` required at runtime by `ifcopenshell.validate`), modular `harness/` helpers, 4 deliverable format skills (`harness/skills/`), and all 29 exported `artifacts/`.
- **Fair play & zero task leakage:** Automated offline test `T-024` (`tools/tests/test_harness_offline.py`) scans every Python file to verify zero dev-task names or domain hints exist, and every auxiliary call uses only the declared `MODEL_NAME`.
- **Reproduce & verify locally:**
  ```bash
  uv run python -m kit validate ../ple-harness
  uv run python -m kit check ../ple-harness --env-file local.env
  uv run python eval/run.py ../ple-harness --env-file local.env
  ```
