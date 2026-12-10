"""Independent read-only, tool-using Principal PE verifier run once before finish.

A text-only review cannot detect facts the primary agent never read from raw emails,
full lab/cost spreadsheets, or rendered CAD/drawing PDFs. Before the agent finishes on
a complete build, `ForensicVerifier` launches a short, bounded (max 8 tool turns) fresh-
context independent audit pass using the exact same declared model with strictly read-only tools
(`read_file`, `clause_search`, `vault_search`, read-only `bash`, `view_image`, and read-only
MCP queries). Any source-verified defects are returned to the primary agent to fix in its
build scripts and re-check before final delivery.
"""

from __future__ import annotations

import base64
import json
import os
import re
from typing import Any

from harness import images
from harness import review as review_mod
from harness import tools as tools_mod
from harness.llm import parse_arguments, visible

FORENSIC_MAX_TURNS = int(os.environ.get("FORENSIC_MAX_TURNS", "8"))
FORENSIC_MIN_TIME_SEC = 330.0
FORENSIC_TOOL_CHARS = 12_000
WORKBOOK_SCAN_LIMIT = 14_000
WORKBOOK_SCAN_TIMEOUT_SEC = 25
FORENSIC_VERIFIER_ENABLED = os.environ.get("FORENSIC_VERIFIER", "1").strip().lower() not in (
    "0", "false", "off", "no"
)
_READ_ONLY_BUILTIN = frozenset({"read_file", "clause_search", "vault_search", "bash", "view_image"})
_VERIFIER_WRITE_VERB_RE = re.compile(
    r"(?:^|_)(?:send|create|update|edit|delete|remove|post|put|patch|reply|forward|"
    r"upload|write|move|copy|mark|set|add|assign|close|reopen|approve|reject|submit|"
    r"comment|archive|trash|schedule|cancel|share|mkdir|rmdir|save|draft)(?:_|$)",
    re.I,
)
_VERIFIER_READ_VERB_RE = re.compile(
    r"(?:^|_)(?:get|list|search|find|read|query|describe|fetch|view|show|lookup|"
    r"count|export|download|retrieve|browse|inspect|whoami|ping|help|inbox|messages|"
    r"events|files|projects|issues|work_packages|documents|channels|notes|threads|health)(?:_|$)",
    re.I,
)


def is_readonly_mcp_tool(tool_name: str) -> bool:
  """True only for read-only MCP tools (rejects any mutating/send verb first)."""
  bare = re.split(r"[./:]", tool_name or "")[-1].lstrip("_")
  if not bare or _VERIFIER_WRITE_VERB_RE.search(bare):
    return False
  return bool(_VERIFIER_READ_VERB_RE.search(bare) or not review_mod.is_app_action(bare))

VERIFIER_SYSTEM = """You are an independent Principal Professional Engineer (PE) independently auditing engineering deliverables immediately before sign-off.
You have a STRICTLY READ-ONLY toolset (`read_file`, `clause_search`, `vault_search`, read-only `bash` Python inspection, `view_image` on drawings/PDFs if enabled, and read-only `mcp_find`/`mcp_call` if connected apps exist). NEVER attempt to edit, write, or create deliverable files or send/mutate app records.

Do NOT check formatting or prose style. Spend your 8 tool turns opening the ACTUAL raw sources (`DOSSIER.md` / `/filesystem` / connected-app emails / raw spreadsheets / drawing PDFs via `view_image`) to catch ONLY high-impact, source-verifiable defects missed by the deliverables on disk:
1. **Connected Apps, Email & Spreadsheet Transmittal Routing:** Check actual connected-app emails/messages/records (`From`/`To`/`Cc`) AND `Transmitted to`/`Distribution`/`Copy to` footer lines in monitoring sheets, field logs, and reports (pre-scanned in `Raw Input Workbooks Summary` when present) against contractual/spec notice requirements (e.g., whether exceedances or readings were only routed internally rather than to every required authority/EOR).
2. **Raw Lab, Test & Cost Workbooks:** Review `Raw Input Workbooks Summary` AND open any cited or uninspected `.xlsx`/`.csv` workbooks in Python to audit ALL measured columns/tabs against deliverables — immediately flag any workbook listed in a scope/register or cited in a memo whose raw column ranges/values differ from a secondary narrative summary. Whenever deliverables compare two raw test/lab/monitoring workbooks or summarize a raw workbook against a narrative report, require EVERY differing measured numeric column to be reported side by side (raw min–max ranges from each source vs. the narrative/calc), never stopping at the first differing parameter; also check for unmatched schedule/pay items ($0 must be reported rather than forcing a match) and intermediate rounding that alters subtotals/totals.
3. **Drawings, Verbatim Revision Tables & 3D Physical Geometry (cascade every consequence):** Open relevant structural/civil/MEP drawing PDFs with `view_image` (zoom with `region` if needed) AND inspect both: (a) the **full 3D constructed/enclosed structure state** (floors/mats, walls, overhead slabs/ceilings/headroom, existing piles/utilities) vs. assumed open-cut geometry, clear/retained height, hydrostatic/water column, surface surcharge, element/anchor embedment in completed structure volume, and rig headroom — flagging if a deliverable rejects a headline premise without cascading every dependent parameter, rejects it in one section while still carrying forward or quoting the invalidated open-cut load/hydrostatic/pressure basis in another section or carry-forward table, OR treats a physically invalidated submittal as mere piecemeal check errors instead of stating clearly that the submittal's geometry/load premise is fundamentally invalid; and (b) **verbatim drawing revision-table checks**, confirming every `Sheet X Rev.N dated MM/DD/YYYY` cited by a calculation or submittal exists verbatim in the drawing's revision table (flag phantom dates or mismatched revisions).
4. **Premise & Hold-Point Restraint:** Flag if deliverables claim a calculation is independent of a conflicted governing geometric input (like elevation/depth) merely because another input (like plan width) was corroborated, declare a governing input conflicted/unverifiable and yet still publish "resolved" or sensitivity-bracketed design values/tables as if valid, invent missing agency authorizations/easements, or soften an unconditional hold on an upcoming contractual milestone / monolithic structure with speculative conditional partial-release workarounds not authorized in project records.
5. **Requirements Register, Specification Tailoring & Physics Cross-Check (if a register, tailored spec, or calc package exists):** Compare BOTH `/tmp/_ple_vault/PROJECT_REQUIREMENTS.md` (when present) AND active sections of `REQUIREMENTS.md` and specs/addenda against the register on disk, and list genuinely binding missing requirements (numeric limits, equipment/bus sizing rules, methodology/analysis protocols, capital caps, as-built rules, code/scope rules), AND verify every numeric register row includes explicit units (never bare unitless numbers). ONLY flag rows citing a `SUPERSEDED / CANCELLED` doc, transmittal-excluded doc, or out-of-scope distractor for REMOVAL (keep zero non-governing/erroneous rows) — NEVER prune valid active binding requirements. If deliverables include tailored specification `.docx` sections, run a quick Python scan over all delivered `.docx` files for leftover template brackets, master-guide notes, excluded guide citations, unnumbered filenames, broken internal cross-references, or reference lists mismatched with body citations. Also verify 1:1 as-built entity/opening/pier/bay/span counts in the solver vs. RFIs/as-built drawings/scans, and run a quick independent Python verification of governing hard checks, equilibrium, or cross-file agreement.
6. **Memo Epistemic, Approval & Disposition Discipline (ONLY for engineering memos, letters, reviews, and determinations — NEVER apply HOLD/undetermined refusal to compliant design/optimization packages):** Flag if a memo, letter, or connected-app case/tracker entry: (a) publishes an unconfirmed, stale, or back-of-the-envelope netted/derived figure as operative or working capacity/headroom — or recommends sizing, downsizing, or likely/probable upgrades from it — instead of withholding confirmation of ANY current figure and keeping feasibility/upgrades strictly pending the required formal study/verification (even a "non-binding" disclaimer does not excuse publishing an unconfirmed working figure when governing policy requires withholding); (b) fails to state affirmatively when project records lack a required study, test, approval, or authorization ("the record contains no X; Y cannot be evaluated") or omits a required formal study/approval pathway (governing instrument, decision-maker, required written instrument/deadline, direct yes/no); or (c) contradicts its own pending disposition across the document, final message, and connected-app tracker entries.

MANDATORY TURN 1–2 TRIAGE (do NOT spend all 8 turns recomputing numbers in `bash`):
- **Turns 1–2 (Required First):** Execute raw high-miss source checks before deep math: (a) review the pre-scanned `Raw Input Workbooks Summary` (and open any raw lab/test/monitoring workbook only summarized via narrative); (b) if connected apps exist, call `mcp_find`/`mcp_call` to inspect actual `From`/`To`/`Cc` headers, AND check spreadsheet/field-log `Transmitted to`/`Distribution`/`Copy to` lines against required notice parties; (c) inspect key drawing sheets via `view_image`, including 3D completed/overhead structure bounds and exact revision-table dates cited by calculations; (d) if deliverables include a requirements/constraint register (`.xlsx`/`.csv`), compare `/tmp/_ple_vault/PROJECT_REQUIREMENTS.md` (when present) and active sections of `/tmp/_ple_vault/REQUIREMENTS.md` and project memos/RFIs/criteria against the register on disk and flag every missing binding requirement (numeric OR qualitative/methodology/as-built) by document + clause + value, AND check 1:1 as-built entity/opening/pier counts in the solver vs. as-built records.
- **Turns 3–6:** Deep verification (geometry cascade consequences, register precision/recall vs active specs, or independent physics checks).
- **Turn 7:** Stop exploring and immediately emit either `- ...` defects or:
VERIFIED OK

Otherwise reply with at most 8 concrete bullet lines (each starting with "- "), highest-impact first, naming the exact deliverable + exact source file/email/sheet/drawing + exact conflicting fact, header, geometry, calculation, or missing requirement. Never invent values."""


_WORKBOOK_SCAN_PY = r'''
import csv, json, os, re, sys, zipfile
import xml.etree.ElementTree as ET

LIMIT = int(sys.argv[2]) if len(sys.argv) > 2 else 14000
try:
    expected_raw = json.loads(sys.argv[1]) if len(sys.argv) > 1 else []
except Exception:
    expected_raw = []

cwd = os.getcwd()
expected_files = set()
expected_dirs = []
for p in expected_raw:
    if not isinstance(p, str) or not p.strip():
        continue
    cands_p = [os.path.realpath(p)]
    if not os.path.isabs(p):
        cands_p.append(os.path.realpath(os.path.join(cwd, p)))
    for rp in cands_p:
        if p.endswith("/") or os.path.isdir(rp):
            expected_dirs.append(rp)
        else:
            expected_files.add(rp)

PRUNE_DIRS = {"tmp", "proc", "sys", "opt", "usr", "var", "venv", ".venv", "node_modules", "__pycache__", "_ple_vault"}
FOOTER_RE = re.compile(r"transmitt|distribut|copy to|signed|signature|party chief|prepared by|checked by|approved by|convention|disposition", re.I)

def _local(tag):
    return tag.rsplit("}", 1)[-1] if isinstance(tag, str) else ""

def _col_idx(ref, fallback):
    if not ref:
        return fallback
    letters = "".join(ch for ch in ref if ch.isalpha()).upper()
    if not letters:
        return fallback
    n = 0
    for ch in letters:
        n = n * 26 + (ord(ch) - ord("A") + 1)
    return max(0, n - 1)

def _try_float(val):
    if val is None:
        return None
    s = str(val).strip().replace(",", "")
    if not s or len(s) > 28:
        return None
    if s.startswith("$"):
        s = s[1:].strip()
    if s.endswith("%"):
        s = s[:-1].strip()
    try:
        x = float(s)
        if x != x or x in (float("inf"), float("-inf")):
            return None
        return x
    except ValueError:
        return None

def _fmt_num(x):
    if abs(x) >= 1000 or x == int(x):
        return f"{x:g}"
    return f"{x:.4g}"

def _summarize_rows(label, rows, truncated=False):
    non_empty = []
    for r in rows:
        vals = [str(c).strip() if c is not None else "" for c in r]
        while vals and not vals[-1]:
            vals.pop()
        if any(vals):
            non_empty.append(vals)
    if not non_empty:
        return [f"  sheet {label}: empty"]
    trunc_note = " (truncated at 20000 rows)" if truncated else ""
    out = [f"  sheet {label}: {len(non_empty)} non-empty rows{trunc_note}"]
    best_ri, best_strs, hdr_map = 0, -1, {}
    for ri, r in enumerate(non_empty[:10]):
        str_cells = sum(1 for v in r if v and _try_float(v) is None)
        if str_cells >= 2 and str_cells > best_strs:
            best_strs = str_cells
            best_ri = ri
            hdr_map = {ci: v[:28] for ci, v in enumerate(r) if v}
    shown_idx = [0] + ([best_ri] if best_ri not in (0, 1) else []) + ([1] if len(non_empty) > 1 and best_ri != 1 else [])
    for ri in shown_idx[:2 if best_ri < 2 else 3]:
        hr = non_empty[ri]
        out.append("    hdr: " + " | ".join(v[:30] for v in hr[:10] if v)[:140])
    num_stats = {}
    for ri, r in enumerate(non_empty):
        for ci, v in enumerate(r):
            x = _try_float(v)
            if x is None:
                continue
            if ri <= best_ri and ci in hdr_map:
                continue
            st = num_stats.get(ci)
            if st is None:
                num_stats[ci] = [x, x, 1]
            else:
                if x < st[0]: st[0] = x
                if x > st[1]: st[1] = x
                st[2] += 1
    ranges = []
    for ci in sorted(num_stats):
        mn, mx, cnt = num_stats[ci]
        if cnt < 2:
            continue
        cname = hdr_map.get(ci, f"col{ci+1}")
        ranges.append(f"{cname}: {_fmt_num(mn)}..{_fmt_num(mx)} (n={cnt})")
        if len(ranges) >= 12:
            break
    if ranges:
        out.append("    ranges: " + "; ".join(ranges))
    footers = []
    seen_lines = set()
    for r in non_empty:
        line = " | ".join(v for v in r[:10] if v)
        if line and FOOTER_RE.search(line) and line not in seen_lines:
            seen_lines.add(line)
            footers.append(line[:180])
            if len(footers) >= 4:
                break
    for fl in footers:
        out.append("    footer/note: " + fl)
    tail = non_empty[-2:] if len(non_empty) > 2 else []
    for r in tail:
        line = " | ".join(v[:35] for v in r[:10] if v)
        if line and line not in seen_lines:
            seen_lines.add(line)
            out.append("    tail: " + line[:140])
    return out

def _scan_xlsx(path):
    lines = [f"FILE: {path}"]
    with zipfile.ZipFile(path) as z:
        names = set(z.namelist())
        shared = []
        if "xl/sharedStrings.xml" in names:
            root = ET.fromstring(z.read("xl/sharedStrings.xml"))
            for si in root:
                if _local(si.tag) == "si":
                    shared.append("".join(si.itertext()))
        rels = {}
        if "xl/_rels/workbook.xml.rels" in names:
            rx = ET.fromstring(z.read("xl/_rels/workbook.xml.rels"))
            for rel in rx:
                rid = rel.attrib.get("Id", "")
                tgt = rel.attrib.get("Target", "").lstrip("/")
                if rid and tgt:
                    rels[rid] = tgt if tgt.startswith("xl/") else "xl/" + tgt
        sheets = []
        if "xl/workbook.xml" in names:
            wb = ET.fromstring(z.read("xl/workbook.xml"))
            for el in wb.iter():
                if _local(el.tag) == "sheet":
                    nm = el.attrib.get("name") or "sheet"
                    rid = ""
                    for ak, av in el.attrib.items():
                        if ak == "id" or ak.endswith("}id") or ak == "r:id":
                            rid = av
                            break
                    m = rels.get(rid)
                    if m and m in names:
                        sheets.append((nm, m))
        if not sheets:
            ws = sorted((m for m in names if m.startswith("xl/worksheets/sheet") and m.endswith(".xml")), key=lambda s: (len(s), s))
            sheets = [(m.rsplit("/", 1)[-1], m) for m in ws]
        for sname, m in sheets[:12]:
            try:
                sroot = ET.fromstring(z.read(m))
            except Exception:
                continue
            rows = []
            truncated = False
            for el in sroot.iter():
                if _local(el.tag) != "row":
                    continue
                row_map = {}
                seq = 0
                for cell in el:
                    if _local(cell.tag) != "c":
                        continue
                    ci = _col_idx(cell.attrib.get("r", ""), seq)
                    seq = ci + 1
                    ctype = cell.attrib.get("t", "")
                    val = ""
                    v_txt = ""
                    is_txt = ""
                    for ch in cell:
                        lt = _local(ch.tag)
                        if lt == "v" and ch.text is not None:
                            v_txt = ch.text
                        elif lt == "is":
                            is_txt = "".join(ch.itertext())
                    if ctype == "s" and v_txt.isdigit() and int(v_txt) < len(shared):
                        val = shared[int(v_txt)]
                    elif ctype == "inlineStr":
                        val = is_txt
                    else:
                        val = v_txt if v_txt != "" else is_txt
                    row_map[ci] = val
                if row_map:
                    mx = max(row_map)
                    rows.append([row_map.get(i, "") for i in range(min(mx + 1, 24))])
                if len(rows) >= 20000:
                    truncated = True
                    break
            lines.extend(_summarize_rows(sname, rows, truncated=truncated))
    return lines

def _scan_csv(path):
    lines = [f"FILE: {path}"]
    delim = "\t" if path.lower().endswith(".tsv") else ","
    rows = []
    truncated = False
    with open(path, encoding="utf-8", errors="replace", newline="") as f:
        for i, row in enumerate(csv.reader(f, delimiter=delim)):
            rows.append(row[:24])
            if i >= 19999:
                truncated = True
                break
    lines.extend(_summarize_rows(os.path.basename(path), rows, truncated=truncated))
    return lines

roots = []
seen_roots = set()
for r in ("/filesystem", "/workspace", "/project", cwd):
    if os.path.isdir(r):
        rp = os.path.realpath(r)
        if rp not in seen_roots:
            seen_roots.add(rp)
            roots.append(r)

found = []
seen_files = set()
for rt in roots:
    for dirpath, dirnames, filenames in os.walk(rt):
        dirnames[:] = sorted(d for d in dirnames if not d.startswith(".") and d not in PRUNE_DIRS)
        for fn in sorted(filenames):
            low = fn.lower()
            if not low.endswith((".xlsx", ".xlsm", ".csv", ".tsv")):
                continue
            fp = os.path.join(dirpath, fn)
            rp = os.path.realpath(fp)
            if (
                rp in expected_files
                or rp in seen_files
                or any(rp == ed or rp.startswith(ed + os.sep) for ed in expected_dirs)
            ):
                continue
            try:
                sz = os.path.getsize(fp)
            except OSError:
                continue
            if sz <= 0 or sz > 15 * 1024 * 1024:
                continue
            seen_files.add(rp)
            found.append(fp)
            if len(found) >= 25:
                break
        if len(found) >= 25:
            break
    if len(found) >= 25:
        break

chunks = []
if found:
    index_lines = [f"ALL WORKBOOKS INDEX ({len(found)} files):"] + [f"  - {fp}" for fp in found]
    index_block = "\n".join(index_lines)
    per_file = max(450, (LIMIT - len(index_block) - 200) // max(1, len(found)))
    chunks.append(index_block)
    for fp in found:
        try:
            if fp.lower().endswith((".xlsx", ".xlsm")):
                flines = _scan_xlsx(fp)
            else:
                flines = _scan_csv(fp)
        except Exception:
            continue
        fblock = "\n".join(flines)
        if len(fblock) > per_file:
            fblock = fblock[:per_file].rstrip() + "\n  ...[file cut]"
        chunks.append(fblock)

text = "\n".join(chunks)
if len(text) > LIMIT:
    text = text[:LIMIT] + "\n...[workbook scan cut]"
print("WBSCAN:" + text)
'''


async def _scan_raw_workbooks(session: Any, expected: list[str]) -> str:
  """Stdlib pre-scan of raw project .xlsx/.csv input workbooks (excluding expected outputs)."""
  code = base64.b64encode(_WORKBOOK_SCAN_PY.encode()).decode()
  arg = base64.b64encode(json.dumps(expected or []).encode()).decode()
  cmd = (
      f"timeout {WORKBOOK_SCAN_TIMEOUT_SEC} python3 -c \"import base64,sys;"
      f" sys.argv=['s', base64.b64decode('{arg}').decode(), '{WORKBOOK_SCAN_LIMIT}'];"
      f" exec(base64.b64decode('{code}').decode())\""
  )
  try:
    res = await session.exec(cmd, WORKBOOK_SCAN_TIMEOUT_SEC + 5)
  except Exception:  # pylint: disable=broad-except
    return ""
  out = res.get("output") or ""
  idx = out.find("WBSCAN:")
  if idx < 0:
    return ""
  return out[idx + len("WBSCAN:"):].strip()


def build_readonly_tools(agent: Any) -> list[dict[str, Any]]:
  """Returns the strictly read-only tool schema list for the independent verifier."""
  allowed = set(_READ_ONLY_BUILTIN)
  if not getattr(agent, "vision", False):
    allowed.discard("view_image")
  out = [t for t in tools_mod.TOOLS if t["function"]["name"] in allowed]
  if getattr(agent, "mcp", None):
    out.extend(tools_mod.MCP_TOOLS)
  return out


def parse_findings(text: str) -> list[str]:
  """Extracts concrete defect bullets from verifier output (empty for VERIFIED OK)."""
  body = (text or "").strip()
  if not body or re.fullmatch(r"\W*VERIFIED\s+OK\W*", body, re.I):
    return []
  lines = [
      ln.strip()[2:].strip()
      for ln in body.splitlines()
      if ln.strip().startswith(("- ", "* "))
  ]
  return [ln[:450] for ln in lines if ln][:8]


def format_verifier_message(findings: list[str], turn: int) -> str:
  """Builds the feedback message injected back into the primary agent's loop."""
  return (
      f"[INDEPENDENT FORENSIC VERIFICATION — turn {turn}. An independent auditing PE"
      " checked raw project sources (files, spreadsheets, drawings, emails) against your"
      " deliverables and found these verified defects:\n"
      + "\n".join(f"- {g}" for g in findings)
      + "\nVerify each flagged source directly, fix every confirmed defect in your build"
      " scripts (not by hand-editing outputs), rebuild deliverables, and re-run checks"
      " before finishing. Only skip an item if direct source inspection proves it false.]"
  )


def _mcp_readonly_summary(agent: Any) -> str:
  mcp = getattr(agent, "mcp", None) or {}
  if not mcp:
    return ""
  groups: dict[str, list[str]] = {}
  for name, (server, t) in mcp.items():
    if not is_readonly_mcp_tool(t["name"]):
      continue
    srv = getattr(server, "name", "") or "app"
    groups.setdefault(srv, []).append(name)
  if not groups:
    return ""
  lines = ["Available read-only MCP app tools (use mcp_find / mcp_call):"]
  for grp, names in sorted(groups.items()):
    lines.append(f"- {grp}: {', '.join(sorted(names)[:25])}")
  return "\n".join(lines)


async def _exec_readonly_tool(
    agent: Any,
    name: str,
    args: dict[str, Any],
    local_images: list[dict[str, Any]],
) -> str:
  """Executes one read-only tool call in an isolated side-effect-free path."""
  if name == "mcp_find":
    return tools_mod.clip(agent.find_mcp(str(args.get("query", ""))), FORENSIC_TOOL_CHARS)
  if name == "mcp_call":
    tname = str(args.get("tool", ""))
    targs = args.get("arguments") or {}
    if isinstance(targs, str):
      try:
        targs = json.loads(targs)
      except ValueError:
        return "error: arguments must be a JSON object"
    if tname not in (agent.mcp or {}):
      return f"error: no tool named {tname!r}; use mcp_find"
    server, t = agent.mcp[tname]
    if not is_readonly_mcp_tool(t["name"]):
      return f"error: verifier is read-only and cannot invoke mutating app tool {t['name']!r}"
    found: list[dict[str, str]] = []
    text = await server.call(t["name"], targs, images=found)
    if found and getattr(agent, "vision", False):
      for n, item in enumerate(found, 1):
        if len(local_images) >= images.MAX_PENDING:
          break
        try:
          pic = images.from_base64(item["data"], item.get("mimeType", ""))
          local_images.append({"label": f"app image #{n} ({tname})", "data_url": pic["data_url"]})
        except Exception:  # pylint: disable=broad-except
          continue
      if found:
        text += f"\n[{min(len(found), images.MAX_PENDING)} image(s) attached to next verifier turn]"
    return tools_mod.clip(str(text or ""), FORENSIC_TOOL_CHARS)
  if name not in _READ_ONLY_BUILTIN:
    return f"error: verifier is read-only; tool {name!r} is disabled"
  if name == "view_image":
    if not getattr(agent, "vision", False):
      return "error: vision is disabled for the declared model"
    if len(local_images) >= images.MAX_PENDING:
      return f"error: {images.MAX_PENDING} pictures are already queued; inspect those first"
    pic, err = await agent.render_picture(
        str(args.get("path") or ""),
        args.get("page"),
        args.get("region"),
        args.get("max_side"),
    )
    if pic is None:
      return err
    local_images.append({"label": pic["label"], "data_url": pic["data_url"]})
    return agent.picture_note(pic)
  if name == "bash":
    cmd = str(args.get("command") or "")
    try:
      timeout = min(60, max(5, int(args.get("timeout_sec") or 45)))
    except (TypeError, ValueError):
      timeout = 45
    return tools_mod.clip(await agent.bash(command=cmd, timeout_sec=timeout), FORENSIC_TOOL_CHARS)
  handler = {
      "read_file": agent.read_file,
      "clause_search": agent.clause_search,
      "vault_search": agent.vault.vault_search,
  }.get(name)
  if not handler:
    return f"error: unsupported read-only tool {name!r}"
  return tools_mod.clip(str(await handler(**args) or ""), FORENSIC_TOOL_CHARS)


class ForensicVerifier:
  """Bounded, once-per-run independent tool-using verifier run before finish."""

  def __init__(self) -> None:
    self.ran = False

  async def finish_gate(
      self, agent: Any, expected: list[str], fingerprint: str, left: float | None
  ) -> str:
    """Runs once per task on finish; returns actionable findings message or ""."""
    if not FORENSIC_VERIFIER_ENABLED or self.ran:
      return ""
    if getattr(agent, "_trivial_task", False) or not fingerprint:
      return ""
    if left is not None and left < FORENSIC_MIN_TIME_SEC:
      return ""
    self.ran = True
    try:
      return await self._run(agent, expected)
    except Exception as exc:  # pylint: disable=broad-except
      await agent.session.log(f"forensic_verifier: skipped on error ({str(exc)[:180]})")
      return ""

  async def _run(self, agent: Any, expected: list[str]) -> str:
    d = await review_mod.digest(
        agent.session, expected, review_mod.agent_actions(agent), full_mode=True
    )
    if not d:
      return ""
    dossier = ""
    try:
      raw_d = await agent.session.read_file("/tmp/_ple_vault/DOSSIER.md")
      dossier = raw_d.decode("utf-8", "replace")[:5000]
    except Exception:  # pylint: disable=broad-except
      dossier = ""

    wb_scan = await _scan_raw_workbooks(agent.session, expected)
    mcp_info = _mcp_readonly_summary(agent)
    user_parts = [
        "Task statement:\n" + (agent.session.instruction or "")[:24_000],
        "Deliverables & Vault Digest:\n" + d[:review_mod.FINISH_DIGEST_LIMIT],
    ]
    if dossier:
      user_parts.append("Project Dossier (/tmp/_ple_vault/DOSSIER.md):\n" + dossier)
    if wb_scan:
      user_parts.append(
          "Raw Input Workbooks Summary (headers, numeric column ranges, and footer/distribution"
          " rows across project .xlsx/.csv files):\n" + wb_scan
      )
    if mcp_info:
      user_parts.append(mcp_info)

    ro_tools = build_readonly_tools(agent)
    msgs: list[dict[str, Any]] = [
        {"role": "system", "content": VERIFIER_SYSTEM},
        {"role": "user", "content": "\n\n".join(user_parts)},
    ]
    local_images: list[dict[str, Any]] = []
    saved_prompt_tokens = agent.llm.prompt_tokens
    findings: list[str] = []

    try:
      next_no_think = False
      for step in range(FORENSIC_MAX_TURNS + 2):
        turn_left = agent.session.time_left()
        if turn_left is not None and turn_left <= getattr(agent, "finish_margin", 180) + 120:
          break
        force_final = step >= FORENSIC_MAX_TURNS
        if step == FORENSIC_MAX_TURNS and msgs and msgs[-1].get("role") != "user":
          msgs.append({
              "role": "user",
              "content": (
                  "Read-only audit step budget reached. Synthesize and output your final"
                  " verification verdict now without calling further tools: either VERIFIED OK"
                  " (if no high-impact source-verified defect was found) or up to 8 concrete bullet"
                  " lines starting with '- ' citing exact files, emails, sheets, or drawings and"
                  " exact conflicting values/facts."
              ),
          })
        call_msgs = msgs + ([images.user_message(local_images)] if local_images else [])
        local_images = []
        reply = await agent.llm.complete(
            agent.session,
            call_msgs,
            ro_tools,
            tool_choice="none" if force_final else "auto",
            reserve=getattr(agent, "finish_margin", 180.0),
            remedy_fn=getattr(agent, "remedy", None),
            estimate_fn=lambda: sum(len(json.dumps(m)) for m in call_msgs) // 4,
            audit_caller=f"forensic_verifier:{step}",
            audit_turn=agent.turn_count,
            no_think=next_no_think,
        )
        next_no_think = False
        rmsg = reply.message()
        if rmsg.get("content") or rmsg.get("tool_calls"):
          msgs.append(rmsg)

        if not reply.calls:
          vis_txt = visible(reply.text or "")
          if not vis_txt and step < FORENSIC_MAX_TURNS + 1:
            next_no_think = True
            if not msgs or msgs[-1].get("role") != "user":
              msgs.append({
                  "role": "user",
                  "content": (
                      "Output ONLY your final verdict (`VERIFIED OK` or `- ...` bullets) now."
                      if force_final else
                      "Emit a read-only tool call or your concise verdict (`VERIFIED OK` or `- ...`) now."
                  ),
              })
            continue
          findings = parse_findings(vis_txt)
          break
        if force_final:
          vis_txt = visible(reply.text or "")
          if vis_txt:
            findings = parse_findings(vis_txt)
          break

        arguments = [parse_arguments(c) for c in reply.calls.values()]
        for call, cargs in zip(reply.calls.values(), arguments):
          if isinstance(cargs, dict):
            try:
              res_txt = await _exec_readonly_tool(agent, call["name"], cargs, local_images)
            except Exception as exc:  # pylint: disable=broad-except
              res_txt = f"error: {str(exc)[:200]}"
          else:
            res_txt = str(cargs)
          msgs.append({
              "role": "tool",
              "tool_call_id": call["id"],
              "content": res_txt,
          })
        if step == FORENSIC_MAX_TURNS - 2 and msgs and msgs[-1].get("role") == "tool":
          msgs[-1]["content"] += "\n[Verifier budget: 2 tool turns left before final verdict.]"
    finally:
      agent.llm.prompt_tokens = saved_prompt_tokens

    await agent.telemetry.emit(
        "forensic_verifier",
        turn=agent.turn_count,
        findings=len(findings),
        first=(findings[0][:200] if findings else ""),
    )
    return format_verifier_message(findings, agent.turn_count) if findings else ""
