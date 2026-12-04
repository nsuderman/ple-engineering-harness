# Step 4 Skill: Independent Audit & Fix (`audit_fix`)

Goal: catch the remaining schema, authority, physics and completeness flaws with an independent
review, fix them, and leave a package that passes the checker.

## Procedure
1. Make sure deliverables are fresh: if `solver.py` / `build_deliverables.py` / the document changed since
   the last build, rerun them and `check_deliverables.py` first.
2. Call `run_auditor()` (or read `/tmp/_ple_vault/AUDIT_REPORT.md`).
3. Fix every CRITICAL and MAJOR finding at its root (inputs, solver, builder, document text). Do not
   argue a finding away in prose. Rerun the build and the checker after each fix.
4. Spot-check the register / citations: pick five rows at random and confirm each with `clause_search`.
5. Finish when the checker passes and the audit is PASS/WARN. Reply with the deliverable paths and
   the key verified figures.
