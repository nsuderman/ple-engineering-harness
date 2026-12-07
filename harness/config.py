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
        "max_reasoning_chars": 14000,
    },
    "medium": {
        "reasoning_effort": "medium",
        "max_output_tokens": 32000,
        "max_turns": 60,
        "stall_warn_turns": 10,
        "stall_gate_turns": 15,
        "stall_stop_turns": 22,
        "audit_max_tokens": 3072,
        "reconcile_max_tokens": 4096,
        "max_reasoning_chars": 16000,
    },
    "high": {
        "reasoning_effort": "high",
        "max_output_tokens": 32000,
        "max_turns": 85,
        "stall_warn_turns": 16,
        "stall_gate_turns": 24,
        "stall_stop_turns": 36,
        "audit_max_tokens": 8192,
        "reconcile_max_tokens": 8192,
        "max_reasoning_chars": 24000,
    },
    "max": {
        "reasoning_effort": "max",
        "max_output_tokens": 32000,
        "max_turns": 110,
        "stall_warn_turns": 18,
        "stall_gate_turns": 28,
        "stall_stop_turns": 42,
        "audit_max_tokens": 8192,
        "reconcile_max_tokens": 8192,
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
# Lean single-agent mode defaults: standard tools, deliverable checker, stop-when-done,
# regression guard, requirements review, and Turn-0 document dossier + CAD drawing detection.
HARNESS_MODE = "lean"
LEAN = True
COMPACT_AT_TOKENS = int(os.environ.get("COMPACT_AT_TOKENS", "96000"))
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
HARD_MAX_TURNS = int(os.environ.get("HARD_MAX_TURNS", "0") or 0)
TURN_EXTENSION = int(os.environ.get("TURN_EXTENSION", "0") or 0)
MIN_EXTEND_SEC = int(os.environ.get("MIN_EXTEND_SEC", "300") or 300)
STOP_RULE = (os.environ.get("STOP_RULE") or "progress").strip().lower()
PROGRESS_STOP = STOP_RULE == "progress"
TOKEN_CEILING = int(os.environ.get("TOKEN_CEILING", "12000000") or 0)
REBUILD_NUDGE_TURNS = int(os.environ.get("REBUILD_NUDGE_TURNS", "20") or 20)
STALE_STOP_NUDGES = int(os.environ.get("STALE_STOP_NUDGES", "0") or 0)
INLINE_NUDGE_COUNT = int(os.environ.get("INLINE_NUDGE_COUNT", "6") or 0)
REBUILD_LOCK_NUDGES = int(os.environ.get("REBUILD_LOCK_NUDGES", "2") or 0)
REQ_REVIEW = os.environ.get("REQ_REVIEW", "1") not in ("0", "", "false", "no")
REVIEW_EVERY = int(os.environ.get("REVIEW_EVERY", "25") or 25)
REVIEW_MAX = int(os.environ.get("REVIEW_MAX", "6") or 6)
BOARD_EVERY = int(os.environ.get("BOARD_EVERY", "10") or 0)
FINISH_GRACE_TURNS = int(os.environ.get("FINISH_GRACE_TURNS", "0") or 0)
DONE_PARTIAL_FRAC = float(os.environ.get("DONE_PARTIAL_FRAC", "0.1") or 0)
BOARD_LOCK = os.environ.get("BOARD_LOCK", "1") not in ("0", "", "false", "no")
CHECK_COVERAGE = os.environ.get("CHECK_COVERAGE", "1") not in ("0", "", "false", "no")
CHECK_COVERAGE_MAX = int(os.environ.get("CHECK_COVERAGE_MAX", "2") or 0)
REQ_SWEEP = os.environ.get("REQ_SWEEP", "1") not in ("0", "", "false", "no")
STOP_BACKSTOP_TURNS = HARD_MAX_TURNS or int(os.environ.get("STOP_BACKSTOP_TURNS", "400") or 400)
HARNESS_TIME_BUDGET_SEC = int(os.environ.get("HARNESS_TIME_BUDGET_SEC", "0") or 0)
FIRST_DRAFT_FRACTION = float(os.environ.get("FIRST_DRAFT_FRACTION", "0.25") or 0.25)
FIRST_DRAFT_TURN = int(os.environ.get("FIRST_DRAFT_TURN", "30") or 30)
FIRST_DRAFT_REPEAT_TURNS = int(os.environ.get("FIRST_DRAFT_REPEAT_TURNS", "6") or 6)
STALL_RESCUES = int(os.environ.get("STALL_RESCUES", "3") or 3)
FULLTEXT_BUDGET_SEC = int(os.environ.get("FULLTEXT_BUDGET_SEC", "150") or 150)
TASK_MODE = os.environ.get("TASK_MODE", "").strip().lower()
MAX_TURNS = _PROFILE["max_turns"]
STALL_WARN_TURNS = _PROFILE["stall_warn_turns"]
LIGHT_THINK_TURNS = 6
STALL_GATE_TURNS = _PROFILE["stall_gate_turns"]
STALL_STOP_TURNS = _PROFILE["stall_stop_turns"]
AUDIT_MAX_TOKENS = _PROFILE["audit_max_tokens"]
RECONCILE_MAX_TOKENS = _PROFILE["reconcile_max_tokens"]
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
