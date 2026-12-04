"""Checkpointed 4-step workflow: contract -> draft -> refine -> audit_fix.

The first complete package comes second, right after the contract, so a run that is cut short
still leaves something gradable; refinement then improves it in place. Steps advance on exit
artifacts found on disk, never on the turn count. The workflow only *guides* (step banners,
skills, pacing notes): it never blocks a tool. All blocking lives in one place,
`Guardrails.pre_tool_check`.

Two task modes share the steps (see `detect_task_mode`):
- `calc`: calculation/design packages (spreadsheets, drawings, models, registers): contract ->
  draft package from best current values -> refine inputs/solver/results and rebuild -> audit.
- `document`: memos, reviews and replies (often over the task's MCP apps): contract -> draft the
  document -> verify every claim against the sources (and do any required app actions) -> audit.
"""

from __future__ import annotations

import base64
import json
import posixpath
from typing import Any

import taskbridge

from harness.skills import detect_formats, format_step_skill_block

STEPS: tuple[str, ...] = ("contract", "draft", "refine", "audit_fix")
STATE_PATH = "/tmp/_ple_vault/STATE.json"
CONTRACT_PATH = "/tmp/_ple_vault/CONTRACT.json"
VERIFIED_PATH = "/tmp/_ple_vault/VERIFIED.md"
DRAFT_NOTE_PATH = "/tmp/_ple_vault/DRAFT.md"
CHECKER_NAME = "check_deliverables.py"

_CALC_EXTS = (".xlsx", ".xlsm", ".csv", ".dxf", ".ifc", ".json", ".py", ".inp", ".idf", ".xml",
              ".yaml", ".yml", ".step", ".stp", ".dwg")
_DOC_EXTS = (".docx", ".doc", ".pdf", ".md", ".txt", ".rtf", ".html")


def detect_task_mode(expected: list[str], instruction: str, n_mcp_servers: int) -> str:
  """Returns `calc` or `document` from the deliverables, the instruction and MCP presence."""
  exts = [posixpath.splitext(p.lower())[1] for p in expected or []]
  if any(e in _CALC_EXTS for e in exts):
    return "calc"
  low = (instruction or "").lower()
  calc_cues = sum(low.count(c) for c in (".xlsx", ".dxf", ".ifc", ".csv", "workbook", "spreadsheet",
                                          "calculation package", "schedule sheet", "constraint register"))
  if ".zip" in exts:
    return "calc" if calc_cues >= 1 else "document"
  if exts and all(e in _DOC_EXTS for e in exts):
    return "calc" if calc_cues >= 3 else "document"
  if n_mcp_servers > 0:
    return "document"
  return "calc" if calc_cues >= 2 else "document"


_HARNESS_SCRATCH = frozenset({CHECKER_NAME, "solver.py", "build_deliverables.py", "results.json",
                              "inputs.json"})


def _looks_like_deliverable(path: str) -> bool:
  """True for a document-type file the model wrote outside /tmp that is not harness scratch."""
  p = str(path or "")
  if not p.startswith("/") or p.startswith("/tmp/"):
    return False
  base = posixpath.basename(p).lower()
  ext = posixpath.splitext(base)[1]
  return base not in _HARNESS_SCRATCH and (ext in _DOC_EXTS or ext in _CALC_EXTS) and ext != ".py"


def step_budget(step_id: str, max_turns: int) -> int:
  """Soft per-step turn budget (guidance only), scaled to the current turn budget."""
  floor_val, frac = {
      "contract": (3, 0.10),
      "draft": (8, 0.30),
      "refine": (10, 0.40),
      "audit_fix": (6, 0.20),
  }.get(step_id, (5, 0.20))
  return max(floor_val, int(max_turns * frac))


def exit_artifact(step_id: str, mode: str) -> str:
  if step_id == "contract":
    return f"{CONTRACT_PATH} + <project_dir>/{CHECKER_NAME}"
  if step_id == "draft":
    return "every required deliverable on disk (complete format, best current values)"
  if step_id == "refine":
    if mode == "document":
      return f"{VERIFIED_PATH} (each claim -> source) and {CHECKER_NAME} passing"
    return f"<project_dir>/results.json, deliverables rebuilt from it, {CHECKER_NAME} passing"
  return "independent audit PASS/WARN on the current deliverables"


_MTIME_SCRIPT = r'''
import json, os, sys
paths = json.loads(sys.argv[1])
out = {}
for p in paths:
    try:
        out[p] = os.path.getmtime(p)
    except OSError:
        out[p] = None
print("MTIMES:" + json.dumps(out))
'''


class WorkflowEngine:
  """Tracks step progress and injects step skills and pacing notes (never blocks tools)."""

  def __init__(self) -> None:
    self.enabled: bool = True
    self.mode: str = "calc"
    self.current_step: str = "contract"
    self.completed_steps: set[str] = set()
    self.step_entered_turn: int = 1
    self.turns_in_step: int = 0
    self.bash_only_streak: int = 0
    self.parallel_batches_in_step: int = 0
    self.injected_skills: set[str] = set()
    self.detected_formats: list[str] = []
    self.contract_valid: bool = False
    self.results_ready: bool = False
    self.deliverables_ready: bool = False
    self.rebuilt_after_results: bool = False
    self.verified_ready: bool = False
    self.checker_exists: bool = False
    self.checker_passed: bool = False
    self.audit_passed: bool = False
    self.history: list[dict[str, Any]] = []

  def to_dict(self) -> dict[str, Any]:
    return {
        "enabled": self.enabled,
        "mode": self.mode,
        "current_step": self.current_step,
        "completed_steps": [s for s in STEPS if s in self.completed_steps],
        "step_entered_turn": self.step_entered_turn,
        "turns_in_step": self.turns_in_step,
        "detected_formats": list(self.detected_formats),
        "artifacts": {
            "contract_valid": self.contract_valid,
            "deliverables_ready": self.deliverables_ready,
            "results_ready": self.results_ready,
            "rebuilt_after_results": self.rebuilt_after_results,
            "verified_ready": self.verified_ready,
            "checker_exists": self.checker_exists,
            "checker_passed": self.checker_passed,
            "audit_passed": self.audit_passed,
        },
        "history": self.history[-12:],
    }

  async def _persist(self, session: taskbridge.Session) -> None:
    try:
      await session.write_file(STATE_PATH, json.dumps(self.to_dict(), indent=2), append=False)
    except taskbridge.TaskError:
      pass

  async def _read_json_ok(self, session: taskbridge.Session, path: str, min_bytes: int = 2) -> bool:
    try:
      raw = await session.read_file(path)
    except taskbridge.TaskError as exc:
      return "over the 10 MB" in str(exc)
    if len(raw) < min_bytes:
      return False
    try:
      parsed = json.loads(raw.decode("utf-8", "replace"))
    except (ValueError, TypeError):
      return False
    return isinstance(parsed, (dict, list)) and len(parsed) > 0

  async def _size(self, session: taskbridge.Session, path: str) -> int:
    try:
      return len(await session.read_file(path))
    except taskbridge.TaskError as exc:
      return 10**7 if "over the 10 MB" in str(exc) else 0

  async def _mtimes(self, session: taskbridge.Session, paths: list[str]) -> dict[str, float | None]:
    code = base64.b64encode(_MTIME_SCRIPT.encode()).decode()
    arg = base64.b64encode(json.dumps(paths).encode()).decode()
    cmd = (f"python3 -c \"import base64,sys; sys.argv=['m', base64.b64decode('{arg}').decode()];"
           f" exec(base64.b64decode('{code}').decode())\"")
    try:
      res = await session.exec(cmd, 10)
    except taskbridge.TaskError:
      return {}
    for line in reversed((res.get("output") or "").splitlines()):
      if line.startswith("MTIMES:"):
        try:
          return json.loads(line[7:])
        except ValueError:
          return {}
    return {}

  async def init_state(
      self,
      session: taskbridge.Session,
      project_dir: str,
      task_spec_text: str,
      expected_deliverables: list[str],
      *,
      instruction_text: str = "",
      mode: str = "calc",
  ) -> str:
    """Initializes STATE.json and returns the Step-1 banner and skill."""
    del project_dir
    is_complex = bool((task_spec_text or "").strip()) or len(instruction_text or "") >= 800
    self.enabled = is_complex
    self.mode = mode
    if not self.enabled:
      return ""
    self.current_step = "contract"
    self.completed_steps = set()
    self.step_entered_turn = 1
    self.turns_in_step = 0
    self.detected_formats = detect_formats(
        f"{task_spec_text}\n{instruction_text}\n" + "\n".join(expected_deliverables or []))
    self.history = [{"step": "contract", "entered_turn": 1}]
    self.injected_skills.add("contract")
    await self._persist(session)
    skill_blk = format_step_skill_block("contract", self.detected_formats, include_body=True, mode=mode)
    banner = (f"[WORKFLOW ({mode} task) STEP 1/4: contract | Exit artifact:"
              f" {exit_artifact('contract', mode)}]")
    return f"{banner}\n\n{skill_blk}"

  def _target_step(self) -> str:
    if self.deliverables_ready:
      refined = (
          (self.verified_ready if self.mode == "document"
           else (self.results_ready and self.rebuilt_after_results))
          and (self.checker_passed or not self.checker_exists)
      )
      return "audit_fix" if refined else "refine"
    if self.contract_valid:
      return "draft"
    return "contract"

  def _notes(self, budget: int) -> list[str]:
    notes: list[str] = []
    step = self.current_step
    if step in ("draft", "refine", "audit_fix") and not self.checker_exists:
      notes.append(
          f"[WORKFLOW NOTE — no `{CHECKER_NAME}` yet: write it now from the deliverable schema in"
          " the task (exact file names, archive members, sheets, columns, layers, row tags,"
          " required sections, minimum row counts). Exit non-zero and print one FAIL line per"
          " problem. The harness runs it after every change to the deliverables.]")
    if self.bash_only_streak >= 3 and step in ("draft", "refine"):
      target = ("write/run the script that builds every deliverable" if step == "draft"
                else ("write/run the solver and rebuild the deliverables" if self.mode == "calc"
                      else "write the verification log and fix the document"))
      notes.append(f"[WORKFLOW NOTE — {self.bash_only_streak} solo bash turns in `{step}`: stop"
                   f" probing; {target}.]")
    elif self.turns_in_step > budget and step != "audit_fix":
      notes.append(f"[WORKFLOW NOTE — `{step}` is past its soft budget ({self.turns_in_step}/{budget}"
                   f" turns): produce {exit_artifact(step, self.mode)} now.]")
    return notes

  async def sync_after_turn(
      self,
      session: taskbridge.Session,
      project_dir: str,
      *,
      turn_count: int,
      max_turns: int,
      tools_used: list[str],
      wrote_this_turn: bool,
      missing_deliverables: list[str],
      expected_deliverables: list[str],
      auditor_passed: bool,
      telemetry: Any,
      checker_exists: bool = False,
      checker_passed: bool = False,
      written_files: Any = (),
  ) -> str:
    """Reads exit artifacts, advances the step, and returns the banner/skill/notes text."""
    if not self.enabled:
      return ""
    self.contract_valid = await self._read_json_ok(session, CONTRACT_PATH, min_bytes=20)
    if self.contract_valid:
      try:
        raw = (await session.read_file(CONTRACT_PATH)).decode("utf-8", "replace")
        refreshed = detect_formats(raw)
        if refreshed:
          self.detected_formats = sorted(set(self.detected_formats) | set(refreshed))
      except taskbridge.TaskError:
        pass
    if expected_deliverables:
      self.deliverables_ready = not missing_deliverables
    else:
      # No deliverable named: a document-type file written outside /tmp counts. DRAFT.md is a
      # working note and is never graded, so it no longer stands in for the deliverable (T-018).
      self.deliverables_ready = any(_looks_like_deliverable(p) for p in written_files or ())
    results_path = posixpath.join(project_dir, "results.json")
    self.results_ready = await self._read_json_ok(session, results_path, min_bytes=20)
    self.rebuilt_after_results = False
    if self.mode == "calc" and self.results_ready and self.deliverables_ready and expected_deliverables:
      mt = await self._mtimes(session, [results_path, *expected_deliverables])
      r = mt.get(results_path)
      ds = [mt.get(p) for p in expected_deliverables]
      self.rebuilt_after_results = bool(r) and all(d is not None and d >= r for d in ds)
    self.verified_ready = await self._size(session, VERIFIED_PATH) >= 200
    self.checker_exists = checker_exists
    self.checker_passed = checker_passed
    self.audit_passed = bool(auditor_passed)

    if self.contract_valid:
      self.completed_steps.add("contract")
    if self.deliverables_ready:
      self.completed_steps.update(("contract", "draft"))
    new_step = self._target_step()
    if new_step == "audit_fix":
      self.completed_steps.add("refine")
    if self.audit_passed and new_step == "audit_fix":
      self.completed_steps.add("audit_fix")

    old_step = self.current_step
    skill_block = ""
    if new_step != old_step:
      self.current_step = new_step
      self.step_entered_turn = turn_count
      self.turns_in_step = 0
      self.bash_only_streak = 0
      self.parallel_batches_in_step = 0
      self.history.append({"step": new_step, "entered_turn": turn_count})
      if telemetry is not None:
        await telemetry.emit("step_transition", turn=turn_count, from_step=old_step, to_step=new_step,
                             completed=[s for s in STEPS if s in self.completed_steps])
      include_body = new_step not in self.injected_skills
      self.injected_skills.add(new_step)
      skill_block = format_step_skill_block(new_step, self.detected_formats,
                                            include_body=include_body, mode=self.mode)
    else:
      self.turns_in_step += 1
      if "parallel_workers" in tools_used:
        self.parallel_batches_in_step += 1
      meaningful = wrote_this_turn or any(
          t in ("write_file", "write_docx", "edit_file", "run_auditor") for t in tools_used)
      if tools_used == ["bash"] and not meaningful:
        self.bash_only_streak += 1
      elif meaningful:
        self.bash_only_streak = 0

    await self._persist(session)
    budget = step_budget(self.current_step, max_turns)
    done = ", ".join(s for s in STEPS if s in self.completed_steps) or "(none)"
    idx = STEPS.index(self.current_step) + 1
    parts = [f"[WORKFLOW ({self.mode}) STEP {idx}/4: {self.current_step} (turn"
             f" {self.turns_in_step}/{budget}) | Completed: {done} | Exit artifact:"
             f" {exit_artifact(self.current_step, self.mode)}]"]
    if skill_block:
      parts.append(skill_block)
    parts.extend(self._notes(budget))
    return "\n".join(parts)

  async def compaction_snippet(self, session: taskbridge.Session) -> str:
    """Returns bounded STATE.json + CONTRACT.json excerpts to carry across compaction."""
    if not self.enabled:
      return ""
    chunks: list[str] = []
    for path, label, cap in ((STATE_PATH, "Persisted STATE.json", 1000),
                             (CONTRACT_PATH, "Persisted CONTRACT.json", 1800)):
      try:
        txt = (await session.read_file(path)).decode("utf-8", "replace").strip()
      except taskbridge.TaskError:
        txt = ""
      if txt:
        chunks.append(f"{label}:\n{txt[:cap]}")
    return "\n\n".join(chunks)
