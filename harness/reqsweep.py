"""Requirement sweep over the project documents, and register coverage (T-064).

Many tasks ask for a requirements register (a sheet or CSV of the binding requirements, each with its
document, clause and value), and graders often treat its completeness as a hard gate. Overnight the
model wrote registers from whatever it happened to read: roof-deck cited about a fifth of the hard
requirements, mv-conveyance under half, and both lost the gated part of their score.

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
from typing import Any

REQ_MD = "/tmp/_ple_vault/REQUIREMENTS.md"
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
VAL = re.compile(r"(?<![\w.])\d[\d,]*(?:\.\d+)?\s*(?:%|percent|mm|cm|m|km|ft|feet|foot|in|inch(?:es)?|psi|psf|ksi|pcf|kpa|mpa|kn|kip|kips|lb|lbs|plf|klf|kw|mw|kva|mva|kv|v|a|amps?|hz|mph|m/s|°\s?[cf]?|deg(?:rees)?|dba?|hours?|hrs?|minutes?|min|seconds?|days?|years?|yrs?|gpm|cfm|l/s|tons?|kg|ohms?)(?![a-z])", re.I)
EQ = re.compile(r"(?<![\w])[A-Za-zΩΦφρλΔ][\w,]{0,5}\s*(?:=|≤|≥|<=|>=)\s*(-?\d[\d,]*(?:\.\d+)?)")  # "R = 3", "Ie = 1.25"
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
cands, seen, per_doc = [], set(), {}
for d in index:
    if not d.get("chars") or d.get("status") in ("superseded", "brief"):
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
        if not (NORM.search(w) and (VAL.search(w) or EQ.search(w))):
            continue
        if w is not s:
            joined = i + 1  # the next line is part of this clause: do not list it again
        key = (d["id"], re.sub(r"\W+", " ", w.lower())[:90])
        if key in seen:
            continue
        seen.add(key); n += 1
        if n > 60:
            continue
        cands.append({"doc": d["id"], "rel": d["rel"], "clause": head or "", "page": page, "line": i + 1,
                      "text": " ".join(w.split())[:260],
                      "values": ([v.strip() for v in VAL.findall(w)] + [m.group(1) for m in EQ.finditer(w)])[:6]})
    if n:
        per_doc[d["id"]] = n
order = {d: k for k, d in enumerate(sorted(per_doc, key=lambda d: (per_doc[d], d)))}
cands = sorted(cands, key=lambda c: (order.get(c["doc"], 0), c["line"]))[:900]
json.dump(cands, open(OUT + "/requirements.json", "w", encoding="utf-8"))
md = ["# Requirement clauses in the project documents (harness sweep)",
      "Sentences with requirement wording (shall, must, minimum, maximum, not exceed, at least ...) and a",
      "value, with the document, the nearest clause heading above them and the page. Not every one binds this",
      "design; a register or design basis should cite every one that does (document, clause, value).", ""]
cur = None
for c in cands:
    if c["doc"] != cur:
        cur = c["doc"]; md += ["", f"## {c['doc']}  ({c['rel']})"]
    md.append(f"- p{c['page'] or '-'} | {c['clause'] or '(no heading)'} | {c['text']}")
open(OUT + "/REQUIREMENTS.md", "w", encoding="utf-8").write("\n".join(md) + "\n")
print("REQ_RESULT:" + json.dumps({"count": len(cands), "docs": len(per_doc),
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
  return (f"\n\n[Requirement clauses: the harness found {res['count']} sentences with requirement wording"
          f" and a value in {res.get('docs', 0)} project documents, listed with document, clause and page"
          f" in {REQ_MD}. If the task asks for a requirements register, design basis or compliance"
          " table, cite every one that binds this design (document, clause, value).]")


def coverage_message(res: dict[str, Any], turn: int) -> str:
  cands, cov = res.get("cands") or 0, res.get("covered") or 0
  if not cands or cov >= cands:
    return ""
  docs = "; ".join(f"{d} {n}" for d, n in (res.get("uncovered_by_doc") or [])[:8])
  ex = "\n".join(f"- {s['doc']} | {s.get('clause') or '(no heading)'} | p{s.get('page') or '-'} | {s['text']}"
                 for s in (res.get("sample") or []))
  never = res.get("never_cited") or []
  never_txt = (f" Documents with requirement clauses your register never cites: {', '.join(never[:8])}."
               if never else "")
  return (f"[REGISTER COVERAGE — turn {turn}: your register ({', '.join(res.get('register_labels') or [])})"
          f" cites about {cov} of the {cands} requirement clauses the harness found in the project"
          f" documents.{never_txt} Not cited yet, by document: {docs}. For example:\n{ex}\nThe full list is in"
          f" {REQ_MD}. Add a row (document, clause, value) for each one that binds this design, from the"
          " build script; leave out the ones that do not apply. A register missing binding requirements"
          " can fail the whole deliverable.]")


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
    key = f"{r.get('rows')}:{r.get('covered')}"
    if key == self.last_key:
      return ""
    self.last_key, self.last_turn = key, agent.turn_count
    await agent.telemetry.emit("register_coverage", turn=agent.turn_count, cands=r.get("cands"),
                               covered=r.get("covered"), rows=r.get("rows"))
    msg = coverage_message(r, agent.turn_count)
    if msg:
      self.count += 1
    return msg
