# Copyright 2026 Google LLC
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#     http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.

"""TaskBridge server entrypoint and engineering agent orchestration loop."""

from __future__ import annotations

import asyncio
import base64
import collections
import hashlib
import json
import os
import posixpath
import re
import shlex
import sys
import time
from typing import Any

_HERE = os.path.dirname(os.path.abspath(__file__))
if _HERE not in sys.path:
  sys.path.insert(0, _HERE)

import openai
import taskbridge

from harness import checker as checker_mod
from harness import deliverables
from harness import docx_writer
from harness import fulltext
from harness import images
from harness.keeper import Keeper
from harness.stop_rule import ProgressStop
from harness import review as review_mod
from harness import reqsweep
from harness import verifier as verifier_mod
from harness.agents import (
    MCP_CATALOG,
    MCP_DIRECT,
    SUMMARY_PROMPT,
    SYSTEM,
    WORKFLOW_LEAN,
    PROGRESS_TIME_LINE,
    format_env_packages,
)
from harness.config import (
    CONTEXT_FULL,
    DIRECT_MCP_CHARS,
    EFFORT,
    FINISH_MARGIN_SEC,
    FIRST_DRAFT_FRACTION,
    FIRST_DRAFT_REPEAT_TURNS,
    FIRST_DRAFT_TURN,
    FULLTEXT_BUDGET_SEC,
    HARD_MAX_TURNS,
    HARNESS_EFFORT,
    HARNESS_TIME_BUDGET_SEC,
    KEEP_FULL_TOOL_RESULTS,
    KEEP_RECENT_RESULTS,
    LEAN,
    LEAN_BUILD_BY_TURN,
    LEAN_BUILD_EVERY,
    PROGRESS_STOP,
    REBUILD_NUDGE_TURNS,
    REBUILD_LOCK_NUDGES,
    STALE_STOP_NUDGES,
    INLINE_NUDGE_COUNT,
    REQ_REVIEW,
    BOARD_LOCK,
    REQ_SWEEP,
    STOP_BACKSTOP_TURNS,
    STOP_RULE,
    TOKEN_CEILING,
    LIGHT_THINK_TURNS,
    MAX_TOOLS,
    MAX_TURNS,
    MIN_EXTEND_SEC,
    MIN_OUTPUT,
    MODEL,
    PARALLEL_AUDIT_WORKERS,
    STALL_GATE_TURNS,
    STALL_RESCUES,
    STALL_STOP_TURNS,
    STALL_WARN_TURNS,
    TASK_MODE,
    TOOL_RESULT_CHARS,
    TURN_EXTENSION,
    TRIM_TOOL_RESULT_CHARS,
    UNREAD_KEEP,
    resolve_effort_profile,
)
from harness.guardrails import Guardrails, detect_task_mode, is_scratch_extract_file
from harness import safety_net
from harness.llm import (
    CutOff,
    LLMRuntime,
    OutOfTime,
    Reply,
    StreamBadRequest,
    StreamCut,
    is_repeating,
    is_repeating_code,
    parse_arguments,
    unique_name,
    visible,
)
from harness.skills import detect_formats, load_skill
from harness.telemetry import Telemetry
from harness.tools import (
    MCP_TOOLS,
    TOOLS,
    MCPServer,
    clip,
    inspect_python_write,
    spill_or_clip,
)
from harness.vault import VaultManager

# Backward-compatible aliases
_is_scratch_extract_file = is_scratch_extract_file
_inspect_python_write = inspect_python_write


# A 400 that is about the pictures sent (not the rest of the request).
_IMAGE_ERROR_RE = re.compile(
    r"image|vision|multimodal|multi-modal|mime|media|inline_?data|base64|image_url", re.I)


CUT_REASONING_KEEP = 4000  # chars of a cut-off reasoning carried into the retry turn
THIN_FINAL_MIN_CHARS = 1200  # minimum non-trivial final summary length before one expansion prompt
_GENERIC_MCP_SERVERS = frozenset({"apps", "default", "mcp", "tools"})
_LOCAL_MCP_GROUPS = frozenset({
    "filesystem", "file", "files", "pdf", "pdfs", "word", "docx",
    "excel", "xlsx", "powerpoint", "pptx", "bash", "shell", "python", "code",
})
_MCP_READ_TOOL_RE = re.compile(
    r"(?:^|_)(?:list|search|get|read|find|fetch|inbox|messages|events|files|"
    r"projects|issues|work_packages|documents|channels|notes)(?:_|$)",
    re.I,
)


def _mcp_app_group(tool_name: str, server_name: str) -> str:
  """Extracts the connected-app family name from an MCP tool and server name."""
  srv = (server_name or "").strip().lower()
  if srv and srv not in _GENERIC_MCP_SERVERS:
    return srv
  suffix = tool_name.split("__", 1)[1] if "__" in tool_name else tool_name
  if "_mcp_" in suffix:
    grp = suffix.split("_mcp_", 1)[0]
  else:
    grp = suffix.split("_", 1)[0]
  return (grp or srv or "mcp").strip().lower()


def cut_reasoning_note(reasoning: str, keep: int = CUT_REASONING_KEEP) -> str:
  """The end of a reasoning that hit its cap, for the retry turn (which runs without thinking).

  The cut reasoning is real work (values read off drawings, a plan); without it the retry acts
  cold. Returns "" when there is nothing to carry."""
  r = (reasoning or "").strip()
  if not r:
    return ""
  tail = r[-keep:]
  if len(r) > keep:
    nl = tail.find("\n")
    tail = "…" + (tail[nl + 1:] if 0 <= nl < 400 else tail)
  return ("\n\nYour reasoning before the cut ended like this; act on it, do not redo it:\n"
          "<<<REASONING\n" + tail + "\nREASONING>>>")


class Agent:
  """Coordinates the single-agent engineering loop, tools, vault, checks, and reviews."""

  # --- Workspace & deliverable discovery ---

  def __init__(self, session: taskbridge.Session):
    self.session = session
    # Enable vision input unless the declared model is text-only.
    self.vision = images.vision_enabled(os.environ.get("MODEL_NAME", ""))
    self.pending_images: list[dict[str, Any]] = []
    self.pictures_viewed = 0
    self.tools = [
        t for t in TOOLS
        if (self.vision or t["function"]["name"] != "view_image")
    ]
    self.mcp: dict[str, tuple[MCPServer, dict[str, Any]]] = {}
    self.app_actions = review_mod.AppActions()  # Records connected-app actions for deliverables review
    self.messages: list[dict[str, Any]] = []
    self.llm = LLMRuntime()
    self.telemetry = Telemetry(session)
    self.vault = VaultManager(session, self.telemetry)
    self.guardrails = Guardrails()
    self.finish_margin: float = FINISH_MARGIN_SEC
    self.wrote_files: set[str] = set()
    self.verified_since_last_write: bool = False
    self.turn_count: int = 0
    self.verification_passes: int = 0
    self.loop_breaks: int = 0
    self.timeout_breaks: int = 0
    self.think_caps_in_step: int = 0
    self.light_think_until: int = 0
    self._light_step: str = ""
    self.task_md_brief: str = ""
    self.last_bash_output: str = ""
    self.last_compact_fail_turn: int = -999
    self.turns_since_write: int = 0
    self.last_disk_fp: str = ""
    self.recent_actions: collections.deque[tuple[str, str]] = (
        collections.deque(maxlen=16)
    )
    self.gate_read_only: bool = False
    self._written_sizes: dict[str, int] = {}  # write_file sizes, for the shrinking-rewrite guard
    self._relock_note = ""
    self._wrote_this_turn: bool = False
    self.blocked_count: int = 0
    self.current_phase: str = "init"
    self.project_dir: str = session.workdir
    self.scratch_scripts_written: int = 0
    self.installed_packages: list[str] = []
    self.missing_packages: list[str] = []
    self._spill_seq: int = 0
    self._deliverables_present: bool = False
    self._deliverables_dirty: bool = False
    self._last_deliv_action_ok: bool = False
    self._last_inspected_deliv_fp: str = ""
    self._scripts_newer_than_deliv: bool = False
    self._last_written_hashes: dict[str, tuple[str, bool]] = {}
    self.keeper = Keeper()
    self.coverage = review_mod.CheckCoverage()  # Verifies model-written checker covers hard requirements
    self.regcov = reqsweep.RegisterCoverage()   # Tracks register coverage against normative requirements
    self.forensic_verifier = verifier_mod.ForensicVerifier()  # Bounded once-per-run tool-using verification before finish
    self.restored_turn: int = 0
    self._exit_restored: bool = False
    self.clean_workspace: bool = False
    self._trivial_task: bool = False
    self._thin_final_refused: bool = False
    self._doc_catalog: list[dict[str, Any]] = []
    self._seen_docs: set[str] = set()
    self._viewed_pdfs: set[str] = set()
    self._unread_docs_refused: bool = False
    self._seen_mcp_apps: set[str] = set()
    self._unread_apps_refused: bool = False
    self._low_time_warned: bool = False
    self.lean_build_nudged_at: int = 0
    # Time-based run length (see config: HARD_MAX_TURNS / TURN_EXTENSION).
    self.turn_budget: int = STOP_BACKSTOP_TURNS if PROGRESS_STOP else MAX_TURNS
    self.stopper = ProgressStop(TOKEN_CEILING, REBUILD_NUDGE_TURNS, STALE_STOP_NUDGES, INLINE_NUDGE_COUNT,
                                REBUILD_LOCK_NUDGES)
    self.reviewer = review_mod.RequirementsReview()
    self.done_rule = review_mod.DoneRule()
    self.build_lock = False           # Engages when board requirements remain missing
    self.still_missing: list[str] = []
    self._still_refused_at = 0
    self._deliv_fp = ""
    self._content_fp = ""      # Deliverable content digest (deliverables.deliverables_content_fingerprint)
    self._content_fp_of = ""   # Mtime fingerprint when _content_fp was computed
    self.budget_extensions: int = 0
    self.run_start_left: float | None = None
    self.first_draft_notices: int = 0
    self.last_first_draft_turn: int = -999
    self.stall_rescues: int = 0
    # Model-written deliverable checker and detected task mode
    self.task_mode: str = "calc"
    self.checker_state: dict[str, Any] = {"exists": False, "passed": False}
    self._checker_fp: str = ""
    self._checker_missing_rejected: bool = False

  @property
  def prompt_tokens(self) -> int:
    return self.llm.prompt_tokens

  @prompt_tokens.setter
  def prompt_tokens(self, val: int) -> None:
    self.llm.prompt_tokens = int(val)

  async def detect_project_dir(self) -> str:
    """Returns the task's project folder: `workdir`, or one subfolder the instruction names.

    The protocol makes `workdir` the folder relative paths resolve against, so the harness
    stays there unless `workdir` holds no top-level files and exactly one subfolder, and the
    instruction names that subfolder by absolute path (calculation packages do: "/filesystem/
    <project>/..."). A lone `input/` folder beside `output/` is not a project folder: descending
    into it would write `output/solution.py` to `input/output/solution.py`.
    """
    found = await self._single_subfolder()
    if found == self.session.workdir:
      return found
    if re.search(re.escape(found.rstrip("/")) + r"(?![\w.-])", self.session.instruction or ""):
      return found
    await self.session.log(f"project dir: staying in {self.session.workdir}"
                           f" ({found} is not named in the instruction)")
    return self.session.workdir

  async def _single_subfolder(self) -> str:
    """Returns the single nested subfolder if workdir has 0 top-level files, else workdir."""
    code = (
        "import os\n"
        f"root = {self.session.workdir!r}\n"
        "skip = {'output', 'submission', '.git', '__pycache__', 'node_modules', '.venv', 'venv'}\n"
        "files, dirs = [], []\n"
        "for name in sorted(os.listdir(root)):\n"
        "  if name.startswith('.') or name in skip:\n"
        "    continue\n"
        "  p = os.path.join(root, name)\n"
        "  if os.path.isfile(p):\n"
        "    files.append(name)\n"
        "  elif os.path.isdir(p):\n"
        "    dirs.append(name)\n"
        "if not files and len(dirs) == 1:\n"
        "  print('PROJ_DIR:' + os.path.join(root, dirs[0]))\n"
        "else:\n"
        "  print('PROJ_DIR:' + root)\n"
    )
    b64 = base64.b64encode(code.encode("utf-8")).decode("ascii")
    cmd = f"python3 -c \"import base64; exec(base64.b64decode({b64!r}).decode())\""
    try:
      res = await self.session.exec(cmd, 5)
    except taskbridge.TaskError:
      return self.session.workdir
    if res.get("exit_code") != 0:
      return self.session.workdir
    for line in reversed((res.get("output") or "").splitlines()):
      if line.startswith("PROJ_DIR:"):
        found = line[len("PROJ_DIR:") :].strip()
        return found or self.session.workdir
    return self.session.workdir

  def expected_deliverables(self) -> list[str]:
    """Extracts expected deliverable file paths referenced in the task prompt."""
    # Relative names resolve where the model's own relative paths do (`project_dir`): the
    # protocol's workdir, or the project subfolder an instruction names and writes relative to.
    return self.guardrails.expected_deliverables(
        self.session.instruction or "", self.project_dir)

  async def missing_deliverables(self) -> list[str]:
    """Returns expected deliverable paths that are missing or zero-byte."""
    missing = await self.guardrails.missing_deliverables(
        self.session, self.session.instruction or "", self.project_dir
    )
    self.last_missing = list(missing)
    return missing

  def deliverables_block(self) -> str:
    """The deliverable list the graders' final message should always carry."""
    expected = self.expected_deliverables()
    missing = set(getattr(self, "last_missing", expected))
    if expected:
      rows = [f"- {p}" + (" (missing)" if p in missing else "") for p in expected]
    else:
      rows = [f"- {p}" for p in sorted(getattr(self, "wrote_files", ()) or ())
              if str(p).startswith("/") and not str(p).startswith("/tmp/")][:15]
    return "Deliverables:\n" + "\n".join(rows) if rows else ""

  def final_answer(self, text: str = "") -> str:
    """The model's answer, with the deliverable list appended when it does not name them all.

    With no answer (a timeout, crash or cancel), the latest substantial summary the model wrote
    stands in for it, so the graders never get a stray mid-run sentence or nothing at all.
    """
    body = (text or "").strip() or getattr(self, "summary_text", "")
    block = self.deliverables_block()
    named = all(posixpath.basename(p) in body for p in self.expected_deliverables())
    if block and not (body and named and self.expected_deliverables()):
      body = f"{body}\n\n{block}" if body else block
    return body or "(no summary was written)"

  async def closing_message(self, text: str = "") -> str:
    """`final_answer` after re-checking the deliverables (packaging may have just built them)."""
    try:
      await self.missing_deliverables()
    except Exception:
      pass
    return self.final_answer(text)

  def note_text(self, text: str) -> None:
    """Keeps the latest substantial model text and refreshes the fallback final message."""
    if len(text) >= 200 or not getattr(self, "summary_text", ""):
      self.summary_text = text.strip()
    self.session.final_message = self.final_answer()

  # --- Main orchestration loop ---

  async def run(self) -> str:
    """Runs the main engineering tool-calling loop until completion."""
    mcp = await self.connect_mcp()
    left = self.session.time_left()
    self.run_start_left = left
    self.finish_margin = (
        FINISH_MARGIN_SEC
        if left is None
        else min(FINISH_MARGIN_SEC, max(left, 0) / 4)
    )
    self.project_dir = await self.detect_project_dir()
    # Deliverables that already exist now (a stub to replace) count as missing until they change.
    await self.guardrails.record_baseline(self.session, self.expected_deliverables())
    await self.session.log(f"deliverables: {json.dumps(self.expected_deliverables())[:400]}")
    audit_brief = ""
    if PARALLEL_AUDIT_WORKERS > 0 and (left is None or left > 900):
      (
          audit_brief,
          self.installed_packages,
          self.missing_packages,
          self.task_md_brief,
      ) = await self.vault.parallel_audit(
          self.llm,
          self.finish_margin,
          self.expected_deliverables(),
          self.remedy,
      )
    ft_res = await fulltext.build_fulltext(self.session, FULLTEXT_BUDGET_SEC)
    await self.session.log(f"fulltext: {json.dumps(ft_res)[:300]}")
    await self.telemetry.emit("fulltext", **{k: v for k, v in ft_res.items() if k != "error"},
                              error=ft_res.get("error", ""))
    self.task_mode = TASK_MODE if TASK_MODE in ("calc", "document") else detect_task_mode(
        self.expected_deliverables(), self.session.instruction or "", len(self.mcp))
    self.clean_workspace = (
        self.task_mode == "document"
        or bool(self.mcp)
        or any(p.endswith("/") for p in self.expected_deliverables())
    )
    self._trivial_task = (
        len((self.session.instruction or "").strip()) < 400
        and not self.mcp
        and not ft_res.get("docs")
    )
    self._doc_catalog = [
        d for d in (ft_res.get("doc_catalog") or [])
        if isinstance(d, dict) and d.get("id")
    ]
    await self.session.log(f"task mode: {self.task_mode}" + (" (clean workspace)" if self.clean_workspace else ""))
    initial_user = self.session.instruction
    if audit_brief:
      initial_user = f"{initial_user}\n\n{audit_brief}"
    if ft_res.get("not_indexed_count"):
      listed = ft_res.get("not_indexed") or []
      more = ft_res["not_indexed_count"] - len(listed)
      initial_user += (
          f"\n\n[Files not in the text index: {ft_res['not_indexed_count']}"
          f" ({ft_res.get('images', 0)} images). Open them with view_image (images, drawing"
          " sheets, PDF pages) or bash: " + ", ".join(listed)
          + (f", and {more} more in /tmp/_ple_vault/fulltext/NOT_INDEXED.txt" if more > 0 else "")
          + "]")
    drawing_pdfs = [p for p in (ft_res.get("drawing_pdfs") or []) if isinstance(p, str)]
    if drawing_pdfs:
      initial_user += (
          f"\n\n[Drawing/plan PDFs detected ({len(drawing_pdfs)}): "
          + ", ".join(drawing_pdfs[:20])
          + ". Text extraction captures only title-block text on CAD/drawing sheets"
          " — inspect relevant sheets with view_image (and zoom with region) to read"
          " geometry, elevations, sections, and callouts.]")
    dossier_lines = [ln for ln in (ft_res.get("dossier_lines") or []) if isinstance(ln, str)]
    if len(dossier_lines) >= 3:
      initial_user += (
          f"\n\n[PROJECT RECORD DOSSIER — {len(self._doc_catalog)} indexed files"
          " (full catalog at /tmp/_ple_vault/DOSSIER.md). Scan all folders before"
          " drafting; open any relevant document via clause_search or"
          " /tmp/_ple_vault/fulltext/<id>.txt:\n"
          + "\n".join(dossier_lines)
          + "]")
    if REQ_SWEEP and not ft_res.get("error"):  # Extract normative requirements at turn 0
      rq_res = await reqsweep.build_requirements(self.session)
      await self.telemetry.emit("req_sweep", count=rq_res.get("count", 0), docs=rq_res.get("docs", 0))
      initial_user += reqsweep.intro_line(rq_res)
      if not rq_res.get("count"):
        self.regcov.available = False
      if (not self._trivial_task
          and reqsweep.wants_register(self.session.instruction or "", self.expected_deliverables())):
        try:
          pr_res = await reqsweep.extract_project_requirements(
              self.session, self.llm, self.session.instruction or "", self.expected_deliverables()
          )
        except Exception:  # pylint: disable=broad-except
          pr_res = {}
        if pr_res.get("ok"):
          await self.telemetry.emit(
              "req_extract", chars=pr_res.get("chars", 0), docs=pr_res.get("docs", 0)
          )
          initial_user += reqsweep.project_req_intro_line(pr_res)
    else:
      self.regcov.available = False
    for fmt_skill in detect_formats(f"{self.session.instruction or ''}\n"
                                    + "\n".join(self.expected_deliverables())):
      body = load_skill(fmt_skill)
      if not body.startswith("error:"):
        initial_user += f"\n\n[FORMAT SKILL: `{fmt_skill}`]\n{body}"
        await self.session.log(f"lean: format skill {fmt_skill} added to the task message")

    env_pkg_text = format_env_packages(
        self.installed_packages, self.missing_packages
    )
    system_text = SYSTEM.format(
        workdir=self.project_dir,
        mcp=mcp,
        minutes=int(left / 60) if left else "unlimited",
        env_packages=env_pkg_text,
        image_tools=", view_image" if self.vision else "",
        workflow_block=WORKFLOW_LEAN,
    )
    if PROGRESS_STOP:
      system_text = re.sub(r"^- You have about .* minutes in total\..*$",
                           lambda _: PROGRESS_TIME_LINE, system_text, count=1, flags=re.M)
    if self.clean_workspace:
      system_text += (
          f"\n- Workspace hygiene: this workspace is graded as a whole. Put"
          f" `check_deliverables.py` in `{checker_mod.CLEAN_CHECKER_PATH}` and keep helper"
          " scripts or temporary notes under `/tmp/_ple_work/`; write only the requested"
          f" final deliverables in `{self.project_dir}`."
      )
    self.messages = [
        {"role": "system", "content": system_text},
        {"role": "user", "content": initial_user},
    ]
    self.last_disk_fp = await self.guardrails.workspace_fingerprint(
        self.session, self.project_dir, self.last_disk_fp
    )
    await self.telemetry.emit(
        "run_start",
        effort=HARNESS_EFFORT,
        reasoning=EFFORT,
        max_turns=MAX_TURNS,
        hard_max_turns=HARD_MAX_TURNS,
        stall_warn=STALL_WARN_TURNS,
        stall_gate=STALL_GATE_TURNS,
        stall_stop=STALL_STOP_TURNS,
        model=MODEL,
        expected=self.expected_deliverables(),
        task_mode=self.task_mode,
        harness_mode="lean",
        stop_rule=STOP_RULE,
        token_ceiling=TOKEN_CEILING if PROGRESS_STOP else 0,
    )

    nudges, head, force_no_think_next = 0, "", False
    self.session.final_message = self.final_answer(getattr(self, "summary_text", ""))
    while True:
      self.turn_count += 1
      self._wrote_this_turn = False
      if (
          self.turn_count > self.turn_budget
          and not await self.extend_turn_budget()
      ):
        await self.session.log(f"stop: reached turn budget ({self.turn_budget})")
        await self.telemetry.emit(
            "stop",
            reason="max_turns",
            turn=min(self.turn_count, self.turn_budget),
            phase=self.current_phase,
            wrote_count=len(self.wrote_files),
            turns_since_write=self.turns_since_write,
        )
        return await self.finish(f"Reached the {self.turn_budget}-turn budget.")
      left = self.session.time_left()
      if left is not None and left < self.finish_margin:
        await self.telemetry.emit(
            "stop",
            reason="time_limit",
            turn=self.turn_count,
            phase=self.current_phase,
            wrote_count=len(self.wrote_files),
            turns_since_write=self.turns_since_write,
        )
        return await self.finish("Time is almost up.")
      use_no_think_turn = force_no_think_next
      force_no_think_next = False
      self.llm.light_think = self.turn_count <= self.light_think_until
      if use_no_think_turn:
        await self.session.log(
            f"turn {self.turn_count}: retrying with enable_thinking=False"
            " after length truncation"
        )
      try:
        reply = await self.complete_main(
            head=head, no_think=use_no_think_turn)
      except OutOfTime:
        await self.telemetry.emit(
            "stop",
            reason="out_of_time",
            turn=self.turn_count,
            phase=self.current_phase,
            wrote_count=len(self.wrote_files),
            turns_since_write=self.turns_since_write,
        )
        return await self.finish(
            "Time is almost up, and the model is not answering."
        )
      except CutOff:
        await self.telemetry.emit(
            "stop",
            reason="cut_off",
            turn=self.turn_count,
            phase=self.current_phase,
            wrote_count=len(self.wrote_files),
            turns_since_write=self.turns_since_write,
        )
        return await self.finish("Time is almost up.")
      except openai.APITimeoutError as exc:
        self.timeout_breaks += 1
        await self.note_think_cap("timeout")
        await self.session.log(
            f"timeout: model call timed out after retries"
            f" (break #{self.timeout_breaks}): {str(exc)[:200]}"
        )
        if self.timeout_breaks >= 3:
          await self.telemetry.emit(
              "stop",
              reason="timeout_loop",
              turn=self.turn_count,
              phase=self.current_phase,
              wrote_count=len(self.wrote_files),
              turns_since_write=self.turns_since_write,
          )
          return await self.finish(
              "Repeated model call timeouts; summarizing current deliverables."
          )
        if self.messages and self.messages[-1]["role"] == "user":
          self.messages.append({
              "role": "assistant",
              "content": "Switching to a concise tool call after timeout.",
          })
        self.messages.append({
            "role": "user",
            "content": (
                "Your previous model call timed out before completing (often"
                " caused by outputting an oversized tool argument such as raw"
                " base64 or a huge monolithic script in one turn). Do NOT"
                " output raw base64 or huge blobs in tool arguments — for MCP"
                " file uploads/attachments pass \"@file_base64:/path/to/file\""
                " (or \"@file_text:/path/to/file\") and the harness will read"
                " and encode the file for you, or split large writes into"
                " smaller steps. Make one concise tool call now."
            ),
        })
        continue

      if reply.finish == "repetition_loop":
        self.loop_breaks += 1
        await self.note_think_cap(reply.finish)
        await self.session.log(
            f"loop: cut off repetitive reply ({len(reply.text)} text /"
            f" {len(reply.reasoning)} reasoning chars, break #{self.loop_breaks})"
        )
        if self.loop_breaks >= 5:
          return await self.closing_message()
        if (
            self.loop_breaks >= 2
            and len(self.messages) > 12
            and self.prompt_tokens > int(self.llm.compact_at() * 0.65)
        ):
          await self.compact(force=True)
        if self.messages and self.messages[-1]["role"] == "user":
          self.messages.append({
              "role": "assistant",
              "content": "Stopping repetition and switching to a direct tool call.",
          })
        self.messages.append({
            "role": "user",
            "content": (
                "Your previous reply entered a repetition loop (in text or tool"
                " arguments) and was cut off without executing. Do not write a"
                " huge monolithic script in one turn — split work into smaller"
                " modular parts, and make ONE clean tool call now."
            ),
        })
        continue

      arguments = [parse_arguments(call) for call in reply.calls.values()]
      msg = reply.message()
      if msg.get("content") or msg.get("tool_calls"):
        self.messages.append(msg)
      text = visible(head + reply.text)
      if text:
        self.note_text(text)

      if not reply.calls:
        if (
            not visible(reply.text)
            and reply.finish in ("length", "reasoning_cap")
            and nudges < 3
        ):
          nudges += 1
          force_no_think_next = True
          await self.note_think_cap(reply.finish)
          await self.session.log(
              f"turn {self.turn_count}: hit {reply.finish}"
              f" ({self.llm.max_output} max_output / {len(reply.reasoning)}"
              " reasoning chars); flipping next turn to enable_thinking=False"
          )
          if self.messages and self.messages[-1]["role"] == "user":
            self.messages.append({
                "role": "assistant",
                "content": (
                    "Switching to a direct tool call with thinking disabled."
                ),
            })
          self.messages.append({
              "role": "user",
              "content": (
                  f"Your reply hit the {self.llm.max_output}-token limit inside"
                  " internal reasoning without calling any tool. Thinking is"
                  " disabled for this retry turn — immediately emit ONE"
                  " concrete tool call (`write_file`, `edit_file`, or `bash`)"
                  " now (split large writes into smaller parts if needed)."
              ) + cut_reasoning_note(reply.reasoning),
          })
          continue
        if visible(reply.text) and reply.finish == "length":
          nudges, head = 0, head + reply.text
          self.messages.append({
              "role": "user",
              "content": (
                  f"Your reply was cut off at the {self.llm.max_output}-token"
                  " output limit. Continue where it stopped, and put long"
                  " content in files with write_file rather than in a reply."
              ),
          })
          continue
        if visible(reply.text) or nudges >= 2:
          stale_msg = self.stopper.finish_gate(self.turn_count) if PROGRESS_STOP else ""
          if stale_msg:
            nudges = 0
            await self.telemetry.emit("finish_gate_stale", turn=self.turn_count,
                                      built_turn=self.stopper.built_turn)
            self.messages.append({"role": "user", "content": stale_msg})
            continue
          if (self.still_missing and self.reviewer.board_turn
              and self._still_refused_at != self.reviewer.board_turn):
            self._still_refused_at = self.reviewer.board_turn
            nudges = 0
            await self.telemetry.emit("still_missing_refusal", turn=self.turn_count,
                                      items=len(self.still_missing))
            self.messages.append({"role": "user", "content": review_mod.still_missing_message(
                self.still_missing, self.turn_count).replace(
                    "[STILL MISSING", "[FINISH REFUSED — STILL MISSING", 1)})
            continue
          accepted, feedback = await deliverables.run_pre_finish_review(
              self, text, left
          )
          if not accepted and feedback:
            nudges = 0
            self.messages.append({"role": "user", "content": feedback})
            continue
          unread_msg = self.unread_docs_refusal(left)
          if unread_msg:
            nudges = 0
            await self.telemetry.emit(
                "finish_gate_unread_docs",
                turn=self.turn_count,
                seen=len(self._seen_docs),
                total=len(self._doc_catalog),
            )
            self.messages.append({"role": "user", "content": unread_msg})
            continue
          apps_msg = self.unread_apps_refusal(left)
          if apps_msg:
            nudges = 0
            await self.telemetry.emit(
                "finish_gate_unread_apps",
                turn=self.turn_count,
                seen=len(self._seen_mcp_apps),
            )
            self.messages.append({"role": "user", "content": apps_msg})
            continue
          if REQ_REVIEW and not self._trivial_task and not await self.missing_deliverables():
            exp_now = self.expected_deliverables()
            fp_now = await deliverables.deliverables_fingerprint(self.session, exp_now)
            fv_msg = await self.forensic_verifier.finish_gate(self, exp_now, fp_now, left)
            if fv_msg:
              nudges = 0
              self.done_rule.reset()  # independent verifier found source-backed defects: fix before finishing
              self.messages.append({"role": "user", "content": fv_msg})
              continue
            review_msg = await self.reviewer.finish_gate(self, exp_now, fp_now)
            if review_msg:
              nudges = 0
              self.done_rule.reset()  # the finish review found gaps: not done after all
              self.messages.append({"role": "user", "content": review_msg})
              continue
          thin_msg = self.thin_final_refusal(text, left)
          if thin_msg:
            nudges = 0
            await self.telemetry.emit(
                "finish_gate_thin_final",
                turn=self.turn_count,
                chars=len((text or "").strip()),
            )
            self.messages.append({"role": "user", "content": thin_msg})
            continue
          await self.telemetry.emit(
              "stop",
              reason="complete",
              turn=self.turn_count,
              phase="done",
              wrote_count=len(self.wrote_files),
              turns_since_write=self.turns_since_write,
          )
          return await self.closing_message(text)
        nudges += 1
        self.messages.append({
            "role": "user",
            "content": (
                "Continue the task using tools (`bash`, `read_file`,"
                " `write_file`); when it is done and verified on disk, answer"
                " with your summary of the deliverables."
            ),
        })
        continue

      nudges, head, force_no_think_next = 0, "", False
      self.loop_breaks = 0
      self._last_deliv_action_ok = False
      missing_now = await self.missing_deliverables()
      for call, args in zip(reply.calls.values(), arguments):
        result = (
            await self.run_tool(call["name"], args, missing_now=missing_now)
            if isinstance(args, dict)
            else args
        )
        if isinstance(args, dict):
          self._note_doc_access(call["name"], args, result)
        if reply.finish == "length" and isinstance(args, str):
          force_no_think_next = True
          result += (
              f" Your reply hit the {self.llm.max_output}-token output limit;"
              " thinking will be disabled on the next turn so you can emit"
              " the tool call cleanly (or write large files in parts)."
          )
        self.messages.append(
            {"role": "tool", "tool_call_id": call["id"], "content": result}
        )

      if self._wrote_this_turn:
        self.turns_since_write = 0
        self.gate_read_only = False
      else:
        self.turns_since_write += 1
        if self.turns_since_write >= STALL_WARN_TURNS:
          fp = await self.guardrails.workspace_fingerprint(
              self.session, self.project_dir, self.last_disk_fp
          )
          if fp and fp != self.last_disk_fp:
            self.last_disk_fp = fp
            self.turns_since_write = 0
            self.gate_read_only = False
            self.recent_actions.clear()

      left = self.session.time_left()
      if PROGRESS_STOP:  # no turn or time pacing: tokens and progress only
        budget = self.stopper.turn_note(self.turn_count, None, self.llm)
      else:
        budget = f"Turn {self.turn_count}/{self.turn_budget}"
        if left is not None:
          budget += f" | {int(left // 60)} min left"
      self.messages[-1]["content"] += f"\n[{budget}]"
      if (
          PROGRESS_STOP
          and left is not None
          and left < self.finish_margin + 300
          and not self._low_time_warned
      ):
        self._low_time_warned = True
        self.messages[-1]["content"] += (
            "\n[TIME LOW — ~5 min remaining: finalize your build scripts, run"
            " your deliverable checker, verify outputs on disk, and finish cleanly.]"
        )
      missing_now = await self.missing_deliverables()
      expected = self.expected_deliverables()
      if self.build_lock and not missing_now:
        self.build_lock = False
        await self.telemetry.emit("build_lock_lifted", turn=self.turn_count)
        self.messages[-1]["content"] += (
            "\n[BUILD LOCK LIFTED — every deliverable exists on disk now. Reading is open again; refine"
            " the deliverables against the requirements.]")
      if (LEAN and missing_now and self.turn_count >= LEAN_BUILD_BY_TURN
          and (not self.lean_build_nudged_at
               or self.turn_count - self.lean_build_nudged_at >= LEAN_BUILD_EVERY)):
        self.lean_build_nudged_at = self.turn_count
        await self.telemetry.emit("build_nudge", turn=self.turn_count, missing=len(missing_now))
        self.messages[-1]["content"] += (
            f"\n[BUILD NOW — turn {self.turn_count}, and these deliverables do not exist yet: "
            + ", ".join(missing_now[:8]) + ". You have read enough for a first version: write the"
            " build script and run it now, so every deliverable exists with your best current"
            " values. Read further only for a specific gap, after they all exist.]")
      if expected and not missing_now:
        deliv_fp = await deliverables.deliverables_fingerprint(self.session, expected)
        self._deliv_fp = deliv_fp
        if PROGRESS_STOP and deliv_fp and deliv_fp != self._content_fp_of:
          # rebuild progress is judged on content: re-running an unchanged builder only moves
          # timestamps and random ids, and must not count as a rebuild (nor lift the lock)
          prev_content = self._content_fp
          self._content_fp = (await deliverables.deliverables_content_fingerprint(self.session, expected)
                              or deliv_fp)
          self._content_fp_of = deliv_fp
          if prev_content and self._content_fp == prev_content:
            await self.telemetry.emit("rebuild_same_content", turn=self.turn_count,
                                      locked=self.stopper.rebuild_locked())
            if self.stopper.rebuild_locked():
              self._relock_note = (
                  "[REBUILD LOCK STAYS ON — that rebuild produced the same deliverables as before;"
                  " only timestamps and generated ids changed. Put your newer results into the"
                  " builder (edit_file), then run it.]")
        self.stopper.note_deliverables(self.turn_count, self._content_fp or deliv_fp)
        deliv_changed = bool(deliv_fp) and (
            deliv_fp != self._last_inspected_deliv_fp
        )
        should_inspect = (not self._deliverables_present) or deliv_changed
        self._deliverables_present = True
        if deliv_changed:
          self._deliverables_dirty = True
        if should_inspect:
          self._last_inspected_deliv_fp = deliv_fp
          self._scripts_newer_than_deliv = False
          defects, deliv_summary = await deliverables.inspect_deliverables(
              self.session, expected, self.missing_deliverables
          )
          if defects:
            await self.telemetry.emit(
                "verify",
                turn=self.turn_count,
                defects=len(defects),
                qa_flagged=False,
                script_flagged=False,
            )
            self.messages[-1]["content"] += (
                "\n[PROGRAMMATIC DELIVERABLE CHECK — DEFECTS FOUND:\n"
                + "\n".join(f"- {d}" for d in defects[:12])
                + "\nFix these defects in your scripts, verify every schema"
                " detail verbatim against `/tmp/_ple_vault/TASK_SPEC.md`,"
                " EXECUTE them via bash to rebuild the deliverable(s), and"
                " confirm the new output passes.]"
            )
          elif deliv_summary:
            self.messages[-1]["content"] += (
                "\n[PROGRAMMATIC DELIVERABLE CHECK — Structural check passed:\n"
                + deliv_summary[:1500]
                + "\nVerify all exact schemas, units, and constraints against"
                " `/tmp/_ple_vault/TASK_SPEC.md`.]"
            )
      checker_note = await self.maybe_run_checker(expected)
      if checker_note:
        self.messages[-1]["content"] += f"\n{checker_note}"
      if self._relock_note:
        self.messages[-1]["content"] += f"\n{self._relock_note}"
        self._relock_note = ""
      if PROGRESS_STOP:
        self.stopper.count_inline(list(reply.calls.values()))
        action, msg = self.stopper.after_turn(self.turn_count, self.llm,
                                              bool(expected) and not missing_now)
        if action == "note":
          if "REBUILD OR FINISH" in msg:
            await self.telemetry.emit("rebuild_nudge", turn=self.turn_count,
                                      built_turn=self.stopper.built_turn, nudge=self.stopper.nudges,
                                      locked=self.stopper.rebuild_locked())
          if "SAVE YOUR CALCULATIONS" in msg:
            await self.telemetry.emit("inline_nudge", turn=self.turn_count,
                                      inline=self.stopper.inline_since_build)
          if (
              "[TOKENS —" in msg
              and REQ_REVIEW
              and not self._trivial_task
              and not missing_now
              and not self.forensic_verifier.ran
          ):
            fp_now = await deliverables.deliverables_fingerprint(self.session, expected)
            fv_msg = await self.forensic_verifier.finish_gate(self, expected, fp_now, left)
            if fv_msg:
              self.done_rule.reset()
              msg += "\n\n" + fv_msg
          # Append as a standalone user message so the model reliably sees the directive.
          self.messages.append({"role": "user", "content": msg})
        elif action:
          await self.session.log(f"stop: {msg}")
          await self.telemetry.emit(
              "stop", reason="token_ceiling" if action == "stop_tokens" else "stale",
              turn=self.turn_count, phase=self.current_phase, wrote_count=len(self.wrote_files),
              turns_since_write=self.turns_since_write, tokens=self.stopper.tokens(self.llm),
              built_turn=self.stopper.built_turn)
          return await self.finish(msg)
      if (REQ_REVIEW and not self._trivial_task and expected and not missing_now
          and self.reviewer.due(self.turn_count, self._deliv_fp)):
        gaps = await self.reviewer.run(self, expected, "build", self._deliv_fp)
        if gaps:  # its own message, like the stop rule's requests
          self.messages.append({"role": "user",
                                "content": review_mod.message(gaps, self.turn_count, closing=False)})
      elif expected and not self._trivial_task and self.reviewer.board_due(self.turn_count):
        board = await self.reviewer.board(self, expected)
        if board:
          done_msg = self.done_rule.after_board(
              self.turn_count, self.reviewer.board_items, self._content_fp or self._deliv_fp,
              self.checks_ok(missing_now))
          if done_msg:
            await self.telemetry.emit("done_signal", turn=self.turn_count,
                                      items=len(self.reviewer.board_items))
          extra = await self.binding_board(missing_now)
          reg = await self.regcov.maybe(self, expected)
          self.messages.append({"role": "user", "content": board + "".join(
              "\n" + m for m in (extra, reg, done_msg) if m)})
      if self.done_rule.stop_due(self.turn_count):
        fp_now = self._content_fp or self._deliv_fp
        if missing_now or fp_now != self.done_rule.done_fp:
          # changed since the done board (or lost a file): score it again before stopping
          board = await self.reviewer.board(self, expected) if expected and not missing_now else ""
          self.done_rule.after_board(self.turn_count, self.reviewer.board_items if board else [],
                                     fp_now, self.checks_ok(missing_now))
          if board and not self.done_rule.done_turn:
            self.messages.append({"role": "user", "content": board})
        if self.done_rule.done_turn:
          await self.session.log(f"stop: done (board all met since turn {self.done_rule.done_turn})")
          await self.telemetry.emit(
              "stop", reason="done", turn=self.turn_count, phase=self.current_phase,
              wrote_count=len(self.wrote_files), turns_since_write=self.turns_since_write,
              done_turn=self.done_rule.done_turn)
          return await self.finish(
              f"The progress board found every requirement met at turn {self.done_rule.done_turn}"
              f" and the {self.done_rule.grace} turns for a last pass are over.")
      self.current_phase = self.guardrails.infer_phase(
          self.turn_count,
          self.wrote_files,
          missing_now,
          expected,
          False,
          False,
          self.verification_passes,
      )

      if (
          self.turns_since_write >= STALL_STOP_TURNS
          and self.stall_rescue(left, missing_now)
      ):
        pass
      elif (
          self.turns_since_write >= STALL_STOP_TURNS
          and not expected
          and left is not None
          and left > self.finish_margin + 120
      ):
        self.turns_since_write = STALL_GATE_TURNS
        await self.session.log("stall_stop skipped (no deliverable path detected)")
      elif self.turns_since_write >= STALL_STOP_TURNS:
        await self.session.log(
            f"stop: stalled {self.turns_since_write} turns with no disk"
            " progress"
        )
        await self.telemetry.emit(
            "turn_end",
            turn=self.turn_count,
            phase=self.current_phase,
            workflow_step="direct",
            tools=[c["name"] for c in reply.calls.values()],
            wrote_this_turn=self._wrote_this_turn,
            wrote_count=len(self.wrote_files),
            turns_since_write=self.turns_since_write,
            gate_read_only=self.gate_read_only,
            prompt_tokens=self.prompt_tokens,
            missing_deliverables=missing_now,
            blocked_count=self.blocked_count,
        )
        await self.telemetry.emit(
            "stop",
            reason="stall_stop",
            turn=self.turn_count,
            phase=self.current_phase,
            wrote_count=len(self.wrote_files),
            turns_since_write=self.turns_since_write,
        )
        return await self.finish(
            f"Stopped after {self.turns_since_write} consecutive turns with no"
            " file progress on disk."
        )

      notices, gate_update = self.guardrails.pacing_notices(
          self.turn_count,
          self.turn_budget,
          self.wrote_files,
          missing_now,
          self.expected_deliverables(),
          self.turns_since_write,
          elapsed_frac=(
              0.0 if PROGRESS_STOP  # no halfway / final-stretch milestones under the progress rule
              else None if (left is None or not self.run_start_left)
              else max(0.0, 1.0 - left / self.run_start_left)
          ),
          minutes_left=None if (left is None or PROGRESS_STOP) else left / 60,
      )
      if gate_update is not None:
        if gate_update and not self.gate_read_only:
          await self.session.log(
              f"gate: activated focus lock (turns_since_write={self.turns_since_write},"
              f" turn={self.turn_count})"
          )
        self.gate_read_only = gate_update
      for notice in notices:
        self.messages[-1]["content"] += f"\n{notice}"
      draft_notice = self.first_draft_notice(left, missing_now, expected)
      if draft_notice:
        self.messages[-1]["content"] += f"\n{draft_notice}"

      await self.telemetry.emit(
          "turn_end",
          turn=self.turn_count,
          phase=self.current_phase,
          workflow_step="direct",
          tools=[c["name"] for c in reply.calls.values()],
          wrote_this_turn=self._wrote_this_turn,
          wrote_count=len(self.wrote_files),
          turns_since_write=self.turns_since_write,
          gate_read_only=self.gate_read_only,
          prompt_tokens=self.prompt_tokens,
          missing_deliverables=missing_now,
          blocked_count=self.blocked_count,
      )
      if (
          # Trims only pay off without a provider prefix cache. With one, each trim makes the
          # next call resend the whole prompt at full price (about 9x the cached rate) to save a
          # few thousand cached tokens per later call; compaction at compact_at() bounds the size.
          not self.llm.prefix_cache_active()
          and (
              (self.turn_count >= 20 and self.turn_count % 20 == 0)
              or self.prompt_tokens > int(self.llm.compact_at() * 0.85)
          )
      ):
        trimmed = self.trim_old_tool_outputs()
        if trimmed:
          self.prompt_tokens = min(
              self.prompt_tokens, self.estimate_prompt_tokens()
          )
      if self.prompt_tokens > self.llm.compact_at():
        await self.compact()

  # --- Deliverable checks, progress boards, and pacing ---

  async def clause_search(self, **kwargs: Any) -> str:
    """Full-text clause search over every project document (see harness/fulltext.py)."""
    allowed = {"query", "doc", "outline", "include_superseded", "limit"}
    return await fulltext.clause_search(
        self.session, **{k: v for k, v in kwargs.items() if k in allowed})

  def checker_file(self) -> str:
    return checker_mod.checker_path(self.project_dir, clean_workspace=self.clean_workspace)

  async def maybe_run_checker(self, expected: list[str], *, force: bool = False) -> str:
    """Runs check_deliverables.py when it or the deliverables changed; returns a note."""
    cfile = self.checker_file()
    fp = await checker_mod.inputs_fingerprint(self.session, self.project_dir, expected, checker_file=cfile)
    if not force and fp and fp == self._checker_fp:
      return ""
    self._checker_fp = fp
    res = await checker_mod.run_checker(self.session, self.project_dir, checker_file=cfile)
    fmt = await checker_mod.format_problems(self.session, expected)
    if fmt:
      if not res.get("exists"):  # no model-written checker: the format check stands alone
        res = {"exists": True, "format_only": True, "passed": True, "exit_code": None,
               "output": "", "fails": [], "path": res.get("path")}
      res = checker_mod.apply_format_problems(res, fmt)
      await self.telemetry.emit("format_check", turn=self.turn_count, files=len(fmt),
                                first=next(iter(fmt.values()))[0][:200])
      if PROGRESS_STOP and self.stopper.relock(self._content_fp or self._deliv_fp):
        await self.telemetry.emit("rebuild_relock", turn=self.turn_count)
        self._relock_note = (
            "[REBUILD LOCK STAYS ON — the rebuild that changed the deliverables added placeholder or"
            " malformed content (see the format check). A rebuild from your real results, with every"
            " file complete, lifts the lock.]")
    prev = self.checker_state
    self.checker_state = res
    if not res.get("exists"):
      # Even without a model-written checker, snapshot complete deliverables once they pass format
      # checks so a later destructive rewrite can be detected and restored at exit.
      if expected and not await self.missing_deliverables():
        warn = await self.keeper.after_check(self, expected, True)
        return warn
      return ""
    await self.telemetry.emit(
        "checker", turn=self.turn_count, passed=bool(res.get("passed")),
        exit_code=res.get("exit_code"), fails=len(res.get("fails") or []))
    await self.session.log(
        f"checker: {'PASS' if res.get('passed') else 'FAIL'} exit={res.get('exit_code')}"
        f" fails={len(res.get('fails') or [])}")
    warn = await self.keeper.after_check(self, expected, bool(res.get("passed")))
    cov = ""
    if self.coverage.due(res, bool((prev or {}).get("passed"))):
      cov = await self.coverage.run(self, res)
      cov = ("\n" + cov) if cov else ""
    if res.get("passed") and prev.get("passed") and not force:
      return warn + cov
    return checker_mod.format_result(res) + warn + cov

  async def package_safety_net(self, reason: str) -> list[dict[str, Any]]:
    """Builds or refreshes zip deliverables from the files beside them; never raises."""
    try:
      results = await safety_net.package_deliverables(
          self.session, self.expected_deliverables(), reason=reason
      )
      if results:
        await self.telemetry.emit(
            "safety_net",
            reason=reason,
            turn=self.turn_count,
            actions=[r.get("action") for r in results],
        )
      return results
    except Exception as exc:  # pylint: disable=broad-except
      try:
        await self.session.log(f"safety_net[{reason}]: failed: {exc!r}"[:400])
      except Exception:  # pylint: disable=broad-except
        pass
      return []

  async def extend_turn_budget(self) -> bool:
    """Extends the turn budget while the task's time limit leaves room to work.

    Returns:
      True if the budget was extended and the run should continue.
    """
    if PROGRESS_STOP:  # the backstop is a safety net, not a budget to extend
      return False
    left = self.session.time_left()
    if left is None:  # no deadline: keep the fixed budget so the run ends
      return False
    if left < self.finish_margin + MIN_EXTEND_SEC:
      return False
    reason = await self.extension_reason()
    if not reason:
      await self.session.log(
          f"budget: not extending at turn {self.turn_count}: deliverables are on disk, the"
          " checker passes and no critical/major audit finding is open")
      await self.telemetry.emit("budget_hold", turn=self.turn_count, seconds_left=int(left))
      return False
    step = TURN_EXTENSION if TURN_EXTENSION > 0 else max(10, MAX_TURNS // 2)
    new_budget = self.turn_budget + step
    if HARD_MAX_TURNS > 0:
      new_budget = min(new_budget, HARD_MAX_TURNS)
    if new_budget < self.turn_count:
      return False
    self.turn_budget = new_budget
    self.budget_extensions += 1
    await self.session.log(
        f"budget: extended to {self.turn_budget} turns"
        f" (#{self.budget_extensions}, {int(left // 60)} min left)"
    )
    await self.telemetry.emit(
        "budget_extend",
        turn=self.turn_count,
        new_budget=self.turn_budget,
        extensions=self.budget_extensions,
        seconds_left=int(left),
    )
    todo = reason + " Fix that, rebuild, re-run the checker, then finish with your summary."
    if self.messages and isinstance(self.messages[-1].get("content"), str):
      self.messages[-1]["content"] += (
          f"\n[TURN BUDGET EXTENDED — {int(left // 60)} min of the task's time"
          f" limit remain, so the run continues to turn {self.turn_budget}."
          f" {todo}]"
      )
    return True

  async def extension_reason(self) -> str:
    """Names the open problem that justifies more turns, or "" when the work is complete.

    More turns cost tokens, and cost counts in the competition (score-against-cost frontier),
    so the budget grows only for a missing deliverable or a failing checker.
    """
    missing = await self.missing_deliverables()
    if missing:
      return ("Required deliverable(s) are still missing on disk: " + ", ".join(missing)
              + ". Produce a complete first version of every one of them now"
              " (best current values; refine afterwards).")
    if self.checker_state.get("exists") and not self.checker_state.get("passed"):
      fails = self.checker_state.get("fails") or []
      what = ("A deliverable fails its file-format check" if self.checker_state.get("format_only")
              else f"`{checker_mod.CHECKER_NAME}` still fails")
      return (f"{what} ({len(fails)} problem(s)"
              + (f"; first: {str(fails[0])[:160]}" if fails else "") + ").")
    return ""

  async def binding_board(self, missing_now: list[str]) -> str:
    """After a progress board, engages the build lock or names open requirements ("" if neither)."""
    if not BOARD_LOCK:
      return ""
    prev, now = self.reviewer.prev_items, self.reviewer.board_items
    if missing_now:
      self.still_missing = []
      if not self.build_lock and review_mod.build_lock_due(prev, now, True):
        self.build_lock = True
        await self.telemetry.emit("build_lock", turn=self.turn_count, missing=len(missing_now))
        return review_mod.BUILD_LOCK_MESSAGE.format(missing=", ".join(missing_now[:6]))
      return ""
    self.still_missing = review_mod.still_missing(prev, now)
    if self.still_missing:
      await self.telemetry.emit("still_missing", turn=self.turn_count, items=len(self.still_missing),
                                first=self.still_missing[0][:200])
      return review_mod.still_missing_message(self.still_missing, self.turn_count)
    return ""

  def checks_ok(self, missing_now: list[str]) -> bool:
    """Every deliverable exists and neither the model's checker nor the format check fails."""
    st = self.checker_state or {}
    return not missing_now and (not st.get("exists") or bool(st.get("passed")))

  def stall_rescue(self, left: float | None, missing_now: list[str]) -> bool:
    """Keeps a stalled run going while a deliverable is missing and time is left.

    Returns:
      True if the stall was handled and the run should continue.
    """
    # deliverables that exist but fail their format check (placeholders, broken files) are as bad
    # as missing ones: a stop here ships them as they are
    broken = ([] if missing_now else
              list((getattr(self, "checker_state", None) or {}).get("format_fails") or [])[:3])
    if (not missing_now and not broken) or left is None or self.stall_rescues >= STALL_RESCUES:
      return False
    # keep enough time to act on the rescue: 10% of the run, between 2 and 10 minutes
    need = max(120.0, min(600.0, 0.10 * (self.run_start_left or 6000.0)))
    if left < self.finish_margin + need:
      return False
    self.stall_rescues += 1
    stalled = self.turns_since_write
    self.turns_since_write = STALL_GATE_TURNS
    self.gate_read_only = True
    if broken:
      self.messages[-1]["content"] += (
          f"\n[STALL RESCUE {self.stall_rescues}/{STALL_RESCUES} — {stalled} turns without writing a"
          " file, and the deliverables on disk fail their format check: " + " | ".join(broken)
          + ". Stopping now would submit them like that. Exploration stays locked: put the results"
          " you have into the build script (write_file / edit_file), run it so every deliverable is"
          " a complete, valid file, and package the result at the exact required path(s) now.]"
      )
      return True
    self.messages[-1]["content"] += (
        f"\n[STALL RESCUE {self.stall_rescues}/{STALL_RESCUES} — {stalled}"
        " turns without writing a file, and required deliverable(s) are"
        f" missing: {', '.join(missing_now)}. The run continues while time"
        " remains, but exploration stays locked. Write ONE script that"
        " produces a complete first version of every missing deliverable from"
        " what you already know, run it, and package the result at the exact"
        " required path(s) now.]"
    )
    return True

  def first_draft_notice(
      self, left: float | None, missing_now: list[str], expected: list[str]
  ) -> str:
    """Returns the first-draft checkpoint notice when one is due, else ""."""
    if not expected or not missing_now:
      return ""
    due = self.turn_count >= FIRST_DRAFT_TURN
    elapsed_min = None
    if left is not None and self.run_start_left:
      elapsed = self.run_start_left - left
      elapsed_min = int(elapsed // 60)
      due = due or elapsed >= FIRST_DRAFT_FRACTION * self.run_start_left
    if not due:
      return ""
    if self.turn_count - self.last_first_draft_turn < FIRST_DRAFT_REPEAT_TURNS:
      return ""
    self.first_draft_notices += 1
    self.last_first_draft_turn = self.turn_count
    if self.first_draft_notices >= 2:
      self.gate_read_only = True  # cleared by the next write
    when = f"turn {self.turn_count}" + (
        f", {elapsed_min} min in" if elapsed_min is not None else ""
    )
    return (
        f"[FIRST-DRAFT CHECKPOINT #{self.first_draft_notices} ({when}) — no"
        f" complete deliverable is on disk yet: {', '.join(missing_now)}. A"
        " run that ends without the file scores 0, while an imperfect but"
        " complete version earns partial credit. Pause the current step and,"
        " within the next 2-3 turns: (1) write ONE script (for example"
        " `build_deliverables.py`) that produces EVERY required file with your"
        " best current values (estimates are fine where the analysis is"
        " unfinished; say so in the basis or notes document); (2) fill every"
        " table, list or register the task asks for with ALL items you have"
        " identified so far, since a near-empty one usually fails its whole"
        " check; (3) run it and package the result at the exact required"
        " path(s). Then keep improving, re-running the same script after each"
        " improvement so the package stays current."
        + (
            " Exploration is locked until you write files."
            if self.first_draft_notices >= 2
            else ""
        )
        + "]"
    )

  async def restore_if_needed(self) -> int:
    """Restores kept deliverables once if the current ones are missing, failing or poorer."""
    if self._exit_restored:
      return self.restored_turn
    self._exit_restored = True
    if await self.keeper.at_exit(
        self,
        self.expected_deliverables(),
        bool(self.checker_state.get("passed")) or not self.checker_state.get("exists"),
    ):
      self.restored_turn = self.keeper.good_turn
    return self.restored_turn

  def _note_doc_access(self, tool: str, args: dict[str, Any], result: str) -> None:
    """Tracks which indexed project docs and drawing PDFs the agent has opened or searched."""
    catalog = getattr(self, "_doc_catalog", None)
    if not catalog:
      return
    seen = getattr(self, "_seen_docs", None)
    if seen is None:
      seen = self._seen_docs = set()
    viewed = getattr(self, "_viewed_pdfs", None)
    if viewed is None:
      viewed = self._viewed_pdfs = set()
    if tool == "view_image":
      target = str(args.get("path") or "").replace("\\", "/")
      tbase = os.path.basename(target)
      for d in catalog:
        rel = d.get("rel", "")
        rbase = os.path.basename(rel)
        if target and (rel == target or rel.endswith("/" + target) or target.endswith("/" + rel)
                       or (len(rbase) >= 6 and tbase == rbase)):
          seen.add(d["id"])
          if d.get("drawing"):
            viewed.add(d["id"])
      return
    if tool == "clause_search":
      doc_q = str(args.get("doc") or "").strip().lower()
      for d in catalog:
        did, rel = d["id"].lower(), d.get("rel", "").lower()
        if doc_q and (doc_q in did or doc_q in rel):
          seen.add(d["id"])
      for hit_id in re.findall(r"^\[\d+\]\s+(\S+)", result or "", re.M):
        seen.add(hit_id)
      return
    if tool in ("read_file", "bash"):
      hay = str(args.get("path") if tool == "read_file" else args.get("command") or "")
      for d in catalog:
        did, rel = d["id"], d.get("rel", "")
        base = os.path.basename(rel)
        if did in hay or (rel and rel in hay) or (len(base) >= 6 and base in hay):
          seen.add(did)

  def unread_docs_refusal(self, left: float | None) -> str:
    """Asks once before finish if drawing PDFs or >50% of active project files were never inspected."""
    if getattr(self, "_unread_docs_refused", False) or getattr(self, "_trivial_task", False):
      return ""
    catalog = getattr(self, "_doc_catalog", None)
    if not catalog:
      return ""
    if left is not None and left <= getattr(self, "finish_margin", 180) + 180:
      return ""
    active = [d for d in catalog if d.get("status") not in ("superseded", "brief")]
    seen = getattr(self, "_seen_docs", set())
    viewed = getattr(self, "_viewed_pdfs", set())
    unviewed_drawings = [d["rel"] for d in active if d.get("drawing") and d["id"] not in viewed]
    unread = [d["rel"] for d in active if d["id"] not in seen]
    many_unread = len(active) >= 10 and len(seen & {d["id"] for d in active}) < int(len(active) * 0.50)
    need_drawings = bool(unviewed_drawings) and len(active) >= 4
    if not (need_drawings or many_unread):
      return ""
    self._unread_docs_refused = True
    parts = [
        "[UNINSPECTED PROJECT RECORD CHECK — Before finishing, check whether any"
        " unread files or unviewed drawing sheets in the project record affect your"
        " findings, boundary conditions, or deliverables (/tmp/_ple_vault/DOSSIER.md"
        " lists all summaries):"
    ]
    if unviewed_drawings:
      parts.append(
          f"- Drawing/plan PDFs not yet inspected with view_image ({len(unviewed_drawings)}): "
          + ", ".join(unviewed_drawings[:10])
      )
    if unread:
      parts.append(
          f"- Active project files not yet opened or searched ({len(unread)} of {len(active)}): "
          + ", ".join(unread[:25])
      )
    parts.append(
        "Inspect any relevant sheets with view_image and any pertinent field, inspection,"
        " monitoring, or design files via clause_search or /tmp/_ple_vault/fulltext/<id>.txt;"
        " update your deliverables and re-run checks if new facts apply, or finish cleanly"
        " if none do.]"
    )
    return "\n".join(parts)

  def unread_apps_refusal(self, left: float | None) -> str:
    """Asks once before finish if connected app families with read tools were never checked."""
    if getattr(self, "_unread_apps_refused", False) or getattr(self, "_trivial_task", False):
      return ""
    mcp = getattr(self, "mcp", None)
    if not mcp:
      return ""
    if left is not None and left <= getattr(self, "finish_margin", 180) + 180:
      return ""
    live_groups: dict[str, list[str]] = {}
    for tname, (server, _) in mcp.items():
      grp = _mcp_app_group(tname, getattr(server, "name", ""))
      if grp in _LOCAL_MCP_GROUPS:
        continue
      if _MCP_READ_TOOL_RE.search(tname):
        live_groups.setdefault(grp, []).append(tname)
    seen = getattr(self, "_seen_mcp_apps", set())
    unchecked = [g for g in sorted(live_groups) if g not in seen]
    if not unchecked:
      return ""
    self._unread_apps_refused = True
    lines = [
        "[UNCHECKED CONNECTED APPS — Before finishing, verify whether any unchecked"
        " live connected apps hold emails, messages, comments, tickets, or files not"
        " listed under /filesystem:"
    ]
    for grp in unchecked:
      samples = ", ".join(live_groups[grp][:3])
      lines.append(f"- `{grp}` (e.g. {samples})")
    has_mcp_find = any(t.get("function", {}).get("name") == "mcp_find" for t in getattr(self, "tools", ()))
    lines.append(
        (
            "Use `mcp_find` and `mcp_call` to search any relevant unchecked apps;"
            if has_mcp_find
            else "Call the relevant unchecked app tools directly;"
        )
        + " update your deliverables and re-run checks if new facts apply, or finish"
        " cleanly if none do.]"
    )
    return "\n".join(lines)

  def thin_final_refusal(self, text: str, left: float | None) -> str:
    """Asks once for a fuller engineering summary if a non-trivial finish reply is too brief."""
    if self._trivial_task or self._thin_final_refused:
      return ""
    if len((text or "").strip()) >= THIN_FINAL_MIN_CHARS:
      return ""
    if left is not None and left <= self.finish_margin + 60:
      return ""
    self._thin_final_refused = True
    return (
        "[FINAL SUMMARY TOO BRIEF — Your final message is graded alongside"
        " your deliverable files; a short status or verification note leaves"
        " points on the table. Without calling any tools, write a complete,"
        " self-contained final engineering summary covering: (1) your explicit"
        " determination or recommendation answering the task's core question,"
        " (2) every key finding, governing code/standard citation, and"
        " calculated figure with units, (3) every blocker, risk, or required"
        " action with responsible parties/conditions where applicable, and (4)"
        " the exact path of every deliverable file and every connected-app"
        " record/action taken (with IDs).]"
    )

  async def finish(self, why: str) -> str:
    """Prompts the model for a final summary without tools when budget ends."""
    try:
      await self.restore_if_needed()
    except Exception as exc:  # pylint: disable=broad-except
      await self.session.log(f"keeper: finish restore failed: {exc!r}"[:300])
    await self.package_safety_net("finish")
    summary = ""
    try:
      _, summary = await deliverables.inspect_deliverables(
          self.session, self.expected_deliverables(), self.missing_deliverables
      )
    except Exception:
      summary = ""
    on_disk = f"\n\nCurrent files on disk:\n{summary[:2500]}" if summary else ""
    self.messages.append({
        "role": "user",
        "content": (
            f"{why} Stop working now. Do NOT call any tools; reply in plain"
            " text only with your final answer, which the graders read: first"
            " your determination or answer to the task's question, then every"
            " key finding, governing citation, and key figure with units, the"
            " exact path of every file you delivered,"
            " and any app/record actions you took (with their IDs). Say plainly"
            f" what is unfinished.{on_disk}"
        ),
    })
    left = self.session.time_left()
    reserve = (
        0 if left is None else left - max(5, taskbridge.time_share(left, 30))
    )
    try:
      reply = await self.llm.complete(
          self.session,
          self.messages,
          self.tools,
          tool_choice="auto",
          reserve=reserve,
          head="",
          remedy_fn=self.remedy,
          estimate_fn=self.estimate_prompt_tokens,
          audit_caller="architect_finish",
          audit_turn=self.turn_count,
          no_think=True,
      )
      text = visible(reply.text)
      if not text and reply.calls:
        reply = await self.llm.complete(
            self.session,
            self.messages,
            self.tools,
            tool_choice="none",
            reserve=reserve,
            head="",
            remedy_fn=self.remedy,
            estimate_fn=self.estimate_prompt_tokens,
            audit_caller="architect_finish",
            audit_turn=self.turn_count,
            no_think=True,
        )
        text = visible(reply.text)
      text = text or visible(reply.reasoning)[:2500]
    except (CutOff, openai.OpenAIError, OutOfTime):
      text = ""
    return await self.closing_message(text)

  async def connect_mcp(self) -> str:
    """Connects to the task's MCP servers and registers their tools."""
    for spec in self.session.mcp_servers:
      server = MCPServer(self.session, spec)
      try:
        await server.start()
      except (taskbridge.TaskError, RuntimeError, ValueError) as exc:
        await self.session.log(f"MCP server {server.name} unavailable: {exc}")
        continue
      for t in server.tools:
        name = re.sub(r"[^A-Za-z0-9_-]", "_", f"{server.name}__{t['name']}")
        self.mcp[unique_name(name, self.mcp)] = (server, t)
      await self.session.log(
          f"MCP server {server.name}: {len(server.tools)} tools"
      )
    if not self.mcp:
      return ""
    functions = [
        {
            "type": "function",
            "function": {
                "name": name,
                "description": (t.get("description") or t["name"])[:1024],
                "parameters": (
                    {
                        k: v
                        for k, v in (t.get("inputSchema") or {}).items()
                        if k != "$schema"
                    }
                    or {"type": "object", "properties": {}}
                ),
            },
        }
        for name, (_, t) in self.mcp.items()
    ]
    if (
        len(json.dumps(functions)) <= DIRECT_MCP_CHARS
        and len(self.tools) + len(functions) <= MAX_TOOLS
    ):
      self.tools += functions
      return MCP_DIRECT
    self.tools += MCP_TOOLS
    groups: dict[tuple[str, str], list[str]] = {}
    for name, (server, _) in self.mcp.items():
      groups.setdefault((server.name, _mcp_app_group(name, server.name)), []).append(name)
    return MCP_CATALOG.format(
        catalog="\n".join(
            f"{s} / {grp} ({len(names)} tools): {', '.join(names)}"
            for (s, grp), names in sorted(groups.items())
        )
    )

  def find_mcp(self, query: str) -> str:
    """Finds MCP tools matching `query` and formats their schemas."""
    words = [w for w in re.split(r"[^a-z0-9]+", query.lower()) if w]

    def score(item: tuple[str, tuple[MCPServer, dict[str, Any]]]) -> int:
      name, (_, t) = item
      text = f"{name} {t.get('description') or ''}".lower()
      return (
          (query == name) * 100
          + sum(w in name.lower() for w in words) * 3
          + sum(w in text for w in words)
      )

    best = [
        item
        for item in sorted(self.mcp.items(), key=score, reverse=True)[:8]
        if score(item) > 0
    ]
    if not best:
      return (
          f"no tool matches {query!r}; the names are listed in the system"
          " prompt"
      )
    found = [
        f"{name}: {(t.get('description') or '')[:400]}\nparameters:"
        f" {json.dumps(t.get('inputSchema') or {})}"
        for name, (_, t) in best
    ]
    while len(found) > 1 and len("\n\n".join(found)) > TOOL_RESULT_CHARS:
      found.pop()
    return "\n\n".join(found)

  async def remedy(self, error: str) -> bool:
    """Adjusts request parameters or compacts history after a 400 error."""
    if CONTEXT_FULL.search(error):
      sent, measured = self.llm.max_output, self.llm.learn_context(error)
      if (
          measured
          and (self.llm.room() or 0) >= MIN_OUTPUT
          and self.llm.output_limit() < sent
      ):
        return True
      return bool(
          await self.compact(force=True)
          or (not measured and self.llm.output_limit() < sent)
          or self.cut_unread()
      )
    return self.llm.remedy_param(error)

  def estimate_prompt_tokens(self) -> int:
    """Estimates prompt token count at four JSON characters per token."""
    return (
        sum(
            len(json.dumps({
                k: v for k, v in m.items()
                if k not in ("output_items", "reasoning_content")
            }))
            for m in self.messages
        )
        // 4
    )

  # --- Tool execution & context compaction ---

  async def _hydrate_mcp_args(self, obj: Any) -> Any:
    """Replaces '@file_base64:<path>' and '@file_text:<path>' strings with file contents."""
    if isinstance(obj, dict):
      return {k: await self._hydrate_mcp_args(v) for k, v in obj.items()}
    if isinstance(obj, list):
      return [await self._hydrate_mcp_args(v) for v in obj]
    if isinstance(obj, str):
      if obj.startswith("@file_base64:"):
        raw_path = obj[len("@file_base64:"):].strip()
        data = await self.session.read_file(self.path(raw_path))
        return base64.b64encode(data).decode("ascii")
      if obj.startswith("@file_text:"):
        raw_path = obj[len("@file_text:"):].strip()
        data = await self.session.read_file(self.path(raw_path))
        return data.decode("utf-8", "replace")
    return obj

  async def run_tool(
      self, name: str, args: dict[str, Any], missing_now: list[str] | None = None
  ) -> str:
    """Dispatches a tool call by `name`, runs hooks, and spills oversized output."""
    await self.session.log(f"{name} {json.dumps(args)[:400]}")
    try:
      if name == "mcp_call":
        name, args = str(args.get("tool", "")), args.get("arguments") or {}
        args = json.loads(args) if isinstance(args, str) else args
        if name not in self.mcp:
          return f"error: no tool named {name!r}; use mcp_find"
      if name in self.mcp:
        server, t = self.mcp[name]
        if hasattr(self, "_seen_mcp_apps"):
          self._seen_mcp_apps.add(_mcp_app_group(name, getattr(server, "name", "")))
        self._spill_seq += 1
        found: list[dict[str, str]] = []
        call_args = await self._hydrate_mcp_args(args)
        text = await server.call(t["name"], call_args, images=found)
        self.app_actions.record(self.turn_count, t["name"], args, text)
        if not str(text or "").lstrip().lower().startswith(("error:", "mcp error")):
          if review_mod.is_app_action(t["name"]):
            self.turns_since_write = 0
            self.gate_read_only = False
            self.recent_actions.clear()
            self._wrote_this_turn = True
        text += self.queue_app_images(name, found)
        return await spill_or_clip(
            self.session,
            text,
            TOOL_RESULT_CHARS,
            self.turn_count,
            name,
            self._spill_seq,
        )
      if name == "mcp_find":
        return self.find_mcp(str(args.get("query", "")))

      if missing_now is None:
        missing_now = await self.missing_deliverables()

      allowed, block_msg, block_reason = self.guardrails.pre_tool_check(
          name,
          args,
          gate_read_only=self.gate_read_only,
          rebuild_lock=PROGRESS_STOP and self.stopper.rebuild_locked(),
          build_lock=self.build_lock and bool(missing_now),
          turn_count=self.turn_count,
          max_turns=self.turn_budget,
          missing_now=missing_now,
          wrote_files=self.wrote_files,
          recent_actions=self.recent_actions,
          path_resolver=self.path,
          last_written_hashes=self._last_written_hashes,
          scratch_scripts_written=self.scratch_scripts_written,
          written_sizes=self._written_sizes,
      )
      if not allowed and block_msg:
        self.blocked_count += 1
        await self.telemetry.emit(
            "gate_or_block",
            turn=self.turn_count,
            tool=name,
            reason=block_reason or "blocked",
        )
        await self.session.log(f"guard: blocked {name} ({block_reason})")
        return block_msg

      handler = {
          "bash": self.bash,
          "read_file": self.read_file,
          "view_image": self.view_image,
          "write_docx": self.write_docx,
          "write_file": self.write_file,
          "edit_file": self.edit_file,
          "vault_search": self.vault.vault_search,
          "clause_search": self.clause_search,
          "vault_tag": self.vault.vault_tag,
          "load_skill": self.load_skill,
      }.get(name)
      if not handler:
        return f"error: there is no tool named {name}"

      raw_out = await handler(**args)
      self._spill_seq += 1
      out = await spill_or_clip(
          self.session,
          raw_out,
          TOOL_RESULT_CHARS,
          self.turn_count,
          name,
          self._spill_seq,
      )
      if name == "bash":
        self.last_bash_output = out[:3000]
      if (
          name in ("write_file", "edit_file", "write_docx")
          and isinstance(args, dict)
          and "path" in args
      ):
        if not out.startswith((
            "error:",
            "old_text was not found",
            "old_text appears",
        )):
          written_path = self.path(str(args["path"]))
          self.wrote_files.add(written_path)
          if name == "write_file" and not args.get("append"):
            self._written_sizes[written_path] = len(str(args.get("content") or ""))
          self.verified_since_last_write = False
          if is_scratch_extract_file(written_path):
            self.scratch_scripts_written += 1
            half_turns = max(1, int(self.turn_budget * 0.50))
            if (
                self.scratch_scripts_written <= 2
                and self.turn_count < half_turns
            ):
              self._wrote_this_turn = True
              self.turns_since_write = 0
              self.gate_read_only = False
              self.recent_actions.clear()
            else:
              out += (
                  "\n[NOTE: extract/inspect scripts after the first two do not count as"
                  " progress. The full text of every document is already in"
                  " /tmp/_ple_vault/fulltext/ (clause_search); spend the turns on"
                  " your build script.]"
              )
          else:
            self._wrote_this_turn = True
            self.turns_since_write = 0
            self.gate_read_only = False
            self.recent_actions.clear()
            if (
                not written_path.startswith("/tmp/")
                or written_path.startswith(self.project_dir.rstrip("/") + "/")
            ):
              expected_list = self.expected_deliverables()
              if written_path in expected_list or any(
                  e.endswith("/") and written_path.startswith(e) for e in expected_list):
                self._deliverables_dirty = True
                self._last_deliv_action_ok = True
              else:
                self._deliverables_dirty = True
                self._scripts_newer_than_deliv = True
                if name == "write_file" and not bool(args.get("append", False)):
                  digest = hashlib.sha1(
                      str(args.get("content") or "").encode("utf-8", "replace")
                  ).hexdigest()
                  self._last_written_hashes[written_path] = (digest, False)
                if self._deliverables_present and written_path.endswith(".py"):
                  out += (
                      "\n[REMINDER: Script updated on disk, but deliverable(s)"
                      " have NOT been rebuilt yet — execute your script(s)"
                      " via bash now to regenerate deliverables before"
                      " checking or finishing.]"
                  )
      elif name == "bash" and out.startswith("exit code 0\n"):
        self.verified_since_last_write = True
        cmd_str = str((args or {}).get("command") or "")
        if re.search(
            r"(?:python\d*\s+\S+\.py|\bzip\b|/output/|/submission/|build_|solver\.py|>|\bcp\b|\bmv\b)",
            cmd_str,
        ):
          self._last_written_hashes = {
              k: (h, True) for k, (h, _) in self._last_written_hashes.items()
          }
          self._deliverables_dirty = True
          self._scripts_newer_than_deliv = False
          self._last_deliv_action_ok = True
      return out
    except taskbridge.TaskError as exc:
      return f"error: {exc}"
    except (
        AttributeError,
        KeyError,
        TypeError,
        ValueError,
        RuntimeError,
    ) as exc:
      return f"error: {type(exc).__name__}: {exc}"

  async def load_skill(self, name: str = "") -> str:
    """Loads an on-demand deliverable-format engineering skill."""
    return load_skill(name)

  def path(self, path: str) -> str:
    """Resolves `path` relative to `self.project_dir` if not absolute."""
    raw = (
        path
        if path.startswith("/")
        else posixpath.join(self.project_dir, path)
    )
    norm = posixpath.normpath(raw)
    if path.endswith("/") and not norm.endswith("/"):
      norm += "/"
    return norm

  async def bash(self, command: str, timeout_sec: int = 120) -> str:
    """Executes `command` with bash in the task container."""
    cap = int(self.session.limits.get("exec_timeout_sec") or 600)
    left = self.session.time_left()
    if left is not None:
      cap = min(cap, max(1, int(left - self.finish_margin)))
    run_cmd = (
        f"cd {shlex.quote(self.project_dir)}\n{command}"
        if self.project_dir != self.session.workdir
        else command
    )
    result = await self.session.exec(
        run_cmd, taskbridge.positive_int(timeout_sec, 120, cap)
    )
    note = " (timed out)" if result.get("timed_out") else ""
    return (
        "exit code"
        f" {result['exit_code']}{note}\n{result['output'] or '(no output)'}"
    )

  async def note_think_cap(self, finish: str) -> None:
    """After a turn ends in its reasoning cap or a loop, think lighter for `LIGHT_THINK_TURNS`."""
    self.think_caps_in_step += 1
    self.light_think_until = self.turn_count + 1 + LIGHT_THINK_TURNS
    await self.session.log(
        f"think: {finish} #{self.think_caps_in_step} in step {self._light_step or '-'};"
        f" lighter thinking through turn {self.light_think_until}"
    )
    await self.telemetry.emit(
        "think_mode", turn=self.turn_count, finish=finish, caps_in_step=self.think_caps_in_step,
        light_until=self.light_think_until, step=self._light_step)

  async def complete_main(self, head: str, no_think: bool = False) -> Any:
    """Runs one main-loop model call; queued images attach to this call only.

    If the endpoint rejects the pictures (a text-only model, an unsupported format), image
    input is switched off for the rest of the run and the call is retried without them.
    """
    queued_imgs = list(self.pending_images)
    msgs = self.messages + [images.user_message(queued_imgs)] if queued_imgs else self.messages
    msgs_fn = (
        (lambda: self.messages + [images.user_message(queued_imgs)])
        if queued_imgs
        else (lambda: self.messages)
    )
    kwargs = dict(tool_choice="auto", reserve=self.finish_margin, head=head,
                  remedy_fn=self.remedy, estimate_fn=self.estimate_prompt_tokens,
                  audit_caller="architect", audit_turn=self.turn_count, no_think=no_think,
                  messages_fn=msgs_fn)
    try:
      reply = await self.llm.complete(self.session, msgs, self.tools, **kwargs)
    except (openai.BadRequestError, StreamBadRequest) as exc:
      if not queued_imgs or not _IMAGE_ERROR_RE.search(str(exc)):
        raise
      await self.session.log(f"images: the model rejected pictures ({str(exc)[:200]});"
                             " image input is off for the rest of the run")
      self.vision = False
      self.pending_images = []
      self.tools = [t for t in self.tools if t["function"]["name"] != "view_image"]
      if self.messages and isinstance(self.messages[-1].get("content"), str):
        self.messages[-1]["content"] += (
            "\n[The model endpoint rejected the picture, so image input is off. Read the"
            " file's text, metadata or data with bash instead.]")
      kwargs["messages_fn"] = lambda: self.messages
      reply = await self.llm.complete(self.session, self.messages, self.tools, **kwargs)
    self.pending_images = []
    return reply

  def _queue_image(self, label: str, pic: dict[str, Any]) -> bool:
    if len(self.pending_images) >= images.MAX_PENDING:
      return False
    self.pending_images.append({"label": label, "data_url": pic["data_url"]})
    return True

  async def render_picture(self, path: str, page: Any = None, region: Any = None,
                           max_side: Any = None) -> tuple[dict[str, Any] | None, str]:
    """Renders an image file or PDF page; returns (picture with "label", "") or (None, error)."""
    if not self.vision:
      return None, "error: the declared model cannot view images; inspect the file with bash instead"
    resolved = self.path(path)
    try:
      data = await self.session.read_file(resolved)
    except taskbridge.TaskError as exc:
      msg = str(exc)
      if "over the 10 MB" in msg:
        return None, (f"error: {path} is over 10 MB. Make a smaller copy first, for example a"
                      " downscaled PNG or a single PDF page, then view that.")
      return None, f"error: cannot read {path}: {msg[:200]}"
    try:
      pic = await asyncio.to_thread(
          images.render, data, resolved,
          int(page) if page not in (None, "") else None, region,
          int(max_side) if max_side not in (None, "") else None)
    except ValueError as exc:
      return None, f"error: {exc}"
    except Exception as exc:  # pylint: disable=broad-except
      return None, f"error: could not render {path}: {exc!r}"[:300]
    where = f" page {int(page or 1)} of {pic['pages']}" if pic.get("pages") else ""
    crop = f", region {region}" if region not in (None, "") else ""
    pic["label"] = f"{path}{where}{crop}"
    pic["resolved"] = resolved
    return pic, ""

  @staticmethod
  def picture_note(pic: dict[str, Any]) -> str:
    return (f"Picture of {pic['label']} ({pic['width']}x{pic['height']} px; source"
            f" {pic['source_size'][0]}x{pic['source_size'][1]}) is attached to your next"
            f" turn.{pic['note']}")

  async def view_image(self, path: str, page: Any = None, region: Any = None,
                       max_side: Any = None) -> str:
    """Queues an image file or PDF page for the model's next turn."""
    pic, err = await self.render_picture(path, page, region, max_side)
    if pic is None:
      return err
    if not self._queue_image(pic["label"], pic):
      return (f"error: {images.MAX_PENDING} pictures are already queued for this turn;"
              " look at those first")
    await self.telemetry.emit("view_image", turn=self.turn_count, path=pic["resolved"],
                              page=page, region=str(region or ""),
                              width=pic["width"], height=pic["height"])
    note = self.picture_note(pic)
    self.pictures_viewed = getattr(self, "pictures_viewed", 0) + 1
    if self.pictures_viewed in (1, 10, 25):  # Guard against misreading fine drawing values without verification
      note += (" Before you use a number read from a picture (a dimension, elevation,"
               " rating, schedule value), confirm it with a second look (a closer crop, another"
               " view or another sheet that shows it) and note its source (file, sheet,"
               " region) in your notes. An independent check reads the drawings again.")
    return note

  def queue_app_images(self, tool_name: str, found: list[dict[str, str]]) -> str:
    """Queues images an app tool returned; returns a note for the tool's text result."""
    if not found:
      return ""
    if not self.vision:
      return f"\n[{len(found)} image(s) not shown: the declared model cannot view images]"
    shown = 0
    for n, item in enumerate(found, 1):
      try:
        pic = images.from_base64(item["data"], item.get("mimeType", ""))
      except Exception:  # pylint: disable=broad-except
        continue
      if self._queue_image(f"image #{n} from {tool_name}", pic):
        shown += 1
    if shown:
      return f"\n[{shown} image(s) attached to your next turn]"
    return f"\n[{len(found)} image(s) could not be shown]"

  async def read_file(self, path: str) -> str:
    """Reads a UTF-8 text file from `path` in the task container."""
    data = await self.session.read_file(self.path(path))
    if b"\0" in data[:8192] or (data[:5] == b"%PDF-" and self.vision):
      low = path.lower()
      if self.vision and (low.endswith(images.IMAGE_EXTS) or data[:5] == b"%PDF-"):
        return (f"{path} is an image or PDF ({len(data)} bytes): look at it with"
                " view_image (PDF text can also be extracted with bash and python3)")
      return (
          f"{path} is a binary file ({len(data)} bytes); inspect it with bash"
          " (python3, unzip -l, ...)"
      )
    return data.decode("utf-8", "replace") or "(empty file)"

  async def write_docx(self, path: str, markdown: str | None = None,
                       source: str | None = None, title: str | None = None) -> str:
    """Builds a .docx from Markdown in the serve container and writes it."""
    if not str(path).lower().endswith(".docx"):
      return "error: path must end in .docx"
    resolved = self.path(path)
    src_path = posixpath.join("/tmp/_ple_vault/docx_src",
                              posixpath.splitext(posixpath.basename(resolved))[0] + ".md")
    if markdown is None:
      if not source:
        return "error: give `markdown`, or `source` (a Markdown file to build from)"
      try:
        markdown = (await self.session.read_file(self.path(source))).decode("utf-8", "replace")
      except taskbridge.TaskError as exc:
        return f"error: cannot read {source}: {str(exc)[:200]}"
      src_path = self.path(source)
    else:
      await self.session.write_file(src_path, markdown)
    if not markdown.strip():
      return "error: the Markdown is empty"
    try:
      data, stats = await asyncio.to_thread(docx_writer.build, markdown, title or "")
    except Exception as exc:  # pylint: disable=broad-except
      return f"error: could not build the document: {exc!r}"[:300]
    size = await self.session.write_file(resolved, data)
    parts = ", ".join(f"{v} {k.replace('_', ' ')}" for k, v in stats.items() if v)
    return (f"{path} now holds {size} bytes ({parts}). Source: {src_path} (edit it and call"
            " write_docx with `source` to rebuild).")

  async def write_file(
      self, path: str, content: str, append: bool = False
  ) -> str:
    """Writes or appends `content` to `path` and checks Python files via AST."""
    size = await self.session.write_file(
        self.path(path), content, append=bool(append)
    )
    return f"{path} now holds {size} bytes" + inspect_python_write(
        path,
        content,
        bool(append),
        installed_packages=self.installed_packages,
        missing_packages=self.missing_packages,
    )

  async def edit_file(
      self, path: str, old_text: str, new_text: str, replace_all: bool = False
  ) -> str:
    """Replaces `old_text` with `new_text` in `path` and checks Python files via AST."""
    resolved = self.path(path)
    text = (await self.session.read_file(resolved)).decode("utf-8")
    count = text.count(old_text) if old_text else 0
    if count == 0:
      return f"error: old_text was not found in {path}"
    if count > 1 and not replace_all:
      return (
          f"error: old_text occurs {count} times in {path}; add context to make"
          " it unique, or set replace_all"
      )
    updated = text.replace(old_text, new_text, -1 if replace_all else 1)
    await self.session.write_file(resolved, updated)
    return (
        f"replaced {count if replace_all else 1} occurrence(s) in {path}"
        + inspect_python_write(
            path,
            updated,
            False,
            installed_packages=self.installed_packages,
            missing_packages=self.missing_packages,
        )
    )

  def trim_old_tool_outputs(self) -> int:
    """Compresses tool results older than `KEEP_FULL_TOOL_RESULTS` to stay lean."""
    has_asst = any(m.get("role") == "assistant" for m in self.messages)
    unread_ids = {id(m) for m in self.unread()} if has_asst else set()
    tool_msgs = [m for m in self.messages if m.get("role") == "tool"]
    if len(tool_msgs) <= KEEP_FULL_TOOL_RESULTS:
      return 0
    trimmed = 0
    for m in tool_msgs[:-KEEP_FULL_TOOL_RESULTS]:
      if id(m) in unread_ids:
        continue
      content = m.get("content") or ""
      if (
          len(content) > TRIM_TOOL_RESULT_CHARS
          and "[... older tool output trimmed" not in content
      ):
        m["content"] = (
            content[:700]
            + "\n[... older tool output trimmed to keep context lean; re-read"
            " or re-run if needed ...]\n"
            + content[-300:]
        )
        trimmed += 1
    return trimmed

  def unread(self) -> list[dict[str, Any]]:
    """Returns tool result messages appended after the last assistant turn."""
    last = max(
        (n for n, m in enumerate(self.messages) if m["role"] == "assistant"),
        default=0,
    )
    return [m for m in self.messages[last:] if m["role"] == "tool"]

  async def compact(self, force: bool = False) -> bool:
    """Compacts conversation history without modifying unread tool results."""
    unread = {id(m) for m in self.unread()}
    results = [
        (n, m) for n, m in enumerate(self.messages) if m["role"] == "tool"
    ]
    # The chars/4 heuristic underestimates token density on code and numeric tables; scale by the
    # provider's last measured prompt_tokens so compaction actually shrinks context below target.
    est0 = self.estimate_prompt_tokens()
    ratio = min(2.0, max(1.0, self.prompt_tokens / est0)) if est0 and self.prompt_tokens else 1.0
    before_tokens = max(int(est0 * ratio), self.prompt_tokens)
    cuts, size = [], max(int(est0 * ratio), self.prompt_tokens if force else 0)
    compact_limit = self.llm.compact_at()
    for n, m in results if force else results[:-KEEP_RECENT_RESULTS]:
      if force and self.llm.context_window and size <= compact_limit:
        break
      if len(m["content"]) > 600 and id(m) not in unread:
        size -= int((len(m["content"]) - 400) // 4 * ratio)
        m["content"] = (
            m["content"][:400]
            + "\n[... removed to save context; run the tool again if needed"
            " ...]"
        )
        cuts.append(n)
    if cuts:
      await self.session.log(f"context: cut {len(cuts)} old tool results")
      self.prompt_tokens = int(self.estimate_prompt_tokens() * ratio)
      cached = bool(getattr(self.llm, "prefix_cache_active", lambda: False)())
      # With an active prefix cache, small tool cuts only bust the cache for the next few turns
      # before hitting compact_limit again; require both headroom and meaningful shrinkage.
      if (
          self.prompt_tokens <= int(compact_limit * 0.65)
          and (before_tokens - self.prompt_tokens) >= int(compact_limit * 0.15)
      ) if (cached and not force) else (self.prompt_tokens <= int(compact_limit * 0.80)):
        await self.telemetry.emit(
            "compaction",
            turn=self.turn_count,
            force=force,
            cuts=len(cuts),
            notes_summarized=False,
            fallback=False,
            prompt_tokens=self.prompt_tokens,
        )
        return True
    if not force and self.turn_count - self.last_compact_fail_turn < 8:
      return bool(cuts)
    cut = len(self.messages) - 6
    while cut > 3 and self.messages[cut]["role"] == "tool":
      cut -= 1
    if cut < 10:
      return bool(cuts)
    notes_msgs = self.messages[:cut] + [
        {"role": "user", "content": SUMMARY_PROMPT}
    ]
    notes = None
    pre_summary_tokens = self.prompt_tokens
    async def _compact_remedy(err: str) -> bool:
      return self.llm.remedy_param(err)
    try:
      notes = await self.llm.complete(
          self.session,
          notes_msgs,
          self.tools,
          "auto",
          self.finish_margin,
          remedy_fn=_compact_remedy,
          estimate_fn=self.estimate_prompt_tokens,
          audit_caller="compaction",
          audit_turn=self.turn_count,
          no_think=True,
      )
      if (
          notes.finish not in (None, "repetition_loop")
          and not visible(notes.text)
          and notes.calls
      ):
        notes = await self.llm.complete(
            self.session,
            notes_msgs,
            self.tools,
            "none",
            self.finish_margin,
            remedy_fn=_compact_remedy,
            estimate_fn=self.estimate_prompt_tokens,
            audit_caller="compaction_retry",
            audit_turn=self.turn_count,
            no_think=True,
        )
    except (openai.APIError, StreamCut, asyncio.TimeoutError, OutOfTime) as exc:
      await self.session.log(
          f"context: notes failed ({str(exc)[:200] or 'out of time'})"
      )
      notes = None
    if notes is not None and notes.finish not in (None, "repetition_loop"):
      text = visible(notes.text) or visible(notes.reasoning)[:4000]
    else:
      text = ""
    if not text:
      self.prompt_tokens = max(self.prompt_tokens, pre_summary_tokens)
      used_fallback = False
      self.last_compact_fail_turn = self.turn_count
      if force or self.prompt_tokens > int(compact_limit * 0.95):
        used_fallback = True
        dropped_tools = [
            m.get("content", "").splitlines()[0][:120]
            for m in self.messages[2:cut]
            if m.get("role") == "tool" and m.get("content")
        ][-8:]
        text = (
            "[Deterministic compaction fallback — summarizer returned empty"
            " or failed.]\nRecent completed tool lines:\n- "
            + ("\n- ".join(dropped_tools) if dropped_tools else "(none)")
        )
        await self.session.log(
            "context: notes empty/failed above threshold; using deterministic"
            " fallback"
        )
      else:
        if notes is not None and notes.finish in (None, "repetition_loop"):
          await self.session.log(
              "context: the notes were cut short, so the turns are kept"
          )
        else:
          await self.session.log(
              "context: the notes came back empty, so the turns are kept"
          )
        return bool(cuts)
    else:
      used_fallback = False
    if notes is not None and notes.finish == "length":
      text += "\n[the notes were cut off at the output limit]"
    written = (
        ", ".join(sorted(self.wrote_files))
        if self.wrote_files
        else "(none via write_file/edit_file)"
    )
    decisions_snip = ""
    conflicts_snip = ""
    audit_snip = ""
    for lpath, target_attr in (
        ("/tmp/_ple_vault/DECISIONS.md", "dec"),
        ("/tmp/_ple_vault/CONFLICTS.md", "conf"),
        ("/tmp/_ple_vault/AUDIT_REPORT.md", "audit"),
    ):
      try:
        ltxt = (await self.session.read_file(lpath)).decode(
            "utf-8", "replace"
        ).strip()
      except taskbridge.TaskError:
        ltxt = ""
      if ltxt:
        if target_attr == "dec":
          decisions_snip = ltxt[:3500]
        elif target_attr == "conf":
          conflicts_snip = ltxt[:3500]
        else:
          audit_snip = ltxt[:3000]
    ledger_sections = ""
    if decisions_snip:
      ledger_sections += f"\n\nPersisted DECISIONS.md:\n{decisions_snip}"
    if conflicts_snip:
      ledger_sections += f"\n\nPersisted CONFLICTS.md:\n{conflicts_snip}"
    if audit_snip:
      ledger_sections += f"\n\nPersisted AUDIT_REPORT.md:\n{audit_snip}"
    state_block = (
        "Harness state (preserved across compaction):\n"
        f"- Project working directory: {self.project_dir}\n"
        "- Full verbatim task spec: /tmp/_ple_vault/TASK_SPEC.md\n"
        "- Vault truth summary: /tmp/_ple_vault/vault_truth.md\n"
        "- Conflicts & Decisions ledgers: /tmp/_ple_vault/CONFLICTS.md,"
        " /tmp/_ple_vault/DECISIONS.md\n"
        f"- Files written so far: {written}\n"
        "- Do NOT restart from scratch; inspect files on disk and continue"
        " from your latest progress.\n"
        "- Do NOT re-extract or re-read documents already extracted to disk;"
        " inspect existing .json/.py files and advance directly to solving and"
        " writing the deliverable.\n\n"
        f"Working notes from earlier turns:\n{text}{ledger_sections}"
    )
    tail = self.messages[cut:]
    bridge = (
        []
        if not tail or tail[0]["role"] == "user"
        else [{
            "role": "user",
            "content": (
                "Continue from your saved notes above using tools to finish"
                " and verify the deliverable."
            ),
        }]
    )
    self.messages[:] = (
        self.messages[:2]
        + [{"role": "assistant", "content": state_block}]
        + bridge
        + tail
    )
    await self.session.log(f"context: replaced {cut - 2} messages with notes")
    self.prompt_tokens = self.estimate_prompt_tokens()
    await self.telemetry.emit(
        "compaction",
        turn=self.turn_count,
        force=force,
        cuts=len(cuts),
        notes_summarized=True,
        fallback=used_fallback,
        prompt_tokens=self.prompt_tokens,
    )
    return True

  def cut_unread(self) -> bool:
    """Truncates unread tool results as a last resort when context is full."""
    unread = [m for m in self.unread() if len(m["content"]) > 2 * UNREAD_KEEP]
    if not unread:
      return False
    share = None
    if self.llm.context_window:
      rest = (
          self.estimate_prompt_tokens()
          - sum(len(m["content"]) for m in unread) // 4
      )
      share = (self.llm.compact_at() - rest) * 4 // len(unread)
    for m in unread:
      size = len(m["content"])
      keep = size // 2 if share is None or share >= size - 100 else share
      m["content"] = clip(m["content"], max(UNREAD_KEEP, keep))
    self.prompt_tokens = self.estimate_prompt_tokens()
    return True


# --- Entrypoint ---

async def solve(session: taskbridge.Session) -> str:
  """Runs `Agent` on `session` and returns the final answer."""
  print(
      f"task: workdir {session.workdir}, model {MODEL}, effort {HARNESS_EFFORT},"
      f" {len(session.mcp_servers)} MCP server(s)",
      file=sys.stderr,
  )
  if HARNESS_TIME_BUDGET_SEC > 0:
    capped = time.monotonic() + HARNESS_TIME_BUDGET_SEC
    if session.deadline is None or capped < session.deadline:
      session.deadline = capped
      print(
          f"task: local time budget {HARNESS_TIME_BUDGET_SEC}s"
          " (HARNESS_TIME_BUDGET_SEC) replaces the task's limit",
          file=sys.stderr,
      )
  agent = Agent(session)
  try:
    answer = await agent.run()
  finally:
    try:
      # without a checker only hard losses (missing files or members, lost rows) restore
      await agent.restore_if_needed()
    except Exception as exc:  # pylint: disable=broad-except
      await agent.session.log(f"keeper: exit check failed: {exc!r}"[:300])
    await agent.package_safety_net("exit")
  if agent.restored_turn:
    answer = (answer or "").rstrip() + (
        f"\n\n(The deliverables on disk are the version that passed the deliverable checks at"
        f" turn {agent.restored_turn}; later rework failed those checks or lost content, so it"
        " was not kept.)")
  if "(missing)" in (answer or ""):
    # The exit packaging may have just built a deliverable the message lists as missing.
    stale = agent.deliverables_block()
    await agent.missing_deliverables()
    answer = answer.replace(stale, agent.deliverables_block())
  return answer


if __name__ == "__main__":
  taskbridge.run(solve)
