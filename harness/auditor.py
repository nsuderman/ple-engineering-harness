"""Programmatic deliverable inspection and independent tool-using auditor passes."""

from __future__ import annotations

import asyncio
import base64
import hashlib
import json
import re
import shlex
import time
from typing import Any

import openai
import taskbridge

import os

from harness import fulltext, images

from harness.agents import (
    AUDITOR_SPECS,
    QA_SYSTEM,
    SCRIPT_AUDIT_SYSTEM,
    format_env_packages,
)
from harness.config import (
    AUDITOR_INCLUDE_REPRO,
    AUDITOR_MAX_ROUNDS,
    AUDITOR_MAX_TOKENS,
    AUDITOR_MAX_TURNS,
    AUDITOR_NO_THINK,
    AUDITOR_TIMEOUT_SEC,
    MAX_TURNS,
    QA_MAX_TOKENS,
    SUBAGENT_REASONING_EFFORT,
)
from harness.llm import (
    CutOff,
    StreamCut,
    _trim_local_tool_messages,
    parse_arguments,
    visible,
)
from harness.tools import (
    AUDITOR_ALLOWED_TOOLS,
    AUDITOR_TOOLS,
    TOOLS,
    auditor_path,
    clip,
)

# T-029: the requirements verifier checks every hard requirement from the task text, without
# seeing the submitter's own checks; it may read drawings itself (a second reading).
REQUIREMENTS_AUDITOR = os.environ.get("AUDITOR_REQUIREMENTS", "1").strip().lower() not in ("0", "false", "no", "off")
_VIEW_IMAGE_TOOL = [t for t in TOOLS if t["function"]["name"] == "view_image"]
_SUBMITTER_NOTES_RE = re.compile(
    r"(^|/)(check_deliverables\.py|results\.json|DRAFT\.md|DECISIONS\.md|STATE\.json|AUDIT_REPORT\.md"
    r"|vault_truth\.md|CONTRACT\.json|REQUIREMENTS\.csv|TASK_SPEC\.md)$|^/tmp/_ple_vault/(?!fulltext/)")

_INSPECT_DELIV_SCRIPT = r"""
import ast, base64, csv, hashlib, io, json, os, re, sys, zipfile

paths = json.loads(base64.b64decode(sys.argv[1]).decode("utf-8"))
# A folder deliverable ("save your answer under output/") is inspected file by file.
_expanded = []
for _p in paths:
    if _p.endswith("/"):
        if not os.path.isdir(_p):
            _expanded.append(_p.rstrip("/"))
            continue
        _found = []
        for _root, _dirs, _files in os.walk(_p):
            _dirs[:] = sorted(d for d in _dirs if not d.startswith((".", "__")))
            _found += [os.path.join(_root, f) for f in sorted(_files) if not f.startswith(".")]
        _expanded += _found[:30] or [_p.rstrip("/")]
    else:
        _expanded.append(_p)
paths = _expanded
defects = []
summary = []
xlsx_fingerprints = {}
dxf_fingerprints = {}

def check_bytes(label, raw, direct_text_ok=False):
    ext = os.path.splitext(label)[1].lower()
    if len(raw) == 0:
        defects.append(f"{label}: 0 bytes (empty file)")
        return
    if ext in (".xlsx", ".xlsm"):
        try:
            import openpyxl
            wb = openpyxl.load_workbook(io.BytesIO(raw), data_only=False)
            if not wb.sheetnames:
                defects.append(f"{label}: workbook has 0 sheets")
                return
            sheet_info = []
            sheet_samples = []
            fp_hasher = hashlib.sha256()
            total_rows = 0
            for s_idx, sname in enumerate(wb.sheetnames):
                ws = wb[sname]
                fp_hasher.update(sname.encode("utf-8", "replace"))
                non_empty = 0
                samples = []
                for r in ws.iter_rows(values_only=True):
                    if any(v is not None and str(v).strip() for v in r):
                        non_empty += 1
                        vals = [str(v).strip()[:40] if v is not None else "" for v in r[:16]]
                        if non_empty <= 250:
                            fp_hasher.update(("|".join(vals) + "\n").encode("utf-8", "replace"))
                        if len(samples) < 3:
                            samples.append(" | ".join(vals[:8])[:120])
                total_rows += non_empty
                sheet_info.append(f"{sname}({non_empty}r)")
                if s_idx < 5 and len(samples) > 1:
                    sheet_samples.append(f"{sname}: " + " // ".join(samples[1:3]))
                elif s_idx < 5 and samples:
                    sheet_samples.append(f"{sname}: {samples[0]}")
            if total_rows < 2:
                defects.append(f"{label}: workbook has only {total_rows} non-empty row(s) across sheets {wb.sheetnames}")
            else:
                fp = fp_hasher.hexdigest()
                xlsx_fingerprints.setdefault(fp, []).append(label)
                sample_tail = (" | samples=[" + "; ".join(sheet_samples) + "]") if sheet_samples else ""
                summary.append(f"{label} ({len(raw)}B): sheets=[{', '.join(sheet_info)}]{sample_tail[:380]}")
        except ImportError:
            summary.append(f"{label} ({len(raw)}B)")
        except Exception as e:
            defects.append(f"{label}: invalid xlsx ({e})")
    elif ext == ".dxf":
        try:
            import ezdxf
            doc = ezdxf.read(io.StringIO(raw.decode("utf-8", "replace")))
            msp_list = list(doc.modelspace())
            ents = len(msp_list)
            layers = [ly.dxf.name for ly in doc.layers][:16]
            all_dxf_texts = []
            for ent in msp_list:
                dt = ent.dxftype()
                if dt == "TEXT" and getattr(ent.dxf, "text", None):
                    t = str(ent.dxf.text).strip()
                    if t:
                        all_dxf_texts.append(t[:60])
                elif dt == "MTEXT":
                    t = (ent.text or "").strip()
                    if t:
                        all_dxf_texts.append(t.replace("\n", " ")[:60])
                elif dt == "INSERT":
                    for att in getattr(ent, "attribs", []):
                        at = getattr(att.dxf, "text", None)
                        if at:
                            all_dxf_texts.append(f"{att.dxf.tag}={str(at).strip()}"[:60])
            dxf_hasher = hashlib.sha256()
            dxf_hasher.update(f"ents={ents};layers={sorted(layers)};".encode("utf-8", "replace"))
            for tx_item in sorted(all_dxf_texts[:200]):
                dxf_hasher.update((tx_item + "\n").encode("utf-8", "replace"))
            dxf_fingerprints.setdefault(dxf_hasher.hexdigest(), []).append(label)
            if ents < 12:
                defects.append(f"{label}: DXF has only {ents} modelspace entities — verify all required schedule rows, text/attribute tables, and geometry layers against the task specification")
            else:
                tx = f", texts={all_dxf_texts[:10]}" if all_dxf_texts else ", texts=[]"
                summary.append(f"{label} ({len(raw)}B): {ents} entities, layers={layers}{tx}")
        except ImportError:
            summary.append(f"{label} ({len(raw)}B)")
        except Exception as e:
            defects.append(f"{label}: invalid DXF ({e})")
    elif ext == ".pdf":
        if not raw.startswith(b"%PDF-") or len(raw) < 500:
            defects.append(f"{label}: invalid or too small PDF ({len(raw)}B)")
        else:
            summary.append(f"{label} ({len(raw)}B): valid PDF header")
    elif ext == ".csv":
        txt = raw.decode("utf-8", "replace")
        rows = [r for r in csv.reader(io.StringIO(txt)) if any(c.strip() for c in r)]
        low = txt.lower()
        if len(rows) < 2:
            defects.append(f"{label}: CSV has only {len(rows)} non-empty row(s)")
        elif not direct_text_ok and len(rows) <= 2:
            defects.append(f"{label}: CSV has only {len(rows) - 1} data row(s) — verify completeness against all required constraints/items in the task specification")
        elif len(rows) <= 3 and any(w in low for w in ("dummy", "placeholder", "todo")):
            defects.append(f"{label}: appears to be a {len(rows)}-row placeholder CSV")
        else:
            sample_rows = [" | ".join(c.strip()[:30] for c in r[:8]) for r in rows[1:3]]
            sample_tail = (" | samples=[" + " // ".join(sample_rows) + "]") if sample_rows else ""
            summary.append(f"{label} ({len(raw)}B): {len(rows)} rows, header={rows[0][:8]}{sample_tail[:240]}")
    elif ext in (".md", ".txt") and not direct_text_ok:
        txt = raw.decode("utf-8", "replace")
        low = txt.lower()
        non_ws = len(re.sub(r"\s+", "", txt))
        if len(txt.strip()) < 100:
            defects.append(f"{label}: only {len(txt.strip())} non-whitespace chars (too short)")
        elif non_ws < 500:
            defects.append(f"{label}: only {non_ws} non-whitespace chars — verify all required sections, basis declarations, and conflict resolutions per spec")
        elif len(txt) < 600 and any(w in low for w in ("dummy", "placeholder", "todo")):
            defects.append(f"{label}: appears to be placeholder text ({len(txt)}B)")
        else:
            head = " / ".join(ln.strip() for ln in txt.splitlines() if ln.strip())[:240]
            summary.append(f"{label} ({len(raw)}B): {head}")
    elif ext == ".py":
        try:
            ast.parse(raw.decode("utf-8", "replace"))
            summary.append(f"{label} ({len(raw)}B): valid Python AST")
        except SyntaxError as e:
            defects.append(f"{label}: Python SyntaxError ({e})")
    elif ext == ".json":
        try:
            json.loads(raw.decode("utf-8", "replace"))
            summary.append(f"{label} ({len(raw)}B): valid JSON")
        except Exception as e:
            defects.append(f"{label}: invalid JSON ({e})")
    else:
        summary.append(f"{label} ({len(raw)}B)")

for path in paths:
    if not os.path.exists(path):
        defects.append(f"{path}: missing on disk")
        continue
    try:
        sz = os.path.getsize(path)
    except OSError as e:
        defects.append(f"{path}: stat failed ({e})")
        continue
    if sz == 0:
        defects.append(f"{path}: 0 bytes (empty file)")
        continue
    if path.lower().endswith(".zip"):
        try:
            with zipfile.ZipFile(path, "r") as zf:
                bad = zf.testzip()
                if bad is not None:
                    defects.append(f"{path}: corrupt zip member {bad}")
                    continue
                members = [m for m in zf.infolist() if not m.is_dir()]
                if not members:
                    defects.append(f"{path}: zip archive has 0 files")
                    continue
                summary.append(f"{path} ({sz}B, {len(members)} files)")
                for m in members:
                    if m.file_size == 0:
                        defects.append(f"{path} -> {m.filename}: 0 bytes (empty placeholder — exclude hidden/empty files such as .keep from archives)")
                        continue
                    with zf.open(m, "r") as mf:
                        raw = mf.read(5_000_000)
                    check_bytes(f"{path} -> {m.filename}", raw, direct_text_ok=False)
        except Exception as e:
            defects.append(f"{path}: invalid zip ({e})")
    else:
        with open(path, "rb") as f:
            raw = f.read(5_000_000)
        check_bytes(path, raw, direct_text_ok=True)

for fp, labels in xlsx_fingerprints.items():
    distinct_names = {os.path.basename(lb.split(" -> ")[-1]) for lb in labels}
    if len(distinct_names) >= 2:
        defects.append(
            f"Identical/duplicated workbook data across {labels} — each unit/plant/case workbook must contain its own distinct computed values."
        )

for fp, labels in dxf_fingerprints.items():
    distinct_names = {os.path.basename(lb.split(" -> ")[-1]) for lb in labels}
    if len(distinct_names) >= 2:
        defects.append(
            f"Identical/duplicated DXF drawing data across {labels} — each unit/plant/case drawing must contain its own distinct equipment/schedule values."
        )

out_obj = {"defects": defects, "summary": summary[:30]}
raw_json = json.dumps(out_obj, ensure_ascii=False)
if len(raw_json) > 24000:
    raw_json = json.dumps({"defects": defects[:20], "summary": [s[:500] for s in summary[:25]]}, ensure_ascii=False)
print("__INSPECT_JSON__" + raw_json)
"""


async def inspect_deliverables(
    session: Any,
    expected: list[str],
    missing_fn: Any,
) -> tuple[list[str], str]:
  """Runs deep Python integrity validation inside the task container."""
  if not expected:
    return [], ""
  b64_script = base64.b64encode(_INSPECT_DELIV_SCRIPT.encode("utf-8")).decode(
      "ascii"
  )
  b64_paths = base64.b64encode(json.dumps(expected).encode("utf-8")).decode(
      "ascii"
  )
  cmd = (
      f"python3 -c \"import base64,sys; sys.argv=['inspect','{b64_paths}']; "
      f"exec(compile(base64.b64decode('{b64_script}').decode(),'<inspect>','exec'))\""
  )
  try:
    res = await session.exec(cmd, 45)
  except taskbridge.TaskError:
    missing = await missing_fn()
    return ([f"{p}: missing or unreadable" for p in missing], "")
  out = res.get("output") or ""
  if "__INSPECT_JSON__" not in out:
    missing = await missing_fn()
    return ([f"{p}: missing or unreadable" for p in missing], "")
  _, _, tail = out.rpartition("__INSPECT_JSON__")
  try:
    data = json.loads(tail.strip())
  except ValueError:
    return [], ""
  return (
      list(data.get("defects") or []),
      "\n".join(str(x) for x in (data.get("summary") or [])),
  )


async def collect_solver_scripts(session: Any, wrote_files: set[str]) -> str:
  """Collects substantial Python solver scripts written during the run for audit."""
  candidates = [
      p
      for p in sorted(wrote_files)
      if p.endswith(".py") and not p.startswith("/tmp/")
  ]
  loaded: list[tuple[str, str]] = []
  for path in candidates:
    try:
      raw = await session.read_file(path)
    except taskbridge.TaskError:
      continue
    txt = raw.decode("utf-8", "replace").strip()
    if len(txt) >= 350:
      loaded.append((path, txt))
  if not loaded:
    return ""
  loaded.sort(key=lambda item: (-len(item[1]), item[0]))
  blocks: list[str] = []
  total_chars = 0
  for path, txt in loaded[:4]:
    if total_chars >= 14_000:
      break
    allow = min(6_000, 14_000 - total_chars)
    snippet = txt[:allow]
    total_chars += len(snippet)
    blocks.append(f"=== SCRIPT {path} ({len(txt)}B) ===\n{snippet}")
  return "\n\n".join(blocks)


async def deliverables_fingerprint(session: Any, expected: list[str]) -> str:
  """Returns a fast SHA1 fingerprint of expected deliverable paths/sizes/mtimes."""
  if not expected:
    return ""
  b64_paths = base64.b64encode(json.dumps(expected).encode("utf-8")).decode(
      "ascii"
  )
  code = (
      "import base64,hashlib,json,os\n"
      f"paths=json.loads(base64.b64decode({b64_paths!r}).decode())\n"
      "parts=[]\n"
      "for q in paths:\n"
      "  sub=[q]\n"
      "  if q.endswith('/') and os.path.isdir(q):\n"
      "    sub=sorted(os.path.join(r,f) for r,_,fs in os.walk(q) for f in fs)[:500] or [q]\n"
      "  for p in sub:\n"
      "   try:\n"
      "    st=os.stat(p)\n"
      "    mt=getattr(st,'st_mtime_ns',int(st.st_mtime*1e9))\n"
      "    parts.append(f'{p}:{int(st.st_size)}:{mt}')\n"
      "   except OSError:\n"
      "    parts.append(f'{p}:MISSING')\n"
      "print('DELIV_FP:'+hashlib.sha1('\\n'.join(parts).encode()).hexdigest()[:16])\n"
  )
  b64_code = base64.b64encode(code.encode("utf-8")).decode("ascii")
  cmd = (
      f"python3 -c \"import base64; exec(base64.b64decode({b64_code!r}).decode())\""
  )
  try:
    res = await session.exec(cmd, 15)
  except taskbridge.TaskError:
    return ""
  if res.get("exit_code") != 0:
    return ""
  for line in reversed((res.get("output") or "").splitlines()):
    if line.startswith("DELIV_FP:"):
      return line[len("DELIV_FP:") :].strip()
  return ""


def _normalize_severity(raw_sev: Any) -> str:
  sev = str(raw_sev or "MAJOR").strip().upper()
  if sev in ("CRITICAL", "MAJOR", "MINOR"):
    return sev
  if sev in ("HIGH", "ERROR", "BLOCKER"):
    return "CRITICAL"
  if sev in ("LOW", "INFO", "NIT"):
    return "MINOR"
  return "MAJOR"


def parse_auditor_verdict(raw_text: str, auditor_name: str) -> dict[str, Any]:
  """Parses structured JSON or plain-text verdict from an auditor response."""
  txt = str(raw_text or "").strip()
  cleaned = re.sub(r"^```(?:json)?\s*|\s*```$", "", txt, flags=re.I | re.M).strip()
  data: dict[str, Any] | None = None
  for cand in (cleaned, txt):
    try:
      obj = json.loads(cand)
      if isinstance(obj, dict):
        data = obj
        break
    except ValueError:
      start, end = cand.find("{"), cand.rfind("}")
      if start != -1 and end > start:
        try:
          obj = json.loads(cand[start : end + 1])
          if isinstance(obj, dict):
            data = obj
            break
        except ValueError:
          pass
  if data is not None:
    raw_verdict = str(data.get("verdict") or "PASS").strip().upper()
    summary = str(data.get("summary") or "").strip()
    defects: list[dict[str, str]] = []
    for item in data.get("defects") or []:
      if isinstance(item, dict):
        defects.append({
            "auditor": auditor_name,
            "severity": _normalize_severity(item.get("severity")),
            "file": str(item.get("file") or "").strip(),
            "check": str(item.get("check") or "").strip(),
            "evidence": str(item.get("evidence") or "").strip(),
            "fix_hint": str(item.get("fix_hint") or "").strip(),
        })
      elif str(item or "").strip():
        defects.append({
            "auditor": auditor_name,
            "severity": "MAJOR",
            "file": "",
            "check": "audit_issue",
            "evidence": str(item).strip()[:300],
            "fix_hint": "",
        })
    if any(d["severity"] in ("CRITICAL", "MAJOR") for d in defects):
      verdict = "FAIL"
    elif raw_verdict == "FAIL":
      verdict = "FAIL"
      if not defects:
        defects.append({
            "auditor": auditor_name,
            "severity": "MAJOR",
            "file": "",
            "check": "audit_fail",
            "evidence": (summary or "Auditor reported FAIL without defect list.")[:300],
            "fix_hint": "",
        })
    elif any(d["severity"] == "MINOR" for d in defects) or raw_verdict == "WARN":
      verdict = "WARN"
    else:
      verdict = "PASS"
    return {
        "verdict": verdict,
        "summary": summary or verdict,
        "defects": defects,
    }

  if re.match(r"^PASS\b", cleaned, re.I):
    return {"verdict": "PASS", "summary": "PASS", "defects": []}

  bullets = [
      ln.lstrip("-*0123456789. ").strip()
      for ln in cleaned.splitlines()
      if ln.strip() and not ln.strip().upper().startswith("ISSUES:")
  ]
  if not bullets:
    bullets = [cleaned[:300] or "Auditor returned non-JSON unverified output"]
  defects = [
      {
          "auditor": auditor_name,
          "severity": "MAJOR",
          "file": "",
          "check": "audit_finding",
          "evidence": b[:320],
          "fix_hint": "",
      }
      for b in bullets[:8]
  ]
  return {
      "verdict": "FAIL",
      "summary": f"{len(defects)} issue(s) reported",
      "defects": defects,
  }


_AUDITOR_MUTATE_CMD_RE = re.compile(
    r"(?:^|[;&|\n]\s*)(?:rm|mv|cp|truncate)\s+[^\n]*(?:/filesystem|\$PROJECT_DIR|/output/|/submission/)"
    r"|(?:>>?|tee\s+(?:-a\s+)?)\s*(?:/filesystem|\$PROJECT_DIR|[^\s]*?/output/|[^\s]*?/submission/)",
    re.I,
)


def _submitter_note(agent: Any, raw_path: str) -> bool:
  """True for the submitter's own scripts and notes, which the requirements verifier skips."""
  resolved = agent.path(raw_path)
  for e in agent.expected_deliverables():
    if resolved == e or (e.endswith("/") and resolved.startswith(e)):
      return False
  return bool(_SUBMITTER_NOTES_RE.search(resolved) or resolved in agent.wrote_files)


async def _run_auditor_tool(
    agent: Any,
    name: str,
    args: dict[str, Any],
    audit_dir: str,
    audit_wrote: set[str],
    deadline: float,
    pictures: list[dict[str, Any]] | None = None,
    independent: bool = False,
) -> str:
  """Executes one sandboxed tool call for an independent auditor sub-agent."""
  if name == "view_image" and pictures is not None:
    if len(pictures) >= images.MAX_PENDING:
      return f"error: {images.MAX_PENDING} pictures are already queued; look at those first"
    pic, err = await agent.render_picture(
        str(args.get("path") or ""), args.get("page"), args.get("region"), args.get("max_side"))
    if pic is None:
      return err
    pictures.append({"label": pic["label"], "data_url": pic["data_url"]})
    return agent.picture_note(pic)
  if name not in AUDITOR_ALLOWED_TOOLS:
    return (
        f"error: tool {name!r} is disabled inside auditors (allowed:"
        f" {', '.join(sorted(AUDITOR_ALLOWED_TOOLS))})"
    )
  try:
    if name == "bash":
      cmd = args.get("command")
      if not isinstance(cmd, str) or not cmd.strip():
        return "error: command must be a non-empty string"
      if _AUDITOR_MUTATE_CMD_RE.search(cmd):
        return (
            "error: auditors are read-only toward project deliverables and"
            f" $PROJECT_DIR. Write verification scripts only inside {audit_dir!r}."
        )
      try:
        req_tmo = int(args.get("timeout_sec") or 45)
      except (TypeError, ValueError):
        req_tmo = 45
      req_tmo = max(5, min(75, req_tmo))
      rem_batch = deadline - time.monotonic()
      left_now = agent.session.time_left()
      rem_task = (
          rem_batch
          if left_now is None
          else left_now - (agent.finish_margin + 15)
      )
      rem_budget = min(rem_batch, rem_task)
      if rem_budget < 5:
        return (
            "error: auditor time budget nearly exhausted; stop calling bash and"
            " return your final JSON verdict now."
        )
      cmd_tmo = max(5, min(75, req_tmo, int(rem_budget)))
      wrapped = (
          f"mkdir -p {shlex.quote(audit_dir)} && cd {shlex.quote(audit_dir)} && "
          f"export AUDIT_DIR={shlex.quote(audit_dir)} "
          f"PROJECT_DIR={shlex.quote(agent.project_dir)} "
          f"PYTHONDONTWRITEBYTECODE=1\n{cmd}"
      )
      res = await agent.session.exec(wrapped, cmd_tmo)
      note = " (timed out)" if res.get("timed_out") else ""
      out = (
          f"exit code {res['exit_code']}{note}\n"
          f"{res['output'] or '(no output)'}"
      )
      return clip(out, 14_000)

    if name == "write_file":
      raw_p = str(args.get("path") or "").strip()
      target = auditor_path(audit_dir, raw_p)
      if not target:
        return (
            f"error: auditors may only write verification scripts inside"
            f" {audit_dir!r} (blocked path {raw_p!r})."
        )
      content = args.get("content")
      if not isinstance(content, str):
        return "error: content must be a string"
      append = bool(args.get("append", False))
      size = await agent.session.write_file(target, content, append=append)
      audit_wrote.add(target)
      return f"{target} now holds {size} bytes"

    if name == "read_file":
      raw_p = str(args.get("path") or "").strip()
      if not raw_p:
        return "error: path is required"
      if independent and _submitter_note(agent, raw_p):
        return ("error: this verifier works independently of the submitter's own scripts and"
                " notes; build your checks from the task statement, the input documents and"
                " the deliverables")
      audit_cand = None if raw_p.startswith("/") else auditor_path(audit_dir, raw_p)
      target = (
          audit_cand
          if audit_cand and audit_cand in audit_wrote
          else agent.path(raw_p)
      )
      try:
        data = await agent.session.read_file(target)
      except taskbridge.TaskError:
        if audit_cand and target != audit_cand:
          data = await agent.session.read_file(audit_cand)
        else:
          raise
      if b"\0" in data[:8192]:
        return (
            f"{raw_p} is a binary file ({len(data)} bytes); inspect it in"
            " Python via bash (e.g. openpyxl, ezdxf, zipfile)."
        )
      return clip(data.decode("utf-8", "replace") or "(empty file)", 14_000)

    if name == "vault_search":
      out = await agent.vault.vault_search(
          query=str(args.get("query") or ""),
          tags=args.get("tags"),
          tag=str(args.get("tag") or ""),
          status=str(args.get("status") or ""),
          links_to=str(args.get("links_to") or ""),
          doc=str(args.get("doc") or ""),
          overrides_only=bool(args.get("overrides_only", False)),
          limit=args.get("limit", 8),
      )
      return clip(out, 14_000)

    if name == "clause_search":
      out = await fulltext.clause_search(
          agent.session,
          query=str(args.get("query") or ""),
          doc=str(args.get("doc") or ""),
          outline=bool(args.get("outline", False)),
          include_superseded=bool(args.get("include_superseded", False)),
          limit=args.get("limit", 8),
      )
      return clip(out, 14_000)
  except taskbridge.TaskError as exc:
    return f"error: {exc}"
  except (AttributeError, KeyError, TypeError, ValueError, RuntimeError) as exc:
    return f"error: {type(exc).__name__}: {exc}"
  return f"error: unhandled tool {name}"


async def _run_single_auditor(
    agent: Any,
    auditor_key: str,
    audit_dir: str,
    expected: list[str],
    deliv_summary: str,
    focus: str,
    deadline: float,
) -> dict[str, Any]:
  """Runs one fresh-context tool-using auditor sub-agent."""
  spec = AUDITOR_SPECS[auditor_key]
  max_t = max(1, min(AUDITOR_MAX_TURNS or spec.max_turns, 6))
  t0 = time.monotonic()
  env_pkg_str = format_env_packages(
      agent.installed_packages, agent.missing_packages
  )
  independent = auditor_key == "requirements"
  vision = independent and bool(getattr(agent, "vision", False))
  sys_prompt = spec.system_prompt.format(
      workdir=agent.project_dir,
      audit_dir=audit_dir,
      env_packages=env_pkg_str,
      max_turns=max_t,
      image_tool=", `view_image`" if vision else "",
      image_hint=(
          ", read that value yourself with `view_image` (crop to the part you need) and"
          " compare it with what the deliverable uses; a difference is a defect."
          if vision else
          ", find it in the document text (`clause_search`) or the file itself and compare"
          " it with what the deliverable uses; a difference is a defect."
      ),
  )
  tools = AUDITOR_TOOLS + (_VIEW_IMAGE_TOOL if vision else [])
  pictures: list[dict[str, Any]] | None = [] if vision else None
  scripts = sorted(
      p for p in agent.wrote_files if p.endswith(".py") and not p.startswith("/tmp/")
  )
  if independent:
    user_parts = [
        "Task statement (verbatim):\n" + clip(agent.session.instruction or "", 24_000),
        f"Deliverable paths: {json.dumps(expected)}",
        f"Project folder: {agent.project_dir}",
    ]
  else:
    user_parts = [
        f"Audit role: {auditor_key}",
        f"Expected deliverable paths: {json.dumps(expected)}",
        f"Workspace Python scripts: {json.dumps(scripts)}",
    ]
  if focus:
    user_parts.append(f"Requested audit focus: {focus}")
  if deliv_summary:
    user_parts.append(f"Programmatic inspection summary:\n{deliv_summary[:6000]}")

  async def _read_vault_clip(vpath: str, limit: int) -> str:
    try:
      raw_v = await agent.session.read_file(vpath)
      txt_v = raw_v.decode("utf-8", "replace").strip()
      return clip(txt_v, limit) if txt_v else ""
    except taskbridge.TaskError:
      return ""

  vault_blocks: list[str] = []
  if independent:
    pass
  elif auditor_key == "spec_and_schema":
    spec_txt = await _read_vault_clip("/tmp/_ple_vault/TASK_SPEC.md", 16_000)
    if spec_txt:
      vault_blocks.append(f"=== /tmp/_ple_vault/TASK_SPEC.md ===\n{spec_txt}")
    conf_txt = await _read_vault_clip("/tmp/_ple_vault/CONFLICTS.md", 5_000)
    if conf_txt:
      vault_blocks.append(f"=== /tmp/_ple_vault/CONFLICTS.md ===\n{conf_txt}")
  elif auditor_key == "physics_and_math":
    truth_txt = await _read_vault_clip("/tmp/_ple_vault/vault_truth.md", 7_000)
    if truth_txt:
      vault_blocks.append(f"=== /tmp/_ple_vault/vault_truth.md ===\n{truth_txt}")
    conf_txt = await _read_vault_clip("/tmp/_ple_vault/CONFLICTS.md", 5_000)
    if conf_txt:
      vault_blocks.append(f"=== /tmp/_ple_vault/CONFLICTS.md ===\n{conf_txt}")
  else:
    truth_txt = await _read_vault_clip("/tmp/_ple_vault/vault_truth.md", 6_000)
    if truth_txt:
      vault_blocks.append(f"=== /tmp/_ple_vault/vault_truth.md ===\n{truth_txt}")

  if vault_blocks:
    user_parts.append(
        "Pre-loaded Vault Reference Files:\n\n" + "\n\n".join(vault_blocks)
    )
  if independent:
    user_parts.append(
        "List the hard requirements, gather any values you need from the input documents,"
        f" then write and run ONE verification script in `{audit_dir}` by turn"
        f" {max(2, max_t - 2)}, and return ONLY your JSON verdict."
    )
  else:
    user_parts.append(
        "Key vault specs/ledgers are already pre-loaded above (also available at"
        " `/tmp/_ple_vault/`). Immediately write and run ONE comprehensive"
        f" Python verification script in your audit dir (`{audit_dir}`) on Turn"
        " 1-2 to verify real files on disk, then return ONLY your JSON verdict."
    )
  msgs: list[dict[str, Any]] = [
      {"role": "system", "content": sys_prompt},
      {"role": "user", "content": "\n\n".join(user_parts)},
  ]
  audit_wrote: set[str] = set()
  turns_used = 0
  tool_calls_cnt = 0
  status = "done"
  final_text = ""
  no_think = bool(AUDITOR_NO_THINK if AUDITOR_NO_THINK is not None else spec.no_think)

  try:
    for step in range(1, max_t + 1):
      rem_batch = deadline - time.monotonic()
      left_now = agent.session.time_left()
      rem_task = (
          rem_batch
          if left_now is None
          else left_now - (agent.finish_margin + 30)
      )
      rem_sec = min(rem_batch, rem_task)
      if rem_sec < 12:
        status = "timeout"
        break
      turns_used = step
      call_msgs = msgs
      if pictures:
        call_msgs = msgs + [images.user_message(pictures)]  # shown on this call only
        pictures.clear()
      reply = await agent.llm.stream_subagent_turn(
          agent.session,
          call_msgs,
          tools,
          "auto",
          AUDITOR_MAX_TOKENS,
          rem_sec,
          agent.finish_margin,
          reasoning_effort=SUBAGENT_REASONING_EFFORT,
          no_think=no_think,
          audit_caller=f"auditor:{auditor_key}",
          audit_turn=step,
      )
      if reply.finish == "repetition_loop":
        status = "loop_break"
        final_text = (
            visible(reply.text) or visible(reply.reasoning)[:2000]
        ).strip()
        break
      arguments = [parse_arguments(call) for call in reply.calls.values()]
      asst_msg = reply.message()
      if asst_msg.get("content") or asst_msg.get("tool_calls"):
        msgs.append(asst_msg)
      if not reply.calls:
        final_text = (
            visible(reply.text) or visible(reply.reasoning)[:2500]
        ).strip()
        status = "done"
        break
      for call, args in zip(reply.calls.values(), arguments):
        cname = call["name"]
        tool_calls_cnt += 1
        res_txt = (
            await _run_auditor_tool(
                agent, cname, args, audit_dir, audit_wrote, deadline,
                pictures=pictures, independent=independent,
            )
            if isinstance(args, dict)
            else args
        )
        msgs.append({"role": "tool", "tool_call_id": call["id"], "content": res_txt})
      msgs[-1]["content"] += f"\n[Auditor turn {step}/{max_t}]"
      if step == max_t - 1:
        msgs[-1]["content"] += (
            " (Next turn is your LAST turn: stop calling tools and return ONLY"
            " your final JSON verdict.)"
        )
      _trim_local_tool_messages(msgs, keep_recent=4, min_chars=1400)
    else:
      status = "turn_limit"
      rem_wrap = deadline - time.monotonic()
      left_now = agent.session.time_left()
      if left_now is not None:
        rem_wrap = min(rem_wrap, left_now - (agent.finish_margin + 15))
      if rem_wrap >= 12:
        msgs.append({
            "role": "user",
            "content": (
                "Auditor turn limit reached. Stop calling tools and return ONLY"
                " valid JSON with your verdict, summary, and concrete defects"
                " observed so far."
            ),
        })
        try:
          wrap = await agent.llm.stream_subagent_turn(
              agent.session,
              msgs,
              tools,
              "none",
              AUDITOR_MAX_TOKENS,
              rem_wrap,
              agent.finish_margin,
              reasoning_effort=SUBAGENT_REASONING_EFFORT,
              no_think=no_think,
              audit_caller=f"auditor:{auditor_key}:wrap",
              audit_turn=max_t,
          )
          final_text = (
              visible(wrap.text) or visible(wrap.reasoning)[:2500]
          ).strip()
        except (CutOff, openai.OpenAIError, StreamCut, asyncio.TimeoutError):
          pass
  except CutOff:
    status = "timeout"
  except (openai.OpenAIError, StreamCut, taskbridge.TaskError, ValueError) as exc:
    status = "error"
    final_text = f"ISSUES:\n- {auditor_key} failed: {type(exc).__name__}: {str(exc)[:180]}"

  parsed = (
      parse_auditor_verdict(final_text, auditor_key)
      if final_text
      else {
          "verdict": "WARN" if status == "timeout" else "FAIL",
          "summary": f"{auditor_key} ended with {status} and no verdict text.",
          "defects": [],
      }
  )
  parsed["auditor"] = auditor_key
  parsed["status"] = status
  parsed["turns_used"] = turns_used
  parsed["tool_calls"] = tool_calls_cnt
  parsed["elapsed_s"] = round(time.monotonic() - t0, 1)
  return parsed


async def run_independent_audit(
    agent: Any,
    auditor_names: list[str] | None = None,
    focus: str = "",
    trigger: str = "manual",
) -> dict[str, Any]:
  """Runs independent tool-using auditors and writes `/tmp/_ple_vault/AUDIT_REPORT.md`."""
  agent.audit_rounds += 1
  round_num = agent.audit_rounds
  valid_keys = tuple(AUDITOR_SPECS.keys())
  selected: list[str] = []
  if isinstance(auditor_names, list):
    for item in auditor_names:
      k = str(item or "").strip()
      if k in valid_keys and k not in selected:
        selected.append(k)
  if not selected:
    selected = ["spec_and_schema", "physics_and_math"]
    if AUDITOR_INCLUDE_REPRO and "code_and_repro" in AUDITOR_SPECS:
      selected.append("code_and_repro")
    if REQUIREMENTS_AUDITOR and (agent.session.instruction or "").strip():
      selected.append("requirements")

  expected = agent.expected_deliverables()
  t0 = time.monotonic()
  await agent.telemetry.emit(
      "audit_start",
      turn=agent.turn_count,
      trigger=trigger,
      round=round_num,
      auditors=selected,
  )
  prog_defects, deliv_summary = await inspect_deliverables(
      agent.session, expected, agent.missing_deliverables
  )
  deadline = time.monotonic() + float(AUDITOR_TIMEOUT_SEC)
  coros = [
      _run_single_auditor(
          agent,
          key,
          f"/tmp/_ple_audit/r{round_num}_t{agent.turn_count}_{key}",
          expected,
          deliv_summary,
          focus,
          deadline,
      )
      for key in selected
  ]
  raw_results = await asyncio.gather(*coros, return_exceptions=True)

  auditor_runs: list[dict[str, Any]] = []
  merged_defects: list[dict[str, str]] = []
  seen_keys: set[tuple[str, str, str, str]] = set()

  def _add_defect(d: dict[str, str]) -> None:
    dk = (
        d["severity"],
        d["file"][:80],
        d["check"][:80],
        d["evidence"][:120],
    )
    if dk not in seen_keys:
      seen_keys.add(dk)
      merged_defects.append(d)

  for pd in prog_defects:
    _add_defect({
        "auditor": "programmatic",
        "severity": "CRITICAL",
        "file": pd.split(":", 1)[0][:120],
        "check": "programmatic_deliverable_check",
        "evidence": pd[:320],
        "fix_hint": "Fix script generation and re-run via bash to rebuild deliverables.",
    })

  for key, res in zip(selected, raw_results):
    if isinstance(res, Exception):
      auditor_runs.append({
          "auditor": key,
          "verdict": "WARN",
          "status": "error",
          "summary": f"Exception: {res}",
          "defects": [],
          "turns_used": 0,
          "tool_calls": 0,
          "elapsed_s": 0.0,
      })
      continue
    auditor_runs.append(res)
    for d in res.get("defects") or []:
      _add_defect(d)

  sev_rank = {"CRITICAL": 0, "MAJOR": 1, "MINOR": 2}
  merged_defects.sort(key=lambda d: sev_rank.get(d["severity"], 3))
  crit_cnt = sum(1 for d in merged_defects if d["severity"] == "CRITICAL")
  maj_cnt = sum(1 for d in merged_defects if d["severity"] == "MAJOR")
  min_cnt = sum(1 for d in merged_defects if d["severity"] == "MINOR")

  if crit_cnt > 0 or maj_cnt > 0 or any(r.get("verdict") == "FAIL" for r in auditor_runs):
    verdict = "FAIL"
  elif min_cnt > 0 or any(r.get("verdict") == "WARN" for r in auditor_runs):
    verdict = "WARN"
  else:
    verdict = "PASS"

  status_fm = "verified" if verdict == "PASS" else "conflicted"
  audit_tag = "#audit/pass" if verdict != "FAIL" else "#audit/fail"
  report_lines = [
      "---",
      "id: AUDIT_REPORT",
      "doc_type: audit_report",
      f"status: {status_fm}",
      f"verdict: {verdict}",
      f"round: {round_num}",
      f"trigger: {trigger}",
      "tags:",
      f'  - "{audit_tag}"',
      "---",
      f"# Independent Engineering Audit Report (Round {round_num}, Turn {agent.turn_count})",
      f"- **Verdict:** `{verdict}` (`{crit_cnt}` CRITICAL, `{maj_cnt}` MAJOR, `{min_cnt}` MINOR)",
      f"- **Trigger:** `{trigger}` | **Auditors:** {', '.join(selected)}",
      "",
      "## Auditor Summaries",
  ]
  for r in auditor_runs:
    report_lines.append(
        f"- **{r['auditor']}** (`{r['verdict']}`, status={r['status']},"
        f" {r['turns_used']}t, {r['tool_calls']} tools, {r['elapsed_s']}s):"
        f" {r['summary']}"
    )
  report_lines.append("")
  report_lines.append("## Itemized Defects")
  if merged_defects:
    for idx, d in enumerate(merged_defects, 1):
      loc = f" `{d['file']}`" if d["file"] else ""
      chk = f" ({d['check']})" if d["check"] else ""
      hint = f" | Fix: {d['fix_hint']}" if d["fix_hint"] else ""
      report_lines.append(
          f"{idx}. **[{d['severity']}]** [{d['auditor']}]{loc}{chk}: {d['evidence']}{hint}"
      )
  else:
    report_lines.append("- None.")

  report_txt = "\n".join(report_lines) + "\n"
  try:
    await agent.session.write_file("/tmp/_ple_vault/AUDIT_REPORT.md", report_txt, append=False)
  except Exception:
    pass
  try:
    dec_line = (
        f"\n- [AUDIT r{round_num} t{agent.turn_count} ({trigger})]:"
        f" {verdict} ({crit_cnt} CRITICAL, {maj_cnt} MAJOR, {min_cnt} MINOR) {audit_tag}\n"
    )
    await agent.session.write_file("/tmp/_ple_vault/DECISIONS.md", dec_line, append=True)
  except Exception:
    pass

  elapsed_s = round(time.monotonic() - t0, 2)
  await agent.telemetry.emit(
      "audit_done",
      turn=agent.turn_count,
      trigger=trigger,
      scope="deliverables",
      round=round_num,
      verdict=verdict,
      defects=len(merged_defects),
      critical_count=crit_cnt,
      major_count=maj_cnt,
      minor_count=min_cnt,
      elapsed_s=elapsed_s,
  )
  spec_flagged = any(
      r["auditor"] == "spec_and_schema" and r["verdict"] == "FAIL"
      for r in auditor_runs
  )
  phys_flagged = any(
      r["auditor"] == "physics_and_math" and r["verdict"] == "FAIL"
      for r in auditor_runs
  )
  await agent.telemetry.emit(
      "verify",
      turn=agent.turn_count,
      defects=len(prog_defects),
      qa_flagged=spec_flagged,
      script_flagged=phys_flagged,
  )
  await agent.session.log(
      f"audit: round {round_num} ({trigger}) -> {verdict}"
      f" ({crit_cnt}C/{maj_cnt}M/{min_cnt}m) in {elapsed_s}s"
  )

  agent.auditor_ran = True
  agent.last_audit_verdict = verdict
  agent.qa_reviewed = True
  agent.scripts_audited = True
  agent._deliverables_dirty = False

  if verdict == "FAIL":
    fb_lines = [
        f"INDEPENDENT AUDIT FAILED (Round {round_num}, {crit_cnt} CRITICAL, {maj_cnt} MAJOR, {min_cnt} MINOR):",
    ]
    for d in merged_defects[:14]:
      loc = f"{d['file']}: " if d["file"] else ""
      hint = f" -> Fix: {d['fix_hint']}" if d["fix_hint"] else ""
      req = f"{d['check']}: " if d.get("check") and d["auditor"] == "requirements" else ""
      fb_lines.append(f"- [{d['severity']}] ({d['auditor']}) {loc}{req}{d['evidence']}{hint}")
    fb_lines.append(
        "Full report saved to `/tmp/_ple_vault/AUDIT_REPORT.md`."
        " Fix EVERY CRITICAL/MAJOR defect in your Python scripts (`solver.py` /"
        " `build_deliverables.py`), EXECUTE them via `bash` to rebuild the"
        " deliverables on disk, and verify before finishing."
    )
    formatted_feedback = "\n".join(fb_lines)
  else:
    fb_lines = [
        f"INDEPENDENT AUDIT {verdict} (Round {round_num}, {crit_cnt} CRITICAL, {maj_cnt} MAJOR, {min_cnt} MINOR).",
    ]
    for r in auditor_runs:
      fb_lines.append(f"- {r['auditor']}: {r['verdict']} — {r['summary'][:200]}")
    if merged_defects:
      for d in merged_defects[:6]:
        fb_lines.append(f"- [{d['severity']}] {d['file']}: {d['evidence']}")
    fb_lines.append("Full report saved to `/tmp/_ple_vault/AUDIT_REPORT.md`.")
    formatted_feedback = "\n".join(fb_lines)

  return {
      "verdict": verdict,
      "round": round_num,
      "defects": merged_defects,
      "auditor_runs": auditor_runs,
      "report_path": "/tmp/_ple_vault/AUDIT_REPORT.md",
      "formatted_feedback": formatted_feedback,
  }


async def run_pre_finish_review(
    agent: Any, final_text: str, left: float | None
) -> tuple[bool, str | None]:
  """Runs programmatic validation + independent Pre-Delivery Audit Gate before finish."""
  if not (
      agent.verification_passes < 6
      and (left is None or left > agent.finish_margin + 180)
  ):
    return True, None

  expected = agent.expected_deliverables()
  if (
      getattr(agent, "_scripts_newer_than_deliv", False)
      and expected
  ):
    agent.verification_passes += 1
    return (
        False,
        "SUBMISSION REJECTED — You modified Python script(s) after deliverables"
        " were last generated, without re-running them. Execute your updated"
        " solver/deliverable builder via `bash` now so the deliverables on disk"
        " reflect your latest fixes, verify them, then finish.",
    )

  # T-009: the model-written checker must pass before a finish is accepted.
  if hasattr(agent, "maybe_run_checker"):
    note = await agent.maybe_run_checker(expected, force=True)
    state = getattr(agent, "checker_state", {}) or {}
    if state.get("exists") and not state.get("passed"):
      agent.verification_passes += 1
      await agent.session.log("verify: rejected finish (check_deliverables.py fails)")
      return False, "SUBMISSION REJECTED — " + (note or "check_deliverables.py fails.")
    if (
        not state.get("exists")
        and expected
        and not getattr(agent, "_checker_missing_rejected", True)
    ):
      agent._checker_missing_rejected = True
      agent.verification_passes += 1
      return (
          False,
          "SUBMISSION REJECTED — there is no check_deliverables.py in the project"
          " directory. Write it from the deliverable schema in the task (file names,"
          " members, sheets, columns, layers, row tags, sections; one FAIL line per"
          " problem, exit 1 on failure), run it, fix what it finds, then finish.",
      )

  defects, summary = await inspect_deliverables(
      agent.session, expected, agent.missing_deliverables
  )
  if defects:
    agent.verification_passes += 1
    await agent.telemetry.emit(
        "verify",
        turn=agent.turn_count,
        defects=len(defects),
        qa_flagged=False,
        script_flagged=False,
    )
    await agent.session.log(
        f"verify: rejected deliverables ({len(defects)} defects): {defects[:4]}"
    )
    msg = (
        "SUBMISSION REJECTED — Programmatic deliverable integrity"
        " check failed:\n"
        + "\n".join(f"- {d}" for d in defects[:15])
        + "\nDo NOT create empty, zero-byte, dummy, or placeholder"
        " files. Write and run real Python scripts (using"
        " openpyxl, ezdxf, reportlab, csv) to generate complete,"
        " populated engineering deliverables, execute them via bash, and"
        " verify every file before finishing."
    )
    return False, msg

  need_audit = (
      (not getattr(agent, "auditor_ran", False) or getattr(agent, "_deliverables_dirty", False))
      and getattr(agent, "audit_rounds", 0) < AUDITOR_MAX_ROUNDS
      and (getattr(agent, "turn_budget", MAX_TURNS) - agent.turn_count) >= 2
      and (left is None or left > max(agent.finish_margin + 240, 600))
      and (bool(agent.task_md_brief) or bool(expected))
      and (bool(expected) or bool(agent.wrote_files))
  )
  if need_audit:
    audit_res = await run_independent_audit(agent, trigger="pre_finish")
    if expected:
      agent._last_audited_deliv_fp = await deliverables_fingerprint(
          agent.session, expected
      )
    if audit_res["verdict"] == "FAIL":
      agent.verification_passes += 1
      return False, audit_res["formatted_feedback"]

  if (
      final_text
      and agent.verification_passes == 0
      and (not agent.wrote_files or not agent.verified_since_last_write)
  ):
    agent.verification_passes += 1
    msg = (
        "Before finishing, run a final verification command via bash: "
        "(1) confirm every requested deliverable file exists at the exact path and is non-empty, "
        "(2) open/parse each output file (e.g. xlsx/zip/pdf/py) in Python to verify all required sheets, columns, and schemas, and "
        "(3) confirm all hard engineering constraints, units, and governing-document rules hold. "
        "Do not create extra files if the task forbids creating other files. "
        "Fix any issue you find, then provide your final summary."
    )
    return False, msg

  return True, None
