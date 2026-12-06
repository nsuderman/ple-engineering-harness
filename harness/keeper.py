"""Keeps the last deliverables that passed the checker, and catches rebuilds that lose content.

Late rework can rebuild a deliverable smaller than an earlier version that already passed the
checker: a table losing most of its rows, a document losing sections. The checker can still
pass (it checks format, not coverage), and the grader then scores the poorer version.

So each time the checker passes, the deliverables are measured by file format (rows of a CSV
or worksheet, paragraphs of a document, lines of text, members of an archive) and copied to
/tmp/_ple_keep/good/ (with no model-written checker: each time the deliverables all exist and
pass the format check; then only hard losses restore at exit). A later check that finds a deliverable well below that measure warns
the model with the numbers. At exit, if the deliverables on disk are missing, fail the checker
or have lost content, the kept copy is put back.
"""

from __future__ import annotations

import json
import shlex
from typing import Any

KEEP_DIR = "/tmp/_ple_keep/good"
PEAK_DIR = "/tmp/_ple_keep/peak"  # T-061: the largest version of each deliverable seen at any check
SHRINK_FRACTION = 0.6  # below 60% of the kept measure is a regression
MIN_LOSS = 3  # and at least this many units (rows, paragraphs, lines) lost

# Runs in the task container with the standard library only. Prints {path: measure}.
_MEASURE_PY = r'''
import json, os, re, sys, zipfile
TEXT = (".csv", ".tsv", ".txt", ".md", ".json", ".dxf", ".py", ".yaml", ".yml", ".xml", ".html", ".tex", ".inp", ".idf", ".ifc")
def units_of(name, data):
    n = name.lower()
    if n.endswith((".xlsx", ".xlsm")):
        try:
            import io
            z = zipfile.ZipFile(io.BytesIO(data))
            return sum(len(re.findall(rb"<row[ >]", z.read(m))) for m in z.namelist()
                       if m.startswith("xl/worksheets/") and m.endswith(".xml")), "rows"
        except Exception:
            return None, ""
    if n.endswith(".docx"):
        try:
            import io
            z = zipfile.ZipFile(io.BytesIO(data))
            return len(re.findall(rb"<w:p[ >]", z.read("word/document.xml"))), "paragraphs"
        except Exception:
            return None, ""
    if n.endswith((".csv", ".tsv")):
        return sum(1 for ln in data.splitlines() if ln.strip()), "rows"
    if n.endswith(TEXT):
        return sum(1 for ln in data.splitlines() if ln.strip()), "lines"
    return None, ""
def measure(path):
    if not os.path.isfile(path):
        return {"exists": False}
    data = open(path, "rb").read()
    out = {"exists": True, "bytes": len(data)}
    if path.lower().endswith(".zip"):
        members = {}
        try:
            z = zipfile.ZipFile(path)
            for m in z.namelist():
                if m.endswith("/"):
                    continue
                d = z.read(m)
                u, kind = units_of(m, d)
                members[m] = {"bytes": len(d), "units": u, "unit": kind}
        except Exception:
            pass
        out["members"] = members
    else:
        u, kind = units_of(path, data)
        out["units"], out["unit"] = u, kind
    return out
paths = json.loads(sys.argv[1])
gone = json.loads(sys.argv[2]) if len(sys.argv) > 2 else []
files, listed = [], set()
for p in paths:
    if p.endswith("/"):
        if os.path.isdir(p):
            found = sorted(os.path.join(p, f) for f in os.listdir(p) if os.path.isfile(os.path.join(p, f)))[:50]
            files += found
            listed.update(found)
    else:
        files.append(p)
out = {}
for f in files:
    out[f] = measure(f)
    if f in listed:
        out[f]["listed"] = True
for f in gone:  # files of a deliverable folder that are no longer there: moved out, or lost?
    if f in out:
        continue
    d = os.path.dirname(f)
    for up in (os.path.dirname(d), os.path.dirname(os.path.dirname(d))):
        q = os.path.join(up, os.path.basename(f))
        if up and os.path.isfile(q):
            out[f] = {"exists": False, "moved_to": q}
            break
print(json.dumps(out))
'''


async def measure(session: Any, paths: list[str], gone: list[str] | None = None) -> dict[str, Any] | None:
  """Measures the deliverables in the task container; None if that could not run.

  gone: files kept from a deliverable folder; one no longer there but found by name one or two
  folders up is reported as moved out ({"exists": False, "moved_to": ...})."""
  if not paths:
    return None
  cmd = (f"python3 -c {shlex.quote(_MEASURE_PY)} {shlex.quote(json.dumps(paths))}"
         f" {shlex.quote(json.dumps(gone or []))}")
  try:
    res = await session.exec(cmd, 120)
  except Exception:  # pylint: disable=broad-except
    return None
  out = (res.get("output") or "").strip()
  if res.get("exit_code"):
    return None
  try:
    return json.loads(out[out.index("{"):])
  except (ValueError, TypeError):
    return None


def is_hard(loss: str) -> bool:
  """Missing files/members and lost table rows are reverted at exit; shorter prose only warns."""
  return loss.endswith("missing") or "(it existed in the kept version)" in loss or " rows" in loss


def _lost(good: dict[str, Any], now: dict[str, Any], label: str) -> str:
  g_units, n_units = good.get("units"), now.get("units")
  if isinstance(g_units, int) and isinstance(n_units, int):
    if n_units < g_units * SHRINK_FRACTION and g_units - n_units >= MIN_LOSS:
      return f"{label}: {g_units} -> {n_units} {good.get('unit') or 'units'}"
    return ""
  g_b, n_b = good.get("bytes") or 0, now.get("bytes") or 0
  if g_b >= 2000 and n_b < g_b * 0.5:
    return f"{label}: {g_b} -> {n_b} bytes"
  return ""


def compare(good: dict[str, Any], now: dict[str, Any]) -> list[str]:
  """Lists what the current deliverables lost against the kept ones (empty if nothing)."""
  return [text for _, text in compare_paths(good, now)]


def compare_paths(good: dict[str, Any], now: dict[str, Any]) -> list[tuple[str, str]]:
  """(path, loss) for each loss against the kept deliverables.

  A file the task did not name, listed from a deliverable folder, that the model moved out of it
  (its own source or check script) is not a loss: overnight it15 moved memo_src.md and
  check_deliverables.py out of output/, and every later package counted as a regression."""
  out: list[tuple[str, str]] = []
  for path, g in (good or {}).items():
    if not g.get("exists"):
      continue
    n = (now or {}).get(path) or {"exists": False}
    if not n.get("exists"):
      if not (g.get("listed") and n.get("moved_to")):
        out.append((path, f"{path}: missing (it existed in the kept version)"))
      continue
    if "members" in g:
      nm = n.get("members") or {}
      for m, gm in g["members"].items():
        if m not in nm:
          out.append((path, f"{path} member {m}: missing"))
        else:
          lost = _lost(gm, nm[m], f"{path} member {m}")
          if lost:
            out.append((path, lost))
    else:
      lost = _lost(g, n, path)
      if lost:
        out.append((path, lost))
  return out


def _files(measures: dict[str, Any]) -> list[str]:
  return [p for p, m in (measures or {}).items() if m.get("exists")]


async def keep(session: Any, measures: dict[str, Any]) -> bool:
  """Copies the measured deliverables to KEEP_DIR, replacing the previous copy."""
  files = _files(measures)
  if not files:
    return False
  rel = " ".join(shlex.quote(p.lstrip("/")) for p in files)
  res = await session.exec(
      f"rm -rf {KEEP_DIR}.new && mkdir -p {KEEP_DIR}.new && cd / && cp --parents {rel}"
      f" {KEEP_DIR}.new/ && rm -rf {KEEP_DIR} && mv {KEEP_DIR}.new {KEEP_DIR}", 120)
  return not res.get("exit_code")


async def restore(session: Any, measures: dict[str, Any], only: list[str] | None = None) -> list[str]:
  """Puts the kept deliverables back (only those paths, if given); returns the paths restored."""
  files = [p for p in _files(measures) if only is None or p in only]
  if not files:
    return []
  rel = " ".join(shlex.quote(p.lstrip("/")) for p in files)
  res = await session.exec(f"cd {KEEP_DIR} && cp --parents {rel} / && echo ok", 120)
  return files if (res.get("output") or "").strip().endswith("ok") else []


def size_of(m: dict[str, Any]) -> int:
  """One comparable size for a measure: summed units (members too), else bytes."""
  if not m or not m.get("exists"):
    return -1
  if "members" in m:
    return sum((mm.get("units") if isinstance(mm.get("units"), int) else mm.get("bytes") or 0)
               for mm in m["members"].values())
  return m["units"] if isinstance(m.get("units"), int) else (m.get("bytes") or 0)


async def keep_peak(session: Any, paths: list[str]) -> bool:
  """Copies these deliverables into PEAK_DIR (other files already there stay)."""
  if not paths:
    return False
  rel = " ".join(shlex.quote(p.lstrip("/")) for p in paths)
  res = await session.exec(f"mkdir -p {PEAK_DIR} && cd / && cp --parents {rel} {PEAK_DIR}/", 120)
  return not res.get("exit_code")


class Keeper:
  """Per-run state: the kept measures and the turn they were taken at."""

  def __init__(self) -> None:
    self.good: dict[str, Any] = {}
    self.good_turn: int = 0
    self.warned_for: str = ""
    # T-061: the kept copy only covers deliverables that passed the checks. Overnight it19's IFC
    # model never passed (schema errors), a rewrite to fix them dropped 5 of 7 buildings, and that
    # shrunk model was the first thing kept, so nothing warned. The peak is the largest version of
    # each deliverable seen at any check, passed or not; a big drop below it warns (no restore).
    self.peak: dict[str, Any] = {}
    self.peak_turn: dict[str, int] = {}
    self.warned_peak: str = ""

  async def peak_check(self, agent: Any, now: dict[str, Any]) -> str:
    """Warns once per loss set when deliverables fall well below their peak; then raises the peak."""
    pairs = compare_paths(self.peak, now) if self.peak else []
    grown = [p for p, m in now.items()
             if m.get("exists") and not m.get("listed") and size_of(m) > max(0, size_of(self.peak.get(p, {})))]
    if grown and await keep_peak(agent.session, grown):
      for p in grown:
        self.peak[p], self.peak_turn[p] = now[p], agent.turn_count
    if not pairs:
      self.warned_peak = ""  # recovered: a later drop warns again
      return ""
    lost = [x for _, x in pairs]
    turns = sorted({self.peak_turn.get(p, 0) for p, _ in pairs})
    await agent.telemetry.emit("peak_regression", turn=agent.turn_count, lost=lost[:8], peak_turns=turns)
    # once per set of files below their peak, not per exact numbers: it25 tried several small test
    # files at the deliverable path (47, 50, 48 lines) and each one repeated the warning
    key = "|".join(sorted({p for p, _ in pairs}))
    if key == self.warned_peak:
      return ""
    self.warned_peak = key
    return (
        "\n[CONTENT LOST — your deliverables were larger at turn " + ", ".join(map(str, turns)) +
        " than now: " + "; ".join(lost[:6]) + ". A rebuild dropped that content (often while fixing"
        " another problem). The larger version is in " + PEAK_DIR + ": bring the dropped content"
        " back while keeping your fixes, unless dropping it was deliberate.]")

  def gone_candidates(self) -> list[str]:
    """Kept files listed from a deliverable folder (checked for having been moved out)."""
    return [p for p, m in self.good.items() if m.get("listed") and m.get("exists")]

  async def after_check(self, agent: Any, expected: list[str], passed: bool) -> str:
    """Call after each checker run; returns a warning for the model, or ""."""
    now = await measure(agent.session, expected, self.gone_candidates())
    if now is None:
      return ""
    lost = compare(self.good, now) if self.good else []
    if lost:
      key = "|".join(lost)
      await agent.telemetry.emit("package_regression", turn=agent.turn_count, lost=lost[:8],
                                 kept_turn=self.good_turn)
      await agent.session.log(f"keeper: regression vs turn {self.good_turn}: {'; '.join(lost[:4])}")
      if key == self.warned_for:
        return ""
      self.warned_for = key
      return (
          f"\n[CONTENT LOST — compared with the deliverables that passed the checker at turn"
          f" {self.good_turn}, the rebuilt ones have less in them: " + "; ".join(lost[:6]) +
          ". Restore what was dropped (the earlier version is in " + KEEP_DIR + "), or rebuild"
          " so nothing is lost. If the run ends like this, the harness ships the earlier"
          " version.]")
    warn = await self.peak_check(agent, now)
    if passed:
      now = {p: m for p, m in now.items() if m.get("exists")}
      if await keep(agent.session, now):
        self.good, self.good_turn, self.warned_for = now, agent.turn_count, ""
        await agent.session.log(f"keeper: kept the deliverables that passed at turn {agent.turn_count}")
    return warn

  async def at_exit(self, agent: Any, expected: list[str], checker_passed: bool) -> list[str]:
    """Puts the kept deliverables back if the current ones are missing, failing or poorer."""
    if not self.good:
      return []
    now = await measure(agent.session, expected, self.gone_candidates())
    if now is None:
      return []
    pairs = compare_paths(self.good, now)
    lost = [x for _, x in pairs]
    hard = [x for x in lost if is_hard(x)]
    if not hard and checker_passed:
      if lost:
        await agent.session.log(f"keeper: kept the current deliverables despite {'; '.join(lost[:3])}")
      return []
    # The checker passes and only some files lost content: put back just those, so the newer work in
    # the others stays (it15 had its final memo replaced by the turn-24 one along with two moved files).
    only = sorted({p for p, x in pairs if is_hard(x)}) if checker_passed else None
    restored = await restore(agent.session, self.good, only)
    if restored:
      why = "; ".join(hard[:4]) if hard else "the checker fails on the current deliverables"
      await agent.session.log(f"keeper: restored the turn-{self.good_turn} deliverables ({why})")
      await agent.telemetry.emit("package_restore", turn=agent.turn_count, kept_turn=self.good_turn,
                                 reason=why[:300], files=restored[:10])
    return restored
