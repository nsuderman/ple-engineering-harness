"""Obsidian-style Project Vault extraction, search, and Turn-0 reconciliation."""

from __future__ import annotations

import asyncio
import base64
import os
import json
import re
import time
from typing import Any

import taskbridge

from harness.agents import AUDIT_SYSTEM, RECONCILE_SYSTEM
from harness.readers import READERS_SRC
from harness.config import (
    AUDIT_MAX_TOKENS,
    COMMON_PROBED_PACKAGES,
    HARNESS_EFFORT,
    LEAN,
    PARALLEL_AUDIT_WORKERS,
    RECONCILE_MAX_TOKENS,
)

# Turn-0 cluster workers that summarise the documents into vault_truth.md (an LLM pass over
# every document). VAULT_BRIEFS=0 keeps the vault, its search and the full-text index but
# skips the workers, to measure what the briefs are worth against their time and tokens.
VAULT_BRIEFS = os.environ.get("VAULT_BRIEFS", "0" if LEAN else "1").strip().lower() not in (
    "0", "false", "no", "off")

# Development only: reuse turn-0 brief texts between test runs of the same task. With
# HARNESS_CHECKPOINT=1 each worker reply is saved under /logs/artifacts/ple_ckpt/brief_cache/
# (keyed by a hash of its prompts); HARNESS_BRIEF_CACHE_DIR (relative to the entry folder)
# points at saved replies to reuse. Same documents and code give the same prompts.
_BRIEF_CACHE_DIR = os.environ.get("HARNESS_BRIEF_CACHE_DIR", "").strip()
if _BRIEF_CACHE_DIR and not os.path.isabs(_BRIEF_CACHE_DIR):
  _BRIEF_CACHE_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), _BRIEF_CACHE_DIR)
_BRIEF_CACHE_SAVE = os.environ.get("HARNESS_CHECKPOINT", "0").strip().lower() in ("1", "true", "yes", "on")


def _brief_cache(call: Any, session: Any) -> Any:
  if not (_BRIEF_CACHE_DIR or _BRIEF_CACHE_SAVE):
    return call
  import hashlib  # pylint: disable=import-outside-toplevel

  async def cached(sess: Any, system: str, prompt: str, *args: Any, **kwargs: Any) -> str:
    key = hashlib.sha256((system + "\0" + prompt).encode("utf-8")).hexdigest()[:24]
    path = os.path.join(_BRIEF_CACHE_DIR, f"{key}.txt") if _BRIEF_CACHE_DIR else ""
    if path and os.path.isfile(path):
      with open(path, encoding="utf-8") as f:
        await session.log(f"brief cache: reused {key}")
        return f.read()
    text = await call(sess, system, prompt, *args, **kwargs)
    if _BRIEF_CACHE_SAVE and text:
      try:
        await session.write_file(f"/logs/artifacts/ple_ckpt/brief_cache/{key}.txt", text)
      except Exception:  # pylint: disable=broad-except
        pass
    return text

  return cached

_AGENT_PREAMBLE_RE = re.compile(
    r"^\s*(?:i(?:'|\s*wi)?ll\s+(?:start|begin|first|read|explore|inspect|check|look|run|analyze)"
    r"|let\s+me\s+(?:start|read|explore|inspect|check|look|begin|first)"
    r"|first,?\s+i\s+(?:need\s+to|will|'ll)"
    r"|to\s+(?:complete|solve|do)\s+this,?\s+i\s+(?:need\s+to|will|'ll))",
    re.I,
)


def _is_degenerate_audit_reply(text: Any, *, min_chars: int = 250) -> bool:
  """Detects empty, truncated, or agent-preamble replies that failed Turn-0 synthesis."""
  if not isinstance(text, str):
    return True
  s = text.strip()
  if len(s) < min_chars:
    return True
  if (
      len(s) < 700
      and "###" not in s
      and "## " not in s
      and _AGENT_PREAMBLE_RE.search(s[:260])
  ):
    return True
  return False

_RENDER_TAGS_HELPER = r"""
def render_tags_md(nodes, tag_counts):
    groups = [
        ("Status", lambda t: t.startswith("#status/") or t == "#verified"),
        ("Document Type", lambda t: t.startswith("#type/")),
        ("Conflicts", lambda t: t.startswith("#conflict/")),
        ("Disciplines", lambda t: t.startswith("#discipline/")),
    ]
    by_tag = {}
    for n in nodes:
        for t in (n.get("tags") or []):
            by_tag.setdefault(t, []).append(n["id"])
    lines = ["# Project Vault — Tag Index\n"]
    used = set()
    for gname, pred in groups:
        matched = sorted(t for t in by_tag if pred(t))
        if not matched:
            continue
        lines.append(f"## {gname}")
        for t in matched:
            used.add(t)
            refs = ", ".join(f"[[{did}]]" for did in sorted(by_tag[t]))
            lines.append(f"- `{t}` ({len(by_tag[t])}): {refs}")
        lines.append("")
    other = sorted(t for t in by_tag if t not in used)
    if other:
        lines.append("## General & File Tags")
        for t in other:
            refs = ", ".join(f"[[{did}]]" for did in sorted(by_tag[t]))
            lines.append(f"- `{t}` ({len(by_tag[t])}): {refs}")
        lines.append("")
    return "\n".join(lines).rstrip() + "\n"
"""

_AUDIT_EXTRACT_SCRIPT = r"""
import csv, importlib.util, json, os, re, zipfile

workdir = os.getcwd()
os.makedirs("/tmp/_ple_audit", exist_ok=True)
os.makedirs("/tmp/_ple_vault/docs", exist_ok=True)
pkgs = [
    p for p in (
        "numpy", "scipy", "pandas", "openpyxl", "ezdxf", "reportlab",
        "pdfplumber", "pypdf", "fitz", "docx", "ifcopenshell", "shapely", "yaml"
    )
    if importlib.util.find_spec(p) is not None
]

skip_dirs = {"output", "submission", ".git", "__pycache__", "node_modules", ".venv", "venv"}
exts = {".md", ".txt", ".docx", ".pdf", ".xlsx", ".xlsm", ".csv", ".json", ".yaml", ".yml", ".dxf", ".xml"} | EXTRA_EXTS
candidates = []
task_md_text = ""

for root, dirs, files in os.walk(workdir):
    dirs[:] = sorted(d for d in dirs if d not in skip_dirs and not d.startswith("."))
    for fname in sorted(files):
        fpath = os.path.join(root, fname)
        rel = os.path.relpath(fpath, workdir)
        ext = os.path.splitext(fname)[1].lower()
        if fname.lower() == "task.md" and not task_md_text:
            try:
                with open(fpath, "r", encoding="utf-8", errors="replace") as f:
                    task_md_text = f.read(60000)
            except Exception:
                pass
            continue
        if ext in exts and fname not in ("SHA256SUMS",):
            try:
                sz = os.path.getsize(fpath)
            except OSError:
                sz = 0
            candidates.append((fpath, rel, ext, sz))

if task_md_text:
    try:
        with open("/tmp/_ple_vault/TASK_SPEC.md", "w", encoding="utf-8") as tsf:
            tsf.write(task_md_text)
    except Exception:
        pass

if len(candidates) < 2:
    print("__AUDIT_JSON__" + json.dumps({
        "installed_packages": pkgs,
        "task_md": task_md_text,
        "docs": [],
    }, ensure_ascii=False))
    raise SystemExit(0)

def priority_key(item):
    _, rel, ext, sz = item
    low = rel.lower()
    sup_penalty = 2 if any(k in low for k in (
        "superseded", "cancelled", "canceled", "void", "obsolete", "license"
    )) else 0
    high_pri = 0 if any(k in low for k in (
        "readme", "rfi", "addend", "amendment", "ahj", "criteria", "spec",
        "basis", "correspond", "schedule", "vendor", "econom", "site",
        "struct", "mech", "elec", "civil", "water", "standard"
    )) else 1
    big_penalty = 1 if sz > 2_000_000 else 0
    return (sup_penalty, big_penalty, high_pri, ext == ".csv", sz, rel)

candidates.sort(key=priority_key)

def read_doc(fpath, ext):
    if ext in EXTRA_EXTS:
        return extra_text(fpath, ext, 20000)
    if ext in (".md", ".txt", ".json", ".yaml", ".yml", ".xml"):
        with open(fpath, "r", encoding="utf-8", errors="replace") as f:
            return f.read(20000)
    if ext == ".csv":
        lines = []
        total_rows = 0
        with open(fpath, "r", encoding="utf-8", errors="replace") as f:
            for i, ln in enumerate(f):
                total_rows += 1
                if i < 15:
                    lines.append(ln.rstrip("\r\n")[:400])
        return f"[CSV rows: {total_rows}]\n" + "\n".join(lines)[:6000]
    if ext == ".docx":
        try:
            import docx
            d = docx.Document(fpath)
            parts = [p.text for p in d.paragraphs if p.text and p.text.strip()]
            for tbl in d.tables:
                for row in tbl.rows:
                    cells = [c.text.strip().replace("\n", " ") for c in row.cells]
                    if any(cells):
                        parts.append(" | ".join(cells))
            return "\n".join(parts)[:25000]
        except Exception:
            import xml.etree.ElementTree as ET
            with zipfile.ZipFile(fpath) as zf:
                xml_bytes = zf.read("word/document.xml")
            root = ET.fromstring(xml_bytes)
            txt = " ".join(root.itertext())
            return re.sub(r"\s+", " ", txt)[:25000]
    if ext == ".pdf":
        chunks = []
        total = 0
        try:
            import pypdf
            reader = pypdf.PdfReader(fpath)
            for pi, page in enumerate(reader.pages[:35]):
                t = page.extract_text() or ""
                if t.strip():
                    s = f"[Page {pi+1}/{len(reader.pages)}]\n{t}"
                    chunks.append(s)
                    total += len(s)
                    if total >= 25000:
                        break
            return "\n".join(chunks)[:25000]
        except Exception:
            pass
        try:
            import fitz
            doc = fitz.open(fpath)
            for pi in range(min(35, len(doc))):
                t = doc[pi].get_text() or ""
                if t.strip():
                    s = f"[Page {pi+1}/{len(doc)}]\n{t}"
                    chunks.append(s)
                    total += len(s)
                    if total >= 25000:
                        break
            return "\n".join(chunks)[:25000]
        except Exception:
            pass
        import pdfplumber
        with pdfplumber.open(fpath) as pdf:
            for pi, page in enumerate(pdf.pages[:25]):
                t = page.extract_text() or ""
                if t.strip():
                    s = f"[Page {pi+1}/{len(pdf.pages)}]\n{t}"
                    chunks.append(s)
                    total += len(s)
                    if total >= 25000:
                        break
        return "\n".join(chunks)[:25000]
    if ext in (".xlsx", ".xlsm"):
        import openpyxl
        wb = openpyxl.load_workbook(fpath, read_only=True, data_only=True)
        out = [f"[Sheets: {', '.join(wb.sheetnames)}]"]
        total = len(out[0])
        for name in wb.sheetnames:
            ws = wb[name]
            out.append(f"--- Sheet: {name} ---")
            kept = 0
            for row in ws.iter_rows(values_only=True):
                if any(v is not None and str(v).strip() for v in row):
                    vals = ["" if v is None else str(v)[:80] for v in row[:20]]
                    line = " | ".join(vals)
                    out.append(line)
                    total += len(line) + 1
                    kept += 1
                    if kept >= 60 or total >= 25000:
                        break
            if total >= 25000:
                break
        wb.close()
        return "\n".join(out)[:25000]
    return ""

SUP_NAME_RE = re.compile(r"(?:^|[^a-z0-9])(superseded|cancelled|canceled|void|obsolete)(?:[^a-z0-9]|$)", re.I)

def classify_doc(rel_sub, ext, txt):
    low = rel_sub.lower()
    head = txt[:4000].lower()
    explicit_sup = bool(SUP_NAME_RE.search(rel_sub))
    if re.search(r"addend|amendment|bulletin|(?:^|[^a-z])asi(?:[^a-z]|$)", low):
        dtype, rank = "addendum", 95
    elif re.search(r"(?:^|[^a-z])ahj(?:[^a-z]|$)|code.?official|permit.?review", low):
        dtype, rank = "ahj", 92
    elif re.search(r"(?:^|[^a-z])rfi(?:[^a-z]|$)", low):
        dtype, rank = "rfi", 90
    elif re.search(r"criteria|basis|(?:^|[^a-z])bod(?:[^a-z]|$)", low):
        dtype, rank = "criteria", 80
    elif re.search(r"correspond|letter|(?:^|[^a-z])ltr(?:[^a-z]|$)|memo|email|minutes", low):
        dtype, rank = "correspondence", 75
    elif re.search(r"spec|section.?\d{2}|\d{2}[_\s]\d{2}[_\s]\d{2}", low):
        dtype, rank = "spec", 70
    elif ext == ".dxf" or "drawing" in low:
        dtype, rank = "drawing", 65
    elif re.search(r"schedule|panel", low):
        dtype, rank = "schedule", 65
    elif re.search(r"calc|load.?profile|profile", low):
        dtype, rank = "calc", 60
    elif re.search(r"vendor|submittal|datasheet|catalog|pricing|service.?life|^vd[-_]|/vd[-_]", low):
        dtype, rank = "datasheet", 55
    elif re.search(r"standard|ufc|ufm|nist|cfr|ashrae|asme|gsa|nasa|ncei|license|manual|weather.?data|readme", low):
        dtype, rank = "standard", 50
    elif re.search(r"\baddendum\b|\bamendment\b", head):
        dtype, rank = "addendum", 95
    elif re.search(r"authority having jurisdiction", head):
        dtype, rank = "ahj", 92
    elif re.search(r"request for information", head):
        dtype, rank = "rfi", 90
    elif re.search(r"design criteria|basis of design", head):
        dtype, rank = "criteria", 80
    else:
        dtype, rank = "other", 40
    if explicit_sup:
        rank = min(rank, 10)
    return dtype, rank, explicit_sup

docs = []
top_dirs = {rel.split(os.sep)[0] for _, rel, _, _ in candidates if os.sep in rel}
strip_top = (len(top_dirs) == 1)

for idx, (fpath, rel, ext, sz) in enumerate(candidates):
    try:
        full_txt = read_doc(fpath, ext).strip()
    except Exception as e:
        full_txt = f"[Extraction error: {e}]"
    safe = re.sub(r"[^A-Za-z0-9._-]+", "_", os.path.basename(rel))[:60]
    audit_path = f"/tmp/_ple_audit/{idx:02d}_{safe}.txt"
    try:
        with open(audit_path, "w", encoding="utf-8") as af:
            af.write(f"SOURCE: {rel} ({sz} bytes)\n\n{full_txt}\n")
    except Exception:
        audit_path = ""
    stem = os.path.splitext(os.path.basename(rel))[0]
    doc_id = f"{idx:02d}_{re.sub(r'[^A-Za-z0-9._-]+', '_', stem)[:44]}"
    rel_sub = rel.split(os.sep, 1)[1] if (strip_top and os.sep in rel) else rel
    dtype, rank, explicit_sup = classify_doc(rel_sub, ext, full_txt)
    is_low_pri_sup = explicit_sup or ("license" in rel_sub.lower())
    aliases = [stem]
    stripped = re.sub(r"[_-]?(?:Rev\.?[A-Z0-9]{1,3}|SUPERSEDED|CANCELLED|CANCELED)$", "", stem, flags=re.I)
    if stripped and stripped not in aliases:
        aliases.append(stripped)
    m_code = re.match(r"^([A-Z]{1,4}(?:-[A-Z0-9]{1,6}){1,3}|[A-Z]-\d{3,4}[A-Z]?)(?:[_\s-]|$)", stem)
    if m_code and m_code.group(1) not in aliases:
        aliases.append(m_code.group(1))
    docs.append({
        "id": doc_id,
        "rel": rel,
        "basename": os.path.basename(rel),
        "stem": stem,
        "ext": ext,
        "bytes": sz,
        "chars": len(full_txt),
        "audit_file": audit_path,
        "vault_file": f"/tmp/_ple_vault/docs/{doc_id}.md",
        "doc_type": dtype,
        "authority_rank": rank,
        "aliases": aliases[:4],
        "excerpt": "",
        "_full": full_txt,
        "_rel_sub": rel_sub,
        "_sup": is_low_pri_sup,
        "_explicit_sup": explicit_sup,
    })

TOTAL_EXCERPT_CAP = 185000
n_active = sum(1 for d in docs if not d["_sup"])
per_doc_floor = min(2500, TOTAL_EXCERPT_CAP // max(1, n_active + 1))
rem_active = n_active
total_excerpt = 0
for d in docs:
    full_txt = d["_full"]
    if not d["_sup"]:
        rem_active = max(0, rem_active - 1)
    if not full_txt or total_excerpt >= TOTAL_EXCERPT_CAP:
        d["excerpt"] = ""
        continue
    if d["_sup"]:
        max_cap = 1500
        avail = max(0, TOTAL_EXCERPT_CAP - total_excerpt - rem_active * per_doc_floor)
    else:
        max_cap = 9000 if d["authority_rank"] >= 60 else 6000
        later_reserve = rem_active * per_doc_floor
        avail = max(per_doc_floor, TOTAL_EXCERPT_CAP - total_excerpt - later_reserve)
    allow = min(max_cap, avail, max(0, TOTAL_EXCERPT_CAP - total_excerpt))
    d["excerpt"] = full_txt[:allow] if allow > 0 else ""
    total_excerpt += len(d["excerpt"])

TAG_RULES = [
    ("#rfi", r"\brfi\b|request for information"),
    ("#addendum", r"\baddend(um|a)\b|\bbulletin\b|\bamendment\b"),
    ("#ahj", r"\bahj\b|authority having jurisdiction|code official|building department|permit review"),
    ("#correspondence", r"correspond|letter|\bmemo\b|meeting minutes"),
    ("#superseding", r"\bsupersed(ed|es|ing)?\b|\boverrid(e|es|ing|den)\b|\breplaces?\b|\bamendment\b|\baddendum\b|\bcancel(led|ed)\b|\bvoid(ed)?\b"),
    ("#criteria", r"criteria|basis of design|\bbod\b|design basis|performance req"),
    ("#spec", r"\bspec(ification)?s?\b|section\s+\d{2}\s\d{2}\s\d{2}"),
    ("#standard", r"\b(ashrae|asme|aci|aisc|nfpa|ieee|api|astm|ibc|asce|iso|cti|awwa|ul|ansi)\b"),
    ("#deliverable", r"deliverable|submission|checklist"),
    ("#template", r"\btemplate\b"),
    ("#mechanical", r"mechan|hvac|chiller|cooling tower|pump|boiler|ahu|cfm|gpm|ton(s|nage)|heat rejection"),
    ("#electrical", r"electr|voltage|kva|ampacity|breaker|transformer|panelboard|feeder|one-line|motor control"),
    ("#structural", r"structur|footing|rebar|concrete|steel|beam|column|seismic|wind load|kip|psf|plf|anchor|slab"),
    ("#civil", r"\bcivil\b|grading|stormwater|drainage|pipe|trench|invert|manhole|paving|earthwork|basin"),
    ("#chemical", r"chemical|reactor|distill|enthalpy|catalyst|molar|reagent"),
    ("#climate", r"climat|weather|wet.?bulb|dry.?bulb|ambient|ashrae climate|tmy"),
    ("#water", r"\bwater\b|makeup|blowdown|cycles of concentration|hardness|alkalinity|conductivity"),
    ("#economics", r"\beconom|\bcost\b|\blcc\b|life.?cycle|\bnpv\b|discount rate|escalation|utility rate|\bopex\b|\bcapex\b"),
    ("#vendor", r"vendor|submittal|datasheet|catalog|cutsheet|manufacturer|quote"),
    ("#schedule", r"schedule|equipment list|bill of materials|\bbom\b"),
    ("#drawing", r"\bdrawing\b|\bdxf\b|plan view|elevation|sheet\s+[a-z]-?\d+"),
    ("#site", r"\bsite\b|setback|property line|boundary|easement"),
    ("#safety", r"safety|relief valve|clearance|egress|hazard|fire|osha"),
    ("#controls", r"control|sequence of operation|bms|scada|setpoint|vfd|sensor|interlock"),
]
DISCIPLINE_FLAT = {
    "#mechanical", "#electrical", "#structural", "#civil", "#chemical",
    "#climate", "#water", "#economics", "#controls", "#safety", "#site",
}
MONTHS = {
    "jan": 1, "feb": 2, "mar": 3, "apr": 4, "may": 5, "jun": 6,
    "jul": 7, "aug": 8, "sep": 9, "oct": 10, "nov": 11, "dec": 12,
}
AUTH_TAGS = {"#rfi", "#addendum", "#ahj", "#correspondence", "#superseding"}
BASE_TAGS = {"#spec", "#drawing", "#schedule", "#criteria", "#vendor", "#standard", "#mechanical", "#structural", "#electrical", "#civil"}
EXT_TAGS = {".pdf": "#pdf", ".docx": "#docx", ".xlsx": "#xlsx", ".xlsm": "#xlsx", ".xls": "#xlsx", ".csv": "#csv", ".dxf": "#dxf"}
STOP_STEMS = {"readme", "index", "notes", "data", "table", "sheet", "task", "draft", "final", "summary", "schedule", "report"}

def extract_dates(txt):
    found = set()
    for m in re.finditer(r"\b(20\d{2})-(\d{2})-(\d{2})\b", txt):
        yr, mo, dy = int(m.group(1)), int(m.group(2)), int(m.group(3))
        if 1 <= mo <= 12 and 1 <= dy <= 31:
            found.add(f"{yr:04d}-{mo:02d}-{dy:02d}")
    for m in re.finditer(r"\b(Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z.]*\s+(\d{1,2}),?\s+(20\d{2})\b", txt, re.I):
        mo = MONTHS.get(m.group(1)[:3].lower(), 0)
        dy, yr = int(m.group(2)), int(m.group(3))
        if mo and 1 <= dy <= 31:
            found.add(f"{yr:04d}-{mo:02d}-{dy:02d}")
    for m in re.finditer(r"\b(\d{1,2})/(\d{1,2})/(20\d{2})\b", txt):
        mo, dy, yr = int(m.group(1)), int(m.group(2)), int(m.group(3))
        if 1 <= mo <= 12 and 1 <= dy <= 31:
            found.add(f"{yr:04d}-{mo:02d}-{dy:02d}")
    return sorted(found)

def uniq_limit(items, lim=12):
    out, seen = [], set()
    for it in items:
        k = it.strip()
        if k and k not in seen:
            seen.add(k)
            out.append(k)
            if len(out) >= lim:
                break
    return out

for d in docs:
    txt = d["_full"]
    rel_for_tags = d["_rel_sub"]
    scan_low = (rel_for_tags + "\n" + txt[:15000]).lower()
    tags = {t for t, pat in TAG_RULES if re.search(pat, scan_low)}
    tags.add(EXT_TAGS.get(d["ext"], "#text"))
    d["tags"] = sorted(tags)
    scan_ent = rel_for_tags + "\n" + txt[:20000]
    dates = extract_dates(scan_ent)
    d["dates"] = dates
    d["latest_date"] = dates[-1] if dates else ""
    d["effective_date"] = d["latest_date"]
    d["revisions"] = uniq_limit([m.group(1) for m in re.finditer(r"\b(Rev\.?\s?[A-Z0-9]{1,3}|Revision\s+[A-Z0-9]{1,3})\b", scan_ent, re.I)], 10)
    d["entities"] = {
        "drawings": uniq_limit(re.findall(r"\b((?:[ACEFLMPST]|FP|IC|EL|ME|ST|PL|AR|CE)-\d{3,4}[A-Z]?)\b", scan_ent), 15),
        "rfis": uniq_limit([re.sub(r"[-_\s#]+", " ", m.group(1).upper()) for m in re.finditer(r"(?<![A-Za-z])((?:RFI|Addendum|Bulletin|ASI)[-_\s#]?\d{1,4}|(?:CO|PR)[-_#\s]\d{1,4})\b", scan_ent, re.I)], 12),
        "specs": uniq_limit(re.findall(r"\b(\d{2}\s\d{2}\s\d{2})\b", scan_ent), 12),
        "standards": uniq_limit([re.sub(r"\s+", " ", m.group(1).upper()) for m in re.finditer(r"\b((?:ASHRAE|ASME|ACI|AISC|NFPA|IEEE|API|ASTM|IBC|ASCE|ISO|UL|CTI|ANSI|AWWA)[-\s]?[A-Z0-9.]{1,12})\b", scan_ent)], 12),
    }
    d["links"] = []
    d["backlinks"] = []

doc_by_id = {d["id"]: d for d in docs}
edge_map = {}

def add_edge(src, dst, reason):
    if src["id"] == dst["id"]:
        return
    src_sup = src["_explicit_sup"]
    dst_sup = dst["_explicit_sup"]
    src_auth = bool(AUTH_TAGS.intersection(src["tags"])) and not src_sup
    dst_auth = bool(AUTH_TAGS.intersection(dst["tags"])) and not dst_sup
    dst_base = bool(BASE_TAGS.intersection(dst["tags"])) or dst_sup
    src_base = bool(BASE_TAGS.intersection(src["tags"])) or src_sup
    newer = bool(src["latest_date"] and dst["latest_date"] and src["latest_date"] > dst["latest_date"])
    older = bool(src["latest_date"] and dst["latest_date"] and dst["latest_date"] > src["latest_date"])
    if (src_sup and not dst_sup) or ((dst_auth and not src_auth) and not dst_sup) or (older and not src_auth and not dst_sup):
        src, dst = dst, src
        src_sup, dst_sup = dst_sup, src_sup
        src_auth, dst_auth = dst_auth, src_auth
        src_base, dst_base = dst_base, src_base
        newer = bool(src["latest_date"] and dst["latest_date"] and src["latest_date"] > dst["latest_date"])
    shared_ref = reason.startswith(("shared_drawing:", "shared_spec:", "mentions:"))
    is_override = bool(
        (dst_sup and not src_sup)
        or (src_auth and not dst_auth and dst_base)
        or (newer and shared_ref and not src_sup and not dst_auth)
    )
    kind = "override_candidate" if is_override else "association"
    pair = (src["id"], dst["id"])
    cur = edge_map.get(pair)
    if cur is None:
        edge_map[pair] = {"source": src["id"], "target": dst["id"], "kind": kind, "reasons": [reason]}
    else:
        if kind == "override_candidate":
            cur["kind"] = "override_candidate"
        if reason not in cur["reasons"] and len(cur["reasons"]) < 5:
            cur["reasons"].append(reason)

for a in docs:
    low_txt = a["_full"][:24000].lower()
    if not low_txt:
        continue
    for b in docs:
        if a["id"] == b["id"]:
            continue
        bname = b["basename"].lower()
        stem_low = b["stem"].lower()
        hit = False
        if len(bname) >= 6 and bname in low_txt:
            hit = True
        elif len(stem_low) >= 5 and stem_low not in STOP_STEMS and re.search(r"\b" + re.escape(stem_low) + r"\b", low_txt):
            hit = True
        if hit:
            add_edge(a, b, f"mentions:{b['basename']}")

for ekind in ("drawings", "rfis", "specs"):
    idx_ent = {}
    for d in docs:
        for val in d["entities"][ekind]:
            idx_ent.setdefault(val, []).append(d)
    for val, grp in idx_ent.items():
        if 2 <= len(grp) <= 8:
            for i in range(len(grp)):
                for j in range(i + 1, len(grp)):
                    add_edge(grp[i], grp[j], f"shared_{ekind[:-1]}:{val}")

edges = sorted(edge_map.values(), key=lambda e: (0 if e["kind"] == "override_candidate" else 1, e["source"], e["target"]))
for e in edges:
    s_doc = doc_by_id[e["source"]]
    t_doc = doc_by_id[e["target"]]
    reason_str = ", ".join(e["reasons"][:3])
    s_doc["links"].append({"id": t_doc["id"], "rel": t_doc["rel"], "kind": e["kind"], "reason": reason_str})
    t_doc["backlinks"].append({"id": s_doc["id"], "rel": s_doc["rel"], "kind": e["kind"], "reason": reason_str})

tag_counts = {}
for d in docs:
    d["supersedes"] = [f"[[{lk['id']}]]" for lk in d["links"] if lk["kind"] == "override_candidate"]
    d["superseded_by"] = [f"[[{bl['id']}]]" for bl in d["backlinks"] if bl["kind"] == "override_candidate"]
    if d["_explicit_sup"]:
        d["status"] = "superseded"
    elif d["superseded_by"]:
        d["status"] = "conflicted"
    else:
        d["status"] = "active"
    hier = set(d["tags"])
    hier.add(f"#type/{d['doc_type']}")
    hier.add(f"#status/{d['status']}")
    for dt in DISCIPLINE_FLAT.intersection(d["tags"]):
        hier.add(f"#discipline/{dt[1:]}")
    if d["status"] == "conflicted" or d["supersedes"]:
        hier.add("#conflict/open")
    d["tags"] = sorted(hier)
    for t in d["tags"]:
        tag_counts[t] = tag_counts.get(t, 0) + 1

parent = {d["id"]: d["id"] for d in docs}
def find_root(x):
    while parent[x] != x:
        parent[x] = parent[parent[x]]
        x = parent[x]
    return x
for e in edges:
    ra, rb = find_root(e["source"]), find_root(e["target"])
    if ra != rb:
        parent[rb] = ra
comp_map = {}
for d in docs:
    comp_map.setdefault(find_root(d["id"]), []).append(d)

DISC_ORDER = ["#mechanical", "#electrical", "#structural", "#civil", "#chemical", "#climate", "#water", "#economics", "#vendor", "#criteria"]
clusters = {}
c_idx = 0
multi_comps = sorted([g for g in comp_map.values() if len(g) >= 2], key=lambda g: (-len(g), g[0]["id"]))
for grp in multi_comps:
    c_idx += 1
    cid = f"C{c_idx}"
    has_ov = any(e["kind"] == "override_candidate" and e["source"] in {x["id"] for x in grp} for e in edges)
    ctags = sorted({t for x in grp for t in x["tags"]})
    clusters[cid] = {"id": cid, "docs": [x["id"] for x in grp], "has_overrides": has_ov, "tags": ctags}
    for x in grp:
        x["cluster"] = cid
for grp in comp_map.values():
    if len(grp) == 1:
        x = grp[0]
        prim = next((t[1:] for t in DISC_ORDER if t in x["tags"]), "general")
        cid = f"T_{prim}"
        x["cluster"] = cid
        ent = clusters.setdefault(cid, {"id": cid, "docs": [], "has_overrides": False, "tags": []})
        ent["docs"].append(x["id"])
        ent["tags"] = sorted(set(ent["tags"]) | set(x["tags"]))

for d in docs:
    back_md = "\n".join(
        f"- {'**[OVERRIDE]** ' if b['kind']=='override_candidate' else ''}[[{b['id']}]] (`{b['rel']}`) — {b['reason']}"
        for b in d["backlinks"]
    ) or "- (none)"
    out_md = "\n".join(
        f"- {'**[OVERRIDE]** ' if lk['kind']=='override_candidate' else ''}[[{lk['id']}]] (`{lk['rel']}`) — {lk['reason']}"
        for lk in d["links"]
    ) or "- (none)"
    sup_warn = (
        "\n> **WARNING: SUPERSEDED / CANCELLED DOCUMENT** — Do NOT use values from this file or cite it as governing authority.\n"
        if d["status"] == "superseded" else ""
    )
    fm = (
        f"---\n"
        f"id: {d['id']}\n"
        f"source_path: {d['_rel_sub']}\n"
        f"rel: {d['rel']}\n"
        f"doc_type: {d['doc_type']}\n"
        f"authority_rank: {d['authority_rank']}\n"
        f"effective_date: \"{d['effective_date']}\"\n"
        f"latest_date: \"{d['latest_date']}\"\n"
        f"status: {d['status']}\n"
        f"supersedes: {json.dumps(d['supersedes'])}\n"
        f"superseded_by: {json.dumps(d['superseded_by'])}\n"
        f"revisions: {json.dumps(d['revisions'])}\n"
        f"cluster: {d['cluster']}\n"
        f"tags: {json.dumps(d['tags'])}\n"
        f"aliases: {json.dumps(d['aliases'])}\n"
        f"---\n\n"
        f"# [[{d['id']}]] — {d['rel']}\n"
        f"{sup_warn}\n"
        f"**Status:** `{d['status']}` | **Type:** `{d['doc_type']}` | **Authority Rank:** `{d['authority_rank']}`\n"
        f"**Tags:** {' '.join(d['tags'])}\n\n"
        f"## Backlinks (Referenced / Possibly Overridden By)\n{back_md}\n\n"
        f"## Outgoing Links\n{out_md}\n\n"
        f"## Extracted Content (EXCERPT: the first part only. Full text: `/tmp/_ple_vault/fulltext/{d['id']}.txt`; search it with `clause_search`)\n{d['_full']}\n"
    )
    try:
        with open(d["vault_file"], "w", encoding="utf-8") as vf:
            vf.write(fm)
    except Exception:
        pass

dated_docs = sorted([d for d in docs if d["latest_date"] or d["revisions"] or AUTH_TAGS.intersection(d["tags"])], key=lambda d: (d["latest_date"] or "0000-00-00", d["id"]), reverse=True)
timeline_rows = []
timeline_md_lines = ["# Revision & Governing Document Timeline\n"]
for d in dated_docs:
    auth_str = " ".join(t for t in d["tags"] if t in AUTH_TAGS)
    rev_str = ", ".join(d["revisions"])
    timeline_rows.append({"id": d["id"], "rel": d["rel"], "latest_date": d["latest_date"], "revisions": d["revisions"], "tags": d["tags"], "auth": bool(auth_str)})
    timeline_md_lines.append(f"- `{d['latest_date'] or 'undated'}` | [{d['status'].upper()}] [[{d['id']}]] (`{d['rel']}`) | {auth_str or '(baseline)'} {('[' + rev_str + ']') if rev_str else ''}")
timeline_md = "\n".join(timeline_md_lines) + "\n"
with open("/tmp/_ple_vault/timeline.md", "w", encoding="utf-8") as tf:
    tf.write(timeline_md)

override_edges = [e for e in edges if e["kind"] == "override_candidate"]
moc_lines = [
    f"# Project Vault — Map of Content (MOC)\n",
    f"- Documents: {len(docs)} | Links: {len(edges)} | Override Candidates: {len(override_edges)} | Clusters: {len(clusters)}\n",
    "## Tag Counts\n" + ", ".join(f"{k} ({v})" for k, v in sorted(tag_counts.items(), key=lambda x: (-x[1], x[0]))),
    "\n## Top Override Candidates",
]
for e in override_edges[:25]:
    moc_lines.append(f"- [[{e['source']}]] **OVERRIDES** [[{e['target']}]] ({', '.join(e['reasons'])})")
if not override_edges:
    moc_lines.append("- (no cross-file overrides detected automatically)")
moc_lines.append("\n## Clusters")
for cid, cinfo in clusters.items():
    moc_lines.append(f"- **{cid}** ({len(cinfo['docs'])} docs): " + ", ".join(f"[[{did}]]" for did in cinfo["docs"][:10]))
with open("/tmp/_ple_vault/MOC_index.md", "w", encoding="utf-8") as mf_out:
    mf_out.write("\n".join(moc_lines) + "\n")

by_dtype = {}
for d in docs:
    by_dtype.setdefault(d["doc_type"], []).append(d)
idx_lines = [
    "# Project Vault — Document Catalog (`INDEX.md`)\n",
    f"Documents: {len(docs)} | Active: {sum(1 for d in docs if d['status']=='active')} | Conflicted: {sum(1 for d in docs if d['status']=='conflicted')} | Superseded: {sum(1 for d in docs if d['status']=='superseded')}\n",
]
for dt in sorted(by_dtype):
    idx_lines.append(f"## #type/{dt}")
    for d in sorted(by_dtype[dt], key=lambda x: (-x["authority_rank"], x["id"])):
        sup_note = ""
        if d["supersedes"]:
            sup_note += f" | supersedes {', '.join(d['supersedes'][:3])}"
        if d["superseded_by"]:
            sup_note += f" | superseded_by {', '.join(d['superseded_by'][:3])}"
        idx_lines.append(
            f"- [{d['status'].upper()}] (rank {d['authority_rank']}, {d['latest_date'] or 'undated'}) [[{d['id']}]] (`{d['_rel_sub']}`){sup_note}"
        )
    idx_lines.append("")
with open("/tmp/_ple_vault/INDEX.md", "w", encoding="utf-8") as idxf:
    idxf.write("\n".join(idx_lines).rstrip() + "\n")

public_nodes = [{k: v for k, v in d.items() if not k.startswith("_")} for d in docs]
with open("/tmp/_ple_vault/TAGS.md", "w", encoding="utf-8") as tagsf:
    tagsf.write(render_tags_md(public_nodes, tag_counts))

sup_docs = [d for d in docs if d["status"] == "superseded"]
conf_lines = [
    "# Project Vault — Conflicts & Supersession Ledger (`CONFLICTS.md`)\n",
    "## Superseded / Cancelled Documents (`#status/superseded` — DO NOT CITE AS GOVERNING)",
]
if sup_docs:
    for d in sup_docs:
        conf_lines.append(f"- [[{d['id']}]] (`{d['_rel_sub']}`) `#status/superseded`")
else:
    conf_lines.append("- (none explicitly flagged in filenames)")
conf_lines.append("\n## Detected Override & Conflict Pairs")
if override_edges:
    for e in override_edges:
        conf_lines.append(f"- [[{e['target']}]] -> [[{e['source']}]] `#conflict/open` ({', '.join(e['reasons'])})")
else:
    conf_lines.append("- (no cross-file override edges detected automatically)")
with open("/tmp/_ple_vault/CONFLICTS.md", "w", encoding="utf-8") as conf_f:
    conf_f.write("\n".join(conf_lines).rstrip() + "\n")

dec_lines = [
    "# Engineering Decisions Ledger (`DECISIONS.md`)\n",
    "Use `vault_tag(target='DECISIONS.md', note=...)` to persist locked design parameters, resolved conflicts, and verified checks across compaction.\n",
    "## Locked Design Basis & Governing Parameters\n- (pending Turn-0 reconciliation & Stage-1 verification)\n",
    "## Resolved Conflicts\n- (pending)\n",
    "## Deliverable Contract Checklist\n- Check `/tmp/_ple_vault/TASK_SPEC.md` verbatim before writing the build scripts.\n",
    "## Verification Notes\n- (pending)\n",
]
with open("/tmp/_ple_vault/DECISIONS.md", "w", encoding="utf-8") as dec_f:
    dec_f.write("\n".join(dec_lines))

with open("/tmp/_ple_vault/graph.json", "w", encoding="utf-8") as gf:
    json.dump({
        "stats": {
            "docs": len(docs),
            "edges": len(edges),
            "overrides": len(override_edges),
            "clusters": len(clusters),
        },
        "installed_packages": pkgs,
        "task_md": task_md_text,
        "tag_counts": tag_counts,
        "nodes": public_nodes,
        "edges": edges,
        "override_edges": override_edges,
        "clusters": clusters,
        "timeline": timeline_rows,
    }, gf, ensure_ascii=False)

with open("/tmp/_ple_audit/_manifest.json", "w", encoding="utf-8") as mf:
    json.dump({
        "installed_packages": pkgs,
        "task_md": task_md_text,
        "docs": [{
            "rel": d["rel"],
            "bytes": d["bytes"],
            "chars": d["chars"],
            "audit_file": d["audit_file"],
            "excerpt": d["excerpt"],
        } for d in docs],
    }, mf, ensure_ascii=False)
print(f"__AUDIT_OK__ {len(docs)}")
"""

_AUDIT_EXTRACT_SCRIPT = READERS_SRC + "\n" + _RENDER_TAGS_HELPER + "\n" + _AUDIT_EXTRACT_SCRIPT

_VAULT_SEARCH_SCRIPT = r"""
import base64, json, os, re, sys

req = json.loads(base64.b64decode(sys.argv[1]).decode("utf-8"))
gpath = "/tmp/_ple_vault/graph.json"
if not os.path.exists(gpath):
    print("Vault not built yet (/tmp/_ple_vault/graph.json not found). Run read_file/bash normally.")
    raise SystemExit(0)

with open(gpath, "r", encoding="utf-8") as f:
    graph = json.load(f)

nodes = graph.get("nodes") or []
node_by_id = {n["id"]: n for n in nodes}
doc_arg = str(req.get("doc") or "").strip().lower()
ov_only = bool(req.get("overrides_only", False))
raw_tags = req.get("tags") or []
if isinstance(raw_tags, str):
    raw_tags = [raw_tags]
single_tag = str(req.get("tag") or "").strip()
if single_tag:
    raw_tags = list(raw_tags) + [single_tag]
want_tags = [(t if t.startswith("#") else "#" + t).lower() for t in raw_tags if str(t).strip()]
want_status = str(req.get("status") or "").strip().lower()
want_links = str(req.get("links_to") or "").strip().lower()
query = str(req.get("query") or "").strip()
limit = max(1, min(20, int(req.get("limit") or 8)))

if ov_only:
    ovs = graph.get("override_edges") or []
    print(f"OVERRIDE CANDIDATES ({len(ovs)}):")
    for e in ovs[:limit]:
        s = node_by_id.get(e["source"], {})
        t = node_by_id.get(e["target"], {})
        print(f"- [[{e['source']}]] ({s.get('rel','')}, status={s.get('status','active')}, {s.get('latest_date','') or 'undated'}) --> [[{e['target']}]] ({t.get('rel','')}, status={t.get('status','active')}, {t.get('latest_date','') or 'undated'}) | {', '.join(e.get('reasons') or [])}")
    if not ovs:
        print("(none)")
    raise SystemExit(0)

if doc_arg:
    matched = [n for n in nodes if doc_arg in n["id"].lower() or doc_arg in n["rel"].lower()]
    if not matched:
        print(f"No vault doc matched {doc_arg!r}.")
        raise SystemExit(0)
    matched.sort(key=lambda x: (1 if x.get("status") == "superseded" else 0, -(x.get("authority_rank") or 40), x["id"]))
    for n in matched[:3]:
        st = (n.get("status") or "active").lower()
        print(f"=== [[{n['id']}]] {n['rel']} ({n['bytes']}B) ===")
        if st == "superseded":
            print("*** WARNING: SUPERSEDED / CANCELLED — DO NOT USE AS GOVERNING AUTHORITY ***")
        print(f"Type: {n.get('doc_type','other')} | Rank: {n.get('authority_rank',40)} | Status: {st} | Date: {n.get('latest_date') or 'undated'} | Cluster: {n.get('cluster')}")
        print(f"Tags: {' '.join(n.get('tags') or [])}")
        if n.get("supersedes"):
            print(f"Supersedes: {', '.join(n['supersedes'])}")
        if n.get("superseded_by"):
            print(f"Superseded by: {', '.join(n['superseded_by'])}")
        if n.get("backlinks"):
            print("Backlinks (possibly overridden by):")
            for b in n["backlinks"]:
                print(f"  <- [[{b['id']}]] ({b['rel']}) [{b['kind']}] {b['reason']}")
        if n.get("links"):
            print("Outgoing links:")
            for lk in n["links"]:
                print(f"  -> [[{lk['id']}]] ({lk['rel']}) [{lk['kind']}] {lk['reason']}")
        vf = n.get("vault_file") or ""
        if vf and os.path.exists(vf):
            with open(vf, "r", encoding="utf-8", errors="replace") as fp:
                txt = fp.read()
            idx_c = txt.find("## Extracted Content\n")
            body = txt[idx_c + 21:] if idx_c >= 0 else txt
            print("--- Content Preview ---")
            print(body[:4500])
    raise SystemExit(0)

pat = None
if query:
    try:
        pat = re.compile(query, re.I)
    except re.error:
        pat = re.compile(re.escape(query), re.I)

def node_links_match(n, needle):
    for lk in (n.get("links") or []):
        if needle in (lk.get("id") or "").lower() or needle in (lk.get("rel") or "").lower():
            return True
    for bl in (n.get("backlinks") or []):
        if needle in (bl.get("id") or "").lower() or needle in (bl.get("rel") or "").lower():
            return True
    for ref in (n.get("supersedes") or []) + (n.get("superseded_by") or []):
        if needle in str(ref).lower():
            return True
    return False

hits = []
for n in nodes:
    ntags = {t.lower() for t in (n.get("tags") or [])}
    if want_tags and not all(t in ntags for t in want_tags):
        continue
    st = (n.get("status") or "active").lower()
    if want_status and st != want_status:
        continue
    if want_links and not node_links_match(n, want_links):
        continue
    score = 0
    snips = []
    vf = n.get("vault_file") or ""
    body = ""
    if vf and os.path.exists(vf):
        with open(vf, "r", encoding="utf-8", errors="replace") as fp:
            raw_v = fp.read()
        idx_c = raw_v.find("## Extracted Content\n")
        body = raw_v[idx_c + 21:] if idx_c >= 0 else raw_v
    elif n.get("excerpt"):
        body = n["excerpt"]
    if pat:
        matches = list(pat.finditer(body))
        if not matches and not pat.search(n["rel"]):
            continue
        score = len(matches) + (5 if pat.search(n["rel"]) else 0) + (2 if any(b.get("kind") == "override_candidate" for b in n.get("backlinks") or []) else 0)
        lines = body.splitlines()
        for li, ln in enumerate(lines):
            if pat.search(ln):
                lo = max(0, li - 1)
                hi = min(len(lines), li + 2)
                snips.append(" | ".join(x.strip() for x in lines[lo:hi] if x.strip())[:240])
                if len(snips) >= 3:
                    break
    else:
        score = len(n.get("backlinks") or []) + (3 if "#rfi" in ntags or "#addendum" in ntags or "#ahj" in ntags else 0)
        snips = [ln.strip()[:220] for ln in body.splitlines() if ln.strip()][:2]
    hits.append((score, n, snips))

hits.sort(key=lambda item: (1 if (item[1].get("status") or "active").lower() == "superseded" else 0, -item[0], -(item[1].get("authority_rank") or 40), item[1]["rel"]))
print(f"VAULT SEARCH HITS: {len(hits)} (showing up to {limit})")
for sc, n, snips in hits[:limit]:
    st = (n.get("status") or "active").lower()
    bl = ", ".join(f"[[{b['id']}]]" for b in (n.get("backlinks") or [])[:4])
    print(f"\n- [[{n['id']}]] {n['rel']} | type={n.get('doc_type','other')} | rank={n.get('authority_rank',40)} | status={st} | date={n.get('latest_date') or 'undated'} | vault={n.get('vault_file')}")
    print(f"  Tags: {' '.join(n.get('tags') or [])}")
    if st == "superseded":
        print("  *** WARNING: SUPERSEDED / CANCELLED — DO NOT USE AS GOVERNING AUTHORITY ***")
    if n.get("supersedes"):
        print(f"  Supersedes: {', '.join(n['supersedes'][:4])}")
    if n.get("superseded_by"):
        print(f"  Superseded by: {', '.join(n['superseded_by'][:4])}")
    if bl:
        print(f"  Backlinks: {bl}")
    for sn in snips:
        print(f"  > {sn}")
"""

_VAULT_TAG_SCRIPT = _RENDER_TAGS_HELPER + "\n" + r"""
import base64, datetime, json, os, re, sys

req = json.loads(base64.b64decode(sys.argv[1]).decode("utf-8"))
target = str(req.get("target") or "").strip()
note = str(req.get("note") or "").strip()
status = str(req.get("status") or "").strip().lower()

def norm_tags(val):
    if val is None:
        return []
    if isinstance(val, str):
        parts = re.split(r"[\s,]+", val.strip())
    elif isinstance(val, list):
        parts = [str(x).strip() for x in val]
    else:
        return []
    out = []
    for p in parts:
        p = p.strip()
        if not p:
            continue
        if not p.startswith("#"):
            p = "#" + p
        if p not in out:
            out.append(p)
    return out

add_tags = norm_tags(req.get("add_tags"))
rem_tags = norm_tags(req.get("remove_tags"))
rem_low = {t.lower() for t in rem_tags}
now_ts = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")

if not target:
    print("error: target is required")
    raise SystemExit(0)

base_t = os.path.basename(target).lower()
if base_t in ("decisions.md", "decisions", "conflicts.md", "conflicts"):
    fname = "DECISIONS.md" if base_t.startswith("decisions") else "CONFLICTS.md"
    lpath = f"/tmp/_ple_vault/{fname}"
    os.makedirs("/tmp/_ple_vault", exist_ok=True)
    if not os.path.exists(lpath):
        with open(lpath, "w", encoding="utf-8") as lf:
            lf.write(f"# {fname[:-3]} Ledger\n")
    tag_str = (" " + " ".join(add_tags)) if add_tags else ""
    st_str = f" [status={status}]" if status else ""
    entry_body = note or "(updated entry)"
    entry = f"\n- `{now_ts}`{st_str}{tag_str}: {entry_body}\n"
    with open(lpath, "a", encoding="utf-8") as lf:
        lf.write(entry)
    print(f"Appended entry to {lpath} ({len(entry)} bytes).")
    print("__VTAG_META__" + json.dumps({
        "target_type": "ledger",
        "status": status or "logged",
        "added_count": len(add_tags),
        "removed_count": len(rem_tags),
        "has_note": bool(note),
    }))
    raise SystemExit(0)

VALID_STATUSES = {"active", "superseded", "conflicted", "verified"}
if status and status not in VALID_STATUSES:
    print(f"error: invalid status {status!r}; allowed: active, superseded, conflicted, verified")
    raise SystemExit(0)

gpath = "/tmp/_ple_vault/graph.json"
if not os.path.exists(gpath):
    print("error: vault not built yet (/tmp/_ple_vault/graph.json missing)")
    raise SystemExit(0)

with open(gpath, "r", encoding="utf-8") as f:
    graph = json.load(f)

nodes = graph.get("nodes") or []
tlow = target.lower()
matched = [n for n in nodes if n["id"] == target]
if not matched:
    matched = [n for n in nodes if n["id"].lower() == tlow]
if not matched:
    matched = [n for n in nodes if n.get("basename", "").lower() == tlow or n.get("rel", "").lower() == tlow]
if not matched:
    matched = [n for n in nodes if tlow in n["id"].lower() or tlow in n.get("rel", "").lower()]

if not matched:
    print(f"error: no vault document matched {target!r}")
    raise SystemExit(0)
if len(matched) > 1:
    cands = ", ".join(n["id"] for n in matched[:8])
    print(f"error: target {target!r} matched {len(matched)} documents ({cands}); specify exact doc id")
    raise SystemExit(0)

node = matched[0]
cur_tags = list(node.get("tags") or [])
new_tags = [t for t in cur_tags if t.lower() not in rem_low]
if status:
    node["status"] = status
    new_tags = [t for t in new_tags if not t.lower().startswith("#status/")]
    st_tag = f"#status/{status}"
    if st_tag not in new_tags:
        new_tags.append(st_tag)
    if status == "verified" and "#verified" not in rem_low and "#verified" not in {x.lower() for x in new_tags}:
        new_tags.append("#verified")

existing_low = {t.lower() for t in new_tags}
for t in add_tags:
    if t.lower() not in existing_low:
        new_tags.append(t)
        existing_low.add(t.lower())
node["tags"] = sorted(set(new_tags))

tag_counts = {}
for n in nodes:
    for t in (n.get("tags") or []):
        tag_counts[t] = tag_counts.get(t, 0) + 1
graph["tag_counts"] = tag_counts

with open(gpath, "w", encoding="utf-8") as f:
    json.dump(graph, f, ensure_ascii=False)

with open("/tmp/_ple_vault/TAGS.md", "w", encoding="utf-8") as tf:
    tf.write(render_tags_md(nodes, tag_counts))

vf = node.get("vault_file") or ""
if vf and os.path.exists(vf):
    with open(vf, "r", encoding="utf-8", errors="replace") as fp:
        md = fp.read()
    m_fm = re.match(r"^---\n(.*?)\n---\n", md, re.S)
    if m_fm:
        fm_lines = m_fm.group(1).splitlines()
        out_fm = []
        seen_st, seen_tg = False, False
        for ln in fm_lines:
            if ln.startswith("status:"):
                out_fm.append(f"status: {node.get('status', 'active')}")
                seen_st = True
            elif ln.startswith("tags:"):
                out_fm.append(f"tags: {json.dumps(node['tags'])}")
                seen_tg = True
            else:
                out_fm.append(ln)
        if not seen_st:
            out_fm.append(f"status: {node.get('status', 'active')}")
        if not seen_tg:
            out_fm.append(f"tags: {json.dumps(node['tags'])}")
        md = "---\n" + "\n".join(out_fm) + "\n---\n" + md[m_fm.end():]
    md = re.sub(r"^\*\*Tags:\*\*.*$", "**Tags:** " + " ".join(node["tags"]), md, flags=re.M)
    md = re.sub(
        r"^\*\*Status:\*\* `[^`]*`",
        f"**Status:** `{node.get('status', 'active')}`",
        md,
        flags=re.M,
    )
    if note:
        note_line = f"- `{now_ts}`: {note}\n"
        if "## Engineer Notes\n" in md:
            md = md.replace("## Engineer Notes\n", f"## Engineer Notes\n{note_line}", 1)
        elif "## Extracted Content\n" in md:
            md = md.replace("## Extracted Content\n", f"## Engineer Notes\n{note_line}\n## Extracted Content\n", 1)
        else:
            md = md.rstrip() + f"\n\n## Engineer Notes\n{note_line}"
    with open(vf, "w", encoding="utf-8") as fp:
        fp.write(md)

print(f"Updated [[{node['id']}]]: status={node.get('status','active')}, tags={' '.join(node['tags'])}" + (f", note recorded" if note else ""))
print("__VTAG_META__" + json.dumps({
    "target_type": "doc",
    "status": node.get("status", "active"),
    "added_count": len(add_tags),
    "removed_count": len(rem_tags),
    "has_note": bool(note),
}))
"""


class VaultManager:
  """Manages Turn-0 vault construction, reconciliation, and `vault_search`."""

  def __init__(self, session: Any, telemetry: Any):
    self.session = session
    self.telemetry = telemetry

  async def parallel_audit(
      self,
      llm: Any,
      finish_margin: float,
      expected_deliverables: list[str],
      remedy_fn: Any,
  ) -> tuple[str, list[str], list[str], str]:
    """Builds the Obsidian Project Vault and runs cluster + Circle-Back audits."""
    t0 = time.monotonic()
    call_worker = _brief_cache(llm.call_worker, self.session)  # dev-only reuse (off unless set)
    b64 = base64.b64encode(_AUDIT_EXTRACT_SCRIPT.encode("utf-8")).decode(
        "ascii"
    )
    cmd = (
        'python3 -c "import base64; '
        f"exec(compile(base64.b64decode('{b64}').decode(),'<audit>','exec'))\""
    )
    try:
      res = await self.session.exec(cmd, 90)
    except taskbridge.TaskError as exc:
      await self.session.log(f"parallel_audit: exec failed ({exc})")
      return "", [], [], ""
    out_txt = res.get("output") or ""
    if res.get("exit_code") != 0:
      await self.session.log(
          f"parallel_audit: script failed exit={res.get('exit_code')}"
          f" out={out_txt[:200]}"
      )
      return "", [], [], ""
    if "__AUDIT_OK__" not in out_txt:
      if "__AUDIT_JSON__" in out_txt:
        _, _, tail = out_txt.rpartition("__AUDIT_JSON__")
        try:
          mini = json.loads(tail.strip())
          pkgs = list(mini.get("installed_packages") or [])
          missing_pkgs = [
              p for p in COMMON_PROBED_PACKAGES if p not in set(pkgs)
          ]
          task_brief = str(mini.get("task_md") or "").strip()[:32000]
          if not task_brief and self.session.instruction:
            task_brief = (self.session.instruction or "")[:32000]
          try:
            if self.session.instruction:
              await self.session.write_file(
                  "/tmp/_ple_vault/TASK_SPEC.md",
                  self.session.instruction[:60000],
              )
          except Exception:
            pass
          return "", pkgs, missing_pkgs, task_brief
        except ValueError:
          pass
      await self.session.log(
          f"parallel_audit: missing marker out={out_txt[:200]}"
      )
      return "", [], [], ""

    graph: dict[str, Any] = {}
    try:
      raw_graph = await self.session.read_file("/tmp/_ple_vault/graph.json")
      graph = json.loads(raw_graph.decode("utf-8"))
    except (taskbridge.TaskError, ValueError):
      try:
        raw_manifest = await self.session.read_file(
            "/tmp/_ple_audit/_manifest.json"
        )
        graph = json.loads(raw_manifest.decode("utf-8"))
      except (taskbridge.TaskError, ValueError) as exc:
        await self.session.log(f"parallel_audit: graph read failed ({exc})")
        return "", [], [], ""

    timeline_md = ""
    try:
      timeline_md = (
          await self.session.read_file("/tmp/_ple_vault/timeline.md")
      ).decode("utf-8", "replace")
    except taskbridge.TaskError:
      timeline_md = ""

    pkgs = list(graph.get("installed_packages") or [])
    missing_pkgs = [p for p in COMMON_PROBED_PACKAGES if p not in set(pkgs)]
    task_md = (graph.get("task_md") or "").strip()
    task_md_brief = (task_md or (self.session.instruction or ""))[:32000]
    docs = graph.get("nodes") or graph.get("docs") or []
    edges = graph.get("edges") or []
    override_edges = graph.get("override_edges") or []
    clusters = graph.get("clusters") or {}
    tag_counts = graph.get("tag_counts") or {}
    raw_task = task_md or (self.session.instruction or "")
    if not task_md and raw_task:
      try:
        await self.session.write_file(
            "/tmp/_ple_vault/TASK_SPEC.md", raw_task[:60000]
        )
      except Exception:
        pass
    if len(docs) < 2:
      return "", pkgs, missing_pkgs, task_md_brief

    await self.telemetry.emit(
        "vault_built",
        docs=len(docs),
        edges=len(edges),
        overrides=len(override_edges),
        clusters=len(clusters),
        tag_counts=tag_counts,
        elapsed_s=round(time.monotonic() - t0, 2),
    )

    doc_by_id = {d.get("id", d["rel"]): d for d in docs}
    n_shards = max(1, PARALLEL_AUDIT_WORKERS)
    shards: list[list[dict[str, Any]]] = [[] for _ in range(n_shards)]
    shard_chars = [0] * n_shards

    ordered_groups: list[list[dict[str, Any]]] = []
    seen_ids: set[str] = set()
    if clusters:
      sorted_clusters = sorted(
          clusters.values(),
          key=lambda c: (
              0 if c.get("has_overrides") else 1,
              -len(c.get("docs") or []),
              c.get("id", ""),
          ),
      )
      for c in sorted_clusters:
        grp = [
            doc_by_id[did]
            for did in (c.get("docs") or [])
            if did in doc_by_id and did not in seen_ids
        ]
        for d in grp:
          seen_ids.add(d.get("id", d["rel"]))
        if grp:
          ordered_groups.append(grp)
    rem = [d for d in docs if d.get("id", d["rel"]) not in seen_ids]
    if rem:
      ordered_groups.append(rem)

    for grp in ordered_groups:
      ex_docs = [d for d in grp if d.get("excerpt")]
      if not ex_docs:
        continue
      grp_len = sum(len(d["excerpt"]) for d in ex_docs)
      best_i = min(range(n_shards), key=lambda i: shard_chars[i])
      if shard_chars[best_i] + grp_len <= 36000 or not shards[best_i]:
        shards[best_i].extend(ex_docs)
        shard_chars[best_i] += grp_len
      else:
        for d in ex_docs:
          bi = min(range(n_shards), key=lambda i: shard_chars[i])
          if shard_chars[bi] + len(d["excerpt"]) <= 36000 or not shards[bi]:
            shards[bi].append(d)
            shard_chars[bi] += len(d["excerpt"])

    active_shards = [s for s in shards if s]
    if len(raw_task) <= 28000:
      header_task = raw_task
    else:
      header_task = (
          raw_task[:14000]
          + "\n...[middle omitted; full text in"
          " /tmp/_ple_vault/TASK_SPEC.md]...\n"
          + raw_task[-14000:]
      )

    task_ref_block = (
        "OFFLINE DOCUMENT AUDIT (NO TOOLS AVAILABLE). The reference task"
        " specification below explains what a downstream engineer will later"
        " build; do NOT adopt that role or say you will read/explore files.\n"
        f"<REFERENCE_TASK_SPEC_DO_NOT_EXECUTE>\n{header_task}\n"
        "</REFERENCE_TASK_SPEC_DO_NOT_EXECUTE>"
    )

    prompts = []
    shard_only_bodies = []
    for idx, sh in enumerate(active_shards, start=1):
      blocks = []
      for d in sh:
        did = d.get("id", d["rel"])
        vpath = d.get("vault_file") or d.get("audit_file") or ""
        tags_str = " ".join(d.get("tags") or [])
        hdr = (
            f"=== [[{did}]] FILE {d['rel']} ({d['bytes']}B,"
            f" type={d.get('doc_type', 'other')},"
            f" rank={d.get('authority_rank', 40)},"
            f" status={d.get('status', 'active')}, tags={tags_str},"
            f" date={d.get('latest_date') or 'undated'},"
            f" revs={d.get('revisions') or []}, vault={vpath}) ==="
        )
        bls = d.get("backlinks") or []
        if bls:
          bl_str = ", ".join(
              f"[[{b['id']}]] ({b['reason']})" for b in bls[:5]
          )
          hdr += f"\n<- BACKLINKS (referenced/possibly overridden by): {bl_str}"
        blocks.append(f"{hdr}\n{d['excerpt']}")
      shard_body = (
          f"Assigned Vault cluster shard {idx}/{len(active_shards)}:\n"
          + "\n\n".join(blocks)
      )
      shard_only_bodies.append(shard_body)
      prompts.append(
          f"{task_ref_block}\n\n{shard_body}\n\n"
          "OUTPUT ONLY THE DENSE 4-SECTION TECHNICAL BRIEF FROM THE PASTED"
          " TEXT ABOVE. Do NOT mention reading or exploring files. Begin"
          " immediately with:\n### 1. GOVERNING VS SUPERSEDED"
      )

    if not prompts or not VAULT_BRIEFS:
      if prompts:
        await self.session.log(
            f"parallel_audit: vault ({len(docs)} docs); cluster briefs off (VAULT_BRIEFS=0)")
      return "", pkgs, missing_pkgs, task_md_brief

    briefs = list(
        await asyncio.gather(
            *(
                call_worker(
                    self.session,
                    AUDIT_SYSTEM,
                    p,
                    max_tokens=AUDIT_MAX_TOKENS,
                    finish_margin=finish_margin,
                    no_think=True,
                    remedy_fn=remedy_fn,
                    audit_caller=f"turn0_audit:shard_{idx}",
                    audit_turn=0,
                )
                for idx, p in enumerate(prompts, start=1)
            ),
            return_exceptions=True,
        )
    )

    degenerate_retries = 0
    retry_indices = [
        i
        for i, b in enumerate(briefs)
        if _is_degenerate_audit_reply(b, min_chars=250)
    ]
    if retry_indices:
      degenerate_retries += len(retry_indices)
      retried = await asyncio.gather(
          *(
              call_worker(
                  self.session,
                  AUDIT_SYSTEM,
                  (
                      "OFFLINE TEXT-ONLY SYNTHESIS (NO TOOLS). Summarize ONLY"
                      " the pasted engineering documents below into structured"
                      " Markdown sections. NEVER say you will read/explore"
                      " files.\n\n"
                      f"{shard_only_bodies[i]}\n\n"
                      "Begin immediately with:\n### 1. GOVERNING VS SUPERSEDED"
                  ),
                  max_tokens=AUDIT_MAX_TOKENS,
                  finish_margin=finish_margin,
                  no_think=True,
                  remedy_fn=remedy_fn,
                  audit_caller=f"turn0_audit_retry:shard_{i + 1}",
                  audit_turn=0,
              )
              for i in retry_indices
          ),
          return_exceptions=True,
      )
      for i, rb in zip(retry_indices, retried):
        if isinstance(rb, str) and rb.strip() and (
            not isinstance(briefs[i], str)
            or not _is_degenerate_audit_reply(rb, min_chars=250)
            or len(rb.strip()) > len(briefs[i].strip())
        ):
          briefs[i] = rb

    valid_briefs = [
        f"--- Cluster Audit Shard {i+1} ---\n{b.strip()}"
        for i, b in enumerate(briefs)
        if isinstance(b, str)
        and b.strip()
        and not _is_degenerate_audit_reply(b, min_chars=180)
    ]
    if not valid_briefs:
      for i, sh in enumerate(active_shards, start=1):
        lines = [f"--- Cluster Deterministic Summary Shard {i} ---"]
        for d in sh:
          did = d.get("id", d["rel"])
          tags_str = " ".join(d.get("tags") or [])
          snip = (d.get("excerpt") or "")[:500].strip()
          lines.append(
              f"#### [[{did}]] {d['rel']}"
              f" (status={d.get('status', 'active')}, tags={tags_str})\n{snip}"
          )
        valid_briefs.append("\n".join(lines))

    truth_text = ""
    if valid_briefs:
      ov_lines = [
          f"- [[{e['source']}]] -> [[{e['target']}]]"
          f" ({', '.join(e.get('reasons') or [])})"
          for e in override_edges[:25]
      ]
      reconcile_core = (
          "Expected deliverable paths:\n"
          + (
              "\n".join(f"- {p}" for p in expected_deliverables)
              if expected_deliverables
              else "(see task prompt)"
          )
          + f"\n\nChronological timeline:\n{(timeline_md or '(none)')[:5000]}\n\n"
          + "Detected Override Candidates:\n"
          + ("\n".join(ov_lines) if ov_lines else "(none detected automatically)")
          + "\n\nCluster Audit Briefs:\n"
          + "\n\n".join(valid_briefs)
      )
      reconcile_prompt = (
          f"{task_ref_block}\n\n{reconcile_core}\n\n"
          "OUTPUT ONLY THE COMPLETE CONFLICT-FREE GROUND-TRUTH MARKDOWN BRIEF."
          " Do NOT say you will read files or begin working. Begin immediately"
          " with:\n### 1. GOVERNING VS SUPERSEDED CONFLICTS"
      )
      reconciled = await call_worker(
          self.session,
          RECONCILE_SYSTEM,
          reconcile_prompt,
          max_tokens=RECONCILE_MAX_TOKENS,
          finish_margin=finish_margin,
          no_think=True,
          remedy_fn=remedy_fn,
          audit_caller="turn0_reconcile",
          audit_turn=0,
      )
      if _is_degenerate_audit_reply(reconciled, min_chars=350):
        degenerate_retries += 1
        retry_reconcile = await call_worker(
            self.session,
            RECONCILE_SYSTEM,
            (
                "OFFLINE TEXT-ONLY RECONCILIATION (NO TOOLS). Merge the"
                " Cluster Audit Briefs below into ONE dense Markdown"
                " ground-truth document. NEVER say you will read files.\n\n"
                f"{reconcile_core}\n\n"
                "Begin immediately with:\n### 1. GOVERNING VS SUPERSEDED"
                " CONFLICTS"
            ),
            max_tokens=RECONCILE_MAX_TOKENS,
            finish_margin=finish_margin,
            no_think=True,
            remedy_fn=remedy_fn,
            audit_caller="turn0_reconcile_retry",
            audit_turn=0,
        )
        if not _is_degenerate_audit_reply(retry_reconcile, min_chars=350):
          reconciled = retry_reconcile
      if _is_degenerate_audit_reply(reconciled, min_chars=250):
        truth_text = "\n\n".join(valid_briefs)
      else:
        truth_text = (reconciled or "").strip() or "\n\n".join(valid_briefs)
      try:
        await self.session.write_file("/tmp/_ple_vault/vault_truth.md", truth_text)
      except Exception:
        pass
      try:
        await self.session.write_file(
            "/tmp/_ple_vault/DECISIONS.md",
            "\n\n## Turn-0 Reconciled Summary\n" + truth_text[:12000] + "\n",
            append=True,
        )
      except Exception:
        pass
      try:
        conflict_cut = truth_text.find("\n### 2.")
        if conflict_cut < 0:
          conflict_cut = truth_text.find("\n## 2.")
        conflict_snip = (
            truth_text[:conflict_cut] if conflict_cut > 0 else truth_text[:3500]
        ).strip()
        if conflict_snip:
          await self.session.write_file(
              "/tmp/_ple_vault/CONFLICTS.md",
              "\n\n## Turn-0 Reconciled Conflict Resolution Notes\n"
              + conflict_snip[:4000]
              + "\n",
              append=True,
          )
      except Exception:
        pass

    elapsed = time.monotonic() - t0
    await self.session.log(
        f"parallel_audit: vault ({len(docs)} docs, {len(edges)} links,"
        f" {len(override_edges)} overrides) + {len(prompts)} cluster workers +"
        f" circle-back finished in {elapsed:.1f}s"
    )
    await self.telemetry.emit(
        "audit_done",
        shards=len(prompts),
        brief_chars=sum(len(b) for b in valid_briefs),
        truth_chars=len(truth_text),
        degenerate_retries=degenerate_retries,
        elapsed_s=round(elapsed, 2),
    )

    parts = [
        f"[OBSIDIAN PROJECT VAULT & CIRCLE-BACK COMPLETE (HARNESS_EFFORT={HARNESS_EFFORT}, {elapsed:.1f}s)]",
        f"Vault stats: {len(docs)} docs | {len(edges)} links | {len(override_edges)} override candidates | {len(clusters)} clusters",
        f"Installed Python packages: {', '.join(pkgs) if pkgs else '(check via python3)'}",
        f"NOT installed (do NOT import): {', '.join(missing_pkgs) if missing_pkgs else '(none)'}",
    ]
    if expected_deliverables:
      parts.append(
          "Expected deliverable path(s) parsed from task prompt:\n"
          + "\n".join(f"- {p}" for p in expected_deliverables)
      )
    if truth_text:
      parts.append(
          "=== CIRCLE-BACK GROUND TRUTH (/tmp/_ple_vault/vault_truth.md) ===\n"
          + truth_text
      )
    elif valid_briefs:
      parts.append(
          "Structured Findings by Worker:\n" + "\n\n".join(valid_briefs)
      )
    sup_docs = [d for d in docs if d.get("status") == "superseded"]
    if sup_docs:
      parts.append(
          "Superseded / Cancelled Docs (NEVER cite as governing):\n"
          + "\n".join(
              f"- [[{d.get('id', d['rel'])}]] {d['rel']} (`#status/superseded`)"
              for d in sup_docs[:20]
          )
      )
    if override_edges:
      parts.append(
          "Detected Override Edges (inspect via `vault_search(overrides_only=True)`):\n"
          + "\n".join(
              f"- [[{e['source']}]] -> [[{e['target']}]]"
              f" ({', '.join(e.get('reasons') or [])})"
              for e in override_edges[:15]
          )
      )
    if tag_counts:
      parts.append(
          "Available Obsidian #tags (filter with `vault_search(tags=[...], status=..., links_to=..., query=...)`):\n"
          + ", ".join(
              f"{k} ({v})"
              for k, v in sorted(
                  tag_counts.items(), key=lambda x: (-x[1], x[0])
              )[:24]
          )
      )
    index_lines = [
        f"- [[{d.get('id', d['rel'])}]] [{str(d.get('status', 'active')).upper()}]"
        f" {d['rel']} ({d['bytes']}B, {' '.join((d.get('tags') or [])[:4])}) ->"
        f" `{d.get('vault_file') or d.get('audit_file')}`"
        for d in docs[:50]
    ]
    if index_lines:
      parts.append("Indexed Vault Notes:\n" + "\n".join(index_lines))
    parts.append(
        "Vault Ledgers & Stage-1 Instruction:\n"
        "- Full verbatim task spec & deliverable schemas:"
        " `/tmp/_ple_vault/TASK_SPEC.md`\n"
        "- Obsidian MOC & Tag/Conflict/Decision ledgers:"
        " `/tmp/_ple_vault/INDEX.md`, `/tmp/_ple_vault/TAGS.md`,"
        " `/tmp/_ple_vault/CONFLICTS.md`, `/tmp/_ple_vault/DECISIONS.md`\n"
        "- Record locked parameters, conflict resolutions, and verified"
        " checks via `vault_tag` (persisted across compaction).\n"
        "- All .docx/.pdf/.dxf text is already in `/tmp/_ple_vault/docs/*.md`."
        " Do NOT write single-file `extract_*.py` scripts; use `vault_search`"
        " or spawn ONE `parallel_workers` batch to parse raw Excel/CSV tables"
        " concurrently into `/tmp/_ple_sub/`, consolidate `inputs.json`, then"
        " run the solver -> `results.json` -> build steps (CONTRACT.json `build_commands`)."
    )
    return "\n\n".join(parts), pkgs, missing_pkgs, task_md_brief

  async def vault_search(
      self,
      query: str = "",
      tags: Any = None,
      tag: str = "",
      status: str = "",
      links_to: str = "",
      doc: str = "",
      overrides_only: bool = False,
      limit: int = 8,
  ) -> str:
    """Searches `/tmp/_ple_vault/` by `#tags`, status, links, keyword/regex, doc, or overrides."""
    req = {
        "query": str(query or ""),
        "tags": tags if tags is not None else [],
        "tag": str(tag or ""),
        "status": str(status or ""),
        "links_to": str(links_to or ""),
        "doc": str(doc or ""),
        "overrides_only": bool(overrides_only),
        "limit": limit,
    }
    b64_script = base64.b64encode(_VAULT_SEARCH_SCRIPT.encode("utf-8")).decode(
        "ascii"
    )
    b64_req = base64.b64encode(json.dumps(req).encode("utf-8")).decode("ascii")
    cmd = (
        f"python3 -c \"import base64,sys; sys.argv=['vsearch','{b64_req}']; "
        f"exec(compile(base64.b64decode('{b64_script}').decode(),'<vsearch>','exec'))\""
    )
    res = await self.session.exec(cmd, 15)
    note = " (timed out)" if res.get("timed_out") else ""
    out = res.get("output") or "(no output)"
    return (
        f"exit code {res.get('exit_code')}{note}\n{out}"
        if res.get("exit_code") != 0
        else out
    )

  async def vault_tag(
      self,
      target: str,
      add_tags: Any = None,
      remove_tags: Any = None,
      status: str = "",
      note: str = "",
  ) -> str:
    """Updates Obsidian tags/status/notes on a vault doc or appends to DECISIONS/CONFLICTS."""
    req = {
        "target": str(target or ""),
        "add_tags": add_tags,
        "remove_tags": remove_tags,
        "status": str(status or ""),
        "note": str(note or ""),
    }
    b64_script = base64.b64encode(_VAULT_TAG_SCRIPT.encode("utf-8")).decode(
        "ascii"
    )
    b64_req = base64.b64encode(json.dumps(req).encode("utf-8")).decode("ascii")
    cmd = (
        f"python3 -c \"import base64,sys; sys.argv=['vtag','{b64_req}']; "
        f"exec(compile(base64.b64decode('{b64_script}').decode(),'<vtag>','exec'))\""
    )
    res = await self.session.exec(cmd, 15)
    note_tmo = " (timed out)" if res.get("timed_out") else ""
    raw_out = res.get("output") or "(no output)"
    if "__VTAG_META__" in raw_out:
      visible_out, _, meta_tail = raw_out.rpartition("__VTAG_META__")
      raw_out = visible_out.strip() or "(updated)"
      try:
        meta = json.loads(meta_tail.strip())
        await self.telemetry.emit(
            "vault_tag",
            target_type=str(meta.get("target_type") or "unknown"),
            status=str(meta.get("status") or ""),
            added_count=int(meta.get("added_count") or 0),
            removed_count=int(meta.get("removed_count") or 0),
            has_note=bool(meta.get("has_note")),
        )
      except (ValueError, TypeError):
        pass
    return (
        f"exit code {res.get('exit_code')}{note_tmo}\n{raw_out}"
        if res.get("exit_code") != 0
        else raw_out
    )
