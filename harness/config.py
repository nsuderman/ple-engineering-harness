"""Effort profiles, environment overrides, and global runtime constants."""

from __future__ import annotations

import os
import re
from typing import Any

MODEL = os.environ.get("MODEL_NAME", "")
# The model's highest reasoning level: max for Claude, GLM, GPT-6 and
# DeepSeek-V4, high for the others (Gemini refuses max). REASONING_EFFORT
# overrides it.
MAX_EFFORT_MODELS = ("claude", "glm", "gpt-6", "deepseek-v4")
_REASON_ORDER = {"minimal": 0, "low": 1, "medium": 2, "high": 3, "max": 4}

COMMON_PROBED_PACKAGES = (
    "numpy",
    "scipy",
    "pandas",
    "openpyxl",
    "ezdxf",
    "reportlab",
    "pdfplumber",
    "pypdf",
    "fitz",
    "docx",
    "ifcopenshell",
    "shapely",
    "yaml",
)

EFFORT_PROFILES: dict[str, dict[str, Any]] = {
    "low": {
        "reasoning_effort": "low",
        "max_output_tokens": 10240,
        "max_turns": 40,
        "stall_warn_turns": 7,
        "stall_gate_turns": 11,
        "stall_stop_turns": 18,
        "audit_max_tokens": 2400,
        "reconcile_max_tokens": 4096,
        "qa_max_tokens": 1800,
        "worker_default_tokens": 1800,
        "worker_cap_tokens": 2560,
        "subagent_max_turns": 6,
        "subagent_max_workers": 3,
        "subagent_timeout_sec": 300,
        "subagent_reasoning_effort": "low",
        "subagent_no_think": True,
        "auditor_max_turns": 5,
        "auditor_timeout_sec": 240,
        "auditor_max_tokens": 2048,
        "auditor_no_think": True,
        "auditor_max_rounds": 2,
        "auditor_include_repro": False,
        "max_reasoning_chars": 14000,
    },
    "medium": {
        "reasoning_effort": "medium",
        "max_output_tokens": 16384,
        "max_turns": 60,
        "stall_warn_turns": 10,
        "stall_gate_turns": 15,
        "stall_stop_turns": 22,
        "audit_max_tokens": 3072,
        "reconcile_max_tokens": 4096,
        "qa_max_tokens": 2200,
        "worker_default_tokens": 2048,
        "worker_cap_tokens": 3072,
        "subagent_max_turns": 6,
        "subagent_max_workers": 3,
        "subagent_timeout_sec": 360,
        "subagent_reasoning_effort": "low",
        "subagent_no_think": True,
        "auditor_max_turns": 5,
        "auditor_timeout_sec": 240,
        "auditor_max_tokens": 2560,
        "auditor_no_think": True,
        "auditor_max_rounds": 2,
        "auditor_include_repro": True,
        "max_reasoning_chars": 16000,
    },
    "high": {
        "reasoning_effort": "high",
        "max_output_tokens": 16384,
        "max_turns": 85,
        "stall_warn_turns": 12,
        "stall_gate_turns": 18,
        "stall_stop_turns": 28,
        "audit_max_tokens": 3584,
        "reconcile_max_tokens": 4096,
        "qa_max_tokens": 2560,
        "worker_default_tokens": 2560,
        "worker_cap_tokens": 3584,
        "subagent_max_turns": 8,
        "subagent_max_workers": 4,
        "subagent_timeout_sec": 480,
        "subagent_reasoning_effort": "medium",
        "subagent_no_think": False,
        "auditor_max_turns": 6,
        "auditor_timeout_sec": 300,
        "auditor_max_tokens": 3072,
        "auditor_no_think": False,
        "auditor_max_rounds": 3,
        "auditor_include_repro": True,
        "max_reasoning_chars": 24000,
    },
    "max": {
        "reasoning_effort": "max",
        "max_output_tokens": 32000,
        "max_turns": 110,
        "stall_warn_turns": 14,
        "stall_gate_turns": 20,
        "stall_stop_turns": 30,
        "audit_max_tokens": 4096,
        "reconcile_max_tokens": 4096,
        "qa_max_tokens": 3200,
        "worker_default_tokens": 3072,
        "worker_cap_tokens": 4096,
        "subagent_max_turns": 10,
        "subagent_max_workers": 4,
        "subagent_timeout_sec": 600,
        "subagent_reasoning_effort": "medium",
        "subagent_no_think": False,
        "auditor_max_turns": 6,
        "auditor_timeout_sec": 360,
        "auditor_max_tokens": 3584,
        "auditor_no_think": False,
        "auditor_max_rounds": 3,
        "auditor_include_repro": True,
        "max_reasoning_chars": 32000,
    },
}


def resolve_effort_profile(
    effort_name: str | None = None,
    model: str | None = None,
    env: Any = None,
) -> dict[str, Any]:
  """Resolves the active `HARNESS_EFFORT` profile with optional env overrides."""
  env_map = os.environ if env is None else env
  raw = (
      effort_name
      if effort_name is not None
      else env_map.get("HARNESS_EFFORT", "high")
  )
  name = (raw or "high").strip().lower()
  if name not in EFFORT_PROFILES:
    name = "high"
  prof = dict(EFFORT_PROFILES[name])
  prof["harness_effort"] = name
  mdl = (
      model if model is not None else env_map.get("MODEL_NAME", MODEL)
  ).lower()
  explicit_reason = (env_map.get("REASONING_EFFORT") or "").strip()
  if explicit_reason:
    reasoning = explicit_reason
  else:
    reasoning = prof["reasoning_effort"]
    if reasoning == "max" and not any(m in mdl for m in MAX_EFFORT_MODELS):
      reasoning = "high"
  prof["reasoning_effort"] = reasoning

  def _int_override(env_key: str, prof_key: str) -> int:
    val = (env_map.get(env_key) or "").strip()
    return int(val) if val else int(prof[prof_key])

  prof["max_output_tokens"] = _int_override(
      "MAX_OUTPUT_TOKENS", "max_output_tokens"
  )
  prof["max_turns"] = _int_override("MAX_TURNS", "max_turns")
  prof["stall_warn_turns"] = _int_override(
      "STALL_WARN_TURNS", "stall_warn_turns"
  )
  prof["stall_gate_turns"] = _int_override(
      "STALL_GATE_TURNS", "stall_gate_turns"
  )
  prof["stall_stop_turns"] = _int_override(
      "STALL_STOP_TURNS", "stall_stop_turns"
  )
  prof["audit_max_tokens"] = _int_override(
      "AUDIT_MAX_TOKENS", "audit_max_tokens"
  )
  prof["reconcile_max_tokens"] = _int_override(
      "RECONCILE_MAX_TOKENS", "reconcile_max_tokens"
  )
  prof["qa_max_tokens"] = _int_override("QA_MAX_TOKENS", "qa_max_tokens")
  prof["worker_default_tokens"] = _int_override(
      "WORKER_DEFAULT_TOKENS", "worker_default_tokens"
  )
  prof["worker_cap_tokens"] = _int_override(
      "WORKER_CAP_TOKENS", "worker_cap_tokens"
  )
  prof["subagent_max_turns"] = _int_override(
      "SUBAGENT_MAX_TURNS", "subagent_max_turns"
  )
  prof["subagent_max_workers"] = _int_override(
      "SUBAGENT_MAX_WORKERS", "subagent_max_workers"
  )
  prof["subagent_timeout_sec"] = _int_override(
      "SUBAGENT_TIMEOUT_SEC", "subagent_timeout_sec"
  )
  raw_sub_reason = (env_map.get("SUBAGENT_REASONING_EFFORT") or "").strip().lower()
  sub_reason = raw_sub_reason or str(prof["subagent_reasoning_effort"]).lower()
  parent_reason = str(reasoning).lower()
  if sub_reason in _REASON_ORDER and parent_reason in _REASON_ORDER:
    if _REASON_ORDER[sub_reason] > _REASON_ORDER[parent_reason]:
      sub_reason = parent_reason
  prof["subagent_reasoning_effort"] = sub_reason

  def _bool_override(env_key: str, prof_key: str) -> bool:
    raw_val = (env_map.get(env_key) or "").strip().lower()
    if raw_val in ("1", "true", "yes"):
      return True
    if raw_val in ("0", "false", "no"):
      return False
    return bool(prof.get(prof_key, False))

  prof["subagent_no_think"] = _bool_override(
      "SUBAGENT_NO_THINK", "subagent_no_think"
  )
  prof["auditor_max_turns"] = _int_override(
      "AUDITOR_MAX_TURNS", "auditor_max_turns"
  )
  prof["auditor_timeout_sec"] = _int_override(
      "AUDITOR_TIMEOUT_SEC", "auditor_timeout_sec"
  )
  prof["auditor_max_tokens"] = _int_override(
      "AUDITOR_MAX_TOKENS", "auditor_max_tokens"
  )
  prof["auditor_no_think"] = _bool_override(
      "AUDITOR_NO_THINK", "auditor_no_think"
  )
  prof["auditor_max_rounds"] = _int_override(
      "AUDITOR_MAX_ROUNDS", "auditor_max_rounds"
  )
  prof["auditor_include_repro"] = _bool_override(
      "AUDITOR_INCLUDE_REPRO", "auditor_include_repro"
  )
  prof["max_reasoning_chars"] = _int_override(
      "MAX_REASONING_CHARS", "max_reasoning_chars"
  )
  return prof


_PROFILE = resolve_effort_profile()
HARNESS_EFFORT = _PROFILE["harness_effort"]
EFFORT = _PROFILE["reasoning_effort"]
DEFAULT_MAX_OUTPUT_TOKENS = _PROFILE["max_output_tokens"]
MAX_REASONING_CHARS = _PROFILE["max_reasoning_chars"]
_TEMP_ENV = os.environ.get("TEMPERATURE", "").strip()
TEMPERATURE_OPT: dict[str, Any] = (
    {"temperature": float(_TEMP_ENV)} if _TEMP_ENV else {}
)
_FREQ_ENV = os.environ.get("FREQUENCY_PENALTY", "").strip()
FREQ_PENALTY_OPT: dict[str, Any] = (
    {"frequency_penalty": float(_FREQ_ENV)} if _FREQ_ENV else {}
)
RESPONSES_MODELS = ("gpt-6",)
RESPONSES_ONLY = re.compile(
    r"/v1/responses|not supported.{0,80} in /v1/chat/completions"
)
CACHE_MARK = "claude" in MODEL.lower()
# HARNESS_MODE=lean: one agent, standard tools, the deliverable checker, stop-when-done and the
# regression guard; no 4-step workflow, vault briefs, auditor or parallel workers. Each piece can
# still be forced back on with its own variable. Compaction at 48k (lean v1) made the model re-read
# the source documents after every cut (three cuts by turn 78 on heat-rejection), so lean compacts
# at 96k. Without the workflow's draft step nothing asked for a first build: lean v1 explored for
# 58 turns before its first deliverable, so from LEAN_BUILD_BY_TURN on, while a deliverable is
# missing, the turn note asks for a first complete version (every LEAN_BUILD_EVERY turns).
HARNESS_MODE = os.environ.get("HARNESS_MODE", "full").strip().lower() or "full"
LEAN = HARNESS_MODE == "lean"
COMPACT_AT_TOKENS = int(os.environ.get("COMPACT_AT_TOKENS", "96000" if LEAN else "150000"))
LEAN_BUILD_BY_TURN = int(os.environ.get("LEAN_BUILD_BY_TURN", "20"))
LEAN_BUILD_EVERY = 8
TOOL_RESULT_CHARS = 30_000
TOOL_SPILL_CHARS = 30_000
DIRECT_MCP_CHARS = 40_000
MAX_TOOLS = 128
KEEP_RECENT_RESULTS = 12
KEEP_FULL_TOOL_RESULTS = 6
TRIM_TOOL_RESULT_CHARS = 1800
PARALLEL_AUDIT_WORKERS = int(os.environ.get("PARALLEL_AUDIT_WORKERS", "4"))
FINISH_MARGIN_SEC = 180
# The task's time limit, not MAX_TURNS, ends a run: when the turn budget runs out while time is
# left, it is extended by TURN_EXTENSION turns (default MAX_TURNS // 2, at least 10). MAX_TURNS still
# paces the workflow and notices. HARD_MAX_TURNS > 0 restores a hard cap (for quick local tests).
HARD_MAX_TURNS = int(os.environ.get("HARD_MAX_TURNS", "0") or 0)
TURN_EXTENSION = int(os.environ.get("TURN_EXTENSION", "0") or 0)
MIN_EXTEND_SEC = int(os.environ.get("MIN_EXTEND_SEC", "300") or 300)
# STOP_RULE=progress (lean default): no turn budget. The model finishes when done (checks still
# required); cost is bounded by TOKEN_CEILING (prompt + completion tokens); once the deliverables
# exist, every REBUILD_NUDGE_TURNS without a rebuild asks for one (or a finish); a stale finish is
# refused once. STALE_STOP_NUDGES > 0 stops after that many ignored requests (default 0: never).
# STOP_BACKSTOP_TURNS (or HARD_MAX_TURNS when set) is a safety net only. See
# harness/stop_rule.py. STOP_RULE=turns keeps the turn budget (full-mode default).
STOP_RULE = (os.environ.get("STOP_RULE") or ("progress" if LEAN else "turns")).strip().lower()
PROGRESS_STOP = STOP_RULE == "progress"
TOKEN_CEILING = int(os.environ.get("TOKEN_CEILING", "12000000") or 0)
REBUILD_NUDGE_TURNS = int(os.environ.get("REBUILD_NUDGE_TURNS", "20") or 20)
STALE_STOP_NUDGES = int(os.environ.get("STALE_STOP_NUDGES", "0") or 0)
INLINE_NUDGE_COUNT = int(os.environ.get("INLINE_NUDGE_COUNT", "6") or 0)
# After REBUILD_LOCK_NUDGES unanswered rebuild requests, reading sources is paused until the
# deliverables change on disk (the focus lock lifts on any file write, which a model can satisfy
# with a side file while it keeps re-reading). 0 turns it off; lean default 2 (~40 stale turns).
REBUILD_LOCK_NUDGES = int(os.environ.get("REBUILD_LOCK_NUDGES", "2" if LEAN else "0") or 0)
# Requirements review (harness/review.py): a tool-free call compares the task with a digest of the
# deliverables on disk at the first build, after rebuilds (at most every REVIEW_EVERY turns) and at
# the first finish per build. On by default in lean mode (full mode has its own auditors).
REQ_REVIEW = os.environ.get("REQ_REVIEW", "1" if LEAN else "0") not in ("0", "", "false", "no")
REVIEW_EVERY = int(os.environ.get("REVIEW_EVERY", "25") or 25)
REVIEW_MAX = int(os.environ.get("REVIEW_MAX", "6") or 6)
# T-052 progress board: every BOARD_EVERY turns (before the first build too) the reviewer scores the
# deliverables on disk against each requirement and names the cheapest missing ones. 0 = off.
BOARD_EVERY = int(os.environ.get("BOARD_EVERY", "10" if LEAN else "0") or 0)
# T-053 finish when done: once a board finds no requirement MISSING and at most DONE_PARTIAL_FRAC of
# them PARTIAL, with the deliverables passing their checks, the model is told it is done and gets
# FINISH_GRACE_TURNS for one last pass; then the run ends with the deliverables on disk (a rebuild
# in the grace turns is re-scored first). Qwen runs reached that state and kept going to the
# 150-turn cap, about a minute a turn. 0 = off.
FINISH_GRACE_TURNS = int(os.environ.get("FINISH_GRACE_TURNS", "6" if LEAN else "0") or 0)
DONE_PARTIAL_FRAC = float(os.environ.get("DONE_PARTIAL_FRAC", "0.1") or 0)
# T-055 binding board: while deliverables are missing, two boards in a row with the same MISSING
# requirements (or nothing met) engage the build lock (reading sources paused until every deliverable
# exists); with deliverables on disk, requirements MISSING on consecutive boards head the board as
# STILL MISSING and a finish is refused once per board while they remain. Overnight it16 read and
# viewed drawings for 30 turns with no deliverable through two build nudges and three boards; it13
# rebuilt for 40 turns while the same items stayed MISSING on four boards. 0 = off.
BOARD_LOCK = os.environ.get("BOARD_LOCK", "1" if LEAN else "0") not in ("0", "", "false", "no")
# T-060: compare the model's own check script with the task statement and name stated rules it never tests
CHECK_COVERAGE = os.environ.get("CHECK_COVERAGE", "1") not in ("0", "", "false", "no")
CHECK_COVERAGE_MAX = int(os.environ.get("CHECK_COVERAGE_MAX", "2") or 0)
# T-064: sweep the project documents for requirement clauses; report register coverage with the boards
REQ_SWEEP = os.environ.get("REQ_SWEEP", "1") not in ("0", "", "false", "no")
STOP_BACKSTOP_TURNS = HARD_MAX_TURNS or int(os.environ.get("STOP_BACKSTOP_TURNS", "400") or 400)
# Local testing only: end the run after this many seconds (0 = use the task's real limit), so every
# time-based rule (first draft, budget extension, finish margin, safety net) is exercised in a short
# run. Never set it in ple-harness/submission.yaml.
HARNESS_TIME_BUDGET_SEC = int(os.environ.get("HARNESS_TIME_BUDGET_SEC", "0") or 0)
# First-draft checkpoint: once this share of the time budget has gone, or this many turns, with
# a required deliverable still missing, the model is told to package a complete rough version now.
FIRST_DRAFT_FRACTION = float(os.environ.get("FIRST_DRAFT_FRACTION", "0.25") or 0.25)
FIRST_DRAFT_TURN = int(os.environ.get("FIRST_DRAFT_TURN", "30") or 30)
FIRST_DRAFT_REPEAT_TURNS = int(os.environ.get("FIRST_DRAFT_REPEAT_TURNS", "6") or 6)
# With a required deliverable missing and time left, a stall resets the read-only gate instead of
# ending the run, up to this many times.
STALL_RESCUES = int(os.environ.get("STALL_RESCUES", "3") or 3)
# T-014: 0 removes the parallel_workers tool from the lead agent (A/B its value on real runs).
PARALLEL_WORKERS = int(os.environ.get("PARALLEL_WORKERS", "0" if LEAN else "1") or 0)
# T-010: seconds allowed for the Turn-0 full-text extraction of every project document.
FULLTEXT_BUDGET_SEC = int(os.environ.get("FULLTEXT_BUDGET_SEC", "150") or 150)
# T-013: force the task mode (calc | document); empty = detect.
TASK_MODE = os.environ.get("TASK_MODE", "").strip().lower()
MAX_TURNS = _PROFILE["max_turns"]
STALL_WARN_TURNS = _PROFILE["stall_warn_turns"]
# After a main turn spends its whole reasoning cap (or loops), the next turns think lighter:
# this many turns after the first such turn in a workflow step, the rest of the step after
# the second.
LIGHT_THINK_TURNS = 6
STALL_GATE_TURNS = _PROFILE["stall_gate_turns"]
STALL_STOP_TURNS = _PROFILE["stall_stop_turns"]
AUDIT_MAX_TOKENS = _PROFILE["audit_max_tokens"]
RECONCILE_MAX_TOKENS = _PROFILE["reconcile_max_tokens"]
QA_MAX_TOKENS = _PROFILE["qa_max_tokens"]
WORKER_DEFAULT_TOKENS = _PROFILE["worker_default_tokens"]
WORKER_CAP_TOKENS = _PROFILE["worker_cap_tokens"]
SUBAGENT_MAX_TURNS = _PROFILE["subagent_max_turns"]
SUBAGENT_MAX_WORKERS = _PROFILE["subagent_max_workers"]
SUBAGENT_TIMEOUT_SEC = _PROFILE["subagent_timeout_sec"]
SUBAGENT_REASONING_EFFORT = _PROFILE["subagent_reasoning_effort"]
SUBAGENT_NO_THINK = _PROFILE["subagent_no_think"]
AUDITOR_MAX_TURNS = _PROFILE["auditor_max_turns"]
AUDITOR_TIMEOUT_SEC = _PROFILE["auditor_timeout_sec"]
AUDITOR_MAX_TOKENS = _PROFILE["auditor_max_tokens"]
AUDITOR_NO_THINK = _PROFILE["auditor_no_think"]
AUDITOR_MAX_ROUNDS = _PROFILE["auditor_max_rounds"]
AUDITOR_INCLUDE_REPRO = _PROFILE["auditor_include_repro"]
RETRY_WAITS = (5, 15, 30, 60, 120)

CONTEXT_FULL = re.compile(
    r"context.?(length|window|size|limit)|maximum context|too many"
    r" tokens|prompt is too long|maximum prompt length"
    r"|(input|prompt|request|messages?)\b[^.]{0,40}(too long|exceed)"
    r"|exceed[^.]{0,40}(token|context)",
    re.I,
)
WINDOW_RE = re.compile(
    r"maximum context length (?:is |of )?(\d+)"
    r"|context (?:window|length|size)(?: limit)?(?: is| of)? (\d+)"
    r"|tokens? > (\d+) maximum|maximum number of tokens allowed \((\d+)\)"
    r"|maximum prompt length is (\d+)",
    re.I,
)
PROMPT_RE = re.compile(
    r"(\d+) input tokens|(\d+) in the messages|prompt is too long: (\d+)"
    r"|input token count \((\d+)\)|request contains (\d+) tokens",
    re.I,
)
MIN_OUTPUT = 1024
UNREAD_KEEP = 600
CONTEXT_MARGIN = 1024
UNSUPPORTED = re.compile(
    r"unsupported|unrecogni[sz]ed|unknown|not supported|does not support|not"
    r" (allowed|permitted)"
    r"|extra (inputs|fields)|unexpected",
    re.I,
)
CALL_FIELDS = {"index", "id", "type", "function"}
FUNCTION_FIELDS = {"name", "arguments"}
DELTA_FIELDS = {
    "role",
    "content",
    "tool_calls",
    "function_call",
    "refusal",
    "audio",
    "annotations",
    "reasoning_content",
    "reasoning",
}
BAD_REQUEST = frozenset({
    "invalid_request_error",
    "context_length_exceeded",
    "invalid_value",
    "invalid_prompt",
})
