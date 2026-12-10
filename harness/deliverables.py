"""Programmatic deliverable inspection and pre-finish integrity verification."""

from __future__ import annotations

import base64
import json
from typing import Any

import taskbridge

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
                    if m.file_size > 50_000_000:
                        summary.append(f"{path} -> {m.filename} ({m.file_size}B, skipped >50MB)")
                        continue
                    with zf.open(m, "r") as mf:
                        raw = mf.read(50_000_001)
                    if len(raw) > 50_000_000:
                        summary.append(f"{path} -> {m.filename} (>{50_000_000}B, skipped >50MB)")
                        continue
                    check_bytes(f"{path} -> {m.filename}", raw, direct_text_ok=False)
        except Exception as e:
            defects.append(f"{path}: invalid zip ({e})")
    else:
        if sz > 50_000_000:
            summary.append(f"{path} ({sz}B, skipped >50MB)")
            continue
        with open(path, "rb") as f:
            raw = f.read(50_000_001)
        if len(raw) > 50_000_000:
            summary.append(f"{path} (>{50_000_000}B, skipped >50MB)")
            continue
        check_bytes(path, raw, direct_text_ok=True)

for fp, labels in xlsx_fingerprints.items():
    distinct_names = {os.path.basename(lb.split(" -> ")[-1]) for lb in labels}
    if len(distinct_names) >= 2:
        defects.append(
            f"Identical/duplicated workbook data across {labels} — each unit/case workbook must contain its own distinct computed values."
        )

for fp, labels in dxf_fingerprints.items():
    distinct_names = {os.path.basename(lb.split(" -> ")[-1]) for lb in labels}
    if len(distinct_names) >= 2:
        defects.append(
            f"Identical/duplicated DXF drawing data across {labels} — each unit/case drawing must contain its own distinct equipment/schedule values."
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


_CONTENT_FP_CODE = r'''
import base64,hashlib,io,json,os,re,zipfile
paths=json.loads(base64.b64decode(PATHS).decode())
VOL=[re.compile(rb'\{?[0-9A-Fa-f]{8}-[0-9A-Fa-f]{4}-[0-9A-Fa-f]{4}-[0-9A-Fa-f]{4}-[0-9A-Fa-f]{12}\}?'),
     re.compile(rb'\d{4}-\d\d-\d\d[T ]\d\d:\d\d:\d\d(?:\.\d+)?(?:Z|[+-]\d\d:?\d\d)?'),
     re.compile(rb'(?<![\d.])24\d{5}\.\d{4,}'),
     re.compile(rb'D:\d{14}[^)>]*'),
     re.compile(rb'/ID\s*\[\s*<[0-9A-Fa-f]+>\s*<[0-9A-Fa-f]+>\s*\]')]
IFC=[re.compile(rb"'[0-9A-Za-z_$]{22}'"), re.compile(rb'IFCOWNERHISTORY\([^;]*')]
SKIP={'docProps/core.xml'}
def dig(b,depth=0):
  if b[:4]==b'PK\x03\x04' and depth<3:
    try:
      z=zipfile.ZipFile(io.BytesIO(b)); h=hashlib.sha1()
      for n in sorted(z.namelist()):
        if n in SKIP or n.endswith('/'): continue
        h.update(n.encode()+b'\0'+dig(z.read(n),depth+1).encode())
      return h.hexdigest()
    except Exception: pass
  for r in VOL: b=r.sub(b'#',b)
  if b[:12]==b'ISO-10303-21':
    for r in IFC: b=r.sub(b'#',b)
  return hashlib.sha1(b).hexdigest()
parts=[]
for q in paths:
  sub=[q]
  if q.endswith('/') and os.path.isdir(q):
    sub=sorted(os.path.join(r,f) for r,_,fs in os.walk(q) for f in fs)[:500] or [q]
  for p in sub:
    try:
      st=os.stat(p)
      if st.st_size>64*2**20: parts.append(f'{p}:{st.st_size}:{st.st_mtime_ns}'); continue
      with open(p,'rb') as fh: parts.append(p+':'+dig(fh.read()))
    except OSError: parts.append(p+':MISSING')
print('CONTENT_FP:'+hashlib.sha1('\n'.join(parts).encode()).hexdigest()[:16])
'''


async def deliverables_content_fingerprint(session: Any, expected: list[str]) -> str:
  """Fingerprint of what the deliverables say, blind to what changes on every save.

  Timestamps, GUIDs, Julian dates (DXF headers), PDF dates/IDs, OOXML docProps/core.xml and IFC
  GlobalIds/owner history are masked, and zip containers are compared member by member, so
  re-running an unchanged builder gives the same fingerprint. "" on failure."""
  if not expected:
    return ""
  b64_paths = base64.b64encode(json.dumps(expected).encode("utf-8")).decode("ascii")
  code = f"PATHS={b64_paths!r}\n" + _CONTENT_FP_CODE
  b64_code = base64.b64encode(code.encode("utf-8")).decode("ascii")
  cmd = f"python3 -c \"import base64; exec(base64.b64decode({b64_code!r}).decode())\""
  try:
    res = await session.exec(cmd, 60)
  except taskbridge.TaskError:
    return ""
  if res.get("exit_code") != 0:
    return ""
  for line in reversed((res.get("output") or "").splitlines()):
    if line.startswith("CONTENT_FP:"):
      return line[len("CONTENT_FP:"):].strip()
  return ""


async def run_pre_finish_review(
    agent: Any, final_text: str, left: float | None
) -> tuple[bool, str | None]:
  """Runs programmatic deliverable validation before accepting a finish."""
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

  # Require the model-written deliverable checker to pass before accepting finish.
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
      chk_path = agent.checker_file() if hasattr(agent, "checker_file") else "check_deliverables.py"
      return (
          False,
          f"SUBMISSION REJECTED — there is no {chk_path}. Write it from the"
          " deliverable schema in the task (file names,"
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

  if (
      final_text
      and agent.verification_passes == 0
      and (expected or agent.wrote_files)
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
