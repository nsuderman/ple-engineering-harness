"""Runs the model-written deliverable checker (`check_deliverables.py`).

During execution, the model writes `<project_dir>/check_deliverables.py` from the deliverable
schema the task specifies: file names, archive members, sheets, columns, layers, row tags,
sections, row counts. The harness runs it whenever the deliverables or the checker change and
before accepting a finish, and shows the failures to the model. This makes format and parse
mistakes visible during the run, where before they only showed up as a zero from the grader
hours later.

The checker is the model's own reading of the task, never the grader's code. The harness does
not read graders.

Each checker run is followed by a format check of its own: every deliverable is validated
against its file format's published schema, chosen by extension (IFC with ifcopenshell's
validator, JSON, zip-based Office files). A model-written checker that only opens the files
can pass a model that any IFC reader rejects; this makes that a failure the model sees.
"""

from __future__ import annotations

import asyncio
import base64
import json
import os
import posixpath
import shlex
import sys
import tempfile
from typing import Any

CHECKER_NAME = "check_deliverables.py"
CHECKER_TIMEOUT_SEC = 90


CLEAN_CHECKER_PATH = "/tmp/_ple_vault/check_deliverables.py"


def checker_path(project_dir: str, clean_workspace: bool = False) -> str:
  return CLEAN_CHECKER_PATH if clean_workspace else posixpath.join(project_dir, CHECKER_NAME)


_FP_SCRIPT = r'''
import hashlib, json, os, sys
paths = json.loads(sys.argv[1])
parts, seen = [], 0
def add(p):
    try:
        st = os.stat(p)
        parts.append(f"{p}:{st.st_size}:{st.st_mtime_ns}")
    except OSError:
        parts.append(f"{p}:MISSING")
dirs = set()
for p in paths:
    add(p)
    if not p.endswith("check_deliverables.py"):
        dirs.add(os.path.dirname(p))
for d in sorted(dirs):
    for root, subdirs, files in os.walk(d):
        subdirs[:] = sorted(x for x in subdirs if not x.startswith((".", "__")))
        for f in sorted(files):
            add(os.path.join(root, f)); seen += 1
            if seen > 2000:
                break
        if seen > 2000:
            break
print("FP:" + hashlib.sha1("|".join(parts).encode()).hexdigest()[:16])
'''


async def inputs_fingerprint(session: Any, project_dir: str, expected: list[str],
                             *, checker_file: str | None = None) -> str:
  """Fingerprint of the checker, the expected deliverables and every file in their folders.

  Deliverables are usually staged as loose files beside the expected archive, so watching only
  the expected paths would miss most changes.
  """
  code = base64.b64encode(_FP_SCRIPT.encode()).decode()
  checkers = [c for c in dict.fromkeys([checker_file, checker_path(project_dir)]) if c]
  arg = base64.b64encode(json.dumps([*checkers, *expected]).encode()).decode()
  cmd = (f"python3 -c \"import base64,sys; sys.argv=['f', base64.b64decode('{arg}').decode()];"
         f" exec(base64.b64decode('{code}').decode())\"")
  try:
    res = await session.exec(cmd, 20)
  except Exception:  # pylint: disable=broad-except
    return ""
  for line in reversed((res.get("output") or "").splitlines()):
    if line.startswith("FP:"):
      return line[3:]
  return ""


async def run_checker(session: Any, project_dir: str, timeout: int = CHECKER_TIMEOUT_SEC,
                      *, checker_file: str | None = None) -> dict[str, Any]:
  """Runs the checker; returns {exists, passed, exit_code, output, fails}. Never raises."""
  default_path = checker_path(project_dir)
  primary = checker_file or default_path
  if primary != default_path:
    cmd = (
        f"cd {shlex.quote(project_dir)} && if [ -f {shlex.quote(primary)} ]; then"
        f" echo __CHECK_USED__=primary; timeout {int(timeout)} python3 {shlex.quote(primary)} 2>&1;"
        " echo \"__CHECK_EXIT__=$?\";"
        f" elif [ -f {CHECKER_NAME} ]; then"
        f" echo __CHECK_USED__=fallback; timeout {int(timeout)} python3 {CHECKER_NAME} 2>&1;"
        " echo \"__CHECK_EXIT__=$?\"; else echo __NO_CHECKER__; fi"
    )
  else:
    cmd = (
        f"cd {shlex.quote(project_dir)} && if [ -f {CHECKER_NAME} ]; then"
        f" timeout {int(timeout)} python3 {CHECKER_NAME} 2>&1; echo \"__CHECK_EXIT__=$?\";"
        " else echo __NO_CHECKER__; fi"
    )
  path = primary
  try:
    res = await session.exec(cmd, timeout + 15)
  except Exception as exc:  # pylint: disable=broad-except
    return {"exists": True, "passed": False, "exit_code": None, "output": f"checker run failed: {exc!r}"[:400],
            "fails": [], "path": path}
  out = res.get("output") or ""
  if "__NO_CHECKER__" in out:
    return {"exists": False, "passed": False, "exit_code": None, "output": "", "fails": [], "path": path}
  code = None
  body_lines = []
  for line in out.splitlines():
    if line == "__CHECK_USED__=primary":
      path = primary
    elif line == "__CHECK_USED__=fallback":
      path = default_path
    elif line.startswith("__CHECK_EXIT__="):
      try:
        code = int(line.split("=", 1)[1])
      except ValueError:
        code = None
    else:
      body_lines.append(line)
  body = "\n".join(body_lines).strip()
  fails = [ln.strip() for ln in body_lines if ln.strip().upper().startswith(("FAIL", "ERROR", "MISSING"))]
  if code == 124:
    body = f"(checker timed out after {timeout}s; keep it fast)\n" + body
  return {"exists": True, "passed": code == 0, "exit_code": code, "output": body, "fails": fails, "path": path}


# Runs in the task container. Checks each deliverable against its file format's own schema with
# whatever validator the container already has, chosen by file extension only: IFC models with
# ifcopenshell.validate (attributes and the schema's EXPRESS WHERE rules), JSON with json.load, Office files and archives with zipfile. A format
# whose validator is not installed is skipped. Prints one JSON object {path: [problems]}.
_FORMAT_PY = r'''
import ast, csv, html, importlib.util, io, json, os, re, sys, tempfile, zipfile
from collections import Counter
# Placeholder content: graders score what is in a deliverable, and a stub passes schema checks
# while shipping empty tables or placeholder prose instead of real engineering content.
PLACEHOLDER_RE = re.compile(r"\b(placeholder|lorem ipsum|to be (?:completed|determined|confirmed|added)|being completed"
                            r"|not yet (?:computed|available|written)|TBD|TODO|dummy|stub)\b", re.I)
SHORT_TEXT = 1500  # a placeholder phrase only counts in a short document
def stub_problems(name, raw):
    n = name.lower()
    try:
        if n.endswith((".csv", ".tsv", ".md", ".txt")):
            text = raw.decode("utf-8", "replace")
        elif n.endswith(".docx"):
            xml = zipfile.ZipFile(io.BytesIO(raw)).read("word/document.xml").decode("utf-8", "replace")
            text = "\n".join(re.sub(r"<[^>]+>", "", p) for p in re.split(r"</w:p>", xml))
        elif n.endswith((".xlsx", ".xlsm")):
            z = zipfile.ZipFile(io.BytesIO(raw))
            sheets = [m for m in z.namelist() if m.startswith("xl/worksheets/sheet") and m.endswith(".xml")]
            rows = [len(re.findall(r"<row[ >]", z.read(m).decode("utf-8", "replace"))) for m in sheets]
            if sheets and max(rows) <= 1:
                return ["no data rows below the header in any sheet: it looks like a placeholder"]
            return []
        else:
            return []
    except Exception:
        return []
    lines = [ln for ln in text.splitlines() if ln.strip()]
    if n.endswith((".csv", ".tsv")):
        if len(lines) <= 1:
            return ["a header and no data rows: it looks like a placeholder"]
    else:
        m = PLACEHOLDER_RE.search(text)
        if m and len(text) < SHORT_TEXT:
            return [f"short ({len(text)} characters) and contains {m.group(0)!r}: it looks like a placeholder;"
                    " it is graded on its content"]
        body = "".join(ln for ln in lines if not ln.lstrip().startswith("#")).strip()
        if n.endswith(".txt"):
            if not body:
                return ["empty text file: it looks like a placeholder"]
        elif len(body) < 40:
            return [f"almost no text ({len(body)} characters besides headings): it looks like a placeholder"]
    return []
_REG_VAL_COLS = frozenset({"value", "limit", "limit_value", "requirement_value"})
_REG_UNIT_COLS = frozenset({"unit", "units"})
def _col_idx(ref, fallback):
    m = re.match(r"([A-Za-z]+)", ref or "")
    if not m:
        return fallback
    n = 0
    for ch in m.group(1).upper():
        n = n * 26 + (ord(ch) - 64)
    return n - 1
def _xlsx_tables(raw):
    z = zipfile.ZipFile(io.BytesIO(raw))
    names = z.namelist()
    shared = []
    if "xl/sharedStrings.xml" in names:
        x = z.read("xl/sharedStrings.xml").decode("utf-8", "replace")
        shared = [html.unescape(re.sub(r"<[^>]+>", "", si)) for si in re.findall(r"<si\b[^>]*>(.*?)</si>", x, re.S)]
    sheets = sorted((m for m in names if m.startswith("xl/worksheets/sheet") and m.endswith(".xml")),
                    key=lambda m: (len(m), m))
    out = []
    for m in sheets[:40]:
        x = z.read(m).decode("utf-8", "replace")
        rows = []
        for r in re.findall(r"<row\b[^>]*>(.*?)</row>", x, re.S):
            cells, next_i = {}, 0
            for attrs, body in re.findall(r"<c\b([^>]*)>(.*?)</c>", r, re.S):
                rm = re.search(r'\br="([^"]+)"', attrs)
                idx = _col_idx(rm.group(1) if rm else "", next_i)
                next_i = idx + 1
                t = re.search(r"<t[^>]*>(.*?)</t>", body, re.S)
                v = re.search(r"<v>(.*?)</v>", body, re.S)
                val = t.group(1) if t else (v.group(1) if v else "")
                if 't="s"' in attrs and val.isdigit() and int(val) < len(shared):
                    val = shared[int(val)]
                else:
                    val = html.unescape(val)
                cells[idx] = val
            if cells:
                w = max(cells) + 1
                rows.append([cells.get(i, "") for i in range(w)])
        out.append(rows)
    return out
def register_problems(name, raw):
    n = name.lower()
    if not n.endswith((".csv", ".tsv", ".xlsx", ".xlsm")):
        return []
    try:
        if n.endswith((".csv", ".tsv")):
            delim = "\t" if n.endswith(".tsv") else ","
            tables = [list(csv.reader(io.StringIO(raw.decode("utf-8", "replace")), delimiter=delim))]
        else:
            tables = _xlsx_tables(raw)
    except Exception:
        return []
    for rows in tables:
        nonempty = [r for r in rows if any(str(c).strip() for c in r)]
        hdr_pos, vcol, ucol, vhdr = None, None, None, "value"
        for i, row in enumerate(nonempty[:5]):
            norm = [str(c).strip().lower() for c in row]
            vi = next((k for k, h in enumerate(norm) if h in _REG_VAL_COLS), None)
            ui = next((k for k, h in enumerate(norm) if h in _REG_UNIT_COLS), None)
            if vi is not None and ui is not None:
                hdr_pos, vcol, ucol, vhdr = i, vi, ui, str(row[vi]).strip()
                break
        if hdr_pos is None:
            continue
        bad = []
        for row in nonempty[hdr_pos + 1:]:
            val = str(row[vcol]).strip() if vcol < len(row) else ""
            if ";" not in val:
                continue
            segs = [s.strip() for s in val.split(";") if s.strip()]
            if len(segs) < 2:
                continue
            num_segs = sum(1 for s in segs if any(c.isdigit() for c in s))
            unit = str(row[ucol]).strip() if ucol < len(row) else ""
            unit_compound = ";" in unit and len([u for u in unit.split(";") if u.strip()]) >= 2
            qual_unit = unit.lower() in ("", "n/a", "na", "none", "text", "-")
            lead_nums = sum(1 for s in segs if re.match(r"^[+-]?(?:\d+\.?\d*|\.\d+)(?:\s|$|%)", s))
            flagged = unit_compound or lead_nums >= 2 or (not qual_unit and (num_segs >= 2 or sum(1 for s in segs if len(s) <= 32) >= 2))
            if flagged:
                bad.append(val[:60])
        if len(bad) >= 3:
            return [
                f"register table has {len(bad)} rows packing multiple values into one '{vhdr}' cell (e.g. {bad[0]!r});"
                " split compound clauses into separate atomic rows with one requirement, one scalar value, and one unit per row"
                " (if a row-count cap applies, prioritize governing hard limits over administrative notes)"
            ]
    return []
NO_IFC = "__NO_IFCOPENSHELL__"  # this Python cannot check IFC: the harness checks the file on its side
def ifc_problems(path):
    try:
        import ifcopenshell, ifcopenshell.validate
    except Exception:
        return [NO_IFC]
    try:
        f = ifcopenshell.open(path)
    except Exception as e:
        return [f"does not open as IFC: {e}"[:300]]
    log = ifcopenshell.validate.json_logger()
    try:
        ifcopenshell.validate.validate(f, log, express_rules=True)  # attribute types and the schema's WHERE rules
    except Exception as e:
        try:  # older validators without the rule engine: attribute-level checks only
            log = ifcopenshell.validate.json_logger()
            ifcopenshell.validate.validate(f, log)
        except Exception:
            return [f"schema validation crashed: {e}"[:300]]
    errs = [s for s in log.statements if s.get("level", "error") == "error"]
    if not errs:
        return ifc_geometry_problems(f)
    kinds = Counter((str(s.get("message", "")).splitlines() or [""])[0][:80] + " | " + str(s.get("attribute", ""))[:80]
                    for s in errs)
    out = [f"{len(errs)} {f.schema} schema violations (ifcopenshell.validate)"]
    for k, n in kinds.most_common(4):
        ex = next((s for s in errs if (str(s.get("message", "")).splitlines() or [""])[0][:80] + " | "
                   + str(s.get("attribute", ""))[:80] == k), {})
        out.append(f"{n}x {k} e.g. {str(ex.get('instance', ''))[:160]}")
    return out + ifc_geometry_problems(f)
# Geometry check: a model can pass schema validation and still have shapes no IFC reader can build
# (e.g. out-of-range IfcIndexedPolyCurve segment indices or unreferenced solids). Build each
# product's shape the way a viewer would, and name the defects that commonly cause a failure.
GEOM_BUDGET_SEC = 40
GEOM_MAX_PRODUCTS = 400
def ifc_geometry_problems(f):
    try:
        import time, ifcopenshell, ifcopenshell.geom
    except Exception:
        return []
    out = []
    for c in f.by_type("IfcIndexedPolyCurve"):
        try:
            n = len(c.Points.CoordList)
            idx = [i for seg in (c.Segments or ()) for i in seg.wrappedValue]
        except Exception:
            continue
        bad = [i for i in idx if not 1 <= i <= n]
        if bad:
            out.append(f"#{c.id()} IfcIndexedPolyCurve: segment index {bad[0]} is outside its point list (1..{n});"
                       " every index must name one of the points (repeat point 1 to close a loop, do not add one)")
            break
    for solid in f.by_type("IfcSolidModel"):
        try:
            if not f.get_inverse(solid):
                out.append(f"#{solid.id()} {solid.is_a()} is not used by any shape representation: no product shows it")
                break
        except Exception:
            break
    try:
        settings = ifcopenshell.geom.settings()
        try:
            settings.set(settings.USE_WORLD_COORDS, True)
        except Exception:
            try:
                settings.set("use-world-coords", True)
            except Exception:
                pass
    except Exception:
        return out
    prods = [p for p in f.by_type("IfcProduct") if getattr(p, "Representation", None)][:GEOM_MAX_PRODUCTS]
    t0, failed, first, wall_boxes, eq_boxes = time.time(), 0, "", [], []
    for p in prods:
        if time.time() - t0 > GEOM_BUDGET_SEC:
            break
        try:
            sh = ifcopenshell.geom.create_shape(settings, p)
            is_wall = p.is_a("IfcWall") and len(wall_boxes) < 100
            is_eq = (p.is_a("IfcUnitaryEquipment") or p.is_a("IfcElectricDistributionBoard")) and len(eq_boxes) < 100
            if is_wall or is_eq:
                v = getattr(getattr(sh, "geometry", None), "verts", None)
                if v:
                    xs, ys, zs = v[0::3], v[1::3], v[2::3]
                    box = (min(xs), max(xs), min(ys), max(ys), min(zs), max(zs))
                    if is_wall:
                        # Thin straight wall panels only; skip wide room-enclosing shells
                        if min(box[1] - box[0], box[3] - box[2]) < 1.0:
                            wall_boxes.append((p, box))
                    else:
                        eq_boxes.append((p, box))
        except Exception as e:
            failed += 1
            if not first:
                first = f"#{p.id()} {p.is_a()} '{(p.Name or '')[:40]}': {str(e).splitlines()[0][:120]}"
    if failed:
        out.insert(0, f"{failed} of {len(prods)} products with a shape representation have geometry an IFC reader"
                      f" cannot build (ifcopenshell.geom), e.g. {first}")
    else:
        if len(prods) >= 2:
            try:
                tree = ifcopenshell.geom.tree()
                t_settings = ifcopenshell.geom.settings()
                it = ifcopenshell.geom.iterator(t_settings, f, 2)
                elems = []
                t_geom = time.time()
                if it.initialize():
                    while len(elems) < GEOM_MAX_PRODUCTS and time.time() - t_geom < GEOM_BUDGET_SEC:
                        sh = it.get()
                        el = f.by_id(sh.id)
                        if el is not None and not (el.is_a("IfcSpace") or el.is_a("IfcOpeningElement")):
                            tree.add_element(sh)
                            elems.append(el)
                        if not it.next():
                            break
                if len(elems) >= 2:
                    res = tree.clash_collision_many(elems, elems, allow_touching=False)
                    seen_pairs, pairs = set(), []
                    for r in res:
                        a = f.by_id(r.a.get_argument(0))
                        b = f.by_id(r.b.get_argument(0))
                        if a.id() != b.id():
                            k = (min(a.id(), b.id()), max(a.id(), b.id()))
                            if k not in seen_pairs:
                                seen_pairs.add(k)
                                pairs.append(f"{(a.Name or a.is_a())[:30]} x {(b.Name or b.is_a())[:30]}")
                    if pairs:
                        pairs.sort()
                        out.append(f"{len(pairs)} colliding IFC product pairs (3D mesh BVH, e.g. "
                                   + ", ".join(pairs[:3])
                                   + "); separate or trim overlapping solids with >=2 mm positive clearance so meshes do not penetrate")
                    _MEP_CONN = ("IfcFlowFitting", "IfcFlowController", "IfcFlowTerminal", "IfcFlowMovingDevice")
                    flow_elems = [e for e in elems if e.is_a("IfcFlowSegment")]
                    other_elems = [
                        e for e in elems
                        if not e.is_a("IfcFlowSegment") and not any(e.is_a(tp) for tp in _MEP_CONN)
                    ]
                    if flow_elems and other_elems:
                        res_t = tree.clash_collision_many(flow_elems, other_elems, allow_touching=True)
                        seen_t, pairs_t = set(), []
                        for r in res_t:
                            a = f.by_id(r.a.get_argument(0))
                            b = f.by_id(r.b.get_argument(0))
                            if a.id() != b.id():
                                k = (min(a.id(), b.id()), max(a.id(), b.id()))
                                if k not in seen_pairs and k not in seen_t:
                                    seen_t.add(k)
                                    pairs_t.append(f"{(a.Name or a.is_a())[:30]} x {(b.Name or b.is_a())[:30]}")
                        if pairs_t:
                            pairs_t.sort()
                            out.append(f"{len(pairs_t)} flow-segment-to-non-segment touching pairs (3D mesh BVH, e.g. "
                                       + ", ".join(pairs_t[:3])
                                       + "); offset proxies, equipment, and structure >=2 mm clear of IfcFlowSegment faces to avoid zero-gap BVH clashes")
            except Exception:
                pass
        if eq_boxes and wall_boxes:
            eq_wall = []
            for p1, b1 in eq_boxes:
                for p2, b2 in wall_boxes:
                    ov = min(min(b1[1], b2[1]) - max(b1[0], b2[0]),
                             min(b1[3], b2[3]) - max(b1[2], b2[2]),
                             min(b1[5], b2[5]) - max(b1[4], b2[4]))
                    if ov >= -0.0001:
                        ov_mm = round(ov * 1000, 1)
                        eq_wall.append((ov_mm, f"{(p1.Name or p1.is_a())[:30]} x {(p2.Name or p2.is_a())[:30]} ({ov_mm} mm)"))
            if eq_wall:
                eq_wall.sort(key=lambda x: -x[0])
                out.append(f"{len(eq_wall)} equipment-to-wall touching/overlapping pairs (e.g. "
                           + ", ".join(d for _, d in eq_wall[:3])
                           + "); offset equipment at least 2-5 mm clear of wall faces to avoid zero-gap BVH clashes")
    return out
def py_problems(src, path):
    try:
        tree = ast.parse(src)
    except SyntaxError as e:
        return [f"not valid Python: {e}"[:200]]
    if path is None:
        return []
    d = os.path.dirname(os.path.abspath(path))
    stdlib = getattr(sys, "stdlib_module_names", frozenset())
    non_local_path = [p for p in sys.path if os.path.abspath(p or ".") != d]
    for node in ast.walk(tree):
        mods = []
        if isinstance(node, ast.Import):
            mods = [a.name.split(".")[0] for a in node.names if a.name]
        elif isinstance(node, ast.ImportFrom):
            if node.level > 0:
                return [f"uses a relative import; a grader that copies only {os.path.basename(path)} elsewhere will fail with ImportError — inline it so the script is self-contained"]
            if node.module:
                mods = [node.module.split(".")[0]]
        for mod in mods:
            if not (os.path.isfile(os.path.join(d, mod + ".py")) or os.path.isfile(os.path.join(d, mod, "__init__.py"))):
                continue
            if mod in stdlib:
                continue
            orig_path = sys.path
            try:
                sys.path = non_local_path
                spec = importlib.util.find_spec(mod)
            except Exception:
                spec = None
            finally:
                sys.path = orig_path
            if spec is None:
                return [f"imports local module '{mod}' from {d}; a grader that copies only {os.path.basename(path)} elsewhere will fail with ModuleNotFoundError — inline it so the script is self-contained"]
    return []
def check(name, data_or_path):
    n = name.lower()
    data = data_or_path if isinstance(data_or_path, bytes) else None
    path = None if data is not None else data_or_path
    if n.endswith(".py"):
        raw = data if data is not None else open(path, "rb").read()
        return py_problems(raw.decode("utf-8", "replace"), path)
    if n.endswith(".ifc"):
        if data is not None:
            with tempfile.NamedTemporaryFile(suffix=".ifc", delete=False) as t:
                t.write(data); path = t.name
        try:
            return ifc_problems(path)
        finally:
            if data is not None:
                os.unlink(path)
    if n.endswith(".json"):
        try:
            json.loads(data if data is not None else open(path, "rb").read())
        except Exception as e:
            return [f"not valid JSON: {e}"[:200]]
    if n.endswith((".xlsx", ".xlsm", ".docx", ".pptx", ".zip")):
        try:
            z = zipfile.ZipFile(io.BytesIO(data) if data is not None else path)
            bad = z.testzip()
            if bad:
                return [f"corrupt archive member {bad}"]
        except Exception as e:
            return [f"not a valid zip-based file: {e}"[:200]]
    return []
paths = json.loads(sys.argv[1])
files = []
for p in paths:
    if p.endswith("/"):
        if os.path.isdir(p):
            files += sorted(os.path.join(p, f) for f in os.listdir(p) if os.path.isfile(os.path.join(p, f)))[:50]
    elif os.path.isfile(p):
        files.append(p)
out = {}
for f in files:
    probs = check(f, f)
    if not probs:
        try:
            raw = open(f, "rb").read()
            probs += stub_problems(f, raw)
            if not probs:
                probs += register_problems(f, raw)
        except Exception:
            pass
    if f.lower().endswith(".zip") and not probs:
        try:
            z = zipfile.ZipFile(f)
            for m in z.namelist()[:200]:
                if m.endswith("/"):
                    continue
                mraw = z.read(m)
                if m.lower().endswith((".ifc", ".json", ".xlsx", ".xlsm", ".docx", ".pptx")):
                    probs += [f"member {m}: {x}" for x in check(m, mraw)]
                mprobs = stub_problems(m, mraw)
                if not mprobs:
                    mprobs = register_problems(m, mraw)
                probs += [f"member {m}: {x}" for x in mprobs]
        except Exception:
            pass
    if probs:
        out[f] = probs[:6]
print("FMT:" + json.dumps(out))
'''
FORMAT_TIMEOUT_SEC = 120
NO_IFC_MARK = "__NO_IFCOPENSHELL__"


async def format_problems(session: Any, expected: list[str]) -> dict[str, list[str]]:
  """Validates the deliverables against their file formats; {} when clean or not checkable."""
  if not expected:
    return {}
  code = base64.b64encode(_FORMAT_PY.encode()).decode()
  arg = base64.b64encode(json.dumps(expected).encode()).decode()
  cmd = (f"timeout {FORMAT_TIMEOUT_SEC} python3 -c \"import base64,sys; sys.argv=['f',"
         f" base64.b64decode('{arg}').decode()]; exec(base64.b64decode('{code}').decode())\"")
  try:
    res = await session.exec(cmd, FORMAT_TIMEOUT_SEC + 15)
  except Exception:  # pylint: disable=broad-except
    return {}
  for line in reversed((res.get("output") or "").splitlines()):
    if line.startswith("FMT:"):
      try:
        found = json.loads(line[4:])
      except ValueError:
        return {}
      found = {p: [str(x) for x in v] for p, v in found.items() if isinstance(v, list) and v}
      return await _check_ifc_here(session, found)
  return {}


LOCAL_IFC_MAX_BYTES = 10_000_000


async def _check_ifc_here(session: Any, found: dict[str, list[str]]) -> dict[str, list[str]]:
  """Validates IFC files locally with the harness's Python when the task container lacks ifcopenshell.

  If the harness environment also lacks ifcopenshell, the marker is dropped cleanly.
  """
  out: dict[str, list[str]] = {}
  for path, probs in found.items():
    if not any(NO_IFC_MARK in x for x in probs):
      out[path] = probs
      continue
    rest = [x for x in probs if NO_IFC_MARK not in x]
    local = await _local_format(session, path)
    merged = rest + [x for x in local if NO_IFC_MARK not in x and x not in rest]
    if merged:
      out[path] = merged[:6]
  return out


async def _local_format(session: Any, path: str) -> list[str]:
  try:
    data = await session.read_file(path)
  except Exception:  # pylint: disable=broad-except
    return []
  if not data or len(data) > LOCAL_IFC_MAX_BYTES:
    return []
  with tempfile.TemporaryDirectory(prefix="ple-fmt-") as tmp:
    local = os.path.join(tmp, os.path.basename(path) or "deliverable")
    with open(local, "wb") as fh:
      fh.write(data)
    try:
      proc = await asyncio.create_subprocess_exec(
          sys.executable, "-c", _FORMAT_PY, json.dumps([local]),
          stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.DEVNULL)
      stdout, _ = await asyncio.wait_for(proc.communicate(), FORMAT_TIMEOUT_SEC)
    except Exception:  # pylint: disable=broad-except
      return []
    for line in reversed(stdout.decode("utf-8", "replace").splitlines()):
      if line.startswith("FMT:"):
        try:
          return [str(x) for x in (json.loads(line[4:]).get(local) or [])]
        except (ValueError, AttributeError):
          return []
  return []


def apply_format_problems(res: dict[str, Any], problems: dict[str, list[str]]) -> dict[str, Any]:
  """Turns a checker result into a failure when a deliverable breaks its file format's schema."""
  if not problems or not res.get("exists"):
    return res
  lines = [f"FAIL format: {p}: {x}" for p, xs in problems.items() for x in xs]
  out = dict(res)
  out["passed"] = False
  out["format_fails"] = lines
  out["fails"] = list(res.get("fails") or []) + lines
  out["output"] = (res.get("output") or "") + "\n" + "\n".join(lines)
  return out


def format_result(res: dict[str, Any], limit: int = 2500) -> str:
  """One bracketed note for the model."""
  if not res.get("exists"):
    return ""
  if res.get("passed"):
    tail = res.get("output", "").strip().splitlines()[-3:]
    return "[CHECKER PASS — check_deliverables.py exit 0" + (": " + " | ".join(tail) if tail else "") + "]"
  shown = "\n".join(res["fails"][:25]) if res.get("fails") else res.get("output", "")
  shown = shown[-limit:]
  if res.get("format_fails") and (res.get("exit_code") == 0 or res.get("format_only")):
    lead = ("a deliverable" if res.get("format_only")
            else "check_deliverables.py passes, but a deliverable")
    return (
        f"[FORMAT CHECK FAIL — {lead} breaks its file"
        f" format's schema, which a reader or grader will reject before looking at the content:\n{shown}\n"
        "Fix the builder so the file is valid (fill required attributes with proper values),"
        " rebuild, and the harness will recheck. You cannot finish while it fails.]"
    )
  return (
      f"[CHECKER FAIL — check_deliverables.py exit {res.get('exit_code')}:\n{shown}\n"
      "Fix the builder (or the checker, only if it misreads the task's schema), rebuild, and the"
      " harness will rerun it. You cannot finish while it fails.]"
  )
