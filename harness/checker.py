"""Runs the model-written deliverable checker (`check_deliverables.py`).

In the contract step the model writes `<project_dir>/check_deliverables.py` from the deliverable
schema the task specifies: file names, archive members, sheets, columns, layers, row tags,
sections, row counts. The harness runs it whenever the deliverables or the checker change and
before accepting a finish, and shows the failures to the model. This makes format and parse
mistakes visible during the run, where before they only showed up as a zero from the grader
hours later.

The checker is the model's own reading of the task, never the grader's code. The harness does
not read graders.
"""

from __future__ import annotations

import base64
import json
import posixpath
import shlex
from typing import Any

CHECKER_NAME = "check_deliverables.py"
CHECKER_TIMEOUT_SEC = 90


def checker_path(project_dir: str) -> str:
  return posixpath.join(project_dir, CHECKER_NAME)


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


async def inputs_fingerprint(session: Any, project_dir: str, expected: list[str]) -> str:
  """Fingerprint of the checker, the expected deliverables and every file in their folders.

  Deliverables are usually staged as loose files beside the expected archive, so watching only
  the expected paths would miss most changes.
  """
  code = base64.b64encode(_FP_SCRIPT.encode()).decode()
  arg = base64.b64encode(json.dumps([checker_path(project_dir), *expected]).encode()).decode()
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


async def run_checker(session: Any, project_dir: str, timeout: int = CHECKER_TIMEOUT_SEC) -> dict[str, Any]:
  """Runs the checker; returns {exists, passed, exit_code, output, fails}. Never raises."""
  path = checker_path(project_dir)
  cmd = (
      f"cd {shlex.quote(project_dir)} && if [ -f {CHECKER_NAME} ]; then"
      f" timeout {int(timeout)} python3 {CHECKER_NAME} 2>&1; echo \"__CHECK_EXIT__=$?\";"
      " else echo __NO_CHECKER__; fi"
  )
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
    if line.startswith("__CHECK_EXIT__="):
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


def format_result(res: dict[str, Any], limit: int = 2500) -> str:
  """One bracketed note for the model."""
  if not res.get("exists"):
    return ""
  if res.get("passed"):
    tail = res.get("output", "").strip().splitlines()[-3:]
    return "[CHECKER PASS — check_deliverables.py exit 0" + (": " + " | ".join(tail) if tail else "") + "]"
  shown = "\n".join(res["fails"][:25]) if res.get("fails") else res.get("output", "")
  shown = shown[-limit:]
  return (
      f"[CHECKER FAIL — check_deliverables.py exit {res.get('exit_code')}:\n{shown}\n"
      "Fix the builder (or the checker, only if it misreads the task's schema), rebuild, and the"
      " harness will rerun it. You cannot finish while it fails.]"
  )
