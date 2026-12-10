"""Submission safety net: make sure a gradable archive is on disk when the run ends.

Graders score whatever deliverable is on disk when the harness exits, and a run that ends with
no archive scores 0 even when the model wrote every inner file. This module (re)builds each
expected `.zip` deliverable from the files next to it, without any model call:

- the archive is missing, empty or not a valid zip, and there are files to put in it, or
- the archive was built from that folder (every member is one of its files) but some of those
  files changed after it was written, so it is stale.

An archive the model built from somewhere else is never touched. Non-zip deliverables cannot be
synthesized and are only reported. Everything runs in one `exec` in the task container, so it is
cheap enough to call at every exit path.
"""

from __future__ import annotations

import base64
import json
from typing import Any

import taskbridge

_RESULT_TAG = "SAFETY_NET_RESULT:"

# Runs inside the task container (python3 standard library only).
_PACKAGER = r'''
import json, os, sys, zipfile

targets = json.loads(sys.argv[1])
MAX_TOTAL = 1_500_000_000
SKIP_DIRS = {"__pycache__", ".git", "node_modules", ".venv", "venv"}

def collect(src, zip_path):
  out = []
  for cur, dirs, files in os.walk(src):
    dirs[:] = sorted(d for d in dirs if not d.startswith(".") and d not in SKIP_DIRS)
    for name in sorted(files):
      if name.startswith(".") or name.endswith(("~", ".tmp", ".part")):
        continue
      path = os.path.join(cur, name)
      if os.path.abspath(path) == os.path.abspath(zip_path):
        continue
      if os.path.islink(path) or not os.path.isfile(path):
        continue
      out.append((os.path.relpath(path, src), path))
  return out

def _looks_like_project_root(d):
  if os.path.basename(os.path.abspath(d)).lower() in ("output", "submission", "deliverables", "out"):
    return False
  try:
    entries = {e.lower() for e in os.listdir(d) if os.path.isdir(os.path.join(d, e))}
  except OSError:
    return False
  return bool(entries & {"input", "docs", "library", "reference", "drawings", "standards"})

def pick_source(zip_path):
  out_dir = os.path.dirname(zip_path)
  stem = os.path.splitext(os.path.basename(zip_path))[0]
  for idx, cand in enumerate((os.path.join(out_dir, stem), os.path.join(out_dir, "submission"), out_dir)):
    if idx == 2 and _looks_like_project_root(cand):
      continue
    if os.path.isdir(cand):
      files = collect(cand, zip_path)
      if files:
        return cand, files
  return None, []

def read_members(zip_path):
  try:
    with zipfile.ZipFile(zip_path) as zf:
      if zf.testzip() is not None:
        return None
      return [i.filename for i in zf.infolist() if not i.is_dir()]
  except Exception:
    return None

results = []
for zip_path in targets:
  res = {"path": zip_path, "action": "none"}
  src, files = pick_source(zip_path)
  res["source"] = src
  res["source_files"] = len(files)
  exists = os.path.isfile(zip_path) and not os.path.islink(zip_path)
  members = read_members(zip_path) if exists and os.path.getsize(zip_path) > 0 else None
  pkg_files = files
  if members:
    rel = {r for r, _ in files}
    member_set = set(members)
    member_files = [(r, p) for r, p in files if r in member_set]
    zip_mtime = os.path.getmtime(zip_path)
    newest = max((os.path.getmtime(p) for _, p in member_files), default=0.0)
    if src and member_set <= rel and member_files and newest > zip_mtime + 2:
      res["action"] = "rebuild_stale"
      pkg_files = member_files
    else:
      res["action"] = "keep"
      res["members"] = len(members)
  elif files:
    res["action"] = "build_missing" if not exists else "rebuild_invalid"
  else:
    res["action"] = "nothing_to_package"
  if res["action"].startswith(("build", "rebuild")):
    total = sum(os.path.getsize(p) for _, p in pkg_files)
    if total > MAX_TOTAL:
      res["action"] = "skipped_too_large"
      res["bytes"] = total
    else:
      tmp = zip_path + ".safety_net.tmp"
      try:
        os.makedirs(os.path.dirname(zip_path), exist_ok=True)
        with zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED) as zf:
          for r, p in pkg_files:
            zf.write(p, r)
        os.replace(tmp, zip_path)
        res["members"] = len(pkg_files)
        res["bytes"] = os.path.getsize(zip_path)
      except Exception as exc:
        res["action"] = "error"
        res["error"] = repr(exc)[:300]
        try:
          os.remove(tmp)
        except OSError:
          pass
  results.append(res)
print("SAFETY_NET_RESULT:" + json.dumps(results))
'''


def zip_deliverables(expected: list[str]) -> list[str]:
  """Returns the expected deliverables that are zip archives."""
  return [p for p in expected or [] if p.lower().endswith(".zip")]


async def package_deliverables(
    session: taskbridge.Session,
    expected: list[str],
    *,
    reason: str,
    timeout_sec: int = 90,
) -> list[dict[str, Any]]:
  """Builds or refreshes each expected zip deliverable; never raises.

  Args:
    session: the task session.
    expected: the deliverable paths the task asks for.
    reason: a short label for the log (for example `finish` or `exit`).
    timeout_sec: the longest the packaging command may run.

  Returns:
    One result dict per zip deliverable (empty when there is none or packaging failed).
  """
  targets = zip_deliverables(expected)
  if not targets:
    return []
  left = session.time_left()
  if left is not None and left < 15:
    return []
  if left is not None:
    timeout_sec = max(5, min(timeout_sec, int(left - 10)))
  code_b64 = base64.b64encode(_PACKAGER.encode("utf-8")).decode("ascii")
  arg_b64 = base64.b64encode(json.dumps(targets).encode("utf-8")).decode("ascii")
  cmd = (
      'python3 -c "import base64,sys; sys.argv=[\'p\', base64.b64decode('
      f"'{arg_b64}').decode()]; exec(base64.b64decode('{code_b64}').decode())\""
  )
  try:
    res = await session.exec(cmd, timeout_sec)
  except Exception as exc:  # the safety net must never take the run down
    try:
      await session.log(f"safety_net[{reason}]: exec failed: {exc!r}"[:400])
    except Exception:
      pass
    return []
  results: list[dict[str, Any]] = []
  for line in reversed((res.get("output") or "").splitlines()):
    if line.startswith(_RESULT_TAG):
      try:
        results = json.loads(line[len(_RESULT_TAG) :])
      except ValueError:
        results = []
      break
  try:
    summary = "; ".join(
        f"{posix_basename(r.get('path', ''))}: {r.get('action')}"
        f" ({r.get('members', 0)} files)"
        for r in results
    ) or f"no result (exit {res.get('exit_code')})"
    await session.log(f"safety_net[{reason}]: {summary}")
  except Exception:
    pass
  return results


def posix_basename(path: str) -> str:
  return str(path).rstrip("/").rsplit("/", 1)[-1]
