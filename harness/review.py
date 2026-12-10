"""Requirements review: a second reader compares the task with what is on disk.

A model's own checks only test what it thought to check, which can pass stubs, partial tables,
or incomplete deliverables. So at a few points the harness makes one tool-free call: the task
statement plus a digest of the deliverables as they are on disk (files, archive members, row counts,
headers, headings, sheet rows, drawing layers and entities, model classes, the start of each text),
with the question "what does the task ask for that these files do not have yet?" The answer goes to
the model as its own message.

When: the first time every deliverable exists; after a rebuild, at most every REVIEW_EVERY turns;
and at the first finish on each build (a finish with gaps is refused once). At most REVIEW_MAX
reviews per run. The reviewer sees only the task statement and the deliverables.

Progress board: every BOARD_EVERY turns, before the first build too, the same reader scores the
deliverables against every requirement (MET / PARTIAL / MISSING) and names the cheapest missing
items so long reading or refinement phases do not overlook absent files or requirements.
"""

from __future__ import annotations

import base64
import hashlib
import json
import re
import shlex
from typing import Any

from harness.config import (BOARD_EVERY, BOARD_LOCK, CHECK_COVERAGE, CHECK_COVERAGE_MAX, DONE_PARTIAL_FRAC,
                            FINISH_GRACE_TURNS, REVIEW_EVERY, REVIEW_MAX)
from harness.llm import visible

DIGEST_LIMIT = 22_000  # characters of digest sent to periodic mid-run reviews/boards
FINISH_DIGEST_LIMIT = 58_000  # larger budget for final Senior PE peer review (fits zip + full vault)
DIGEST_TMP_PATH = "/tmp/_ple_vault/_digest.txt"
DIGEST_TIMEOUT_SEC = 90

# Runs in the task container with the standard library only. Prints "DIGEST:" + text.
_DIGEST_PY = r'''
import io, json, os, re, sys, zipfile
from collections import Counter
FULL = len(sys.argv) > 2 and sys.argv[2] == "1"
PER = 8500 if FULL else 2200
TEXT_CLIP = 8000 if FULL else 1500
CSV_CLIP = 12000 if FULL else 1500
REG_HEAD_A = re.compile(r"clause|section|reference|\bref\b|citation|source|document|\bdoc\b|standard|code", re.I)
REG_HEAD_B = re.compile(r"requirement|criteri|limit|value|rule|provision|description", re.I)
def clip(s, n=PER):
    return s if len(s) <= n else s[:n] + f" ...[{len(s) - n} more chars]"
def text_part(t):
    heads = [l.strip()[:90] for l in t.splitlines() if l.lstrip().startswith("#")][:40]
    return f"{len(t)} chars" + (f"; headings: {' | '.join(heads)}" if heads else "") + "\n" + clip(t, TEXT_CLIP)
XLSX_PER = 18000 if FULL else 7000
def _sheet_files(z, names):
    # Map (title, member) in workbook order via workbook.xml.rels (text sort puts sheet10 before sheet2)
    sheets = sorted((m for m in names if m.startswith("xl/worksheets/sheet") and m.endswith(".xml")),
                    key=lambda m: (len(m), m))
    if "xl/workbook.xml" not in names:
        return [(m.rsplit("/", 1)[-1], m) for m in sheets]
    wb = z.read("xl/workbook.xml").decode("utf-8", "replace")
    decl = re.findall(r"<sheet\b([^>]*)/?>", wb)
    rels = {}
    if "xl/_rels/workbook.xml.rels" in names:
        rx = z.read("xl/_rels/workbook.xml.rels").decode("utf-8", "replace")
        for a in re.findall(r"<Relationship\b([^>]*)/?>", rx):
            i = re.search(r'\bId="([^"]+)"', a); t = re.search(r'\bTarget="([^"]+)"', a)
            if i and t:
                tg = t.group(1).lstrip("/")
                rels[i.group(1)] = tg if tg.startswith("xl/") else "xl/" + tg
    out = []
    for k, a in enumerate(decl):
        nm = re.search(r'\bname="([^"]*)"', a); rid = re.search(r'\br:id="([^"]+)"', a) or re.search(r'\bid="([^"]+)"', a)
        m = rels.get(rid.group(1)) if rid else None
        if not m or m not in names:
            m = sheets[k] if k < len(sheets) else None
        if m:
            out.append(((nm.group(1) if nm else m), m))
    return out or [(m.rsplit("/", 1)[-1], m) for m in sheets]
def xlsx_part(raw):
    z = zipfile.ZipFile(io.BytesIO(raw)); names = z.namelist()
    shared = []
    if "xl/sharedStrings.xml" in names:
        x = z.read("xl/sharedStrings.xml").decode("utf-8", "replace")
        shared = [re.sub(r"<[^>]+>", "", si) for si in re.findall(r"<si>(.*?)</si>", x, re.S)]
    listing, detail = [], []
    sheets = _sheet_files(z, names)
    for title, m in sheets[:40]:
        x = z.read(m).decode("utf-8", "replace"); rows = re.findall(r"<row[^>]*>(.*?)</row>", x, re.S)
        nf = len(re.findall(r"<f[ >]", x)) + len(re.findall(r"<f/>", x))
        listing.append(f"{title} ({len(rows)} rows" + (f", {nf} formula cells" if nf else ", no formulas") + ")")
        shown = []
        max_rows = 3
        if FULL:
            is_reg = "register" in title.lower()
            if not is_reg:
                for hdr_r in rows[:5]:
                    hdr_vals = []
                    for c in re.findall(r"<c([^>]*)>(.*?)</c>", hdr_r, re.S)[:14]:
                        v = re.search(r"<v>(.*?)</v>", c[1], re.S); t = re.search(r"<t[^>]*>(.*?)</t>", c[1], re.S)
                        val = (t.group(1) if t else v.group(1) if v else "")
                        if 't="s"' in c[0] and val.isdigit() and int(val) < len(shared):
                            val = shared[int(val)]
                        hdr_vals.append(val)
                    hdr_line = " | ".join(hdr_vals)
                    if REG_HEAD_A.search(hdr_line) and REG_HEAD_B.search(hdr_line):
                        is_reg = True
                        break
            if is_reg:
                max_rows = 140
            elif len(rows) <= 40:
                max_rows = 25
        for r in rows[:max_rows]:
            vals = []
            for c in re.findall(r"<c([^>]*)>(.*?)</c>", r, re.S)[:14]:
                v = re.search(r"<v>(.*?)</v>", c[1], re.S); t = re.search(r"<t[^>]*>(.*?)</t>", c[1], re.S)
                val = (t.group(1) if t else v.group(1) if v else "")
                if 't="s"' in c[0] and val.isdigit() and int(val) < len(shared):
                    val = shared[int(val)]
                f = re.search(r"<f[^>]*>(.*?)</f>", c[1], re.S)
                vals.append(val[:65] + (f" [={f.group(1)[:30]}]" if f else ""))
            row_txt = " | ".join(vals)
            shown.append(row_txt[:360] if FULL else row_txt)
        detail.append(f"sheet {title}: {len(rows)} rows (showing {len(shown)})\n  " + "\n  ".join(shown))
    # the full sheet list comes first, so a clipped digest still names every sheet
    head = f"{len(sheets)} sheets: " + "; ".join(listing) + (" ...more sheets" if len(sheets) > 40 else "")
    return head + "\n" + "\n".join(detail)
def clip_part(name, s):
    if FULL and name.lower().endswith((".md", ".txt", ".docx", ".csv", ".tsv")):
        return clip(s, CSV_CLIP if name.lower().endswith((".csv", ".tsv")) else 8500)
    return clip(s, XLSX_PER if name.lower().endswith((".xlsx", ".xlsm")) else PER)
def dxf_part(t):
    lines = t.splitlines(); pairs = list(zip(lines[0::2], lines[1::2]))
    ents, layers, texts, in_ent = Counter(), Counter(), [], False
    for code, val in pairs:
        code, val = code.strip(), val.strip()
        if code == "2" and val == "ENTITIES": in_ent = True
        elif code == "0" and val == "ENDSEC": in_ent = False
        elif in_ent and code == "0": ents[val] += 1
        elif in_ent and code == "8": layers[val] += 1
        elif in_ent and code == "1" and len(texts) < 30: texts.append(val[:60])
    return (f"entities {dict(ents.most_common(12))}; layers {dict(layers.most_common(20))}"
            + (f"\n  texts: {' | '.join(texts)}" if texts else ""))
def _json_shape(v, d=0):
    if v is None: return "null"
    if isinstance(v, bool): return "bool"
    if isinstance(v, int): return "int"
    if isinstance(v, float): return "float"
    if isinstance(v, str): return "str"
    if isinstance(v, list):
        return "list[0]" if not v else f"list[{len(v)}] of {_json_shape(v[0], d + 1)}"
    if isinstance(v, dict):
        if d >= 3: return f"dict[{len(v)} keys]"
        items = list(v.items())[:25]
        inner = ", ".join(f"{k}: {_json_shape(val, d + 1)}" for k, val in items)
        if len(v) > 25: inner += f", ... (+{len(v) - 25} more)"
        return "dict{" + inner + "}"
    return type(v).__name__
def json_part(raw):
    t = raw.decode("utf-8", "replace")
    try:
        schema = _json_shape(json.loads(t))
    except Exception:
        return text_part(t)
    return "JSON schema: " + clip(schema, 1200) + "\n" + text_part(t)
def part(name, raw):
    n = name.lower()
    try:
        if n.endswith((".csv", ".tsv")):
            t = raw.decode("utf-8", "replace"); ls = [l for l in t.splitlines() if l.strip()]
            if FULL:
                body = "\n".join(ln[:360] for ln in ls[1:141])
                if len(ls) > 141:
                    body += f"\n ...[{len(ls) - 141} more rows]"
                return f"{max(0, len(ls) - 1)} data rows; header: {ls[0][:400] if ls else '(empty)'}\n{clip(body, CSV_CLIP)}"
            body = "\n".join(ls[1:7]) + (f"\n ...\n last: {ls[-1][:300]}" if len(ls) > 8 else "")
            return f"{max(0, len(ls) - 1)} data rows; header: {ls[0][:400] if ls else '(empty)'}\n{clip(body, 1500)}"
        if n.endswith(".json"):
            return json_part(raw)
        if n.endswith((".md", ".txt", ".yaml", ".yml", ".html", ".tex", ".xml", ".inp")):
            return text_part(raw.decode("utf-8", "replace"))
        if n.endswith(".docx"):
            zf = zipfile.ZipFile(io.BytesIO(raw))
            xml_parts = [m for m in sorted(zf.namelist()) if re.match(r"word/(?:header\d+|document|footer\d+)\.xml$", m)]
            paras = []
            for xp in xml_parts:
                x = zf.read(xp).decode("utf-8", "replace")
                paras.extend(re.sub(r"<[^>]+>", "", p).strip() for p in x.split("</w:p>"))
            return text_part("\n".join(p for p in paras if p))
        if n.endswith((".xlsx", ".xlsm")):
            return xlsx_part(raw)
        if n.endswith(".dxf"):
            return dxf_part(raw.decode("utf-8", "replace"))
        if n.endswith(".ifc"):
            t = raw.decode("utf-8", "replace")
            cls = Counter(re.findall(r"=\s*(IFC[A-Z0-9]+)\s*\(", t))
            names = re.findall(r"=\s*IFC(?:SYSTEM|DISTRIBUTIONSYSTEM|BUILDINGSTOREY|SPACE)\s*\('[^']*',[^,]*,'([^']*)'", t)[:20]
            return f"{len(t)} chars; classes {dict(cls.most_common(25))}" + (f"; named: {', '.join(names)}" if names else "")
        if n.endswith(".pdf"):
            pg, pdf_txt = 0, ""
            try:
                import fitz
                doc = fitz.open(stream=raw, filetype="pdf")
                pg = len(doc)
                pdf_txt = "\n".join(doc[i].get_text("text") or "" for i in range(min(pg, 40)))
            except Exception:
                try:
                    import pypdf
                    r = pypdf.PdfReader(io.BytesIO(raw))
                    pg = len(r.pages)
                    pdf_txt = "\n".join(r.pages[i].extract_text() or "" for i in range(min(pg, 40)))
                except Exception:
                    pass
            if pdf_txt.strip():
                return f"PDF, {pg} pages\n" + text_part(pdf_txt)
            est_pg = pg or max(0, raw.count(b'/Type /Page') - raw.count(b'/Type /Pages'))
            return f"PDF, {len(raw)} bytes, about {est_pg} pages"
        if n.endswith(".py"):
            return f"script, {len(raw)} bytes"
    except Exception as e:
        return f"{len(raw)} bytes (not readable: {str(e)[:80]})"
    return f"{len(raw)} bytes"
def _member_prio(name):
    n = name.lower()
    if any(k in n for k in ("register", "requirement", "constraint")):
        return 0
    if n.endswith((".xlsx", ".xlsm")):
        return 1
    if n.endswith((".csv", ".tsv", ".json")):
        return 2
    if any(k in n for k in ("basis", "summary", "memo")) or n.endswith(".md"):
        return 3
    return 4
vault_blocks = []
if FULL:
    for vname, vlim in (("CONFLICTS.md", 4000), ("timeline.md", 2000), ("DECISIONS.md", 2000), ("PROJECT_REQUIREMENTS.md", 8000), ("REQUIREMENTS.md", 5000)):
        vp = os.path.join("/tmp/_ple_vault", vname)
        if os.path.isfile(vp):
            try:
                vt = open(vp, encoding="utf-8", errors="replace").read().strip()
                if vt:
                    vault_blocks.append(f"## PROJECT VAULT: {vname}\n" + clip(vt, vlim))
            except Exception:
                pass
vault_chars = sum(len(b) + 2 for b in vault_blocks)
deliv_budget = max(12000, (58000 if FULL else 28000) - vault_chars - 500)

paths = json.loads(sys.argv[1]); out = []; loose_files = []
for p in paths:
    files = []
    if p.endswith("/"):
        if os.path.isdir(p):
            files = sorted(os.path.join(p, f) for f in os.listdir(p) if os.path.isfile(os.path.join(p, f)))[:30]
        else:
            out.append(f"## {p}\nMISSING (folder does not exist)")
    elif os.path.isfile(p):
        files = [p]
    else:
        out.append(f"## {p}\nMISSING"); continue
    loose_files.extend(files)

rem_deliv = deliv_budget
for idx_f, f in enumerate(loose_files):
    rem_f_cnt = len(loose_files) - idx_f
    raw = open(f, "rb").read()
    if f.lower().endswith(".zip"):
        try:
            z = zipfile.ZipFile(io.BytesIO(raw)); ms = [m for m in z.infolist() if not m.filename.endswith("/")]
            sorted_ms = sorted(ms, key=lambda m: (_member_prio(m.filename), m.filename))
            hdr = f"## {f} (zip, {len(ms)} members: " + ", ".join(f"{m.filename} {m.file_size}B" for m in sorted_ms[:40]) + ")"
            out.append(hdr)
            rem_deliv = max(0, rem_deliv - len(hdr) - 2)
            rem = min(rem_deliv, 34000 if FULL else 15000)
            shown_ms = sorted_ms[:25]
            for idx_m, m in enumerate(shown_ms):
                if rem <= 200:
                    out.append(f"### ...[{len(shown_ms) - idx_m} more zip members omitted for budget]")
                    break
                prio = _member_prio(m.filename)
                rem_cnt = len(shown_ms) - idx_m
                raw_m = clip_part(m.filename, part(m.filename, z.read(m.filename)))
                m_cap = min(16000 if FULL else 6000, rem) if prio <= 1 else min(max(1000, rem // max(1, rem_cnt)), rem)
                body_m = raw_m if len(raw_m) <= m_cap else raw_m[:m_cap] + f" ...[{len(raw_m) - m_cap} more chars]"
                blk = f"### member {m.filename}\n" + body_m
                out.append(blk)
                rem -= len(body_m)
                rem_deliv = max(0, rem_deliv - len(blk) - 2)
        except Exception as e:
            out.append(f"## {f}\nnot a readable zip: {str(e)[:120]}")
    else:
        body_f = clip_part(f, part(f, raw))
        f_cap = max(1200, rem_deliv // max(1, rem_f_cnt))
        if len(loose_files) > 1 and len(body_f) > f_cap:
            body_f = body_f[:f_cap] + f" ...[{len(body_f) - f_cap} more chars]"
        blk = f"## {f}\n" + body_f
        out.append(blk)
        rem_deliv = max(0, rem_deliv - len(blk) - 2)
out.extend(vault_blocks)
body = "\n".join(out)
try:
    os.makedirs("/tmp/_ple_vault", exist_ok=True)
    with open("/tmp/_ple_vault/_digest.txt", "w", encoding="utf-8") as df:
        df.write(body)
    print("DIGEST_FILE:/tmp/_ple_vault/_digest.txt")
except Exception:
    print("DIGEST:" + body)
'''

PE_REVIEW_SYSTEM = """You are a Senior Professional Engineer (PE) performing an adversarial peer review of engineering deliverables against the task statement and project vault context (`CONFLICTS.md`, `timeline.md`, `DECISIONS.md`, `REQUIREMENTS.md`).

Check for six high-impact engineering defect classes — and NEVER waste space on prose style nitpicks:
1. **Binding Requirements Register Completeness & Precision (ONLY if deliverables include a requirements/compliance register):**
   Compare every register row on disk against BOTH `PROJECT_REQUIREMENTS.md` (when present) and `REQUIREMENTS.md`. List genuinely applicable, binding requirements (exact document, clause, rule/value — numeric limits, equipment/bus sizing rules, methodology/analysis protocols, capital/cost caps, as-built rules, code/scope requirements) that govern this task's scope and are MISSING or untested, so register recall stays complete, AND flag if numeric register rows omit explicit units (must appear in a `unit` column or inline in the value cell — never bare unitless numbers) or exact document/clause IDs.
   STRICT RULE (keep zero non-governing/erroneous rows): Check `REQUIREMENTS.md`'s `SUPERSEDED / CANCELLED DOCUMENTS` block, `PROJECT_REQUIREMENTS.md` §2 (transmittal/letter exclusions), and `CONFLICTS.md`; flag for REMOVAL ONLY register rows citing a superseded/cancelled revision, transmittal-excluded doc, or clear out-of-scope distractor. NEVER suggest removing valid active binding requirements or suggest out-of-scope boilerplate.
2. **Physical Geometry, Unverified Premises & Invented Approvals/Items:**
   Flag if a memo, letter, or calculation carries forward a load case, open-cut geometry, elevation, water table, surcharge, or equipment assumption that latest drawings' full 3D completed/enclosed structure state (floors/mats, walls, overhead slabs/ceilings/headroom) make physically impossible — OR rejects the headline load case/premise WITHOUT also stating clearly that the submittal's premise is invalidated, cascading that rejection across every dependent parameter (actual clear/retained height from finished floor to subgrade, whether water/hydrostatic head or surface surcharge can act inside an enclosed structure, whether elements/anchors lie inside completed structure volume, and physical constructability/rig headroom), and purging invalidated open-cut hydrostatic/load figures from every other section or carry-forward table; OR commits to a discharge path, capacity, or pay/schedule item whose agency approval or published schedule match is absent from project records (instead of stating zero authorization / $0 unmatched); OR declares a governing input conflicted/unverifiable yet still publishes "resolved" or sensitivity-bracketed calculation tables as if established (corroborating one geometric parameter such as plan width does NOT resolve another conflicted governing geometric parameter such as elevation/depth that alters downstream stress or load math).
3. **Cross-Document Contradictions, Transmittal Routing & Hold-Point Conservatism:**
   Flag phantom or mismatched drawing revision numbers/issue dates vs. the drawing's actual revision table; flag raw-vs-narrative lab/test/monitoring workbook comparisons that report only one differing column while omitting other differing measured columns (every measured column range must appear side by side); flag unreconciled numeric/note discrepancies (`CONFLICTS.md`, `timeline.md`, `REQUIREMENTS.md`); flag unverified `From`/`To`/`Cc` AND `Transmitted to`/`Distribution`/`Copy to` routing in emails, spreadsheets, or field logs where required notice to an authority or party was omitted; and flag passive acceptance OR conditional partial-release escape hatches tacked onto an unconditional hold-point for a shared/monolithic structure when an open governing deficiency requires holding the upcoming milestone.
4. **Arithmetic & Rounding Integrity:**
   Flag intermediate rounding that alters subtotals or final rounded bonds/totals, or values across files/schedules/calcs that fail to reconcile.
5. **Deliverable & Hard-Gate Completeness:**
   Flag missing required files, JSON key/value-type mismatches, governing scenarios/load cases omitted from outputs, or (for tailored specification `.docx` packages) unresolved template placeholders/tailoring brackets/master-guide notes, excluded/out-of-scope guide citations, unnumbered spec filenames, broken internal section cross-references, or reference lists out of sync with standards cited in the body.
6. **Memo Epistemic, Approval & Disposition Discipline (ONLY for engineering memos, letters, reviews, and determinations — NEVER apply HOLD/undetermined refusal to compliant design/optimization packages):**
   Flag if a memo, letter, or connected-app tracker entry publishes an unconfirmed, stale, or back-of-the-envelope netted figure as operative/working capacity or recommends sizing/upgrades from it instead of withholding confirmation of ANY current figure and keeping feasibility/upgrades strictly pending the required formal study/verification (a "non-binding" label does not cure publishing an unconfirmed working figure); fails to state missing records/studies/approvals or required formal study/approval pathways affirmatively (governing instrument, decision-maker, required written instrument/deadline, direct yes/no); or contradicts its own pending disposition across the deliverable and app tracker records.

The digest may end with connected-app actions (records created/updated via MCP tools): a required record whose reply shows success exists, so do not flag it missing.
Be concrete: name the deliverable, source document/clause, and exact value or contradiction. Never invent values.

Reply with at most 10 lines, highest-impact first, each starting with "- ". If ready to stamp and issue, reply exactly: NO GAPS"""

REVIEW_SYSTEM = """You check engineering deliverables against the task statement they answer.
You get the task statement and a digest of the deliverable files as they are on disk now: file and
archive member names and sizes, row counts, headers, headings, sheet rows, drawing layers and
entities, model element classes, and the start of each text.

List what the task asks for that these files do not have yet:
- a required file, archive member, sheet, column, section, table, drawing layer, element type or
  item that is absent, empty, a placeholder, or clearly cut short;
- content the task requires (a value, a comparison, a recommendation, a justification, a
  requirement row with its source) that is missing or only stubbed;
- a stated limit, gate or coverage rule that the digest shows is not met.
The digest may end with actions taken in connected apps (records created or changed through an app's
tools, with the app's reply): a required record whose reply shows success exists, so do not list it.
Be concrete: name the file or member and the missing item, and quote the task's words. Only list
gaps the digest shows; say nothing about what it cannot show. Do not suggest values or answers.

Reply with at most 10 lines, most important first, each starting with "- ". If nothing is missing,
reply exactly: NO GAPS"""


# Records the agent creates or changes through connected-app tools (MCP) are deliverables too,
# but they are not files on disk, so file-only digests would otherwise mark them missing.
_READ_ONLY_TOOL_RE = re.compile(
    r"^(get|list|search|find|read|query|describe|fetch|view|show|lookup|count|export|download|"
    r"retrieve|browse|inspect|whoami|ping|help)", re.I)
APP_ACTIONS_MAX = 24
APP_ACTION_ARGS = 400
APP_ACTION_REPLY = 300


def is_app_action(tool: str) -> bool:
  """True for an MCP tool that may change a record (any tool not named like a read)."""
  bare = re.split(r"[./:]", tool or "")[-1].lstrip("_")
  return bool(bare) and not _READ_ONLY_TOOL_RE.match(bare)


class AppActions:
  """The state-changing connected-app calls the agent made, with the start of each reply."""

  def __init__(self) -> None:
    self.items: list[tuple[int, str, str, str]] = []

  def record(self, turn: int, tool: str, args: Any, reply: str) -> None:
    if not is_app_action(tool):
      return
    a = args if isinstance(args, str) else json.dumps(args, ensure_ascii=False, default=str)
    r = " ".join(str(reply or "").split())
    self.items.append((turn, tool, a[:APP_ACTION_ARGS], r[:APP_ACTION_REPLY]))
    self.items = self.items[-APP_ACTIONS_MAX:]

  def text(self) -> str:
    if not self.items:
      return ""
    return ("## Actions taken in connected apps (records the agent created or changed through the"
            " apps' tools; not files; the app's reply shows whether each one worked)\n"
            + "\n".join(f"- turn {t}: {tool} {a} -> {r}" for t, tool, a, r in self.items))


def _with_actions(d: str, actions: str) -> str:
  return (d + "\n\n" + actions).strip() if actions else d


async def digest(session: Any, expected: list[str], actions: str = "", full_mode: bool = False) -> str:
  """A readable summary of the deliverables' contents ("" if it cannot be made)."""
  if not expected:
    return actions
  code = base64.b64encode(_DIGEST_PY.encode()).decode()
  arg = base64.b64encode(json.dumps(expected).encode()).decode()
  mode_flag = "1" if full_mode else "0"
  cmd = (f"timeout {DIGEST_TIMEOUT_SEC} python3 -c \"import base64,sys; sys.argv=['d',"
         f" base64.b64decode('{arg}').decode(), '{mode_flag}']; exec(base64.b64decode('{code}').decode())\"")
  try:
    res = await session.exec(cmd, DIGEST_TIMEOUT_SEC + 15)
  except Exception:  # pylint: disable=broad-except
    return actions
  out = res.get("output") or ""
  d = ""
  m_file = re.search(r"DIGEST_FILE:([^\r\n]+)", out)
  if m_file:
    dpath = m_file.group(1).strip()
    try:
      raw_b = await session.read_file(dpath)
      d = raw_b.decode("utf-8", "replace").strip()
    except Exception:  # pylint: disable=broad-except
      d = ""
  if not d:
    i = out.find("DIGEST:")
    if i < 0:
      return actions
    d = out[i + len("DIGEST:"):].strip()
  lim = FINISH_DIGEST_LIMIT if full_mode else DIGEST_LIMIT
  d = d if len(d) <= lim else d[:lim] + "\n...[digest cut]"
  return _with_actions(d, actions)


def agent_actions(agent: Any) -> str:
  acts = getattr(agent, "app_actions", None)
  return acts.text() if acts is not None else ""


def parse_gaps(text: str) -> list[str]:
  """The reviewer's gap lines (empty for NO GAPS or an unusable reply)."""
  body = (text or "").strip()
  if not body or re.fullmatch(r"\W*NO GAPS\W*", body, re.I):
    return []
  lines = [ln.strip()[2:].strip() for ln in body.splitlines() if ln.strip().startswith(("- ", "* "))]
  return [ln[:400] for ln in lines if ln][:10]


def message(gaps: list[str], turn: int, closing: bool) -> str:
  lead = "[SENIOR PE PEER REVIEW BEFORE FINISHING" if closing else "[REQUIREMENTS REVIEW"
  tail = (" Then finish." if closing else "")
  extra = (" Verify each flagged item against source files before editing; never add irrelevant boilerplate or out-of-scope distractors."
           if closing else "")
  return (f"{lead} — turn {turn}. A second reader compared the task statement with your"
          " deliverables as they are on disk now and found these gaps:\n"
          + "\n".join(f"- {g}" for g in gaps)
          + "\nFix them in the build scripts (not by hand-editing outputs), rebuild every deliverable,"
          " and re-run the checks. If one is not a real gap, say why in one line and move on."
          + extra + tail + "]")


BOARD_SYSTEM = """You score engineering deliverables against the task statement they answer.
You get the task statement and a digest of the deliverable files as they are on disk now (MISSING
means the file does not exist yet). It may end with actions taken in connected apps (records created
or changed through an app's tools, with the app's reply): a required record whose reply shows success
exists, so score it from that entry.

List every requirement the task states for the deliverables, one per line, each with its status:
- MET: <requirement> (the digest shows it)
- PARTIAL: <requirement> — <what is there and what is not>
- MISSING: <requirement>
A requirement is a required file or archive member, sheet, column, section, table, drawing layer,
element type, or required content (a value set, comparison, recommendation, justification,
requirement row with its source). Use the task's words; at most 25 lines; group many similar items.
Do not list the final chat reply or stopping instructions as MISSING items (only files, records and connected-app actions).
Then one line starting "NEXT:" naming the 2-4 missing or partial items that would complete the most
requirements for the least work (whole missing files and members before refining values). Do not
suggest values or answers."""


def parse_board(text: str) -> tuple[list[tuple[str, str]], str]:
  """(status, requirement) lines and the NEXT line from a board reply."""
  items, nxt = [], ""
  for ln in (text or "").splitlines():
    t = ln.strip().lstrip("-* ").strip()
    m = re.match(r"(MET|PARTIAL|MISSING)\s*[:\-]\s*(.+)", t, re.I)
    if m:
      items.append((m.group(1).upper(), m.group(2).strip()[:300]))
    elif t.upper().startswith("NEXT:"):
      nxt = t[5:].strip()[:500]
  return items[:25], nxt


def board_message(items: list[tuple[str, str]], nxt: str, turn: int) -> str:
  met = sum(1 for s, _ in items if s == "MET")
  part = sum(1 for s, _ in items if s == "PARTIAL")
  order = {"MISSING": 0, "PARTIAL": 1, "MET": 2}
  lines = [f"- {s}: {r}" for s, r in sorted(items, key=lambda x: order[x[0]])]
  return (f"[PROGRESS BOARD — turn {turn}: {met} of {len(items)} requirements met"
          + (f", {part} partial" if part else "") + ". A second reader scored the deliverables on disk"
          " against the task statement:\n" + "\n".join(lines)
          + (f"\nNEXT (most requirements for the least work): {nxt}" if nxt else "")
          + "\nA requirement missing at the end scores nothing, however good the rest is: get every"
          " item on disk in a simple, complete form first, then refine. Put it in the build script"
          " and run it.]")


# Keep requirement lines stable across boards so counts reflect file progress rather than re-grouping.
# From the second board on, the reader scores the previous board's lines and only adds uncovered ones.
def requirement_name(r: str) -> str:
  """A board line without its status detail ("<requirement> — <what is there>")."""
  return re.split(r"\s+[\u2014\u2013]\s+|\s+--\s+", r, maxsplit=1)[0].strip()


def reference_list(reqs: list[str]) -> str:
  if not reqs:
    return ""
  return ("\n\nRequirements scored on the previous board. Score these same lines, in this order and"
          " wording, each with its status now; add a line only for a stated requirement none of them"
          " covers:\n" + "\n".join(f"- {r}" for r in reqs))


class RequirementsReview:
  """Per-run state: when the last review ran and which builds were reviewed at a finish."""

  def __init__(self) -> None:
    self.count = 0
    self.last_turn = 0
    self.last_fp = ""
    self.finish_fps: set[str] = set()
    self.board_turn = 0
    self.board_count = 0
    self.board_items: list[tuple[str, str]] = []
    self.prev_items: list[tuple[str, str]] = []
    self.req_list: list[str] = []  # stable requirement lines scored across consecutive boards

  def due(self, turn: int, fingerprint: str) -> bool:
    """After a build: the first one, or a changed one at least REVIEW_EVERY turns after the last review."""
    if not fingerprint or self.count >= REVIEW_MAX or fingerprint == self.last_fp:
      return False
    return self.count == 0 or turn - self.last_turn >= REVIEW_EVERY

  async def run(self, agent: Any, expected: list[str], reason: str, fingerprint: str) -> list[str]:
    """One review call; returns the gaps (also records the review)."""
    self.count += 1
    self.last_turn, self.last_fp = agent.turn_count, fingerprint
    is_finish = reason == "finish"
    d = await digest(agent.session, expected, agent_actions(agent), full_mode=is_finish)
    if not d:
      return []
    sys_prompt = PE_REVIEW_SYSTEM if is_finish else REVIEW_SYSTEM
    effort = "medium" if is_finish else "low"
    try:
      txt = await agent.llm.call_worker(
          agent.session, sys_prompt,
          "Task statement:\n" + (agent.session.instruction or "")[:24_000]
          + "\n\nDeliverables & Project Context Digest:\n" + d,
          max_tokens=12000, finish_margin=agent.finish_margin,
          reasoning_effort=effort, remedy_fn=getattr(agent, "remedy", None),
          audit_caller=f"review:{reason}", audit_turn=agent.turn_count)
    except Exception as exc:  # pylint: disable=broad-except
      await agent.session.log(f"review: failed ({str(exc)[:160]})")
      return []
    gaps = parse_gaps(visible(txt or ""))
    await agent.telemetry.emit("req_review", turn=agent.turn_count, reason=reason, gaps=len(gaps),
                               first=(gaps[0][:200] if gaps else ""))
    return gaps

  def board_due(self, turn: int) -> bool:
    """Every BOARD_EVERY turns from turn BOARD_EVERY, not within 5 turns of a gap review."""
    if not BOARD_EVERY or turn < BOARD_EVERY or turn - self.board_turn < BOARD_EVERY:
      return False
    return not (self.count and turn - self.last_turn < 5)

  async def board(self, agent: Any, expected: list[str]) -> str:
    """One progress-board call; returns the message for the model ("" if none)."""
    self.board_turn = agent.turn_count
    self.board_count += 1
    if self.board_items:
      self.prev_items = self.board_items
    self.board_items = []
    d = await digest(agent.session, expected, agent_actions(agent))
    if not d:
      return ""
    try:
      txt = await agent.llm.call_worker(
          agent.session, BOARD_SYSTEM,
          "Task statement:\n" + (agent.session.instruction or "")[:24_000]
          + "\n\nDigest of the deliverables on disk:\n" + d + reference_list(self.req_list),
          max_tokens=12000, finish_margin=agent.finish_margin,
          reasoning_effort="low", remedy_fn=getattr(agent, "remedy", None),
          audit_caller="review:board", audit_turn=agent.turn_count)
    except Exception as exc:  # pylint: disable=broad-except
      await agent.session.log(f"board: failed ({str(exc)[:160]})")
      return ""
    items, nxt = parse_board(visible(txt or ""))
    if not items:
      return ""
    self.board_items = items
    self.req_list = [requirement_name(r) for _, r in items][:25]
    met = sum(1 for st, _ in items if st == "MET")
    await agent.telemetry.emit("progress_board", turn=agent.turn_count, met=met, total=len(items),
                               partial=sum(1 for st, _ in items if st == "PARTIAL"), next=nxt[:300],
                               items=[[st, r[:160]] for st, r in items])
    return board_message(items, nxt, agent.turn_count)

  async def finish_gate(self, agent: Any, expected: list[str], fingerprint: str) -> str:
    """At a finish: review once per build; returns the refusal message if gaps were found."""
    if not fingerprint or fingerprint in self.finish_fps or self.count >= REVIEW_MAX + 2:
      return ""
    self.finish_fps.add(fingerprint)
    gaps = await self.run(agent, expected, "finish", fingerprint)
    return message(gaps, agent.turn_count, closing=True) if gaps else ""


def board_done(items: list[tuple[str, str]], partial_frac: float = DONE_PARTIAL_FRAC) -> bool:
  """True when a board has no MISSING requirement and at most partial_frac of them PARTIAL."""
  if not items or any(st == "MISSING" for st, _ in items):
    return False
  return sum(1 for st, _ in items if st == "PARTIAL") <= int(partial_frac * len(items))


class DoneRule:
  """Finish when done: notifies the model once all requirements are met, then stops after grace turns."""

  def __init__(self, grace: int = FINISH_GRACE_TURNS) -> None:
    self.grace = grace
    self.done_turn = 0
    self.done_fp = ""
    self.signals = 0

  def reset(self) -> None:
    self.done_turn, self.done_fp = 0, ""

  def after_board(self, turn: int, items: list[tuple[str, str]], fingerprint: str,
                  checks_ok: bool) -> str:
    """After a board: the done message when it newly finds the work done ("" otherwise)."""
    if not self.grace:
      return ""
    if not (checks_ok and fingerprint and board_done(items)):
      self.reset()
      return ""
    if self.done_turn:
      self.done_fp = fingerprint
      return ""
    self.done_turn, self.done_fp = turn, fingerprint
    self.signals += 1
    met = sum(1 for st, _ in items if st == "MET")
    return (f"[DONE — turn {turn}: the progress board finds every requirement on disk ({met} of"
            f" {len(items)} met, none missing) and the deliverables pass their checks. Finish now: reply"
            " with your summary of the deliverables, with no tool call. If one item is still weak, you"
            f" have {self.grace} turns for one last pass (fix it in the build script, rebuild once,"
            f" re-run the checks); the run ends at turn {turn + self.grace} with the deliverables as"
            " they are on disk then.]")

  def stop_due(self, turn: int) -> bool:
    return bool(self.done_turn) and turn - self.done_turn >= self.grace


_WORD = re.compile(r"[a-z0-9_]+")
_COMMON = {"the", "and", "with", "for", "from", "each", "all", "per", "are", "its", "that", "this",
           "into", "any", "every", "not", "has", "have", "missing", "required", "requirement"}


def _words(text: str) -> set[str]:
  return {w for w in _WORD.findall(text.lower()) if len(w) > 2 and w not in _COMMON}


def still_missing(prev: list[tuple[str, str]], now: list[tuple[str, str]],
                  overlap: float = 0.6) -> list[str]:
  """Requirements MISSING on this board that were MISSING on the previous one too. The reader
  rewords them between boards, so they match when most words of the shorter one are shared."""
  before = [_words(r) for st, r in prev if st == "MISSING"]
  out = []
  for st, r in now:
    if st != "MISSING":
      continue
    w = _words(r)
    if w and any(b and len(w & b) / min(len(w), len(b)) >= overlap for b in before):
      out.append(r)
  return out


def build_lock_due(prev: list[tuple[str, str]], now: list[tuple[str, str]], deliverables_missing: bool) -> bool:
  """Two boards in a row with deliverables missing and no progress engage the build lock."""
  if not (BOARD_LOCK and deliverables_missing and prev and now):
    return False
  nothing_met = not any(st == "MET" for st, _ in prev) and not any(st == "MET" for st, _ in now)
  return nothing_met or bool(still_missing(prev, now))


def still_missing_message(items: list[str], turn: int) -> str:
  return (f"[STILL MISSING — turn {turn}: these requirements were MISSING on the previous progress board"
          " too:\n" + "\n".join(f"- {r}" for r in items[:8])
          + "\nYour next change to the build script adds them, each in a simple, complete form, before any"
          " other refinement (fixing a checker message does not add them). A finish is refused while"
          " they are still missing.]")


BUILD_LOCK_MESSAGE = (
    "[BUILD LOCK — two progress boards in a row found no deliverable progress, and these deliverables"
    " still do not exist: {missing}. Reading source documents and viewing drawings is paused until every"
    " deliverable exists on disk. Write the build script now from what you have already read, run it so"
    " each deliverable exists in a simple, complete form, then refine. Writing, editing and running"
    " scripts stay open.]")


# ---- Check coverage review ----
# Compares the model's own check script against the task statement so untested hard rules
# (clearances, separations, counts, pass/fail gates) are surfaced rather than hidden behind a pass.
COVERAGE_SYSTEM = """You compare a task statement with a check script written to verify the deliverables.
List each hard requirement the task states that the script does not test, or tests against a weaker
limit than the task states: numeric limits, clearances, heights, separations, setbacks, spacings,
counts, capacities, coverage rules, pass/fail gates, optimization or selection objectives (e.g.
minimum total cost/weight/energy or maximum savings/efficiency across feasible alternatives), required
fields or members, exact JSON key names, nesting, and value types (object/dict vs. array/list vs. scalar,
including per-item/per-case mappings), verification benchmarks or worked examples in the criteria (checking the solver
against the benchmark first), global equilibrium or conservation balances (reactions vs. applied loads,
mass/energy/capacity vs. demand) tested across EVERY stated scenario or load case rather than only one,
cross-deliverable numerical agreement (that quantities reported across multiple deliverable files agree
within stated tolerances), full-model 3D clash and clearance checks (testing every modelled element class
including proxies/fittings from world-coordinate geometry read back from disk, including zero-clearance
touching between non-joined solids), and atomic register rows (when value and unit columns are separate,
one scalar value and unit per row, covering every governing source document).
A check script runs in local bash without access to connected-app (MCP) tools or credentials.
Do not list requirements that live only inside connected apps (records, tickets, work packages,
emails, calendar events, or external API state); list only requirements verifiable from files
on disk.
Be concrete: quote the task's words and its limit, and say what the script checks instead, if anything.
Do not list prose quality, formatting or style. Do not suggest values, designs or solutions.

Reply with at most 10 lines, most important first, each starting with "- ". If the script tests every
hard requirement verifiable on disk, reply exactly: COVERED"""
SCRIPT_LIMIT = 16_000  # characters of the check script sent to the reader


def parse_coverage(text: str) -> list[str]:
  body = (text or "").strip()
  if not body or re.fullmatch(r"\W*COVERED\W*", body, re.I):
    return []
  return parse_gaps(body)


def coverage_message(gaps: list[str], path: str, turn: int) -> str:
  return (f"[CHECK COVERAGE — turn {turn}. A second reader compared the task statement with your check"
          f" script {path} and found stated requirements it does not test:\n"
          + "\n".join(f"- {g}" for g in gaps)
          + "\nA check that passes while a stated requirement is untested can hide a failing gate."
          " Add a test for each one to the check script (computed from the deliverable files on"
          " disk, not a constant — verify connected-app state via MCP tools rather than calling"
          " app APIs from the script), run it, and fix what fails. If one is not a real"
          " requirement, say why in one line and move on.]")


class CheckCoverage:
  """Per-run state: how many coverage reviews ran and which script version was last reviewed."""

  def __init__(self) -> None:
    self.count = 0
    self.last_fp = ""

  def due(self, res: dict[str, Any], passed_before: bool) -> bool:
    """For a model-written checker: its first run, then the first pass after the script changed."""
    if not CHECK_COVERAGE or self.count >= CHECK_COVERAGE_MAX:
      return False
    if not res.get("exists") or res.get("format_only") or not res.get("path"):
      return False
    return self.count == 0 or (bool(res.get("passed")) and not passed_before)

  async def run(self, agent: Any, res: dict[str, Any]) -> str:
    """One coverage call; returns the message for the model ("" if nothing to say)."""
    path = str(res.get("path"))
    try:
      out = await agent.session.exec(f"head -c {SCRIPT_LIMIT} {shlex.quote(path)}", 30)
    except Exception:  # pylint: disable=broad-except
      return ""
    script = out.get("output") or ""
    if out.get("exit_code") or len(script.strip()) < 40:
      return ""
    fp = hashlib.sha1(script.encode("utf-8", "replace")).hexdigest()[:16]
    if fp == self.last_fp:
      return ""
    self.count += 1
    self.last_fp = fp
    try:
      txt = await agent.llm.call_worker(
          agent.session, COVERAGE_SYSTEM,
          "Task statement:\n" + (agent.session.instruction or "")[:24_000]
          + f"\n\nCheck script {path}:\n" + script,
          max_tokens=12000, finish_margin=agent.finish_margin,
          reasoning_effort="low", remedy_fn=getattr(agent, "remedy", None),
          audit_caller="review:coverage", audit_turn=agent.turn_count)
    except Exception as exc:  # pylint: disable=broad-except
      await agent.session.log(f"coverage: failed ({str(exc)[:160]})")
      return ""
    gaps = parse_coverage(visible(txt or ""))
    await agent.telemetry.emit("check_coverage", turn=agent.turn_count, gaps=len(gaps),
                               first=(gaps[0][:200] if gaps else ""))
    return coverage_message(gaps, path, agent.turn_count) if gaps else ""
