"""Lifecycle guardrails: pre-tool gating, mid-run scratch locks, and phase pacing."""

from __future__ import annotations

import base64
import collections
import hashlib
import json
import posixpath
import re
from typing import Any

import taskbridge

from harness.config import STALL_GATE_TURNS, STALL_WARN_TURNS

SCRATCH_SCRIPT_RE = re.compile(
    r"^(?:extract|inspect|debug|dump|peek|probe|read|parse_only|list|scan|find)_.*\.py$",
    re.I,
)
_PARSE_SCRIPT_RE = re.compile(r"^(?:parse|consolidate)_.*\.py$", re.I)
DELIVERABLE_PATH_RE = re.compile(
    r"(/(?:filesystem|app)/[^\s`'\"<>(),;]+?\.(?:zip|py|ifc|xlsx|xlsm|pdf|docx|csv|json|md|txt|dxf|yaml|yml|inp|idf|xml))"
)
DELIVERABLE_CUE_RE = re.compile(
    r"\b(write|deliver|deliverable|save|create|produce|submit|output|submission)\b",
    re.I,
)
_DELIV_EXTS = (".zip", ".xlsx", ".xlsm", ".docx", ".pdf", ".dxf")
_VAULT_LEDGER_PATHS = frozenset({
    "/tmp/_ple_vault/vault_truth.md",
    "/tmp/_ple_vault/TASK_SPEC.md",
    "/tmp/_ple_vault/CONTRACT.json",
    "/tmp/_ple_vault/STATE.json",
    "/tmp/_ple_vault/CONFLICTS.md",
    "/tmp/_ple_vault/DECISIONS.md",
    "/tmp/_ple_vault/INDEX.md",
    "/tmp/_ple_vault/TAGS.md",
    "/tmp/_ple_vault/AUDIT_REPORT.md",
})
_GATE_ALLOW_BASH_RE = re.compile(
    r"(?:\bpython\d*\s+(?:\S*/)?\w+\.py\b|\bzip\b|\bunzip\b|\bmkdir\b|\bcp\b|\bmv\b|>\s*\S+)",
    re.I,
)


def is_scratch_extract_file(path: str) -> bool:
  """Returns True for throwaway single-file extract/inspect Python scripts."""
  base = posixpath.basename(str(path or "").strip())
  return bool(SCRATCH_SCRIPT_RE.match(base))


class Guardrails:
  """Encapsulates deliverable discovery, phase inference, and pre/post-turn hooks."""

  def expected_deliverables(self, instruction: str) -> list[str]:
    """Extracts expected deliverable file paths referenced in the task prompt."""
    paths: list[str] = []
    for match in DELIVERABLE_PATH_RE.finditer(instruction or ""):
      path = match.group(1)
      if (
          path.endswith("/task.md")
          or "/project/" in path
          or "/library/" in path
          or "/templates/" in path
      ):
        continue
      ctx = instruction[max(0, match.start() - 140) : match.start()]
      if (
          "/output/" in path
          or "/submission/" in path
          or DELIVERABLE_CUE_RE.search(ctx)
      ):
        if path not in paths:
          paths.append(path)
    return paths

  async def missing_deliverables(
      self, session: Any, instruction: str
  ) -> list[str]:
    """Returns expected deliverable paths that are missing or zero-byte."""
    missing: list[str] = []
    for path in self.expected_deliverables(instruction):
      try:
        data = await session.read_file(path)
      except taskbridge.TaskError as exc:
        if "over the 10 MB" not in str(exc):
          missing.append(path)
        continue
      if not data:
        missing.append(path)
    return missing

  async def workspace_fingerprint(
      self, session: Any, project_dir: str, last_fp: str
  ) -> str:
    """Returns a fast read-only fingerprint of non-hidden files in `project_dir`."""
    code = (
        f"import hashlib,os,re; root={project_dir!r}; items=[]; total=0; max_m=0\n"
        "skip={'.git','__pycache__','_ple_audit'}\n"
        "skip_re=re.compile(r'^(?:extract|inspect|debug|dump|peek|probe|read|parse_only|list|scan|find)_.*\\.py$',re.I)\n"
        "for cur,dirs,files in os.walk(root):\n"
        "  rel=os.path.relpath(cur,root)\n"
        "  depth=0 if rel=='.' else rel.count(os.sep)+1\n"
        "  dirs[:]=[d for d in sorted(dirs) if not d.startswith('.') and d not in skip and depth<4]\n"
        "  for f in sorted(files):\n"
        "    if f.startswith('.') or skip_re.match(f): continue\n"
        "    p=os.path.join(cur,f)\n"
        "    try: st=os.stat(p)\n"
        "    except OSError: continue\n"
        "    sz=int(st.st_size); mt=int(st.st_mtime); total+=sz; max_m=max(max_m,mt)\n"
        "    items.append(f'{rel}/{f}:{sz}:{mt}')\n"
        "h=hashlib.sha1('\\n'.join(items).encode()).hexdigest()[:12]\n"
        "print(f'FP:{len(items)}:{total}:{max_m}:{h}')\n"
    )
    b64 = base64.b64encode(code.encode("utf-8")).decode("ascii")
    cmd = (
        'python3 -c "import base64; '
        f"exec(base64.b64decode('{b64}').decode())\""
    )
    try:
      res = await session.exec(cmd, 15)
    except taskbridge.TaskError:
      return last_fp
    if res.get("exit_code") != 0:
      return last_fp
    for line in reversed((res.get("output") or "").splitlines()):
      if line.startswith("FP:"):
        return line.strip()
    return last_fp

  def infer_phase(
      self,
      turn_count: int,
      wrote_files: set[str],
      missing: list[str] | None,
      expected: list[str],
      qa_reviewed: bool,
      scripts_audited: bool,
      verification_passes: int,
  ) -> str:
    """Infers current 4-stage pipeline phase for live telemetry."""
    if turn_count <= 0:
      return "vault"
    if qa_reviewed or scripts_audited or verification_passes > 0:
      return "verify_audit"
    has_deliv_write = any(
        not p.startswith("/tmp/") and p.lower().endswith(_DELIV_EXTS)
        for p in wrote_files
    )
    if (missing is not None and not missing and expected) or has_deliv_write:
      return "deliverables"
    has_solver_write = any(
        not p.startswith("/tmp/")
        and (
            posixpath.basename(p) == "results.json"
            or (
                p.endswith(".py")
                and not is_scratch_extract_file(p)
                and not _PARSE_SCRIPT_RE.match(posixpath.basename(p))
            )
        )
        for p in wrote_files
    )
    if has_solver_write:
      return "solve"
    return "extract_inputs"

  def pre_tool_check(
      self,
      name: str,
      args: dict[str, Any],
      *,
      gate_read_only: bool,
      turn_count: int,
      max_turns: int,
      missing_now: list[str],
      wrote_files: set[str],
      recent_actions: collections.deque[tuple[str, str]],
      path_resolver: Any,
      last_written_hashes: dict[str, tuple[str, bool]] | None = None,
      scratch_scripts_written: int = 0,
  ) -> tuple[bool, str | None, str | None]:
    """Evaluates pre-tool hooks (phase gate, mid-run scratch lock, duplicate guard)."""
    if name == "run_auditor" and missing_now:
      return (
          False,
          "BLOCKED (auditor prerequisite): Deliverables are still missing on"
          f" disk ({', '.join(missing_now)}). Generate the deliverables first"
          " via bash before running independent auditors.",
          "auditor_missing_deliverables",
      )

    half_turns = max(1, int(max_turns * 0.50))
    if gate_read_only:
      if name == "read_file" and isinstance(args, dict):
        resolved = path_resolver(str(args.get("path", "")))
        if (
            resolved in wrote_files
            or resolved in _VAULT_LEDGER_PATHS
        ):
          pass
        else:
          return (
              False,
              "BLOCKED (phase gate): Too many turns without advancing to"
              " solver/deliverables (or in final wrap-up). Reading raw source"
              " files, vault_search, parallel_workers, and scratch"
              " extract_*.py scripts are LOCKED until you write or update real"
              " pipeline files (`solver.py`, `build_deliverables.py`) or"
              " missing deliverables (you may still read your own written"
              " scripts or `/tmp/_ple_vault/` truth/spec/ledger files).",
              "phase_gate",
          )
      elif name in ("vault_tag", "run_auditor", "load_skill"):
        pass
      elif name == "bash" and missing_now:
        cmd = str((args or {}).get("command") or "")
        if not _GATE_ALLOW_BASH_RE.search(cmd):
          return (
              False,
              "BLOCKED (phase gate): Read-only bash probing is locked while"
              " deliverables are missing. Write `solver.py`/`build_deliverables.py`"
              " via `write_file` or execute a real Python script (`python3"
              " solver.py` / `python3 build_deliverables.py`) now.",
              "phase_gate",
          )
      elif (
          name == "parallel_workers"
          and turn_count < int(max_turns * 0.80)
          and isinstance(args, dict)
          and isinstance(args.get("tasks"), list)
          and len(args["tasks"]) > 0
          and all(
              isinstance(t, dict)
              and str(t.get("role") or "").strip().lower()
              in ("analyst", "optimizer", "engineer")
              for t in args["tasks"]
          )
      ):
        pass
      elif name in ("parallel_workers", "vault_search") or (
          name in ("write_file", "edit_file")
          and isinstance(args, dict)
          and is_scratch_extract_file(str(args.get("path", "")))
          and (scratch_scripts_written >= 1 or turn_count >= half_turns)
      ):
        rename_hint = (
            " Rename this script to a permanent pipeline file (e.g.,"
            " build_inputs.py, solver.py, or build_deliverables.py — not"
            " extract_*.py) and write/run it now."
            if name in ("write_file", "edit_file")
            else ""
        )
        return (
            False,
            "BLOCKED (phase gate): Too many turns without advancing to"
            " solver/deliverables (or in final wrap-up). read_file,"
            " vault_search, parallel_workers, and scratch extract_*.py scripts"
            " are LOCKED until you write or update real pipeline files"
            " (`inputs.json`, `build_inputs.py`, `solver.py`,"
            " `build_deliverables.py`) or missing deliverables."
            + rename_hint,
            "phase_gate",
        )

    if (
        turn_count >= half_turns
        and missing_now
        and name in ("write_file", "edit_file")
        and isinstance(args, dict)
        and is_scratch_extract_file(str(args.get("path", "")))
    ):
      return (
          False,
          f"BLOCKED (mid-run scratch lock at turn {turn_count}/{max_turns}):"
          " Throwaway extract/inspect scripts are locked past 50% turn budget"
          " while deliverables are missing. Read `/tmp/_ple_vault/docs/*.md` or"
          " write/run `solver.py` and `build_deliverables.py` directly. Rename"
          " it to a permanent pipeline script (build_inputs.py, solver.py, or"
          " build_deliverables.py) instead of extract_*.py.",
          "scratch_script_lock",
      )

    if (
        name == "write_file"
        and isinstance(args, dict)
        and not args.get("append", False)
        and last_written_hashes is not None
    ):
      resolved_w = path_resolver(str(args.get("path", "")))
      digest = hashlib.sha1(
          str(args.get("content") or "").encode("utf-8", "replace")
      ).hexdigest()
      if last_written_hashes.get(resolved_w) == (digest, False):
        return (
            False,
            f"BLOCKED (duplicate write): You already wrote these exact bytes"
            f" to {resolved_w} without executing it via bash. Run your script"
            " via bash now (e.g. `python3 solver.py && python3"
            " build_deliverables.py`) instead of rewriting the same unchanged"
            " file.",
            "duplicate_write",
        )

    sig: tuple[str, str] | None = None
    if name == "read_file" and isinstance(args, dict):
      sig = ("read_file", path_resolver(str(args.get("path", ""))))
    elif name == "bash" and isinstance(args, dict):
      sig = ("bash", " ".join(str(args.get("command", "")).split())[:200])
    elif name == "vault_search" and isinstance(args, dict):
      sig = (
          "vault_search",
          json.dumps(
              {
                  "q": args.get("query", ""),
                  "t": sorted(str(x).lower() for x in (args.get("tags") or [])),
                  "d": args.get("doc", ""),
                  "o": bool(args.get("overrides_only", False)),
              },
              sort_keys=True,
          ),
      )
    if sig is not None:
      if sum(1 for x in recent_actions if x == sig) >= 2:
        return (
            False,
            "BLOCKED (duplicate action): You already ran this exact call"
            " multiple times with no file progress in between. Stop repeating"
            " inspections and write/run your Python solver or deliverable"
            " builder now.",
            "duplicate_action",
        )
      recent_actions.append(sig)
    return True, None, None

  def pacing_notices(
      self,
      turn_count: int,
      max_turns: int,
      wrote_files: set[str],
      missing_now: list[str],
      expected: list[str],
      turns_since_write: int,
  ) -> tuple[list[str], bool | None]:
    """Computes stall/milestone notices and optional `gate_read_only` updates."""
    notices: list[str] = []
    gate_update: bool | None = None

    if turns_since_write >= STALL_GATE_TURNS:
      gate_update = True
      missing_txt = ", ".join(missing_now) if missing_now else "(deliverables)"
      notices.append(
          f"[PHASE GATE — {turns_since_write} turns with no disk"
          " progress: reading raw source files, vault_search, and"
          " parallel_workers are now LOCKED until you write or update"
          f" code/deliverables with write_file, edit_file, or bash."
          f" Missing deliverables: {missing_txt}.]"
      )
    elif turns_since_write == STALL_WARN_TURNS:
      missing_txt = (
          f" Missing deliverables: {', '.join(missing_now)}."
          if missing_now
          else ""
      )
      notices.append(
          f"[STALL WARNING — {turns_since_write} turns with no file"
          f" progress on disk:{missing_txt} Stop reading/exploring and"
          " write/run your Python solver or deliverable generator on the very"
          " next turn.]"
      )

    stage2_turn = min(16, max(7, max_turns // 4))
    deliv_turns = tuple(
        sorted({max(stage2_turn + 5, int(max_turns * f)) for f in (0.42, 0.62, 0.78)})
    )
    final_stretch_turn = max(1, int(max_turns * 0.65))
    packaging_turn = max(1, int(max_turns * 0.72))
    urgent_wrap_turn = max(1, int(max_turns * 0.80))

    if turn_count == stage2_turn:
      py_files = [
          p
          for p in wrote_files
          if p.endswith(".py")
          and not p.startswith("/tmp/")
          and not is_scratch_extract_file(p)
      ]
      if len(py_files) < 2 or missing_now:
        notices.append(
            f"[Stage-2 Checkpoint — Turn {turn_count}: Consolidate"
            " verified vault facts into `inputs.json` and run `solver.py` ->"
            " `results.json` now rather than spending turns on isolated"
            " inspections.]"
        )
    elif turn_count in deliv_turns:
      if missing_now:
        notices.append(
            f"[Checkpoint — Turn {turn_count}: Required deliverable(s)"
            f" still missing on disk: {', '.join(missing_now)}. Reuse"
            " `/tmp/_ple_vault/vault_truth.md` and `results.json` (or use"
            " `parallel_workers` for independent multi-unit/multi-file"
            " parts), write real populated deliverables with Python (Do NOT"
            " write dummy or zero-byte placeholder files), then verify and"
            " optimize them.]"
        )
      elif not expected and not wrote_files:
        notices.append(
            f"[Checkpoint — Turn {turn_count}: No files written via"
            " write_file/edit_file yet — write your first complete"
            " deliverable soon so you have time to verify and optimize it.]"
        )

    if turn_count == final_stretch_turn:
      rem_t = max(0, max_turns - turn_count)
      notices.append(
          f"[FINAL STRETCH — {rem_t} turns left: Freeze exploration."
          " Generate all remaining deliverables, run Python verification"
          " checks, and finish.]"
      )

    if (
        turn_count == packaging_turn
        and turn_count not in deliv_turns
        and missing_now
    ):
      rem_t = max(0, max_turns - turn_count)
      notices.append(
          f"[PACKAGING CHECKPOINT — Turn {turn_count}/{max_turns} ({rem_t}"
          " turns left): Write and run `build_deliverables.py` NOW to produce"
          f" {', '.join(missing_now)} so >= 10 turns remain to debug"
          " packaging errors and verify outputs.]"
      )

    if turn_count >= urgent_wrap_turn:
      if missing_now:
        gate_update = True
        notices.append(
            f"[URGENT WRAP-UP — {max(0, max_turns - turn_count)} turns"
            " left: raw source read_file, vault_search, parallel_workers, and"
            " scratch extract_*.py scripts are LOCKED until missing"
            f" deliverables are written: {', '.join(missing_now)}. Write and"
            " verify them immediately.]"
        )
      elif turns_since_write < STALL_GATE_TURNS and gate_update is None:
        gate_update = False

    return notices, gate_update
