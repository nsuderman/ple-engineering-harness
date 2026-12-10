"""Full-text document store and clause search.

The Turn-0 vault keeps short excerpts of each project document for its summaries. Registers,
design bases and conflict resolutions need the exact document + clause behind every requirement,
which usually sits deep inside long standards. This module writes the complete extracted text of
every project document to `/tmp/_ple_vault/fulltext/<doc_id>.txt` (one container command, with
its own time budget) and gives the model `clause_search`: keyword/regex search over that text
that reports each hit with its document, status, nearest clause/section/table heading and page,
plus an outline mode that lists a document's clause headings.

Generic: nothing here depends on a particular task, discipline or document set.
"""

from __future__ import annotations

import base64
import json
from typing import Any

from harness.readers import READERS_SRC

FULLTEXT_DIR = "/tmp/_ple_vault/fulltext"

# Runs in the task container, cwd = the session workdir. argv[1] = JSON {"budget_sec": n}.
_BUILD_SCRIPT = r'''
import json, os, re, sys, time, zipfile

req = json.loads(sys.argv[1])
budget = float(req.get("budget_sec", 150))
t0 = time.monotonic()
OUT = "/tmp/_ple_vault/fulltext"
os.makedirs(OUT, exist_ok=True)
workdir = os.getcwd()
MAX_CHARS = 4_000_000
SKIP_DIRS = {"output", "submission", ".git", "__pycache__", "node_modules", ".venv", "venv"}
DOC_EXTS = {".pdf", ".docx", ".md", ".txt", ".xlsx", ".xlsm", ".dxf", ".json", ".yaml", ".yml", ".xml", ".csv"} | EXTRA_EXTS
IMAGE_EXTS = {".png", ".jpg", ".jpeg", ".gif", ".webp", ".bmp", ".tif", ".tiff"}

def left():
    return budget - (time.monotonic() - t0)

def pdf_text(path):
    try:
        import fitz
        doc = fitz.open(path)
        parts, is_drawing = [], False
        for i, page in enumerate(doc):
            txt_p = page.get_text() or ""
            parts.append(f"[Page {i+1}/{len(doc)}]\n{txt_p}")
            if not is_drawing and i < 12:
                try:
                    w, h = page.rect.width, page.rect.height
                    if max(w, h) > 1008:
                        is_drawing = True
                    elif len(txt_p.strip()) < 600 and (len(page.get_drawings()) >= 40 or len(page.get_images()) >= 1):
                        is_drawing = True
                except Exception:
                    pass
            if left() < 5:
                parts.append("[... extraction stopped: time budget ...]")
                break
        return "\n".join(parts), is_drawing, len(doc)
    except Exception:
        pass
    try:
        import pypdf
        r = pypdf.PdfReader(path)
        parts = []
        for i, page in enumerate(r.pages):
            parts.append(f"[Page {i+1}/{len(r.pages)}]\n{page.extract_text() or ''}")
            if left() < 5:
                parts.append("[... extraction stopped: time budget ...]")
                break
        return "\n".join(parts), False, len(r.pages)
    except Exception:
        pass
    import pdfplumber
    parts = []
    with pdfplumber.open(path) as pdf:
        n_pg = len(pdf.pages)
        for i, page in enumerate(pdf.pages):
            parts.append(f"[Page {i+1}/{n_pg}]\n{page.extract_text() or ''}")
            if left() < 5:
                parts.append("[... extraction stopped: time budget ...]")
                break
    return "\n".join(parts), False, n_pg

def _docx_hf_parts(path):
    import xml.etree.ElementTree as ET
    headers, footers = [], []
    try:
        with zipfile.ZipFile(path) as zf:
            names = sorted(zf.namelist())
            for nm in names:
                is_h = nm.startswith("word/header") and nm.endswith(".xml")
                is_f = nm.startswith("word/footer") and nm.endswith(".xml")
                if not (is_h or is_f):
                    continue
                root = ET.fromstring(zf.read(nm))
                ns = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
                lines = ["".join(t.text or "" for t in p.iter(ns + "t")).strip() for p in root.iter(ns + "p")]
                lines = [ln for ln in lines if ln]
                if lines:
                    (headers if is_h else footers).extend(lines)
    except Exception:
        pass
    return headers, footers

def docx_text(path):
    try:
        import docx
        d = docx.Document(path)
        parts = []
        headers, footers = _docx_hf_parts(path)
        parts.extend(headers)
        body = d.element.body
        # paragraphs and tables in document order
        for child in body.iterchildren():
            tag = child.tag.rsplit("}", 1)[-1]
            if tag == "p":
                t = "".join(n.text or "" for n in child.iter() if n.tag.endswith("}t"))
                if t.strip():
                    parts.append(t)
            elif tag == "tbl":
                for row in child.iter():
                    if row.tag.endswith("}tr"):
                        cells = []
                        for cell in row:
                            if cell.tag.endswith("}tc"):
                                p_txts = [
                                    "".join(n.text or "" for n in p.iter() if n.tag.endswith("}t")).strip()
                                    for p in cell.iter() if p.tag.endswith("}p")
                                ]
                                c_txt = " ".join(x for x in p_txts if x)
                                if not c_txt:
                                    c_txt = "".join((n.text or "") for n in cell.iter() if n.tag.endswith("}t")).strip()
                                cells.append(c_txt)
                        if any(cells):
                            parts.append(" | ".join(cells))
        parts.extend(footers)
        return "\n".join(parts)
    except Exception:
        import xml.etree.ElementTree as ET
        headers, footers = _docx_hf_parts(path)
        with zipfile.ZipFile(path) as zf:
            root = ET.fromstring(zf.read("word/document.xml"))
        ns = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
        paras = ["".join(t.text or "" for t in p.iter(ns + "t")) for p in root.iter(ns + "p")]
        return "\n".join(headers + [p for p in paras if p.strip()] + footers)

def xlsx_text(path):
    import openpyxl
    wb = openpyxl.load_workbook(path, read_only=True, data_only=True)
    out = []
    for name in wb.sheetnames:
        out.append(f"--- Sheet: {name} ---")
        for row in wb[name].iter_rows(values_only=True):
            if any(v is not None and str(v).strip() for v in row):
                out.append(" | ".join("" if v is None else str(v) for v in row))
            if len(out) > 60000:
                out.append("[... rows truncated ...]")
                break
    wb.close()
    return "\n".join(out)

def csv_text(path):
    lines = []
    n = 0
    with open(path, "r", encoding="utf-8", errors="replace") as f:
        for i, ln in enumerate(f):
            if i < 60:
                lines.append(ln.rstrip("\r\n")[:600])
            n = i + 1
    return f"[CSV data file: {n} rows; first {len(lines)} shown - parse the file itself for the data]\n" + "\n".join(lines)

def extract(path, ext):
    if ext == ".pdf":
        return pdf_text(path)
    if ext == ".docx":
        return docx_text(path), False, 0
    if ext in (".xlsx", ".xlsm"):
        return xlsx_text(path), False, 0
    if ext == ".csv":
        return csv_text(path), False, 0
    if ext in EXTRA_EXTS:
        return extra_text(path, ext, MAX_CHARS), False, 0
    with open(path, "r", encoding="utf-8", errors="replace") as f:
        return f.read(MAX_CHARS), False, 0

def _doc_summary(rel, status, txt, is_drawing, n_pages):
    lines = []
    for ln in (txt or "").splitlines():
        s = " ".join(ln.split())
        if len(s) < 4 or s.startswith("[Page ") or s.startswith("--- Sheet:") or s.startswith("SOURCE:"):
            continue
        if re.fullmatch(r"[\d\W_]+", s):
            continue
        lines.append(s)
        if len(lines) >= 2:
            break
    summary = " / ".join(lines)
    if len(summary) > 115:
        summary = summary[:112] + "..."
    size_tag = f"{n_pages}p" if n_pages else f"{max(1, len(txt) // 1000)}k"
    return size_tag, summary

# Reuse the vault's document ids and status when the vault was built.
nodes = []
try:
    with open("/tmp/_ple_vault/graph.json", encoding="utf-8") as f:
        nodes = json.load(f).get("nodes") or []
except Exception:
    nodes = []
docs = []
if nodes:
    for n in nodes:
        p = os.path.join(workdir, n.get("rel", ""))
        if os.path.isfile(p):
            docs.append({"id": n["id"], "rel": n["rel"], "path": p, "ext": n.get("ext") or os.path.splitext(p)[1].lower(),
                         "status": n.get("status", "active"), "type": n.get("doc_type", "")})
else:
    idx = 0
    for root, dirs, files in os.walk(workdir):
        dirs[:] = sorted(d for d in dirs if d not in SKIP_DIRS and not d.startswith("."))
        for fn in sorted(files):
            ext = os.path.splitext(fn)[1].lower()
            if ext not in DOC_EXTS or fn.startswith("."):
                continue
            p = os.path.join(root, fn)
            rel = os.path.relpath(p, workdir)
            stem = re.sub(r"[^A-Za-z0-9._-]+", "_", os.path.splitext(fn)[0])[:44]
            sup = bool(re.search(r"(?:^|[^a-z])(superseded|cancelled|canceled|void|obsolete)(?:[^a-z]|$)", rel, re.I))
            status = "brief" if fn.lower() == "task.md" else ("superseded" if sup else "active")
            docs.append({"id": f"{idx:02d}_{stem}", "rel": rel, "path": p, "ext": ext,
                         "status": status, "type": ""})
            idx += 1

# Small files first, so a time-out costs only the largest documents.
docs.sort(key=lambda d: os.path.getsize(d["path"]))
index = []
for d in docs:
    if left() < 8:
        index.append({**{k: d[k] for k in ("id", "rel", "status")}, "chars": 0, "complete": False, "note": "skipped: time budget"})
        continue
    try:
        txt, is_drawing, n_pages = extract(d["path"], d["ext"])
        complete = "extraction stopped" not in txt[-200:]
    except Exception as e:
        txt, complete, is_drawing, n_pages = f"[extraction error: {e}]", False, False, 0
    if len(txt) > MAX_CHARS:
        txt, complete = txt[:MAX_CHARS] + "\n[... truncated at 4,000,000 chars ...]", False
    header = f"SOURCE: {d['rel']} | STATUS: {d['status']} | TYPE: {d['type']} | CHARS: {len(txt)}\n\n"
    try:
        with open(os.path.join(OUT, d["id"] + ".txt"), "w", encoding="utf-8") as f:
            f.write(header + txt)
    except Exception:
        continue
    size_tag, summary = _doc_summary(d["rel"], d["status"], txt, is_drawing, n_pages)
    flags = (" | SUPERSEDED" if d["status"] == "superseded" else "") + (" | DRAWING-PDF" if is_drawing else "")
    dline = f"{d['id']} | {d['rel']} | {size_tag}{flags}" + (f" | {summary}" if summary else "")
    if len(dline) > 195:
        dline = dline[:192] + "..."
    index.append({"id": d["id"], "rel": d["rel"], "status": d["status"], "chars": len(txt),
                  "complete": complete, "drawing": is_drawing, "pages": n_pages, "dossier": dline})
with open(os.path.join(OUT, "INDEX.json"), "w", encoding="utf-8") as f:
    json.dump([{k: v for k, v in i.items() if k != "dossier"} for i in index], f, indent=1)
# Folder-sorted document dossier so every report, drawing and log is visible at Turn 0
dossier_entries = sorted((i for i in index if i.get("chars") and i.get("dossier")), key=lambda i: i["rel"])
all_dossier_lines = [i["dossier"] for i in dossier_entries]
with open("/tmp/_ple_vault/DOSSIER.md", "w", encoding="utf-8") as f:
    f.write("# Project Record Dossier\n\n" + "\n".join(all_dossier_lines) + "\n")
drawing_pdfs = sorted(i["rel"] for i in dossier_entries if i.get("drawing") and i.get("status") != "superseded")[:30]
dossier_lines, d_chars = [], 0
for dl in all_dossier_lines[:80]:
    if d_chars + len(dl) + 1 > 11_000:
        break
    dossier_lines.append(dl)
    d_chars += len(dl) + 1
doc_catalog = [{"id": i["id"], "rel": i["rel"], "status": i["status"], "drawing": bool(i.get("drawing"))}
               for i in dossier_entries[:150]]
# Files the index does not hold, so the model knows to open them another way.
indexed = {i["rel"] for i in index if i.get("chars")}
not_indexed, images = [], 0
for root, dirs, files in os.walk(workdir):
    dirs[:] = sorted(d for d in dirs if d not in SKIP_DIRS and not d.startswith("."))
    for fn in sorted(files):
        if fn.startswith("."):
            continue
        rel = os.path.relpath(os.path.join(root, fn), workdir)
        ext = os.path.splitext(fn)[1].lower()
        if rel in indexed or fn.lower() == "task.md":
            continue
        if ext in IMAGE_EXTS:
            images += 1
        not_indexed.append(rel)
with open(os.path.join(OUT, "NOT_INDEXED.txt"), "w", encoding="utf-8") as f:
    f.write("\n".join(not_indexed))
done = sum(1 for i in index if i.get("chars"))
print("FULLTEXT_RESULT:" + json.dumps({"not_indexed": not_indexed[:40], "not_indexed_count": len(not_indexed),
      "images": images, "docs": len(index), "written": done,
      "complete": sum(1 for i in index if i.get("complete")), "chars": sum(i.get("chars", 0) for i in index),
      "drawing_pdfs": drawing_pdfs, "dossier_lines": dossier_lines, "doc_catalog": doc_catalog,
      "seconds": round(time.monotonic() - t0, 1)}))
'''

_BUILD_SCRIPT = READERS_SRC + _BUILD_SCRIPT

# Runs in the task container. argv[1] = JSON request.
_SEARCH_SCRIPT = r'''
import json, os, re, sys

req = json.loads(sys.argv[1])
OUT = "/tmp/_ple_vault/fulltext"
query = str(req.get("query") or "").strip()
doc_filter = str(req.get("doc") or "").strip().lower()
outline = bool(req.get("outline"))
limit = max(1, min(int(req.get("limit") or 8), 25))
include_sup = bool(req.get("include_superseded"))

HEADING_RES = [
    re.compile(r"^(§\s*\d+[\w.\-]*(?:\s*\([a-z0-9]{1,4}\))*)"),
    re.compile(r"^((?:Section|SECTION|Sec\.|Paragraph|PARAGRAPH|Para\.?|Article|ARTICLE|Clause|CLAUSE|Part|PART|Subpart|SUBPART|Chapter|CHAPTER|Appendix|APPENDIX|Annex|ANNEX|Table|TABLE|Figure|FIGURE|Exhibit|EXHIBIT|Item|ITEM)\s+[A-Z0-9][\w.\-–]*)"),
    re.compile(r"^(\d{1,2}-\d{1,3}(?:\.\d{1,3}){0,4})\s+\S"),
    re.compile(r"^(\d{1,2}(?:\.\d{1,3}){1,5}\.?)\s+[A-Z(\"']"),
    re.compile(r"^(\d{1,2}\.)\s+[A-Z][A-Za-z]"),
    re.compile(r"^([A-Z]{1,3}-?\d{1,4}(?:\.\d{1,3}){0,3})\s+[A-Z][a-z]"),
]
PAGE_RE = re.compile(r"^\[Page (\d+)/(\d+)\]")

def heading_of(line):
    s = line.strip()
    if not s or len(s) > 220:
        return None
    for k, rx in enumerate(HEADING_RES):
        # the looser numbered patterns only count on short, heading-like lines
        if k >= 2 and len(s) > 90:
            continue
        if rx.match(s):
            return s[:110]
    return None

def load_index():
    try:
        with open(os.path.join(OUT, "INDEX.json"), encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return []

index = load_index()
if not index:
    print("clause_search: the full-text store is not built yet (it is built at the start of the run). "
          "Use vault_search or read the files directly.")
    raise SystemExit(0)
docs = [d for d in index if d.get("chars")]
if doc_filter:
    docs = [d for d in docs if doc_filter in d["id"].lower() or doc_filter in d["rel"].lower()]
    if not docs:
        print(f"clause_search: no document matches doc={doc_filter!r}. Documents: " +
              ", ".join(d["id"] for d in index[:80]))
        raise SystemExit(0)

def lines_of(d):
    with open(os.path.join(OUT, d["id"] + ".txt"), encoding="utf-8", errors="replace") as f:
        return f.read().splitlines()

if outline:
    for d in docs[:3]:
        lines = lines_of(d)
        page, seen, out = None, set(), []
        for ln in lines:
            pm = PAGE_RE.match(ln)
            if pm:
                page = pm.group(1)
                continue
            h = heading_of(ln)
            if h and h not in seen:
                seen.add(h)
                out.append(f"  p{page or '-'}  {h}")
        print(f"== {d['id']} ({d['rel']}) status={d['status']} chars={d['chars']}: {len(out)} headings")
        print("\n".join(out[:400]) + ("\n  ... (more; narrow with clause_search query)" if len(out) > 400 else ""))
    raise SystemExit(0)

if not query:
    print("clause_search: give a query (keywords, a quoted phrase or a regex), or outline=true with doc=...")
    raise SystemExit(0)

phrases = re.findall(r'"([^"]+)"', query)
rest = re.sub(r'"[^"]+"', " ", query)
regex = None
if re.search(r"(?:\\\w|\||\.\*|\.\+|\^|\$)", rest) and not phrases:
    try:
        regex = re.compile(rest.strip(), re.I)
    except re.error:
        regex = None
terms = [t.lower() for t in phrases] + [t.lower() for t in re.findall(r"[\w.§%/-]{2,}", rest)]
if not terms and regex is None:
    print("clause_search: no usable search terms")
    raise SystemExit(0)

def _run_search(use_regex, use_terms):
    out_hits = []
    for d in docs:
        sup = d.get("status") == "superseded"
        if sup and not include_sup and not doc_filter:
            continue
        lines = lines_of(d)
        low = [ln.lower() for ln in lines]
        page, head = None, None
        pages, heads = [], []
        for ln in lines:
            pm = PAGE_RE.match(ln)
            if pm:
                page = pm.group(1)
            else:
                h = heading_of(ln)
                if h:
                    head = h
            pages.append(page)
            heads.append(head)
        for i in range(len(lines)):
            if use_regex is not None:
                if not use_regex.search(lines[i]):
                    continue
                score = 1.0
            else:
                if not use_terms or not any(t in low[i] for t in use_terms):
                    continue
                window = " ".join(low[max(0, i - 2): i + 3])
                score = sum(1 for t in use_terms if t in window) + 0.5 * sum(1 for t in use_terms if t in low[i])
            if sup:
                score -= 0.75
            if d.get("status") == "brief":
                score -= 0.5
            snippet = " ".join(x.strip() for x in lines[max(0, i - 2): i + 4] if x.strip())[:600]
            out_hits.append((score, d, i, pages[i], heads[i], snippet))
    return out_hits

hits = _run_search(regex, terms)
if not hits and regex is not None and terms:
    hits = _run_search(None, terms)

hits.sort(key=lambda h: (-h[0], h[1]["id"], h[2]))
shown, used = 0, set()
for score, d, i, page, head, snippet in hits:
    key = (d["id"], i // 6)
    if key in used:
        continue
    used.add(key)
    if shown >= limit:
        break
    flag = {"superseded": "  ** SUPERSEDED/CANCELLED - do not cite as authority **",
            "brief": "  (task brief - cite the project document it points to, not the brief)"}.get(d.get("status"), "")
    print(f"[{shown+1}] {d['id']}  ({d['rel']})  status={d['status']}{flag}")
    print(f"    clause: {head or '(no numbered heading found above)'} | page: {page or '-'} | line {i+1}")
    print(f"    {snippet}")
    shown += 1
if not shown:
    print("clause_search: no matches" + ("" if include_sup else " in active documents (try include_superseded=true or other terms)"))
else:
    print(f"({shown} of {len(hits)} matching lines shown; full text: {OUT}/<doc_id>.txt; outline=true lists a document's clauses)")
'''


def _cmd(script: str, payload: dict[str, Any]) -> str:
  code_b64 = base64.b64encode(script.encode("utf-8")).decode("ascii")
  arg_b64 = base64.b64encode(json.dumps(payload).encode("utf-8")).decode("ascii")
  return (
      'python3 -c "import base64,sys; sys.argv=[\'x\', base64.b64decode('
      f"'{arg_b64}').decode()]; exec(compile(base64.b64decode('{code_b64}')"
      ".decode(),'<fulltext>','exec'))\""
  )


async def build_fulltext(session: Any, budget_sec: int = 150) -> dict[str, Any]:
  """Writes the full text of every project document; returns counts (never raises)."""
  left = session.time_left()
  if left is not None:
    budget_sec = int(max(20, min(budget_sec, left * 0.05)))
  try:
    res = await session.exec(_cmd(_BUILD_SCRIPT, {"budget_sec": budget_sec}), budget_sec + 30)
  except Exception as exc:  # pylint: disable=broad-except
    return {"error": repr(exc)[:300]}
  for line in reversed((res.get("output") or "").splitlines()):
    if line.startswith("FULLTEXT_RESULT:"):
      try:
        return json.loads(line[len("FULLTEXT_RESULT:") :])
      except ValueError:
        break
  return {"error": f"exit {res.get('exit_code')}: {(res.get('output') or '')[-300:]}"}


async def clause_search(
    session: Any,
    query: str = "",
    doc: str = "",
    outline: bool = False,
    include_superseded: bool = False,
    limit: int = 8,
) -> str:
  """Searches the full-text store; returns hits with document, clause heading and page."""
  payload = {
      "query": str(query or ""),
      "doc": str(doc or ""),
      "outline": bool(outline),
      "include_superseded": bool(include_superseded),
      "limit": limit,
  }
  res = await session.exec(_cmd(_SEARCH_SCRIPT, payload), 40)
  out = res.get("output") or "(no output)"
  if res.get("exit_code") != 0:
    return f"exit code {res.get('exit_code')}\n{out}"
  return out
