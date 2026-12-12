# Built Like an Engineering Office: A Lean, Self-Verifying Harness for Physical Engineering

## Submission Metadata
- **Committed Single Target (`submission.yaml`):** `google-cloud/gemini-4-neon` (`HARNESS_EFFORT: "high"`, `COMPACT_AT_TOKENS: "120000"`)
- **GitHub Repository:** `https://github.com/nsuderman/ple-engineering-harness`
- **40-Char Commit SHA (`git rev-parse HEAD`):** `d5240f9f0a4233c029aaf40b93d2be7e7bd9d35a`
- **Media Gallery Images:** `cover_kaggle.png` · `fig1_architecture_kaggle.png` · `fig2_pareto_kaggle.png` · `fig3_breakdown_kaggle.png`

---

## Summary

A frontier LLM dropped cold into a 40-file physical-engineering folder acts like a talented junior engineer working without an office QA process. It rarely fails on the math—instead, it misses a revision buried in an email, ships a 3D IFC model with a sub-millimeter pipe clash, overwrites working work late in the run, or burns tokens across subagents. In PLE, breaking even one hard rule drops the whole optimization score to **zero** (`0.4 p + 0.6 G O'`, where `G = 0`).

I built a **single-agent harness (`v2.0.2`)** (`~12.7k` custom Python LOC; `14.2k` total with `taskbridge.py`, zero task-specific rules) around four office habits:
1. **Turn-0 intake:** Run a full-folder requirement sweep (`reqsweep.py`) and extract text from every PDF, Office doc, CAD file, email, and app before designing.
2. **Live file & geometry QA:** Run 3D IFC checks, independent audits (`verifier.py`), JSON type checks, and placeholder scans whenever output files change—even when the task container lacks CAD libraries.
3. **Cache & upload discipline:** Keeping earlier history intact preserves provider prefix caching (**69–79% hits**), while local file substitution (`_hydrate_mcp_args()`) and a 3-try timeout cap eliminate upload stalls.
4. **Protect passing work until exit:** Snapshot passing files (`Keeper`), verify claims against sources (`review.py`, `guardrails.py`), and rebuild missing `.zip` files on exit (`safety_net.py`).

Across all **29 public dev tasks**, **`google-cloud/gemini-4-neon`** scored **`0.5824` mean** (`0.527` median, `$9.55/task`, `$277.08` total, `56.4 min` median, **0 crashes, 0 zeros**)—up **`+0.040`** over `v1.0.0` (`0.543`), beating the `#1` official Neon baseline (`0.525 @ $18.13`) by **`+0.057`** at **`1.90×` lower cost**, and **`4.22×`** above the `0.138` prize floor. On **`grok-4.7`**, the core harness scored **`0.434` (`$4.22/task`, 29/29, 0 zeros)** vs. **`0.302` (`$8.01`)** baseline (**`+44%` score, `47%` lower cost**).

---

## 1. How the Harness Works

*[Upload `fig1_architecture_kaggle.png` — Two-Container Architecture (Serve Container vs. Isolated Task Container) — to Kaggle Media Gallery and embed here]*

One continuous agent runs inside `serve.py` across **two isolated containers** over `TaskBridge`: heavy CAD/BIM and document libraries (`ifcopenshell`, `PyMuPDF`, `python-docx`, `Pillow`, `pytest`) live in the serve container (`2 CPU`, `4 GB` RAM, read-only root), while stdlib intake scripts keep `/app/` clean.

- **Turn-0 Intake (`vault.py`, `fulltext.py`, `readers.py`, `reqsweep.py`):** Stdlib parsers index PDF, `.docx`, `.xlsx/.xls`, `.dxf`, `.eml`, `.ics`, `.pptx`, `.step/.ifc`, and FreeCAD files into `/tmp/_ple_vault/` (`DOSSIER.md`, `REQUIREMENTS.md`), flag CAD PDFs for vision, and group 300+ MCP tools by app family.
- **Vision, Word & MCP File Substitution (`images.py`, `docx_writer.py`, `serve.py`):** `view_image` injects PDF zoom crops into **the next turn only**. `write_docx` builds `.docx` outputs from Markdown. `_hydrate_mcp_args()` swaps `@file_base64:<path>` and `@file_text:<path>` locally on upload.
- **Live QA & Finish Guards (`checker.py`, `verifier.py`, `review.py`, `keeper.py`, `safety_net.py`):** Runs `check_deliverables.py`, IFC4 EXPRESS (`express_rules=True`), 3D mesh collision checks, Excel/JSON (`_json_shape`) checks, and an independent audit (`verifier.py`). Every 10 turns, tool-free boards track requirements; final review blocks unverified sign-off or unread docs/apps, `Keeper` restores backups after regressions, and `safety_net.py` rebuilds stale `.zip`s on a `12M`-token budget.

---

## 2. What Broke and How I Fixed It

Every change came from reading failed run logs—testing locally on **Qwen 4 FP8** first, then verifying across **`grok-4.7`**, **`gpt-6-astra`**, **`gemini-3.8-flash`**, and **`gemini-4-neon`**.

### 1. Multi-Agent Handoffs Burned Tokens Without Fixing Files (`heat-rejection`, Qwen 4 FP8)
- **Problem:** Splitting work across planner, drafter, refiner, and LLM auditor subagents scored **`0.193`** in `96m` (**6.16M input tokens**)—the turn-49 auditor burned 2.7M tokens without editing files. Stripping down too far (`lean` v1, 48k compaction, no draft nudge) stalled at **`0.000`** (`46m`, 58 read-only turns).
- **Fix:** One continuous loop with a turn-20 draft nudge and 96k compaction hit **`0.243`** in **`38m`** (**3.06M tokens**). Deleting `~3,800` lines (`~21%`) of subagent code lifted Grok's mean score by **`+0.025`**.

### 2. Box Checks Missed Sub-Millimeter 3D Clashes (`0.000 → 0.981`)
- **Problem:** A `>2 mm` bounding-box check missed `0.5–1.0 mm` pipe overlaps, corner wall overlaps (`Wall-05 × Wall-04`), `0 mm` equipment touches (`TERMINATION-CRAH-04 × CHW-006`), `1,390` missing-context entities, and `302` bad 2D curves.
- **Fix:** Strict schema checks (`ifcopenshell.validate(..., express_rules=True)`) and 3D mesh collision checks (`ifcopenshell.geom.tree().clash_collision_many`) caught all defects live with zero false positives: `data-hall-mep-routing` hit **`0.923`** (Neon) / **`0.935`** (Grok); `data-hall-mep-routing-offset` climbed **`0.000 → 0.947`** (Neon), **`0.964`** (`gpt-6-astra`), and **`0.981`** (`grok-4.7`).

### 3. Memos Sounded Confident While Contradicting Calculations (`v1 → v2.0.2`)
- **Problem:** Agents shipped polished approval memos built on unverified inputs, missed email conflicts, or failed checks.
- **Fix:** Pairing an independent deliverable audit (`verifier.py`) with a final review (`review.py`) that checks numbers against source files and blocks premature sign-off raised `rubric` **`0.559 → 0.661` (`+0.102`)**, `checks-judge` **`0.458 → 0.643` (`+0.185`)**, and Civil **`0.485 → 0.654` (`+0.169`)**—lifting `footing-settlement` (`0.307 → 1.000`), `foundation-strategy` (`0.238 → 0.829`), `pre-app-capacity` (`0.231 → 0.718` Neon; `0.256 → 0.949` Grok), and `shoring` (`0.303 → 0.762`).

### 4. Base64 Uploads Over MCP Caused 50-Minute Timeout Loops (`cc11e6b`)
- **Problem:** Writing `36,000+` base64 chars inside JSON tool arguments for a 54 KB Nextcloud upload exceeded HTTP read timeouts and looped ~50m.
- **Fix:** `_hydrate_mcp_args()` lets the model pass `@file_base64:<path>` or `@file_text:<path>` while `serve.py` reads the file locally, plus a 3-try timeout cap (`no_think` fallback)—yielding **`0` timeouts** and exact byte-for-byte uploads.

### 5. Cache Stability, Soft Stop Rules & JSON Checks
- Preserving earlier messages kept **69–79% cache hit rates**; disabling hard board cutoffs (`FINISH_GRACE_TURNS=0`) kept iterative solves running (`heat-rejection`: `0.000 → 0.364` `v1` → `0.386` `v2`); and `_json_shape` type checks caught broken outputs (`seismic`: `0.000 → 0.234` Grok, `0.212 → 0.318` Neon `v2`).

### What Didn't Work (Reverted)
- Long prompt additions regressed strict `checks` tasks; 85-turn limits killed Flash in `8.5m` (`0.000`); strict checklist gates forced distractor padding on `wind-diaphragm-shear` (`0.183 → 0.141`). Targeted verification checks beat heavy prompting.

---

## 3. Cross-Model Generalization, Results & Cost

*[Upload `fig2_pareto_kaggle.png` (Score vs. Cost Pareto Frontier) and `fig3_breakdown_kaggle.png` (Figure 3 — The Harness Effect) to Kaggle Media Gallery and embed here]*

### Full 29-Task Dev Comparison Across Model Families

| Model (Family) | Dev Tasks | Mean / Median | Avg Input (Cache %) | Avg Output | Cost / Task (Total) | Median Time | Crashes / Zeros |
|---|---:|---:|---:|---:|---:|---:|---:|
| **`google-cloud/gemini-4-neon` (`v2.0.2`)** (**Submitted**) | **29 / 29** | **`0.582` / `0.527`** | `5.88M` (`69.4%`) | `237.0k` | **`$9.55`** (`$277.08`) | `56.4 min` | **`0` / `0`** |
| `google-cloud/gemini-4-neon` (`v1.0.0` baseline) | 29 / 29 | `0.543` / `0.429` | `4.47M` (`79.1%`) | `175.7k` | `$5.97` (`$173.08`) | `30.7 min` | `0` / `0` |
| `grok-4.7` (xAI — Cross-Family Validation) | 29 / 29 | `0.434` / `0.307` | `4.64M` (`78.3%`) | `63.9k` | `$4.22` (`$122.26`) | `32.9 min` | `0` / `0` |

Targeted cross-family checks also verified open-weight **Qwen 4 FP8** (Alibaba, local ablations), **`gpt-6-astra`** (OpenAI, `0.000 → 0.964` on MEP Offset), and **`gemini-3.8-flash`**.

- **Changes that helped every model:** The lean single-agent loop, prefix-cache preservation (`69.4%–79.1%` cache hits), Turn-0 full-text indexing, `Keeper` backups, JSON type checks (`0.000 → 0.234` Grok / `0.318` Neon `v2` on `seismic`), local `@file_base64:` MCP file substitution, and 3D mesh + EXPRESS verification (`data-hall-mep-routing-offset`: `0.947–0.949` Neon, `0.964` GPT-6 Astra, `0.981` Grok 4.7) yielded **`0` crashes and `0` zeros across all 29 tasks** on every full sweep.
- **How `v2.0.2` and model choice shift accuracy vs. cost:** Compared to `v1.0.0`, `v2.0.2` spends more tokens in thorough audit/verification turns (`4.47M → 5.88M` in, `$5.97 → $9.55/task`), buying **`+0.040` overall** (`+0.102` `rubric`, `+0.185` `checks-judge`, `+0.169` Civil) and lifting Neon from `0.543` to **`0.582`** (`+0.057` over `#1` at `1.90×` lower cost). Against `grok-4.7` (`$4.22`), Neon delivers **`+0.148`** higher mean score. I commit **`google-cloud/gemini-4-neon`** (`submission.yaml` @ `d5240f9f0a4233c029aaf40b93d2be7e7bd9d35a`).

### Published Leaderboard & 29-Task Profile

| System / Baseline | Model | Eval Split | Mean Score | Cost / Task | Notes |
|---|---|---|---|---|---|
| **Final Entry (`v2.0.2`)** | **`google-cloud/gemini-4-neon`** | **29 public dev (29/29 scored)** | **`0.582`** | **`$9.55`** | **`+0.057` over #1 at `1.90×` lower cost; 0 crashes, 0 zeros; 3× `1.000`, 16× `>= 0.50`** |
| Harness Baseline (`v1.0.0`) | `google-cloud/gemini-4-neon` | 29 public dev (29/29 scored) | `0.543` | `$5.97` | `3.04×` cheaper than #1; 0 crashes, 0 zeros |
| Official Benchmark #1 | Gemini 4 Neon (`hermes`) | 56 hidden test (`ple-bench.com`) | 0.525 | $18.13 | Published baseline |
| Official Benchmark #2 | Claude Opus 5.5 (`openhands`) | 56 hidden test (`ple-bench.com`) | 0.486 | $14.87 | Published baseline |
| Official Benchmark #3 | Gemini 4 Carbon (`agy`) | 56 hidden test (`ple-bench.com`) | 0.468 | $7.16 | Published baseline |
| **Cross-Model Validation** | **`grok-4.7`** | **29 public dev (29/29 scored)** | **`0.434`** | **`$4.22`** | **`+44%` score, `47%` lower cost vs. official Grok baseline** |
| Official Baseline | Grok 4.7 (`pi`) | 56 hidden test (`ple-bench.com`) | 0.302 | $8.01 | Published baseline |
| Official Baseline | Gemini 3.8 Flash (`openhands`) | 56 hidden test (`ple-bench.com`) | 0.282 | $3.21 | Published baseline |
| Stage 2 Prize Floor | — | 56 hidden test (`ple-bench.com`) | 0.138 | — | Minimum qualifying score (`4.22×` below this Neon entry) |

*Submitted runs are measured on the 29-task public dev set; published baselines reflect the 56-task hidden test leaderboard on `ple-bench.com`.*

| Domain / Grading Slice (29 Dev Tasks) | Count | Neon v2.0.2 Mean | Neon Avg Cost | Grok 4.7 Mean |
|---|---:|---:|---:|---:|
| **Civil / Mechanical / Electrical / Structural** | 9 / 7 / 9 / 4 | `0.654 / 0.621 / 0.616 / 0.278` | `$8.26 / $8.17 / $10.96 / $11.73` | `0.487 / 0.581 / 0.361 / 0.223` |
| **Grading: `rubric` / `checks-judge` / `checks`** | 14 / 3 / 12 | `0.661 / 0.643 / 0.475` | `$6.90 / $12.07 / $12.02` | `0.440 / 0.448 / 0.424` |

---

## 4. Clean Code & Reproducibility

- **Repository layout:** `submission.yaml`, `serve.py`, `taskbridge.py`, pinned `requirements.txt` (`ifcopenshell==0.8.4.post1`, `pytest==9.2.0`), modular `harness/`, 4 format skills (`harness/skills/`), and all 29 exported `artifacts/`.
- **Fair play & zero leakage:** Zero task-name branching, zero hardcoded domain values, zero grader inspection, zero API keys/private endpoints, and all LLM calls use only `MODEL_NAME` (`google-cloud/gemini-4-neon`).
- **Verify locally (from `ple/`):**
  ```bash
  uv run python -m kit validate ../ple-harness
  uv run python -m kit artifacts ../ple-harness
  uv run python -m kit check ../ple-harness --env-file local.env
  uv run python eval/run.py ../ple-harness --env-file local.env
  ```

### Citation
```bibtex
@misc{han2026ple,
  title         = {{PLE}: Physical-Engineering's Last Exam},
  author        = {Rujun Han and Yufan Zhuang and Arijit Ray and Han Yu and
                   Zhongying CuiZhu and George Lee and Yifei Ming and Binz Roy and
                   Varun Sakalkar and Vishy Tirumalashetty and Burak Gokturk and
                   Tomas Pfister and Chen-Yu Lee},
  year          = {2026},
  eprint        = {2610.30537},
  archivePrefix = {arXiv},
  primaryClass  = {cs.AI},
  url           = {https://arxiv.org/abs/2610.30537}
}
```
