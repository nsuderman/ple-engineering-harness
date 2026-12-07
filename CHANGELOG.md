# Changelog

All notable milestones for `ple-engineering-harness` (Stage 1 — Physical-Engineering's Last Exam / PLEBench).

## [1.0.0] — Stage 1 Submission (2026-12-07)

### Benchmark Validation
- **Official `google-cloud/gemini-4-neon` 29/29 dev sweep:** **`0.5428`** (`0.543`) mean score (`0.429` median, `0.212–1.000` range, `29/29` scored, `0` crashes, `0` zeros, `13/29 >= 0.50`, `8/29 >= 0.80`, `3/29 = 1.000`) at **`$5.97/task` mean** (`$5.35` median, `$173.08` total, `30.7 min` median runtime). Exceeds the official `#1` Gemini 4 Neon baseline (`0.525 @ $18.13/task`) by `+0.018` at **`3.04×` lower cost**, and sits **`3.93×`** above the `0.138` Stage 1 prize floor.
- **Cross-model `grok-4.7` 29/29 dev sweep:** `0.434` mean (`0.307` median, `$4.22/task`, `$122.26` total, `32.9 min` median), verifying model-agnostic portability across frontier backbones.
- **Submission artifacts & `kit check`:** Exported all 29 task `artifacts/` (`29 of 29 dev tasks usable`) and passed `uv run python -m kit check` with `ready to submit`.

### Coverage, Grounding & Verification
- **MCP app-family catalog & single-gate coverage:** Grouped discovered MCP tools by app family and added a one-time `unread_apps_refusal` gate when an app-heavy task attempts `finish()` without inspecting relevant connected apps (`5923441`).
- **Turn-0 document dossier & CAD drawing detection:** Added automatic Turn-0 dossier generation, vector/CAD PDF detection, an unread-document single gate, and scenario equilibrium checks (`6f4f002`).
- **Full-model 3D BVH IFC clash & schema validation:** Extended format-generic verification in `checker.py` with full-model 3D BVH collision checking on `IfcFlowSegment` solids (`>2 mm` overlap), zero-gap touching checks (`IfcFlowSegment` vs. walls/equipment), equipment-wall contact checks, and `ifcopenshell` EXPRESS schema validation (`b2bbf08`, `8bc5efc`, `28e8444`, `610b8b3`).
- **JSON value-type schema validation & script checks:** Added JSON value-type checks across digest, coverage, and deliverable skills (`e2a3dbb`), standalone `.py` local-import validation, and `pytest` inclusion in `requirements.txt` (`12ff374`).
- **Substantive finish & register hygiene:** Enforced atomic register rows and strengthened clash/consistency checks (`4b498c3`), plus a one-time `thin_final_refusal` gate requiring substantive engineering summaries on non-trivial rubric/judge finishes (`e46ada4`).

### Architecture, Stability & Cost Control
- **Lean single-agent consolidation:** Removed legacy full-mode multi-stage modules, per-step skills, and stale artifacts in favor of the streamlined `HARNESS_MODE=lean` loop (`231a73a`), polished `deliverables.py` naming (`a6415a3`), and set `submission.yaml` to `google-cloud/gemini-4-neon`, `HARNESS_EFFORT=high`, `COMPACT_AT_TOKENS=120000` (`61684aa`).
- **Context & caching robustness:** Fixed hosted compaction errors, prevented prefix-cache thrash by preserving message prefixes during active cache hits, relaxed frontier stall thresholds, and added optimization-objective checks (`987b4e2`).
- **False-positive & regression prevention:** Defaulted `FINISH_GRACE_TURNS=0` so progress boards never force-stop active solves (`7ce6e10`), fixed repetition-guard false positives on structured bullet lists/filenames (`b9c9c1d`), excluded MCP app state from bash check coverage and retried transient `content_filter` responses (`82cb329`), and reverted an overly strict `reqsweep` finish-gate experiment after single-task regression testing (`9d081b4`).
