# Step 3 Skill: Parallel Subsystem Solving & Optimization (`solve`)

Goal: Build a fast, physically sound, zero-fallback Python model and optimize feasible design variables rather than coding everything sequentially in large context.

## Required Exit Artifact
Write and execute `<project_dir>/solver.py` producing verified `<project_dir>/results.json` covering all modeled design variables, hard constraint margins, and optimized objective `O'`.

## Parallel Delegation Pattern (Use `parallel_workers`!)
Before writing a monolithic `solver.py`, spawn 2–3 concurrent sub-agents (`no_think=True`) passing `inputs.json`, `/tmp/_ple_vault/CONTRACT.json`, and `/tmp/_ple_vault/vault_truth.md`:
1. **`analyst` (`role="analyst"`):** Build and unit-test a clean subsystem calculation module (`$SUB_DIR/submodel.py` + verified JSON results) enforcing mass/energy/load balance and explicit unit conversions.
2. **`optimizer` (`role="optimizer"`):** Build and run a programmatic design-space & sensitivity sweep (`$SUB_DIR/sweep.py` + `$SUB_DIR/sweep_results.json`) checking EVERY hard constraint in `CONTRACT.json` (`G=1` required!) and optimizing the objective metric `O'`.
3. **`engineer` (`role="engineer"`, optional when multiple variants/units/addenda exist):** Cross-check every governing override from `/tmp/_ple_vault/CONFLICTS.md` and emit `$SUB_DIR/constraint_audit.json`.

## Architect Integration Rules
- Read worker outputs/scripts from `/tmp/_ple_sub/...`, import or clean-integrate them into concise `solver.py`, and run `python3 solver.py` immediately.
- NEVER burn consecutive solo `bash` turns probing numbers manually.
- NEVER use `import random`, placeholder constants, or `try ... except: inputs = {}` silent fallbacks — raise loudly on missing/NaN values and inspect the root cause.
- Lock key verified numbers and governing equations with `vault_tag(target="DECISIONS.md", add_tags=["#verified"])`.
