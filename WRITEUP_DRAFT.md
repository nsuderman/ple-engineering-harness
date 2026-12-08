# Built Like an Engineering Office: A Lean, Self-Verifying Harness for Physical Engineering

## Submission Metadata
- **Committed Single Target (`submission.yaml`):** `google-cloud/gemini-4-neon` (`HARNESS_EFFORT: "high"`, `COMPACT_AT_TOKENS: "120000"`)
- **GitHub Repository:** `https://github.com/nsuderman/ple-engineering-harness`
- **40-Char Commit SHA (`git rev-parse HEAD`):** `f35f6be72d8ed1a49ac7da39e1b65e351ae0dcf8`
- **Media Gallery Images:** `cover_kaggle.png` · `fig1_architecture_kaggle.png` · `fig2_pareto_kaggle.png` · `fig3_breakdown_kaggle.png`

---

## Summary

A frontier LLM dropped cold into a 40-file physical-engineering folder acts like a talented junior engineer working without an office QA process. It rarely fails on the math—instead, it misses a revision buried in an email, ships a 3D IFC model with a sub-millimeter pipe clash, overwrites working work late in the run, or burns tokens across subagents. In PLE, breaking even one hard rule drops the whole optimization score to **zero** (`0.4 p + 0.6 G O'`, where `G = 0`).

I built a **single-agent harness** (`~11.3k` custom Python LOC; `12.8k` total with `taskbridge.py`, zero task-specific rules) around four office habits:
1. **Upfront project intake (Turn 0):** Pull full text from every PDF, Word doc, spreadsheet, CAD drawing, email, and connected app before designing.
2. **Live physical QA on real files:** Run 3D IFC geometry checks, JSON type checks, register checks, and placeholder scans inside the serve container whenever deliverables change—even when the task container lacks CAD libraries.
3. **Prefix-cache discipline:** Rewriting earlier messages breaks the provider cache and forces full-price re-ingestion. Leaving history untouched sustains **78–79% mean cache hits** across models and cuts spend ~`3×`.
4. **Protect passing work until exit:** Snapshot passing deliverables (`Keeper`), verify prompt coverage before exit (`review.py`, `guardrails.py`), and auto-build missing `.zip` files (`safety_net.py`).

Across all **29 public dev tasks**, **`google-cloud/gemini-4-neon`** scored **`0.543` mean** (`$5.97/task`, `$173.08` total, `30.7 min` median, **0 crashes, 0 zeros**)—beating the `#1` official Neon baseline (`0.525 @ $18.13/task`) at **`3.04×` lower cost** and clearing the `0.138` prize floor by **`3.93×`**. On **`grok-4.7`**, the identical harness scored **`0.434` (`$4.22/task`, 29/29 dev, 0 zeros)** vs. the official Grok baseline of **`0.302` (`$8.01/task`)** (**`+44%` score at `47%` lower cost**).

---

## 1. How the Harness Works

*[Upload `fig1_architecture_kaggle.png` — Two-Container Architecture (Serve Container vs. Isolated Task Container) — to Kaggle Media Gallery and embed here]*

One continuous agent runs inside `serve.py` across **two isolated containers** over `TaskBridge`: heavy CAD/BIM and document libraries (`ifcopenshell`, `PyMuPDF`, `python-docx`, `Pillow`, `pytest`) live in the serve container (`2 CPU`, `4 GB` RAM, read-only root), while stdlib intake scripts keep `/app/` clean.

- **Turn-0 Project Vault (`vault.py`, `fulltext.py`, `readers.py`, `reqsweep.py`):** Before Turn 1, stdlib readers extract full text from PDFs, `.docx`, `.xlsx/.xls`, `.dxf`, `.eml`, `.ics`, `.pptx`, `.step/.ifc`, and FreeCAD files into `/tmp/_ple_vault/`. They build `DOSSIER.md`, flag vector CAD PDFs needing vision, group 300+ MCP tools by app family (`mail`, `Nextcloud`, `Wiki.js`, `Redmine`), extract normative clauses into `REQUIREMENTS.md`, and index active vs. superseded docs for `clause_search` and `vault_search`.
- **1-Turn Vision & Word Authoring (`images.py`, `docx_writer.py`):** `view_image` renders PDF zoom crops (`region=[x0,y0,x1,y1]`) into **the next turn only**, keeping history lean and text-only. `write_docx` builds clean `.docx` files while retaining an editable Markdown source.
- **Live Physical QA (`checker.py`, `deliverables.py`):** Runs `check_deliverables.py` plus automatic checks: full IFC4 EXPRESS rules (`express_rules=True`), serve-side 3D mesh BVH clash checks, semicolon-packed Excel checks, recursive JSON key/value-type checks (`_json_shape`), standalone Python import checks, and placeholder scans (`TODO`, stubs).
- **Boards, Gates & Backups (`review.py`, `stop_rule.py`, `guardrails.py`, `keeper.py`, `safety_net.py`):** Every 10 turns, tool-free checks track prompt coverage (`MET / PARTIAL / MISSING`). One-time finish gates catch unread docs, unvisited MCP apps, or thin final memos (`< 1,200` chars). `ProgressStop` uses a `12M`-token ceiling, `Keeper` restores passing/peak snapshots on late regressions, and `safety_net.py` rebuilds stale `.zip` archives on exit.

---

## 2. What Broke and How I Fixed It

Fixes came from failure-log postmortems—fuzzing locally on **Qwen 4 FP8** first, then validating across **`grok-4.7`**, **`gpt-6-astra`**, **`gemini-3.8-flash`**, and **`gemini-4-neon`**.

### 1. One Lean Loop Beat Multi-Agent Pipelines (`heat-rejection`, Qwen 4 FP8)
- **Legacy multi-agent** (contract → draft → refine → LLM auditors): **`0.193`**, 96m, **6.16M input tokens** (turn-49 auditor burned 2.7M tokens without rebuilding).
- **Early single-agent (`lean` v1)** without build nudge + 48k compaction: **`0.000`**, 46m, 3.71M tokens (58 read-only turns).
- **Single-agent + turn-20 `BUILD NOW` nudge + 96k compaction (`lean` v2):** **`0.243`**, **38m**, **3.06M tokens** — higher score in half the tokens and `2.5×` less time. Deleting `~3,800` lines (`~21%`) of subagent scaffolding raised Grok mean scores by `+0.025`.

### 2. Live 3D BVH Clash Checking Took Offset MEP Routing From `0.000` to `0.981`
1. **Hidden EXPRESS bugs:** Enabling `ifcopenshell.validate(..., express_rules=True)` caught `1,390` missing-context entities and `302` 2D-curve violations (`ERR_VALIDATE`) mid-run.
2. **Sub-millimeter clashes & 3D BVH (`610b8b3`):** A `>2 mm` box check missed `0.5–1.0 mm` pipe overlaps, corner wall overlaps (`Wall-05 × Wall-04`), and `0 mm` equipment touches (`TERMINATION-CRAH-04 × CHW-006`). Running full-model 3D mesh BVH (`ifcopenshell.geom.tree().clash_collision_many`) caught all defects live with zero false positives (`0.928` and `1.000` baselines).
- **Results:** `data-hall-mep-routing`: Neon **`0.000 → 0.921`** (`18.5m`, `$2.75`), Grok **`0.935`**. `data-hall-mep-routing-offset`: Neon **`0.949`** (`$3.65`), `gpt-6-astra` **`0.000 → 0.964`** (`25.7m`, cleared 14 busway clashes), `grok-4.7` **`0.000 → 0.981`**.

### 3. Prefix-Cache Preservation & Pre-Finish Gates
- **Prefix cache:** Skipping mid-run prefix trims during active hits (`>= 50%` over `20k+` tokens) and scaling compaction by `prompt_tokens` held **78–79% cache hit rates**, cutting Neon spend to **`$5.97/task`**.
- **Advisory `DoneRule` (`FINISH_GRACE_TURNS=0`):** Hard stops cut Neon off at Turn 37 on `heat-rejection` (`0.000` → **`0.364`** advisory; `0.386` earlier) while still scoring `1.000` on `data-center-site-model` and `backfeed-energization-reply`.
- **MCP app grouping & schema checks:** Grouping 300+ `apps__*` tools + `unread_apps_refusal()` lifted `permission-to-operate-memo` from **`0.068 → 0.727`**. Refusing `< 1,200`-char final memos raised `backfeed` to `1.000`; `_json_shape` value-type checks rescued `seismic-diaphragm-shear` (`0.000 → 0.234` Grok / **`0.212`** Neon).

### What Didn't Work (Reverted)
- **Fixed 85-turn cap:** Stopped `gemini-3.8-flash` in `8.5m` with a turn-14 stub (`0.000`) → replaced by token ceilings.
- **Rebuild locks without backups:** Forced Qwen to overwrite working files with 100-byte stubs (`0.193 → 0.000`) → replaced by `Keeper` snapshots.
- **Aggressive register-coverage gate:** Forced Grok on `wind-diaphragm-shear` to pad 14 distractor OSHA rules (`29 CFR 1926.757`), dropping precision `1.000 → 0.667` and score `0.183 → 0.141` → reverted before locking for Neon.

---

## 3. Cross-Model Generalization, Results & Cost

*[Upload `fig2_pareto_kaggle.png` (Score vs. Cost Pareto Frontier) and `fig3_breakdown_kaggle.png` (Figure 3 — The Harness Effect) to Kaggle Media Gallery and embed here]*

### Full 29-Task Dev Comparison Across Model Families

| Model (Family) | Dev Tasks | Mean / Median | Avg Input (Cache %) | Avg Output | Cost / Task (Total) | Median Time | Crashes / Zeros |
|---|---:|---:|---:|---:|---:|---:|---:|
| **`google-cloud/gemini-4-neon`** (Google — **Submitted Target**) | **29 / 29** | **`0.543` / `0.429`** | `4.47M` (`79.1%`) | `175.7k` | **`$5.97`** (`$173.08`) | `30.7 min` | **`0` / `0`** |
| **`grok-4.7`** (xAI — Cross-Family Validation) | **29 / 29** | **`0.434` / `0.307`** | `4.64M` (`78.3%`) | `63.9k` | **`$4.22`** (`$122.26`) | `32.9 min` | **`0` / `0`** |
| **Model Shift (`grok-4.7 → gemini-4-neon`)** | — | **`+0.109` / `+0.122`** | `-0.17M` (`+0.8 pp`) | **`2.75×`** | **`+$1.75`** (`+41%`) | `-2.2 min` | — |

Targeted cross-family checks also verified open-weight **Qwen 4 FP8** (Alibaba, local ablations), **`gpt-6-astra`** (OpenAI, `0.000 → 0.964` on MEP Offset), and **`gemini-3.8-flash`**.

- **Changes that helped every model:** The lean single-agent loop, prefix-cache preservation (`79.1%` Neon / `78.3%` Grok cache hit rates; halved Qwen input tokens), Turn-0 full-text indexing, `Keeper` backups, JSON type checks (`0.000 → 0.234` Grok / `0.212` Neon on `seismic`), and 3D BVH + EXPRESS verification (`data-hall-mep-routing-offset`: `0.949` Neon, `0.964` GPT-6 Astra, `0.981` Grok 4.7) yielded **`0` crashes and `0` zeros across all 29 tasks** on both full-sweep models.
- **Changes that helped only one model / tier:** The Turn-20 `BUILD NOW` nudge primarily rescued local **Qwen 4 FP8** (`0.000 → 0.243`) from 58-turn read loops; token ceilings replacing 85-turn caps specifically unblocked fast **Gemini 3.8 Flash** runs; advisory `DoneRule` (`FINISH_GRACE_TURNS=0`) lifted iterative optimization on **Gemini 4 Neon** (`heat-rejection`: `0.000 → 0.364`); and MCP app grouping + `unread_apps_refusal()` unlocked **Neon**'s large Electrical jump (`0.678` vs. Grok `0.361`), whereas Grok still under-synthesized multi-app context even after visiting apps.
- **How model choice shifts accuracy and token cost (Committed Target):** On the identical harness, switching from `grok-4.7` to `google-cloud/gemini-4-neon` leaves input volume (`4.64M → 4.47M`) and cache hit rate (`78.3% → 79.1%`) virtually unchanged. Nearly the entire `+$1.75/task` cost delta (`$4.22 → $5.97`) buys **`2.75×` more reasoning/output tokens (`63.9k → 175.7k`)**, yielding **`+0.109` higher mean score** (`+0.317` Electrical, `+0.120` `checks`, `+0.119` `rubric`), while Mechanical (`0.581 → 0.600`) and Civil (`0.487 → 0.485`) are nearly model-invariant. I commit **`google-cloud/gemini-4-neon`** (`submission.yaml` @ `f35f6be72d8ed1a49ac7da39e1b65e351ae0dcf8`) as the single submission target for its accuracy lead at `3.04×` lower cost than the `#1` baseline.

### Published Leaderboard & 29-Task Profile

| System / Baseline | Model | Eval Split | Mean Score | Cost / Task | Notes |
|---|---|---|---|---|---|
| **Final Entry (This Harness)** | **`google-cloud/gemini-4-neon`** | **29 public dev (29/29 scored)** | **`0.543`** | **`$5.97`** | **`3.04×` cheaper than #1; 0 crashes, 0 zeros; 3× `1.000`, 8× `>= 0.80`** |
| Official Benchmark #1 | Gemini 4 Neon (`hermes`) | 56 hidden test (`ple-bench.com`) | 0.525 | $18.13 | Published baseline |
| Official Benchmark #2 | Claude Opus 5.5 (`openhands`) | 56 hidden test (`ple-bench.com`) | 0.486 | $14.87 | Published baseline |
| Official Benchmark #3 | Gemini 4 Carbon (`agy`) | 56 hidden test (`ple-bench.com`) | 0.468 | $7.16 | Published baseline |
| **Cross-Model Validation** | **`grok-4.7`** | **29 public dev (29/29 scored)** | **`0.434`** | **`$4.22`** | **`+44%` score, `47%` lower cost vs. official Grok baseline** |
| Official Baseline | Grok 4.7 (`pi`) | 56 hidden test (`ple-bench.com`) | 0.302 | $8.01 | Published baseline |
| Official Baseline | Gemini 3.8 Flash (`openhands`) | 56 hidden test (`ple-bench.com`) | 0.282 | $3.21 | Published baseline |
| Stage 2 Prize Floor | — | 56 hidden test (`ple-bench.com`) | 0.138 | — | Minimum qualifying score (`3.93×` below this Neon entry) |

*Submitted runs are measured on the 29-task public dev set; published baselines reflect the 56-task hidden test leaderboard on `ple-bench.com`.*

| Domain / Grading Slice (29 Dev Tasks) | Count | Neon Mean | Neon Avg Cost | Grok 4.7 Mean |
|---|---:|---:|---:|---:|
| **Electrical / Mechanical / Civil / Structural** | 9 / 7 / 9 / 4 | `0.678 / 0.600 / 0.485 / 0.269` | `$7.26 / $4.50 / $4.92 / $7.98` | `0.361 / 0.581 / 0.487 / 0.223` |
| **Grading: `rubric` / `checks` / `checks-judge`** | 14 / 12 / 3 | `0.559 / 0.545 / 0.458` | `$4.93 / $6.61 / $8.28` | `0.440 / 0.424 / 0.448` |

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
