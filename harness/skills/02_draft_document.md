# Step 2 Skill: Draft the Document First (`draft`, document task)

Goal: write the complete required document (memo, review, reply, report, form) early in its final
format and location, so the run is gradable from here on. Refine afterwards.

## Exit artifact
Every expected deliverable exists in the required format and passes `check_deliverables.py`.
If the task names no output file, save the document where the task's answer is read (the
working directory, or the folder the task names) in the format it implies, for example `.docx`.
`/tmp/_ple_vault/DRAFT.md` is for working notes only: it is never graded.

## How
0. For a Word deliverable (`.docx`), write it with `write_docx` from Markdown: it needs nothing
   installed in the container. Keep editing the saved Markdown source and rebuild with `source`.
1. Follow the required structure exactly: sections, headings, fields, ordering, length limits,
   addressee, references. Copy the required headings verbatim from the task.
2. Fill each section with your best current answer. Each claim cites a document and a clause, from
   `/tmp/_ple_vault/REQUIREMENTS.csv` or `clause_search`.
3. If the task uses apps or tools (MCP servers), read what they hold now (records, messages, tickets)
   before you write. Actions the task asks you to take in an app (create, update, send) are part of
   the deliverable: list them in `/tmp/_ple_vault/DRAFT.md` and carry them out in the next step.
4. Run `python3 check_deliverables.py` and fix any structural failures.
