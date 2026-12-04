"""Lifecycle guardrails: the single tool-blocking policy (focus lock + anti-loop) and pacing."""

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
    """The single tool-blocking policy of the harness.

    1. Focus lock (`gate_read_only`): engaged on a long stall or in the final stretch with
       deliverables missing; released by the next disk progress. While engaged, exploration
       (raw-source read_file, vault_search, parallel_workers, read-only bash) is refused with
       one consistent message; writing, running scripts, clause_search, vault_tag, load_skill,
       run_auditor and reading the agent's own files / vault ledgers stay open.
    2. Anti-loop guards: identical rewrite without running, the same call three times.
    3. run_auditor needs deliverables on disk.
    The workflow engine never blocks; there is no scratch-script lock.
    """
    del turn_count, max_turns, scratch_scripts_written
    if name == "run_auditor" and missing_now:
      return (
          False,
          "BLOCKED (auditor prerequisite): deliverables are still missing on"
          f" disk ({', '.join(missing_now)}). Build them first.",
          "auditor_missing_deliverables",
      )

    if gate_read_only:
      allowed = name in ("write_file", "edit_file", "vault_tag", "load_skill",
                         "run_auditor", "clause_search")
      if name == "read_file" and isinstance(args, dict):
        resolved = path_resolver(str(args.get("path", "")))
        allowed = resolved in wrote_files or resolved in _VAULT_LEDGER_PATHS
      elif name == "bash":
        cmd = str((args or {}).get("command") or "")
        allowed = bool(_GATE_ALLOW_BASH_RE.search(cmd))
      if not allowed:
        missing_txt = (f" Missing: {', '.join(missing_now)}." if missing_now else "")
        return (
            False,
            f"BLOCKED (focus lock): `{name}` is exploration, and exploration is paused until the"
            " deliverables move forward on disk." + missing_txt + " Allowed now: write_file /"
            " edit_file, bash that runs a script or writes files, clause_search for a citation,"
            " reading your own files and /tmp/_ple_vault ledgers. The lock lifts on your next"
            " file change.",
            "focus_lock",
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
            f"BLOCKED (repeat): you already wrote these exact bytes to {resolved_w}"
            " and have not run it since. Run it with bash instead of rewriting it.",
            "duplicate_write",
        )

    sig: tuple[str, str] | None = None
    if name == "read_file" and isinstance(args, dict):
      sig = ("read_file", path_resolver(str(args.get("path", ""))))
    elif name == "bash" and isinstance(args, dict):
      sig = ("bash", " ".join(str(args.get("command", "")).split())[:200])
    elif name in ("vault_search", "clause_search") and isinstance(args, dict):
      sig = (name, json.dumps({k: args.get(k) for k in sorted(args)}, sort_keys=True,
                              default=str)[:300])
    if sig is not None:
      if sum(1 for x in recent_actions if x == sig) >= 2:
        return (
            False,
            "BLOCKED (repeat): you already ran this exact call twice with no file"
            " progress in between; its result has not changed. Use what it returned.",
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
      *,
      elapsed_frac: float | None = None,
      minutes_left: float | None = None,
  ) -> tuple[list[str], bool | None]:
    """Stall and time-based milestone notices, plus focus-lock updates.

    Milestones use the fraction of wall-clock time used (`elapsed_frac`); without a deadline
    they fall back to the fraction of the turn budget. Each milestone fires once.
    """
    del wrote_files
    notices: list[str] = []
    gate_update: bool | None = None
    fired: set[str] = self.__dict__.setdefault("_milestones_fired", set())

    if turns_since_write >= STALL_GATE_TURNS:
      gate_update = True
      notices.append(
          f"[FOCUS LOCK — {turns_since_write} turns with no disk progress: exploration is"
          " paused until you change a file (write/edit, or run a script that writes)."
          + (f" Missing deliverables: {', '.join(missing_now)}." if missing_now else "") + "]"
      )
    elif turns_since_write == STALL_WARN_TURNS:
      notices.append(
          f"[STALL WARNING — {turns_since_write} turns with no file progress on disk."
          + (f" Missing: {', '.join(missing_now)}." if missing_now else "")
          + " Write or run the builder on the next turn.]"
      )

    frac = elapsed_frac
    if frac is None:
      frac = turn_count / max(1, max_turns)
    left_txt = f"~{int(minutes_left)} min left" if minutes_left is not None else (
        f"{max(0, max_turns - turn_count)} turns left")

    def once(key: str, threshold: float) -> bool:
      if frac >= threshold and key not in fired:
        fired.add(key)
        return True
      return False

    if once("half", 0.50):
      if missing_now:
        notices.append(
            f"[HALFWAY ({left_txt}) — still missing: {', '.join(missing_now)}. Build them now with"
            " best current values; refine afterwards.]")
      elif not expected and turns_since_write > 0 and frac < 0.65:
        notices.append(f"[HALFWAY ({left_txt}) — make sure the complete deliverable is on disk.]")
    if once("final", 0.65):
      notices.append(
          f"[FINAL STRETCH ({left_txt}) — stop exploring. Finish the open refinements, rebuild,"
          " run check_deliverables.py, audit.]")
    if frac >= 0.80:
      if missing_now:
        gate_update = True
        if once("urgent", 0.80):
          notices.append(
              f"[URGENT ({left_txt}) — deliverables missing: {', '.join(missing_now)}. Focus lock"
              " is on until they exist on disk.]")
      elif turns_since_write < STALL_GATE_TURNS and gate_update is None:
        gate_update = False

    return notices, gate_update
