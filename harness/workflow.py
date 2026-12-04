"""Pure-Python checkpointed 5-step workflow state machine for PLE."""

from __future__ import annotations

import json
import posixpath
import re
from typing import Any

import taskbridge

from harness.skills import detect_formats, format_step_skill_block

STEPS: tuple[str, ...] = ("contract", "ingest", "solve", "build", "audit_fix")
STATE_PATH = "/tmp/_ple_vault/STATE.json"
CONTRACT_PATH = "/tmp/_ple_vault/CONTRACT.json"

_STEP_INDEX = {name: i for i, name in enumerate(STEPS)}
_EXIT_ARTIFACTS = {
    "contract": "/tmp/_ple_vault/CONTRACT.json",
    "ingest": "<project_dir>/inputs.json",
    "solve": "<project_dir>/results.json",
    "build": "expected deliverables (e.g. output/submission.zip)",
    "audit_fix": "clean AUDIT_REPORT.md / verified PASS",
}
_PIPELINE_BASH_RE = re.compile(
    r"\bpython\d*\s+(?:\S*/)?(?:build_inputs|solver|build_deliverables|verify|run_|make_|gen_|calc_|check_)\w*\.py\b|\bzip\b|\bunzip\b",
    re.I,
)


def step_budget(step_id: str, max_turns: int) -> int:
  """Returns soft per-step turn budget scaled to `max_turns`."""
  fractions = {
      "contract": (3, 0.10),
      "ingest": (5, 0.15),
      "solve": (8, 0.28),
      "build": (7, 0.22),
      "audit_fix": (6, 0.25),
  }
  floor_val, frac = fractions.get(step_id, (5, 0.20))
  return max(floor_val, int(max_turns * frac))


class WorkflowEngine:
  """Tracks checkpointed 5-step progress, injected skills, and bash wandering."""

  def __init__(self) -> None:
    self.enabled: bool = True
    self.current_step: str = "contract"
    self.completed_steps: set[str] = set()
    self.step_entered_turn: int = 1
    self.turns_in_step: int = 0
    self.bash_only_streak: int = 0
    self.parallel_batches_in_step: int = 0
    self.injected_skills: set[str] = set()
    self.detected_formats: list[str] = []
    self.contract_valid: bool = False
    self.inputs_ready: bool = False
    self.results_ready: bool = False
    self.deliverables_ready: bool = False
    self.audit_passed: bool = False
    self.history: list[dict[str, Any]] = []

  def to_dict(self) -> dict[str, Any]:
    """Serializes workflow state to a JSON-safe dictionary."""
    return {
        "enabled": self.enabled,
        "current_step": self.current_step,
        "completed_steps": [s for s in STEPS if s in self.completed_steps],
        "step_entered_turn": self.step_entered_turn,
        "turns_in_step": self.turns_in_step,
        "bash_only_streak": self.bash_only_streak,
        "parallel_batches_in_step": self.parallel_batches_in_step,
        "injected_skills": sorted(self.injected_skills),
        "detected_formats": list(self.detected_formats),
        "artifacts": {
            "contract_valid": self.contract_valid,
            "inputs_ready": self.inputs_ready,
            "results_ready": self.results_ready,
            "deliverables_ready": self.deliverables_ready,
            "audit_passed": self.audit_passed,
        },
        "history": self.history[-12:],
    }

  async def _persist(self, session: taskbridge.Session) -> None:
    try:
      await session.write_file(
          STATE_PATH, json.dumps(self.to_dict(), indent=2), append=False
      )
    except taskbridge.TaskError:
      pass

  async def _read_json_ok(
      self, session: taskbridge.Session, path: str, min_bytes: int = 2
  ) -> tuple[bool, Any]:
    try:
      raw = await session.read_file(path)
    except taskbridge.TaskError as exc:
      if "over the 10 MB" in str(exc):
        return True, None
      return False, None
    if len(raw) < min_bytes:
      return False, None
    try:
      parsed = json.loads(raw.decode("utf-8", "replace"))
    except (ValueError, TypeError):
      return False, None
    if isinstance(parsed, (dict, list)) and len(parsed) > 0:
      return True, parsed
    return False, None

  async def init_state(
      self,
      session: taskbridge.Session,
      project_dir: str,
      task_spec_text: str,
      expected_deliverables: list[str],
      *,
      instruction_text: str = "",
  ) -> str:
    """Initializes `/tmp/_ple_vault/STATE.json` and returns Step-1 banner + skill."""
    del project_dir  # preserved in signature for clarity/logging
    is_complex = bool((task_spec_text or "").strip()) or len(
        instruction_text or ""
    ) >= 800
    self.enabled = is_complex
    if not self.enabled:
      return ""
    self.current_step = "contract"
    self.completed_steps = set()
    self.step_entered_turn = 1
    self.turns_in_step = 0
    self.bash_only_streak = 0
    self.parallel_batches_in_step = 0
    self.detected_formats = detect_formats(
        f"{task_spec_text}\n" + "\n".join(expected_deliverables or [])
    )
    self.history = [{"step": "contract", "entered_turn": 1}]
    self.injected_skills.add("01_contract")
    await self._persist(session)
    skill_blk = format_step_skill_block(
        "contract", self.detected_formats, include_body=True
    )
    banner = (
        "[WORKFLOW STEP: contract (turn 0/4) | Completed: (none) | Exit"
        f" artifact: {_EXIT_ARTIFACTS['contract']}]"
    )
    return f"{banner}\n\n{skill_blk}"

  def _target_step(self, expected_deliverables: list[str]) -> str:
    if self.deliverables_ready:
      return "audit_fix"
    if self.results_ready:
      return "build"
    if self.inputs_ready:
      return "solve"
    if self.contract_valid:
      return "ingest"
    # Even if contract was skipped, stay aligned with downstream artifacts
    del expected_deliverables
    return "contract"

  def _anti_wander_notice(
      self, step_id: str, turns_in_step: int, budget: int
  ) -> str:
    if self.bash_only_streak >= 3 and step_id in ("ingest", "solve", "build"):
      if step_id == "ingest":
        return (
            f"[WORKFLOW GUARD — {self.bash_only_streak} consecutive solo bash"
            " turns in Step 2 (ingest): Stop ad-hoc bash probing — call"
            " `parallel_workers` with `extractor` workers OR write and execute"
            " `build_inputs.py` -> `inputs.json` now.]"
        )
      if step_id == "solve":
        return (
            f"[WORKFLOW GUARD — {self.bash_only_streak} consecutive solo bash"
            " turns in Step 3 (solve): Stop ad-hoc bash probing — call"
            " `parallel_workers` with 2–3 `analyst`/`optimizer` sub-agents OR"
            " write `solver.py` via `write_file` on your very next turn.]"
        )
      return (
          f"[WORKFLOW GUARD — {self.bash_only_streak} consecutive solo bash"
          " turns in Step 4 (build): Stop ad-hoc bash probing — fan out"
          " `engineer` workers via `parallel_workers` OR write/execute"
          " `build_deliverables.py` now.]"
      )
    if turns_in_step > budget and step_id != "audit_fix":
      return (
          f"[WORKFLOW PACE — Step `{step_id}` exceeded soft budget"
          f" ({turns_in_step}/{budget} turns): produce"
          f" {_EXIT_ARTIFACTS[step_id]} immediately to unlock the next step.]"
      )
    return ""

  def pre_tool_gate(
      self,
      name: str,
      args: dict[str, Any],
      *,
      path_resolver: Any,
      max_turns: int = 40,
  ) -> tuple[bool, str | None, str | None]:
    """Enforces hard step-transition and anti-wander gates before tool execution."""
    if not self.enabled:
      return True, None, None

    if self.current_step == "contract" and not self.contract_valid:
      if name == "parallel_workers":
        return (
            False,
            f"BLOCKED (Step 1 contract gate): Write {CONTRACT_PATH} via"
            " `write_file` BEFORE calling `parallel_workers`, so extractors"
            " receive an exact schema contract.",
            "workflow_contract_gate",
        )
      if self.turns_in_step >= 3:
        if name == "bash":
          return (
              False,
              "BLOCKED (Step 1 contract gate): You spent 3+ turns without"
              f" writing {CONTRACT_PATH}. Write valid CONTRACT.json via"
              " write_file now to unlock Step 2 (ingest).",
              "workflow_contract_gate",
          )
        if name == "read_file" and isinstance(args, dict):
          resolved = path_resolver(str(args.get("path", "")))
          if not (
              resolved.startswith("/tmp/_ple_vault/")
              or posixpath.basename(resolved) == "task.md"
          ):
            return (
                False,
                "BLOCKED (Step 1 contract gate): You spent 3+ turns without"
                f" writing {CONTRACT_PATH}. Write valid CONTRACT.json via"
                " write_file now to unlock Step 2 (ingest).",
                "workflow_contract_gate",
            )

    if self.current_step == "ingest" and not self.inputs_ready:
      ingest_cap = max(5, step_budget("ingest", max_turns))
      if name == "parallel_workers" and (
          self.parallel_batches_in_step >= 1
          or self.turns_in_step >= ingest_cap
      ):
        return (
            False,
            "BLOCKED (Step 2 ingest gate): You already ran a parallel"
            " extractor batch in Step 2 (or hit the step turn cap). Consolidate"
            " `/tmp/_ple_sub/` outputs and write `build_inputs.py` ->"
            " `inputs.json` via `write_file` + `bash` now.",
            "workflow_ingest_gate",
        )
      if self.turns_in_step >= ingest_cap:
        if name == "bash":
          cmd = str((args or {}).get("command") or "")
          if not _PIPELINE_BASH_RE.search(cmd):
            return (
                False,
                f"BLOCKED (Step 2 ingest gate): {self.turns_in_step}/{ingest_cap}"
                " turns in Step 2 without `inputs.json`. Ad-hoc bash probing is"
                " locked — write `build_inputs.py` / `inputs.json` via"
                " `write_file` and execute `python3 build_inputs.py` now.",
                "workflow_ingest_gate",
            )
        elif name == "read_file" and isinstance(args, dict):
          resolved = path_resolver(str(args.get("path", "")))
          if not (
              resolved.startswith("/tmp/_ple_vault/")
              or resolved.startswith("/tmp/_ple_sub/")
              or posixpath.basename(resolved) in ("build_inputs.py", "inputs.json")
          ):
            return (
                False,
                f"BLOCKED (Step 2 ingest gate): {self.turns_in_step}/{ingest_cap}"
                " turns in Step 2 without `inputs.json`. Read `/tmp/_ple_sub/`"
                " outputs or write `build_inputs.py` -> `inputs.json` now.",
                "workflow_ingest_gate",
            )

    if self.current_step == "solve" and not self.results_ready:
      solve_cap = max(8, step_budget("solve", max_turns))
      if name == "parallel_workers" and (
          self.parallel_batches_in_step >= 2
          or self.turns_in_step >= solve_cap
      ):
        return (
            False,
            "BLOCKED (Step 3 solve gate): Parallel worker budget for Step 3"
            " is exhausted. Integrate `/tmp/_ple_sub/` modules into `solver.py`"
            " and run `python3 solver.py` -> `results.json` now.",
            "workflow_solve_gate",
        )
      if self.turns_in_step >= solve_cap and name == "bash":
        cmd = str((args or {}).get("command") or "")
        if not _PIPELINE_BASH_RE.search(cmd):
          return (
              False,
              f"BLOCKED (Step 3 solve gate): {self.turns_in_step}/{solve_cap}"
              " turns in Step 3 without `results.json`. Ad-hoc bash is locked"
              " — write `solver.py` via `write_file` and execute `python3"
              " solver.py` now.",
              "workflow_solve_gate",
          )

    if self.current_step == "build" and not self.deliverables_ready:
      build_cap = max(6, step_budget("build", max_turns))
      if name == "parallel_workers" and (
          self.parallel_batches_in_step >= 2
          or self.turns_in_step >= build_cap
      ):
        return (
            False,
            "BLOCKED (Step 4 build gate): Parallel worker budget for Step 4"
            " is exhausted. Write `build_deliverables.py` and execute it via"
            " `bash` to assemble required deliverables now.",
            "workflow_build_gate",
        )
      if self.turns_in_step >= build_cap and name == "bash":
        cmd = str((args or {}).get("command") or "")
        if not _PIPELINE_BASH_RE.search(cmd):
          return (
              False,
              f"BLOCKED (Step 4 build gate): {self.turns_in_step}/{build_cap}"
              " turns in Step 4 without all deliverables on disk. Ad-hoc bash"
              " is locked — write/run `build_deliverables.py` now.",
              "workflow_build_gate",
          )

    if (
        self.current_step in ("ingest", "solve", "build")
        and self.bash_only_streak >= 3
        and name == "bash"
    ):
      cmd = str((args or {}).get("command") or "")
      if not _PIPELINE_BASH_RE.search(cmd):
        directives = {
            "ingest": (
                "Call `parallel_workers` with `role='extractor'` OR write and"
                " run `build_inputs.py` -> `inputs.json`."
            ),
            "solve": (
                "Call `parallel_workers` with `role='analyst'`/`'optimizer'`"
                " OR write and run `solver.py` -> `results.json`."
            ),
            "build": (
                "Call `parallel_workers` with `role='engineer'` OR write and"
                " run `build_deliverables.py` -> deliverables."
            ),
        }
        return (
            False,
            f"BLOCKED (Step `{self.current_step}` anti-wander gate): You ran"
            f" {self.bash_only_streak} consecutive solo bash turns without"
            " writing code or delegating. Ad-hoc bash probing is locked —"
            f" {directives[self.current_step]}",
            "workflow_bash_gate",
        )

    return True, None, None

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
  ) -> str:
    """Checks exit artifacts on disk, transitions step/skills, and guards wandering."""
    if not self.enabled:
      return ""
    contract_ok, contract_obj = await self._read_json_ok(
        session, CONTRACT_PATH, min_bytes=20
    )
    self.contract_valid = contract_ok
    if contract_ok and contract_obj is not None:
      refreshed = detect_formats(json.dumps(contract_obj))
      if refreshed:
        self.detected_formats = sorted(set(self.detected_formats) | set(refreshed))

    inputs_ok, _ = await self._read_json_ok(
        session, posixpath.join(project_dir, "inputs.json"), min_bytes=20
    )
    self.inputs_ready = inputs_ok

    results_ok, _ = await self._read_json_ok(
        session, posixpath.join(project_dir, "results.json"), min_bytes=20
    )
    self.results_ready = results_ok

    self.deliverables_ready = bool(expected_deliverables) and not bool(
        missing_deliverables
    )
    self.audit_passed = bool(auditor_passed)

    # Mark prerequisite milestones completed once their artifact or downstream artifact exists
    if self.contract_valid:
      self.completed_steps.add("contract")
    if self.inputs_ready:
      self.completed_steps.update(("contract", "ingest"))
    if self.results_ready:
      self.completed_steps.update(("contract", "ingest", "solve"))
    if self.deliverables_ready:
      self.completed_steps.update(("contract", "ingest", "solve", "build"))
    if self.audit_passed and self.deliverables_ready:
      self.completed_steps.add("audit_fix")

    old_step = self.current_step
    new_step = self._target_step(expected_deliverables)
    transitioned = new_step != old_step
    skill_block = ""

    if transitioned:
      self.current_step = new_step
      self.step_entered_turn = turn_count
      self.turns_in_step = 0
      self.bash_only_streak = 0
      self.parallel_batches_in_step = 0
      self.history.append({"step": new_step, "entered_turn": turn_count})
      if telemetry is not None:
        await telemetry.emit(
            "step_transition",
            turn=turn_count,
            from_step=old_step,
            to_step=new_step,
            completed=[s for s in STEPS if s in self.completed_steps],
        )
      step_skill_key = {
          "contract": "01_contract",
          "ingest": "02_parallel_ingest",
          "solve": "03_parallel_solve",
          "build": "04_parallel_build",
          "audit_fix": "05_audit_and_fix",
      }[new_step]
      include_body = step_skill_key not in self.injected_skills
      self.injected_skills.add(step_skill_key)
      if new_step == "build":
        for fmt_sk in self.detected_formats:
          self.injected_skills.add(fmt_sk)
      skill_block = format_step_skill_block(
          new_step, self.detected_formats, include_body=include_body
      )
    else:
      self.turns_in_step += 1
      if "parallel_workers" in tools_used:
        self.parallel_batches_in_step += 1
      used_meaningful = wrote_this_turn or any(
          t in ("write_file", "edit_file", "run_auditor")
          for t in tools_used
      )
      if tools_used == ["bash"] and not used_meaningful:
        self.bash_only_streak += 1
      elif used_meaningful:
        self.bash_only_streak = 0

    await self._persist(session)

    budget = step_budget(self.current_step, max_turns)
    completed_str = (
        ", ".join(s for s in STEPS if s in self.completed_steps) or "(none)"
    )
    parts = [
        f"[WORKFLOW STEP: {self.current_step}"
        f" (turn {self.turns_in_step}/{budget}) | Completed: {completed_str}"
        f" | Exit artifact: {_EXIT_ARTIFACTS[self.current_step]}]"
    ]
    if skill_block:
      parts.append(skill_block)
    guard_note = self._anti_wander_notice(
        self.current_step, self.turns_in_step, budget
    )
    if guard_note:
      parts.append(guard_note)
    return "\n".join(parts)

  async def compaction_snippet(self, session: taskbridge.Session) -> str:
    """Returns bounded STATE.json + CONTRACT.json excerpts for post-compaction state."""
    if not self.enabled:
      return ""
    chunks: list[str] = []
    for path, label, cap in (
        (STATE_PATH, "Persisted STATE.json", 1000),
        (CONTRACT_PATH, "Persisted CONTRACT.json", 1800),
    ):
      try:
        txt = (
            (await session.read_file(path)).decode("utf-8", "replace").strip()
        )
      except taskbridge.TaskError:
        txt = ""
      if txt:
        chunks.append(f"{label}:\n{txt[:cap]}")
    return "\n\n".join(chunks)
