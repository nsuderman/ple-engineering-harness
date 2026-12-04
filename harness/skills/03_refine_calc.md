# Step 3 Skill: Refine Values In Place (`refine`, calculation task)

Goal: replace the preliminary values in the drafted package with verified calculations, keeping the
package complete and passing the checker at every step.

## Exit artifact
`<project_dir>/results.json` from a real `solver.py`, deliverables rebuilt from it (newer than
results.json), and `check_deliverables.py` passing.

## How
1. Write `<project_dir>/solver.py`: load inputs from the project files (parse the data files themselves;
   no hand-typed tables), apply the governing criteria from REQUIREMENTS.csv, check every hard
   constraint, sweep the design variables for the objective, and write `results.json` with values,
   margins and the source of each assumption.
2. Run `python3 solver.py && python3 build_deliverables.py && python3 check_deliverables.py` together.
   Never leave the package older than results.json.
3. Work through `/tmp/_ple_vault/DRAFT.md`'s open items in order of how many deliverable fields they
   feed. Use `clause_search` for every requirement you need to confirm; append new ones to
   REQUIREMENTS.csv and rebuild the register.
4. Optional: for independent subsystems, `parallel_workers` (`analyst` / `optimizer` roles) can build
   and test modules in `$SUB_DIR` for you to import. Do not wait on them for anything you can do faster yourself.

## Discipline
- No `import random`, placeholder constants, or silent `except:` fallbacks; fail loudly on missing data.
- Lock key verified numbers with `vault_tag(target="DECISIONS.md", add_tags=["#verified"])`.
