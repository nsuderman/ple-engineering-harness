"""Requirement sweep over the project documents, and register coverage.

Many tasks ask for a requirements register (a sheet or CSV of the binding requirements, each with its
document, clause and value), and graders often treat its completeness as a hard gate. Without a
systematic sweep, models tend to cite only the documents they happened to read in detail.

At the start of a run, after the full-text store is built, `build_requirements` sweeps every active
project document for normative sentences that carry a value (shall / must / minimum / maximum /
not exceed / at least ... with a number and unit) and writes them, with document, nearest clause
heading and page, to /tmp/_ple_vault/REQUIREMENTS.md. With each progress board, `RegisterCoverage`
finds any register-like table among the deliverables, matches its rows against those clauses and
tells the model which documents and clauses it does not cite yet.

Generic: the patterns are normative wording and engineering units, nothing task-specific, and the
inputs are the task's own documents and the model's own deliverables.
"""

from __future__ import annotations

import base64
import json
import re
from typing import Any

from harness.llm import visible

REQ_MD = "/tmp/_ple_vault/REQUIREMENTS.md"
PROJ_REQ_MD = "/tmp/_ple_vault/PROJECT_REQUIREMENTS.md"
REGCOV_MAX = 4  # coverage notes per run
REGCOV_EVERY = 10  # turns between notes

_SWEEP_SCRIPT = r'''
import json, os, re, sys
OUT = "/tmp/_ple_vault"; FT = OUT + "/fulltext"
HEADING_RES = [
    re.compile(r"^(§\s*\d+[\w.\-]*(?:\s*\([a-z0-9]{1,4}\))*)"),
    re.compile(r"^((?:Section|SECTION|Sec\.|Paragraph|PARAGRAPH|Para\.?|Article|ARTICLE|Clause|CLAUSE|Part|PART|Chapter|CHAPTER|Appendix|APPENDIX|Annex|ANNEX|Table|TABLE|Item|ITEM)\s+[A-Z0-9][\w.\-–]*)"),
    re.compile(r"^(\d{1,2}-\d{1,3}(?:\.\d{1,3}){0,4})\s+\S"),
    re.compile(r"^(\d{1,2}(?:\.\d{1,3}){1,5}\.?)\s+[A-Z(\"']"),
    re.compile(r"^([A-Z]{1,3}-?\d{1,4}(?:\.\d{1,3}){0,3})\s+[A-Z][a-z]"),
]
PAGE_RE = re.compile(r"^\[Page (\d+)/(\d+)\]")
NORM = re.compile(r"\b(shall|must|required|requires|minimum|maximum|min\.|max\.|not (?:less|more|greater|lower|higher|fewer) than|not (?:to )?exceed|exceeding|at least|no (?:less|more|greater) than|limited to|or (?:less|more|greater)|prohibited|permitted)\b|[≤≥]|<=|>=", re.I)
VAL = re.compile(r"(?<![\w.])\d[\d,]*(?:\.\d+)?\s*(?:%|percent|mm|cm|m|km|ft|feet|foot|in|inch(?:es)?|psi|psf|ksi|ksf|tsf|pcf|pci|kpa|mpa|kn|kip|kips|lb|lbs|plf|klf|kw|mw|kva|mva|kv|ka|kaic|kcmil|awg|v|a|amps?|hz|mph|fps|ft/s|m/s|°\s?[cf]?|deg(?:rees)?|dba?|hours?|hrs?|minutes?|min|seconds?|days?|years?|yrs?|gpm|gpd|gph|cfm|scfm|l/s|l/min|m3/h|m/h|btu|mbh|kw/ton|cfs|sf|sy|cy|lf|acres?|gal|gallons?|mils?|ga\.?|gauge|in/ft|mm/m|tons?|kg|ohms?|ohm/km|ohm/kft|Ω|cycles?|coc|ppm|ppb|mg/l|ntu|ph|p\.?u\.?|pf|kvar|mvar|var)(?![a-z])", re.I)
EQ = re.compile(r"(?<![\w])[A-Za-zΩΦφρλΔ][\w,]{0,5}\s*(?:=|≤|≥|<=|>=)\s*(-?\d[\d,]*(?:\.\d+)?)")  # "R = 3", "Ie = 1.25"
RATIO = re.compile(r"\b[LhH]\s*/\s*\d{2,4}\b|\b1\s*:\s*\d+(?:\.\d+)?\b")  # "L/240", "H/400", "1:2"
MONEY = re.compile(r"\$\s*\d[\d,]*(?:\.\d+)?(?:\s*[kmbKMB]|\s*(?:million|thousand))?|\b\d[\d,]*(?:\.\d+)?\s*USD\b", re.I)
def heading_of(s):
    if not s or len(s) > 220:
        return None
    for k, rx in enumerate(HEADING_RES):
        if k >= 2 and len(s) > 90:
            continue
        if rx.match(s):
            return s[:100]
    return None
try:
    index = json.load(open(FT + "/INDEX.json", encoding="utf-8"))
except Exception:
    index = []
superseded_docs = [(d.get("id", ""), d.get("rel", ""), d.get("status", ""))
                   for d in index if d.get("id") and d.get("status") in ("superseded", "cancelled")]
cands, seen, per_doc = [], set(), {}
for d in index:
    if not d.get("chars") or d.get("status") in ("superseded", "cancelled", "brief"):
        continue
    try:
        lines = open(os.path.join(FT, d["id"] + ".txt"), encoding="utf-8", errors="replace").read().splitlines()
    except Exception:
        continue
    page, head, n, joined = None, None, 0, -1
    for i, ln in enumerate(lines):
        pm = PAGE_RE.match(ln)
        if pm:
            page = pm.group(1); continue
        s = ln.strip()
        h = heading_of(s)
        if h:
            head = h
        if len(s) < 15 or i == joined:
            continue
        # a short line whose sentence runs on is joined with the next line; a finished one is not
        cont = len(s) < 70 and i + 1 < len(lines) and not s.endswith((".", ";", ":", "?", "!")) and lines[i + 1].strip()
        w = (s + " " + lines[i + 1].strip()) if cont else s
        if not (NORM.search(w) and (VAL.search(w) or EQ.search(w) or RATIO.search(w) or MONEY.search(w))):
            continue
        if w is not s:
            joined = i + 1  # the next line is part of this clause: do not list it again
        key = (d["id"], re.sub(r"\W+", " ", w.lower())[:90])
        if key in seen:
            continue
        seen.add(key); n += 1
        if n > 120:
            continue
        vals = (
            [v.strip() for v in VAL.findall(w)]
            + [m.group(1) for m in EQ.finditer(w)]
            + [m.group(0).strip() for m in RATIO.finditer(w)]
            + [m.group(0).strip() for m in MONEY.finditer(w)]
        )
        cands.append({"doc": d["id"], "rel": d["rel"], "clause": head or "", "page": page, "line": i + 1,
                      "text": " ".join(w.split())[:260],
                      "values": vals[:8]})
    if n:
        per_doc[d["id"]] = n
order = {d: k for k, d in enumerate(sorted(per_doc, key=lambda d: (per_doc[d], d)))}
cands = sorted(cands, key=lambda c: (order.get(c["doc"], 0), c["line"]))[:1500]
json.dump(cands, open(OUT + "/requirements.json", "w", encoding="utf-8"))
json.dump(superseded_docs, open(OUT + "/superseded.json", "w", encoding="utf-8"))
md = ["# Requirement clauses in the project documents (harness sweep)",
      "Active-document sentences with requirement wording (shall, must, minimum, maximum, not exceed, at least ...) and a",
      "value, with the document, the nearest clause heading above them and the page. Cite ONLY requirements that bind this",
      "design (document, clause, value); omit non-applicable distractors and NEVER cite superseded/cancelled documents.", ""]
if superseded_docs:
    md += ["## SUPERSEDED / CANCELLED DOCUMENTS (DO NOT CITE AS GOVERNING IN REGISTER)"]
    for sid, srel, sst in superseded_docs:
        md.append(f"- {sid} ({srel}) [{sst}]")
cur = None
for c in cands:
    if c["doc"] != cur:
        cur = c["doc"]; md += ["", f"## {c['doc']}  ({c['rel']})"]
    md.append(f"- p{c['page'] or '-'} | {c['clause'] or '(no heading)'} | {c['text']}")
open(OUT + "/REQUIREMENTS.md", "w", encoding="utf-8").write("\n".join(md) + "\n")
print("REQ_RESULT:" + json.dumps({"count": len(cands), "superseded_count": len(superseded_docs), "docs": len(per_doc),
      "top": sorted(per_doc.items(), key=lambda x: -x[1])[:8]}))
'''

_COVER_SCRIPT = r'''
import csv, io, json, os, re, sys, zipfile
paths = json.loads(sys.argv[1])
try:
    cands = json.load(open("/tmp/_ple_vault/requirements.json", encoding="utf-8"))
except Exception:
    cands = []
REF_COL = re.compile(r"clause|section|reference|\bref\b|citation|source|document|\bdoc\b|standard|code", re.I)
REQ_COL = re.compile(r"requirement|criteri|limit|value|text|description|provision|rule", re.I)
def xlsx_tables(data, label):
    out = []
    try:
        import openpyxl
        wb = openpyxl.load_workbook(io.BytesIO(data), read_only=True, data_only=True)
        for ws in wb.worksheets:
            rows = [["" if v is None else str(v) for v in r] for r in ws.iter_rows(values_only=True)]
            rows = [r for r in rows if any(x.strip() for x in r)]
            if rows:
                out.append((f"{label} sheet {ws.title}", rows))
        return out
    except Exception:
        pass
    try:
        z = zipfile.ZipFile(io.BytesIO(data)); names = z.namelist()
        shared = []
        if "xl/sharedStrings.xml" in names:
            x = z.read("xl/sharedStrings.xml").decode("utf-8", "replace")
            shared = [re.sub(r"<[^>]+>", "", si) for si in re.findall(r"<si>(.*?)</si>", x, re.S)]
        sheets = sorted((m for m in names if m.startswith("xl/worksheets/sheet") and m.endswith(".xml")), key=lambda m: (len(m), m))
        for m in sheets:
            x = z.read(m).decode("utf-8", "replace"); rows = []
            for r in re.findall(r"<row[^>]*>(.*?)</row>", x, re.S):
                vals = []
                for a, body in re.findall(r"<c([^>]*)>(.*?)</c>", r, re.S):
                    v = re.search(r"<v>(.*?)</v>", body, re.S); t = re.search(r"<t[^>]*>(.*?)</t>", body, re.S)
                    val = t.group(1) if t else v.group(1) if v else ""
                    if 't="s"' in a and val.isdigit() and int(val) < len(shared):
                        val = shared[int(val)]
                    vals.append(val)
                if any(s.strip() for s in vals):
                    rows.append(vals)
            if rows:
                out.append((f"{label} {m.rsplit('/', 1)[-1]}", rows))
    except Exception:
        pass
    return out
def tables_of(name, data):
    n = name.lower()
    if n.endswith((".csv", ".tsv")):
        t = data.decode("utf-8", "replace")
        rows = [r for r in csv.reader(io.StringIO(t), delimiter="\t" if n.endswith(".tsv") else ",") if any(x.strip() for x in r)]
        return [(name, rows)] if rows else []
    if n.endswith((".xlsx", ".xlsm")):
        return xlsx_tables(data, name)
    return []
tables = []
for p in paths:
    files = []
    if p.endswith("/") and os.path.isdir(p):
        files = [os.path.join(p, f) for f in sorted(os.listdir(p)) if os.path.isfile(os.path.join(p, f))][:30]
    elif os.path.isfile(p):
        files = [p]
    for f in files:
        try:
            data = open(f, "rb").read()
        except Exception:
            continue
        if f.lower().endswith(".zip"):
            try:
                z = zipfile.ZipFile(io.BytesIO(data))
                for m in z.namelist()[:40]:
                    tables += tables_of(f"{f}:{m}", z.read(m))
            except Exception:
                pass
        else:
            tables += tables_of(f, data)
regs = []
for label, rows in tables:
    head = " | ".join(rows[0]) if rows else ""
    named = "register" in label.lower()
    if (named or (REF_COL.search(head) and REQ_COL.search(head))) and len(rows) >= 1:
        regs.append((label, rows))
if not regs or not cands:
    print("REGCOV:" + json.dumps({"registers": len(regs), "cands": len(cands)})); raise SystemExit(0)
rows = [" | ".join(r).lower() for _, rr in regs for r in rr[1:]]
def num_tokens(c):
    out = []
    for v in c.get("values") or []:
        m = re.match(r"\d[\d,]*(?:\.\d+)?", v)
        if m:
            t = m.group(0).replace(",", "")
            if len(t.replace(".", "")) >= 2:
                out.append(t)
    return out
def clause_token(c):
    m = re.search(r"\d+(?:[.\-]\d+)+|\d+", c.get("clause") or "")
    return m.group(0) if m else ""
def doc_tokens(c):
    toks = [t for t in re.split(r"[\W_]+", (c.get("doc") or "").lower()) if len(t) >= 3 and not t.isdigit()]
    toks += [t for t in re.split(r"[\W_]+", (c.get("doc") or "").lower()) if re.fullmatch(r"[a-z]*\d+[a-z0-9]*", t) and len(t) >= 3]
    return list(dict.fromkeys(toks))
def has(row, tok):
    return bool(tok) and re.search(r"(?<![\w.])" + re.escape(tok) + r"(?![\w])", row) is not None
covered, uncovered = 0, []
for c in cands:
    ct, dts, nts = clause_token(c), doc_tokens(c), num_tokens(c)
    ok = False
    for r in rows:
        d_hit = any(t in r for t in dts)
        if ct and has(r, ct) and (d_hit or any(has(r, n) for n in nts)):
            ok = True; break
        if d_hit and any(has(r, n) for n in nts if len(n.replace(".", "")) >= 3):
            ok = True; break
    if ok:
        covered += 1
    else:
        uncovered.append(c)
sup_cited = []
try:
    sup_docs = json.load(open("/tmp/_ple_vault/superseded.json", encoding="utf-8"))
except Exception:
    sup_docs = []
_GEN_TOKS = {"rev", "rev0", "rev1", "rev2", "rev3", "draft", "plan", "spec", "report", "sheet",
             "final", "design", "model", "notes", "table", "email", "memo", "letter", "project",
             "package", "section", "study", "document", "calc", "calcs"}
for item in sup_docs:
    if isinstance(item, (list, tuple)) and len(item) >= 2:
        sid, srel = str(item[0] or ""), str(item[1] or "")
    elif isinstance(item, dict):
        sid, srel = str(item.get("id") or ""), str(item.get("rel") or "")
    else:
        continue
    stem = os.path.splitext(os.path.basename(srel))[0].lower()
    clean_id = re.sub(r"^\d+_", "", sid.lower())
    all_toks = [t for t in re.split(r"[\W_]+", clean_id) if len(t) >= 2]
    non_gen = [t for t in re.split(r"[\W_]+", clean_id) if len(t) >= 4 and t not in _GEN_TOKS]
    cands_str = []
    if len(sid) >= 6:
        cands_str.append(sid.lower())
    if len(non_gen) >= 2 or (len(non_gen) >= 1 and len(all_toks) >= 2):
        for base in (clean_id, stem, re.sub(r"[_\s]+", " ", stem).strip()):
            if len(base) >= 6:
                cands_str.append(base)
    cands_str = list(dict.fromkeys(cands_str))
    if any(any(has(r, cs) or cs in r for cs in cands_str) for r in rows):
        sup_cited.append(sid or stem)
by_doc, total = {}, {}
for c in cands:
    total[c["doc"]] = total.get(c["doc"], 0) + 1
for c in uncovered:
    by_doc.setdefault(c["doc"], []).append(c)
never = [d for d in sorted(by_doc, key=lambda d: (total[d], d)) if len(by_doc[d]) == total[d]]
sample, k = [], 0
docs = sorted(by_doc, key=lambda d: (total[d], d))
while len(sample) < 8 and any(len(by_doc[d]) > k for d in docs):
    for d in docs:
        if len(by_doc[d]) > k and len(sample) < 8:
            sample.append(by_doc[d][k])
    k += 1
print("REGCOV:" + json.dumps({"registers": len(regs), "register_labels": [l for l, _ in regs][:4],
      "rows": len(rows), "cands": len(cands), "covered": covered,
      "superseded_cited": sup_cited[:10],
      "uncovered_by_doc": [[d, len(by_doc[d])] for d in docs[:10]], "never_cited": never[:10],
      "sample": [{"doc": c["doc"], "clause": c["clause"], "page": c["page"], "text": c["text"][:200]} for c in sample]}))
'''


def _cmd(script: str, arg: str) -> str:
  code = base64.b64encode(script.encode("utf-8")).decode("ascii")
  a = base64.b64encode(arg.encode("utf-8")).decode("ascii")
  return (f"python3 -c \"import base64,sys; sys.argv=['x', base64.b64decode('{a}').decode()];"
          f" exec(compile(base64.b64decode('{code}').decode(),'<reqsweep>','exec'))\"")


def _parse(out: str, tag: str) -> dict[str, Any]:
  for line in reversed((out or "").splitlines()):
    if line.startswith(tag):
      try:
        return json.loads(line[len(tag):])
      except ValueError:
        break
  return {}


_COLLECT_PROJ_DOCS_PY = r'''
import json, os

OUT = "/tmp/_ple_vault"; FT = OUT + "/fulltext"
SKIP_EXT = (".dxf", ".ifc", ".step", ".stp", ".stl", ".iges", ".igs", ".png", ".jpg", ".jpeg", ".csv", ".tsv", ".json", ".xml", ".log", ".inp")
try:
    index = json.load(open(FT + "/INDEX.json", encoding="utf-8"))
except Exception:
    index = []
try:
    superseded = json.load(open(OUT + "/superseded.json", encoding="utf-8"))
except Exception:
    superseded = []

cands = []
for d in index:
    did = d.get("id") or ""
    rel = str(d.get("rel") or "")
    rlow = rel.lower()
    st = str(d.get("status") or "")
    ch = int(d.get("chars") or 0)
    if not did or ch <= 0 or st in ("superseded", "cancelled", "brief"):
        continue
    if "/library/" in rlow or rlow.startswith("library/"):
        continue
    if rlow.endswith(SKIP_EXT):
        continue
    if ch > 180_000:
        continue
    ft_path = os.path.join(FT, did + ".txt")
    if os.path.isfile(ft_path):
        ext_prio = 0 if rlow.endswith((".pdf", ".docx", ".md", ".txt", ".eml")) else 1
        cands.append((ext_prio, ch, did, rel, ft_path))

cands.sort(key=lambda x: (x[0], x[1], x[2]))
selected = cands[:30]
if not selected:
    print("PROJ_DOCS_EMPTY")
    raise SystemExit(0)

loaded = []
for order_idx, (_, ch, did, rel, fp) in enumerate(selected):
    try:
        txt = open(fp, encoding="utf-8", errors="replace").read().strip()
    except Exception:
        continue
    if txt:
        loaded.append((order_idx, ch, did, rel, txt))

if not loaded:
    print("PROJ_DOCS_EMPTY")
    raise SystemExit(0)

sup_block = ""
if superseded:
    sup_lines = ["=== SUPERSEDED / CANCELLED DOCUMENTS (NEVER CITE) ==="]
    for item in superseded[:30]:
        if isinstance(item, (list, tuple)) and len(item) >= 2:
            sup_lines.append(f"- {item[0]} ({item[1]})")
        elif isinstance(item, dict):
            sup_lines.append(f"- {item.get('id')} ({item.get('rel')})")
    sup_block = "\n".join(sup_lines)

TOTAL_BUDGET = 54_000 - (len(sup_block) + 4 if sup_block else 0)
# Water-filling allocation: small docs keep exact length; freed budget flows to larger criteria docs.
by_size = sorted(loaded, key=lambda x: len(x[4]))
rem_budget = max(12_000, TOTAL_BUDGET)
allocated = {}
for idx_s, (order_idx, ch, did, rel, txt) in enumerate(by_size):
    rem_docs = len(by_size) - idx_s
    alloc = max(1800, rem_budget // max(1, rem_docs))
    if len(txt) > alloc:
        head = alloc * 2 // 3
        tail = alloc - head - 40
        txt = txt[:head] + "\n...[trimmed]...\n" + (txt[-tail:] if tail > 0 else "")
    allocated[order_idx] = f"=== DOC: {did} ({rel}, {ch} chars) ===\n{txt}"
    rem_budget = max(0, rem_budget - len(txt))

parts = ([sup_block] if sup_block else []) + [
    allocated[order_idx] for order_idx, _, _, _, _ in loaded if order_idx in allocated
]

os.makedirs(OUT, exist_ok=True)
out_path = OUT + "/_proj_docs.txt"
open(out_path, "w", encoding="utf-8").write("\n\n".join(parts))
print(f"PROJ_DOCS_FILE:{out_path}|COUNT:{len(loaded)}")
'''

PROJ_REQ_SYSTEM = """You are a principal engineering compliance auditor extracting EVERY binding project requirement and record override from active project-specific documents (memos, RFIs, transmittals, addenda, design criteria, peer-review comments, survey/as-built scans, schedules).
All active project documents are pasted below (huge codebooks and already-flagged superseded files are omitted).
Output ONLY concise, exact Markdown with these three sections — do NOT invent any values or cite superseded/cancelled/other-building distractor documents:

## 1. BINDING PROJECT REQUIREMENTS (NUMERIC & QUALITATIVE)
Table columns: `Document | Clause/Section | Requirement | Exact Value & Units | Kind`
Include EVERY binding requirement governing the project: BOTH numeric limits/parameters (with explicit units!) AND non-numeric rules (required code/edition basis, analysis methodology/protocol, governing criteria, peer-review mandates, owner/AHJ directives, capital/budget caps, scope/exclusion rules, erection/field/operational constraints). Mark `Kind` as `hard`, `soft`, `method`, or `as-built`.

## 2. SUPERSEDED / CANCELLED BY TRANSMITTAL OR LETTER (DO NOT CITE)
List every document, drawing, or prior directive declared superseded, cancelled, replaced, or out-of-scope by any transmittal, addendum, or letter.

## 3. AS-BUILT GEOMETRY & RECORD OVERRIDES
List every as-built count, opening, bay, pier, panel, span, elevation, equipment schedule, or field scan override that updates earlier design drawings."""


def wants_register(instruction: str, expected: list[str]) -> bool:
  """True when deliverables include a requirements/constraint/compliance register."""
  instr = instruction or ""
  exp = expected or []
  has_zip = any(str(p).lower().endswith(".zip") for p in exp)
  if has_zip and re.search(r"\bregister\b", instr, re.I):
    return True
  if re.search(r"\b(?:constraint|requirements?|compliance)_?register(?:\.(?:csv|xlsx|md))?\b", instr, re.I):
    return True
  has_docx_only = exp and all(str(p).lower().endswith(".docx") for p in exp)
  if (not has_docx_only
      and re.search(r"\bregister\b", instr, re.I)
      and re.search(r"\b(?:sheet|tab|table|columns?|rows?)\b", instr, re.I)):
    return True
  return False


async def extract_project_requirements(
    session: Any, llm: Any, instruction: str, expected: list[str]
) -> dict[str, Any]:
  """Extracts numeric + qualitative project requirements via one Turn-0 worker call."""
  try:
    res = await session.exec(_cmd(_COLLECT_PROJ_DOCS_PY, "{}"), 60)
  except Exception:  # pylint: disable=broad-except
    return {}
  out = res.get("output") or ""
  m = re.search(r"PROJ_DOCS_FILE:([^|\r\n]+)\|COUNT:(\d+)", out)
  if not m:
    return {}
  docs_path, count = m.group(1).strip(), int(m.group(2))
  try:
    raw_docs = (await session.read_file(docs_path)).decode("utf-8", "replace").strip()
  except Exception:  # pylint: disable=broad-except
    return {}
  if not raw_docs:
    return {}
  user_prompt = (
      "Task brief (excerpt):\n" + (instruction or "")[:4000]
      + "\n\nActive project documents:\n" + raw_docs[:64_000]
  )
  try:
    reply_txt = await llm.call_worker(
        session,
        PROJ_REQ_SYSTEM,
        user_prompt,
        max_tokens=8000,
        no_think=False,
        audit_caller="req_extract",
        audit_turn=0,
        reasoning_effort="low",
    )
  except Exception:  # pylint: disable=broad-except
    return {}
  clean = visible(reply_txt or "").strip()
  if not clean:
    return {}
  try:
    await session.write_file(PROJ_REQ_MD, clean.encode("utf-8"))
  except Exception:  # pylint: disable=broad-except
    return {}
  return {"ok": True, "chars": len(clean), "docs": count}


def project_req_intro_line(res: dict[str, Any]) -> str:
  """Note pointing the primary engineer to PROJECT_REQUIREMENTS.md when generated."""
  if not res.get("ok"):
    return ""
  return (
      f"\n\n[Active project-doc requirements & as-built overrides: the harness audited"
      f" {res.get('docs', 0)} concise active project documents and wrote numeric + qualitative/"
      f"methodology requirements, transmittal exclusions, and as-built overrides to {PROJ_REQ_MD}."
      " Read it before building your solver and requirements register.]"
  )


async def build_requirements(session: Any) -> dict[str, Any]:
  """Sweeps the full-text store for requirement clauses; returns counts ({} on failure)."""
  try:
    res = await session.exec(_cmd(_SWEEP_SCRIPT, "{}"), 90)
  except Exception:  # pylint: disable=broad-except
    return {}
  return _parse(res.get("output") or "", "REQ_RESULT:")


def intro_line(res: dict[str, Any]) -> str:
  """One line for the task message, or "" when the sweep found nothing."""
  if not res.get("count"):
    return ""
  sup = res.get("superseded_count") or 0
  sup_txt = (f" A top section also lists {sup} superseded/cancelled document(s) to exclude."
             if sup else "")
  return (f"\n\n[Requirement clauses: the harness found {res['count']} sentences with requirement wording"
          f" and a value in {res.get('docs', 0)} active project documents, listed with document, clause and page"
          f" in {REQ_MD}.{sup_txt} If the task asks for a requirements register, design basis or compliance"
          " table, cite every one that binds this design (document, clause, value)"
          " and omit non-applicable or superseded items.]")


def coverage_message(res: dict[str, Any], turn: int) -> str:
  cands, cov = res.get("cands") or 0, res.get("covered") or 0
  sup_cited = res.get("superseded_cited") or []
  if (not cands or cov >= cands) and not sup_cited:
    return ""
  prec_warn = ""
  if sup_cited:
    prec_warn = (f"PRECISION WARNING: register rows appear to reference superseded/cancelled"
                 f" document(s) ({', '.join(sup_cited[:6])}) — verify and remove any"
                 " non-governing citations to keep zero non-governing/erroneous rows.\n")
  if not cands or cov >= cands:
    return f"[REGISTER PRECISION — turn {turn}: {prec_warn.strip()}]"
  docs = "; ".join(f"{d} {n}" for d, n in (res.get("uncovered_by_doc") or [])[:8])
  ex = "\n".join(f"- {s['doc']} | {s.get('clause') or '(no heading)'} | p{s.get('page') or '-'} | {s['text']}"
                 for s in (res.get("sample") or []))
  never = res.get("never_cited") or []
  never_txt = (f" Documents with requirement clauses your register never cites: {', '.join(never[:8])}."
               if never else "")
  return (f"[REGISTER COVERAGE — turn {turn}: {prec_warn}your register ({', '.join(res.get('register_labels') or [])})"
          f" cites about {cov} of the {cands} requirement clauses the harness found in active project"
          f" documents.{never_txt} Not cited yet, by document: {docs}. For example:\n{ex}\nThe full list is in"
          f" {REQ_MD}. Add ONLY binding clauses that govern this task's active scope (document, clause, value),"
          " from the build script; omit non-applicable or superseded items. A register missing binding"
          " requirements can fail the whole deliverable.]")


class RegisterCoverage:
  """Per-run state: how many coverage notes went out, when, and for which register content."""

  def __init__(self) -> None:
    self.count = 0
    self.last_turn = -REGCOV_EVERY
    self.last_key = ""
    self.available = True

  async def maybe(self, agent: Any, expected: list[str]) -> str:
    if not self.available or not expected or self.count >= REGCOV_MAX:
      return ""
    if agent.turn_count - self.last_turn < REGCOV_EVERY:
      return ""
    try:
      res = await agent.session.exec(_cmd(_COVER_SCRIPT, json.dumps(expected)), 90)
    except Exception:  # pylint: disable=broad-except
      return ""
    r = _parse(res.get("output") or "", "REGCOV:")
    if r and r.get("cands") == 0:
      self.available = False  # the sweep found no requirement clauses: nothing to compare with
      return ""
    if not r.get("cands"):
      return ""
    if not r.get("registers"):
      return ""
    key = f"{r.get('rows')}:{r.get('covered')}:{len(r.get('superseded_cited') or [])}"
    if key == self.last_key:
      return ""
    self.last_key, self.last_turn = key, agent.turn_count
    await agent.telemetry.emit("register_coverage", turn=agent.turn_count, cands=r.get("cands"),
                               covered=r.get("covered"), rows=r.get("rows"),
                               superseded_cited=len(r.get("superseded_cited") or []))
    msg = coverage_message(r, agent.turn_count)
    if msg:
      self.count += 1
    return msg
