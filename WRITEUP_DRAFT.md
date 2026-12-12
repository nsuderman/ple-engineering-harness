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
1. **Upfront project intake (Turn 0):** Water-fill requirement sweep (`reqsweep.py`) plus full-text extraction from every PDF, Word doc, spreadsheet, CAD drawing, email, and connected app before designing.
2. **Live 3-layer physical QA:** Run 3D IFC geometry checks, `ForensicVerifier` audits (`verifier.py`), JSON type checks, register checks, and placeholder scans inside the serve container whenever deliverables change—even when the task container lacks CAD libraries.
3. **Prefix-cache & upload discipline:** Leaving earlier history untouched preserves provider prefix caching (**69–79% cache hits** across sweeps), while `@file_base64:`/`@file_text:` MCP hydration and `APITimeoutError` step-down caps prevent multi-minute binary upload stalls.
4. **Protect passing work until exit:** Snapshot passing deliverables (`Keeper`), enforce `PE Review` + scoped memo epistemic/disposition checks (`review.py`, `guardrails.py`), and auto-build missing `.zip` files (`safety_net.py`).

Across all **29 public dev tasks**, **`google-cloud/gemini-4-neon`** scored **`0.5824` mean** (`0.527` median, `$9.55/task`, `$277.08` total, `56.4 min` median, **0 crashes, 0 zeros**)—up **`+0.040`** over `v1.0.0` (`0.543`), beating the `#1` official Neon baseline (`0.525 @ $18.13`) by **`+0.057`** at **`1.90×` lower cost**, and **`4.22×`** above the `0.138` prize floor. On **`grok-4.7`**, the core harness scored **`0.434` (`$4.22/task`, 29/29, 0 zeros)** vs. **`0.302` (`$8.01`)** baseline (**`+44%` score, `47%` lower cost**).

---

## 1. How the Harness Works

*[Upload `fig1_architecture_kaggle.png` — Two-Container Architecture (Serve Container vs. Isolated Task Container) — to Kaggle Media Gallery and embed here]*

One continuous agent runs inside `serve.py` across **two isolated containers** over `TaskBridge`: heavy CAD/BIM and document libraries (`ifcopenshell`, `PyMuPDF`, `python-docx`, `Pillow`, `pytest`) live in the serve container (`2 CPU`, `4 GB` RAM, read-only root), while stdlib intake scripts keep `/app/` clean.

- **Turn-0 Vault & Water-Fill Extractor (`vault.py`, `fulltext.py`, `readers.py`, `reqsweep.py`):** Stdlib readers parse PDFs, `.docx`, `.xlsx/.xls`, `.dxf`, `.eml`, `.ics`, `.pptx`, `.step/.ifc`, and FreeCAD files into `/tmp/_ple_vault/`, building `DOSSIER.md`, flagging CAD PDFs for vision, grouping 300+ MCP tools by app family, extracting normative clauses into `REQUIREMENTS.md`, and indexing active vs. superseded docs.
- **1-Turn Vision, Word & MCP Hydration (`images.py`, `docx_writer.py`, `serve.py`):** `view_image` injects PDF zoom crops (`region=[x0,y0,x1,y1]`) into **the next turn only**. `write_docx` compiles clean `.docx` files while keeping Markdown sources. Recursive `_hydrate_mcp_args()` substitutes `@file_base64:<path>` and `@file_text:<path>` at dispatch time, preventing binary upload timeouts.
- **3-Layer Live Physical QA (`checker.py`, `verifier.py`, `deliverables.py`):** Runs `check_deliverables.py`, format-generic checks, and an independent `ForensicVerifier` (`verifier.py`): full IFC4 EXPRESS rules (`express_rules=True`), serve-side 3D mesh BVH clash checks, semicolon-packed Excel checks, recursive JSON key/value-type checks (`_json_shape`), standalone Python import checks, and placeholder scans (`TODO`, stubs).
- **`PE Review`, Boards & Backups (`review.py`, `stop_rule.py`, `guardrails.py`, `keeper.py`, `safety_net.py`):** Every 10 turns, tool-free checks track prompt coverage (`MET / PARTIAL / MISSING`). `PE Review` and `ForensicVerifier` enforce scoped memo epistemic/disposition checks (grounded calcs, no unverified sign-offs) alongside single finish gates (`unread_docs`, `unread_apps`, thin memos). `ProgressStop` uses a `12M`-token ceiling, `Keeper` restores passing/peak snapshots on late regressions, and `safety_net.py` rebuilds stale `.zip` archives on exit.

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
- **Results:** `data-hall-mep-routing`: Neon **`0.923`** (`v2`), Grok **`0.935`**. `data-hall-mep-routing-offset`: Neon **`0.947`** (`v2`; `0.949` `v1`), `gpt-6-astra` **`0.000 → 0.964`** (`25.7m`, cleared 14 busway clashes), `grok-4.7` **`0.000 → 0.981`**.

### 3. `v2.0.2`: 3-Layer Defense-in-Depth, `@file_base64:` Hydration & Surgical Parity
- **3-Layer QA (`20d5433` → `13207d9`):** Coupling `ForensicVerifier` (`verifier.py`) with `PE Review` (`review.py`) and scoped memo epistemic/disposition checks lifted `rubric` tasks **`0.559 → 0.661` (`+0.102`)**, `checks-judge` **`0.458 → 0.643` (`+0.185`)**, and Civil **`0.485 → 0.654` (`+0.169`)** — including `footing-settlement-verification` (`0.307 → 1.000`), `foundation-strategy` (`0.238 → 0.829`), `pre-application-capacity-response` (`0.231 → 0.718` Neon; `0.256 → 0.949` Grok), and `shoring-design-verification` (`0.303 → 0.762`).
- **`@file_base64:` MCP hydration & timeout cap (`cc11e6b`):** Streaming `36k` base64 chars through tool arguments on Nextcloud uploads caused `APITimeoutError` loops (`~50m`). Generic `_hydrate_mcp_args()` file substitution cut `pre-application-capacity-response` to `0` timeouts and exact byte-for-byte uploads.
- **Prefix-cache & pre-finish gates:** Preserving history during active hits sustained **69–79% cache hits**, advisory `DoneRule` (`FINISH_GRACE_TURNS=0`) lifted iterative solves (`heat-rejection`: `0.364` `v1` → `0.386` `v2`), and `_json_shape` checks rescued `seismic-diaphragm-shear` (`0.212 → 0.318` Neon `v2`).

### What Didn't Work (Reverted)
- **Heavy prompt packs & fixed caps:** Multi-paragraph prompt ablations caused regressions across `checks` tasks; fixed 85-turn caps stopped Flash in `8.5m` (`0.000`); aggressive register gates forced distractor padding (`wind`: `0.183 → 0.141`). Surgical verification parity beat heavy prompt bloat.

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

- **Changes that helped every model:** The lean single-agent loop, prefix-cache preservation (`69.4%–79.1%` cache hits), Turn-0 full-text indexing, `Keeper` backups, JSON type checks (`0.000 → 0.234` Grok / `0.318` Neon `v2` on `seismic`), `@file_base64:` MCP hydration, and 3D BVH + EXPRESS verification (`data-hall-mep-routing-offset`: `0.947–0.949` Neon, `0.964` GPT-6 Astra, `0.981` Grok 4.7) yielded **`0` crashes and `0` zeros across all 29 tasks** on every full sweep.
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
