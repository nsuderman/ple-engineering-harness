"""Unified LLM streaming client (Chat Completions + Responses), loop guards, and remedies."""

from __future__ import annotations

import asyncio
import collections
import contextlib
import json
import os
import re
import time
from typing import Any
import types

import openai

from harness import config
from harness.config import (
    BAD_REQUEST,
    CACHE_MARK,
    CALL_FIELDS,
    COMPACT_AT_TOKENS,
    CONTEXT_FULL,
    CONTEXT_MARGIN,
    DEFAULT_MAX_OUTPUT_TOKENS,
    DELTA_FIELDS,
    EFFORT,
    FREQ_PENALTY_OPT,
    FUNCTION_FIELDS,
    MAX_REASONING_CHARS,
    MIN_OUTPUT,
    MODEL,
    PROMPT_RE,
    RESPONSES_MODELS,
    RESPONSES_ONLY,
    RETRY_WAITS,
    TEMPERATURE_OPT,
    UNREAD_KEEP,
    UNSUPPORTED,
    WINDOW_RE,
)

THINK_BLOCK_RE = re.compile(r"<think>.*?(?:</think>|$)", re.S)
CHANNEL_BLOCK_RE = re.compile(
    r"<\|channel>thought\b.*?(?:<channel\|>|$)|<\|channel>.*?<channel\|>|<\|/?channel\|?>",
    re.S,
)
_CONTENT_FILTER_RE = re.compile(
    r"content_filter|content[ _]management[ _]policy|jailbreak", re.I
)
LLM_AUDIT_PATH = "/tmp/_ple_vault/llm_audit.jsonl"


def _summarize_audit_messages(
    messages: list[dict[str, Any]],
) -> tuple[dict[str, int], str]:
  """Computes per-role char counts and a bounded preview of the trailing input."""
  role_chars: dict[str, int] = {}
  for m in messages:
    role = str(m.get("role") or "other")
    c = m.get("content")
    n = len(c) if isinstance(c, str) else len(str(c or ""))
    if m.get("tool_calls"):
      try:
        n += len(json.dumps(m["tool_calls"], ensure_ascii=False))
      except Exception:
        pass
    role_chars[role] = role_chars.get(role, 0) + n

  last_input = ""
  if messages and messages[-1].get("role") == "tool":
    trailing: list[str] = []
    for m in reversed(messages):
      if m.get("role") != "tool":
        break
      tc = str(m.get("content") or "")
      trailing.append(f"[tool] {tc[:400]}")
    trailing.reverse()
    last_input = "\n".join(trailing)[:1200]
  else:
    for m in reversed(messages):
      if m.get("role") != "system":
        c = m.get("content")
        last_input = (c if isinstance(c, str) else str(c or ""))[:1200]
        break
  return role_chars, last_input


def create_client() -> openai.AsyncOpenAI:
  """Instantiates the shared OpenAI-compatible async streaming client."""
  return openai.AsyncOpenAI(
      base_url=os.environ.get("MODEL_BASE_URL"),
      api_key=os.environ.get("MODEL_API_KEY") or "none",
      max_retries=0,
      timeout=900,
  )


def clip_text(text: str, limit: int) -> str:
  """Middle-truncates `text` to at most `limit` characters."""
  if len(text) <= limit:
    return text
  head = limit * 2 // 3
  return (
      f"{text[:head]}\n[... {len(text) - limit} characters cut"
      f" ...]\n{text[-(limit - head):]}"
  )


def _trim_local_tool_messages(
    messages: list[dict[str, Any]],
    keep_recent: int = 4,
    min_chars: int = 1400,
) -> int:
  """Compresses older tool outputs in a local message list to keep context small."""
  last_asst = max(
      (i for i, m in enumerate(messages) if m.get("role") == "assistant"),
      default=0,
  )
  unread_ids = {
      id(m) for m in messages[last_asst:] if m.get("role") == "tool"
  }
  tool_msgs = [m for m in messages if m.get("role") == "tool"]
  candidates = tool_msgs if keep_recent <= 0 else tool_msgs[:-keep_recent]
  trimmed = 0
  for m in candidates:
    if id(m) in unread_ids:
      continue
    content = m.get("content") or ""
    if (
        len(content) > min_chars
        and "[... older tool output trimmed" not in content
    ):
      keep_head = min(500, min_chars // 2)
      keep_tail = min(250, min_chars // 4)
      m["content"] = (
          content[:keep_head]
          + "\n[... older tool output trimmed to keep sub-agent context lean"
          " ...]\n"
          + (content[-keep_tail:] if keep_tail else "")
      )
      trimmed += 1
  return trimmed


def parse_arguments(call: dict[str, Any]) -> dict[str, Any] | str:
  """Parses a tool call's arguments into a dict or returns an error string."""

  def reject(constant: str) -> None:
    raise ValueError(f"{constant} is not valid JSON")

  try:
    args = json.loads(call["arguments"] or "{}", parse_constant=reject)
    if not isinstance(args, dict):
      raise ValueError("the arguments must be a JSON object")
    call["arguments"] = (
        json.dumps(args, ensure_ascii=False)
        .encode("utf-8", "replace")
        .decode("utf-8")
    )
    return args
  except ValueError as exc:
    call["arguments"] = "{}"
    return (
        f"error: the arguments are not a valid JSON object ({exc}); send the"
        " call again"
    )


def unique_name(name: str, taken: Any) -> str:
  """Truncates `name` to 64 chars and appends `_2`, `_3`, ... if in `taken`."""
  candidate, n = name[:64], 1
  while candidate in taken:
    n += 1
    candidate = f"{name[:63 - len(str(n))]}_{n}"
  return candidate


def visible(text: str) -> str:
  """Strips `<think>...</think>` and Gemma `<|channel>...<channel|>` blocks."""
  cleaned = THINK_BLOCK_RE.sub("", text or "")
  cleaned = CHANNEL_BLOCK_RE.sub("", cleaned)
  return cleaned.strip()


def _repeated_with_same_continuation(
    haystack: str, needle: str, min_hits: int, min_same_cont: int
) -> bool:
  """True when `needle` recurs with repeated suffix text, avoiding shared-prefix false positives."""
  if not needle:
    return False
  starts: list[int] = []
  pos, step = 0, len(needle)
  while (idx := haystack.find(needle, pos)) >= 0:
    starts.append(idx)
    pos = idx + step
  if len(starts) < min_hits:
    return False
  conts = [haystack[i + step : i + step + 24] for i in starts[:-1]]
  return bool(conts) and collections.Counter(conts).most_common(1)[0][1] >= min_same_cont


def is_repeating(text: str) -> bool:
  """Detects degenerate verbatim or near-verbatim prose/reasoning loops."""
  if not text or len(text) < 400:
    return False
  tail = text[-2400:]
  if len(tail) >= 240:
    probe = tail[-60:].strip()
    if (
        len(probe) >= 35
        and re.search(r"[A-Za-z0-9]", probe)
        and _repeated_with_same_continuation(tail, probe, 4, 2)
    ):
      return True
  raw_lines = [
      ln.strip()
      for ln in tail.splitlines()
      if len(ln.strip()) >= 8 and re.search(r"[A-Za-z0-9]", ln)
  ]
  run = 1
  for prev, curr in zip(raw_lines, raw_lines[1:]):
    if curr == prev:
      run += 1
      if run >= 4:
        return True
    else:
      run = 1
  chunks = [ln for ln in raw_lines if len(ln) >= 12]
  if len(chunks) < 10:
    chunks = [
        s.strip()
        for s in re.split(r"(?:[.!?]+(?:\s|$)|\n+)", tail)
        if len(s.strip()) >= 12 and re.search(r"[A-Za-z0-9]", s)
    ]
  if len(chunks) >= 10:
    top = collections.Counter(chunks).most_common(1)[0][1]
    uniq_ratio = len(set(chunks)) / len(chunks)
    if top >= 4 and uniq_ratio <= 0.50:
      return True
  tail600 = text[-600:]
  if len(tail600) >= 200:
    probe16 = tail600[-28:].strip()
    if (
        len(probe16) >= 16
        and re.search(r"[A-Za-z0-9]", probe16)
        and _repeated_with_same_continuation(tail600, probe16, 6, 3)
    ):
      return True
  if re.search(
      r"([)\]}]\s*){24,}$|([)\]}.,;!?*#\-]\s+){20,}[)\]}.,;!?*#\-]?$",
      text[-1600:],
  ):
    return True
  return False


def is_repeating_code(text: str) -> bool:
  """Detects degenerate loops in JSON/code tool arguments without blocking normal multi-case scripts."""
  if not text or len(text) < 1800:
    return False
  if (
      re.search(r"(\\_\\{){5,}", text[-800:])
      or text[-800:].count(r"\_\_{") >= 3
      or text[-800:].count(r"\_") >= 20
  ):
    return True
  tail = text[-2400:]
  if len(tail) >= 240:
    probe = tail[-60:].strip()
    if (
        len(probe) >= 50
        and re.search(r"[A-Za-z0-9]", probe)
        and tail.count(probe) >= 6
    ):
      return True
  raw_lines = [
      ln.strip()
      for ln in tail.splitlines()
      if len(ln.strip()) >= 12 and re.search(r"[A-Za-z0-9]", ln)
  ]
  run = 1
  for prev, curr in zip(raw_lines, raw_lines[1:]):
    if curr == prev:
      run += 1
      if run >= 8:
        return True
    else:
      run = 1
  chunks = [ln for ln in raw_lines if len(ln) >= 16]
  if len(chunks) >= 20:
    top = collections.Counter(chunks).most_common(1)[0][1]
    uniq_ratio = len(set(chunks)) / len(chunks)
    if top >= 8 and uniq_ratio <= 0.25:
      return True
  tail600 = text[-600:]
  if len(tail600) >= 200:
    probe20 = tail600[-28:].strip()
    if (
        len(probe20) >= 20
        and re.search(r"[A-Za-z0-9]", probe20)
        and tail600.count(probe20) >= 12
    ):
      return True
  if re.search(
      r"([)\]}]\s*){32,}$|([)\]}.,;!?*#\-]\s+){28,}[)\]}.,;!?*#\-]?$",
      text[-1600:],
  ):
    return True
  return False


def extra_fields(part: Any, known: set[str]) -> dict[str, Any]:
  """Extracts non-null extra fields from a streamed SDK object `part`."""
  fields = getattr(part, "model_extra", None) or {}
  return {k: v for k, v in fields.items() if k not in known and v is not None}


def merged(old: Any, new: Any, key: str = "") -> Any:
  """Merges a single delta's extra field value `new` into `old`."""
  if key == "thinking_blocks" and isinstance(new, list):
    return thinking_blocks(old if isinstance(old, list) else [], new)
  if isinstance(old, dict) and isinstance(new, dict):
    return {**old, **{k: merged(old.get(k), v, k) for k, v in new.items()}}
  if isinstance(old, list) and isinstance(new, list):
    return old + new
  return new


def thinking_blocks(
    blocks: list[dict[str, Any]], new: list[Any]
) -> list[dict[str, Any]]:
  """Accumulates streamed Claude `thinking_blocks` deltas."""
  out = [dict(b) for b in blocks]
  for b in new:
    if not isinstance(b, dict):
      continue
    last = out[-1] if out else None
    if (
        last is None
        or last.get("signature")
        or last.get("data")
        or b.get("data")
        or last.get("type") != b.get("type")
    ):
      out.append(dict(b))
      continue
    last["thinking"] = (last.get("thinking") or "") + (b.get("thinking") or "")
    if b.get("signature"):
      last["signature"] = b["signature"]
  return out


def signed(block: Any) -> bool:
  """Returns whether `block` has a `signature` or redacted `data` field."""
  return isinstance(block, dict) and bool(
      block.get("signature") or block.get("data")
  )


def drop_thinking(
    message: dict[str, Any], unless: Any = lambda block: False
) -> dict[str, Any]:
  """Filters `thinking_blocks` in `message`, keeping blocks matching `unless`."""
  if isinstance(message.get("thinking_blocks"), list):
    message["thinking_blocks"] = [
        b for b in message["thinking_blocks"] if unless(b)
    ]
  fields = message.get("provider_specific_fields")
  if isinstance(fields, dict) and isinstance(
      fields.get("thinking_blocks"), list
  ):
    message["provider_specific_fields"] = {
        **fields,
        "thinking_blocks": [b for b in fields["thinking_blocks"] if unless(b)],
    }
  return message


def marked(messages: list[dict[str, Any]]) -> list[dict[str, Any]]:
  """Marks cache breakpoints on Chat Completions prompts for Claude models."""
  if not CACHE_MARK:
    return messages
  out = list(messages)
  for i in {0, len(out) - 1}:
    m, content = out[i], out[i].get("content")
    if isinstance(content, str) and content:
      out[i] = {
          **m,
          "content": [{
              "type": "text",
              "text": content,
              "cache_control": {"type": "ephemeral"},
          }],
      }
    elif isinstance(content, list) and content:
      parts = [dict(p) for p in content]
      parts[-1]["cache_control"] = {"type": "ephemeral"}
      out[i] = {**m, "content": parts}
    else:
      out[i] = {**m, "cache_control": {"type": "ephemeral"}}
  return out


def response_input(messages: list[dict[str, Any]]) -> list[dict[str, Any]]:
  """Converts Chat Completions messages into Responses API input items."""
  items = []
  for m in messages:
    if m["role"] == "tool":
      items.append({
          "type": "function_call_output",
          "call_id": m["tool_call_id"],
          "output": m["content"],
      })
    elif m["role"] != "assistant":
      content = m["content"]
      if isinstance(content, list):  # text and pictures (T-019)
        content = [
            {"type": "input_image", "image_url": p["image_url"]["url"]}
            if p.get("type") == "image_url"
            else {"type": "input_text", "text": p.get("text", "")}
            for p in content
        ]
      items.append({"role": m["role"], "content": content})
    elif "output_items" in m:
      calls = iter(m.get("tool_calls") or [])
      for item in m["output_items"]:
        call = None
        if item.get("type") == "function_call":
          call = next(calls, None)
        if call:
          item = {
              **item,
              "call_id": call["id"],
              "name": call["function"]["name"],
              "arguments": call["function"]["arguments"],
          }
        items.append(item)
    else:
      if m.get("content"):
        items.append({"role": "assistant", "content": m["content"]})
      items += [
          {
              "type": "function_call",
              "call_id": c["id"],
              "name": c["function"]["name"],
              "arguments": c["function"]["arguments"],
          }
          for c in m.get("tool_calls") or []
      ]
  return items


def chat_usage(usage: Any) -> Any:
  """Returns Responses API `usage` normalized to Chat Completions fields."""
  if usage is None:
    return None
  details = getattr(usage, "input_tokens_details", None)
  return types.SimpleNamespace(
      prompt_tokens=usage.input_tokens or 0,
      completion_tokens=usage.output_tokens or 0,
      prompt_tokens_details=types.SimpleNamespace(
          cached_tokens=getattr(details, "cached_tokens", 0) or 0
      ),
  )


class Reply:
  """Accumulates a streamed chat-completion response and its tool calls."""

  def __init__(self) -> None:
    self.text, self.reasoning, self.calls, self.usage, self.finish = (
        "",
        "",
        {},
        None,
        None,
    )
    self.extra: dict[str, Any] = {}
    self._by_index: dict[int, int] = {}
    self._by_id: dict[str, int] = {}
    self._last: int | None = None

  def add_call(self, part: Any) -> None:
    """Adds one streamed tool-call delta to the accumulated calls."""
    index, call_id = (
        getattr(part, "index", None),
        getattr(part, "id", None) or "",
    )
    function = getattr(part, "function", None)
    name = (getattr(function, "name", None) or "") if function else ""
    key = self._by_index.get(index) if index is not None else None
    if (
        key is not None
        and call_id
        and self.calls[key]["id"] not in ("", call_id)
    ):
      key = None
    if (
        key is not None
        and not call_id
        and name
        and self._another_call(self.calls[key], name)
    ):
      key = None
    if key is None and call_id:
      key = self._by_id.get(call_id)
    if (
        key is None
        and index is None
        and not call_id
        and self._last is not None
        and not (name and self._another_call(self.calls[self._last], name))
    ):
      key = self._last
    if key is None:
      key = len(self.calls)
      self.calls[key] = {
          "id": "",
          "name": "",
          "arguments": "",
          "extra": {},
          "function_extra": {},
      }
    if index is not None:
      self._by_index[index] = key
    if call_id:
      self._by_id[call_id] = key
    call = self.calls[key]
    call["id"] = call["id"] or call_id
    call["name"] = call["name"] or name
    call["arguments"] += (
        (getattr(function, "arguments", None) or "") if function else ""
    )
    call["extra"] = merged(call["extra"], extra_fields(part, CALL_FIELDS))
    if function:
      call["function_extra"] = merged(
          call["function_extra"], extra_fields(function, FUNCTION_FIELDS)
      )
    self._last = key

  @staticmethod
  def _another_call(call: dict[str, Any], name: str) -> bool:
    """Checks whether a nameless-ID delta for `name` starts a new tool call."""
    if not call["name"]:
      return False
    if name != call["name"]:
      return True
    try:
      return isinstance(json.loads(call["arguments"]), dict)
    except ValueError:
      return False

  def message(self) -> dict[str, Any]:
    """Builds the assistant message dict for the conversation history."""
    clean_text = CHANNEL_BLOCK_RE.sub("", self.text or "").strip()
    message: dict[str, Any] = {
        **self.extra,
        "role": "assistant",
        "content": clean_text or None,
    }
    if self.calls:
      message["tool_calls"] = [
          {
              **c["extra"],
              "id": c["id"],
              "type": "function",
              "function": {
                  **c["function_extra"],
                  "name": c["name"],
                  "arguments": c["arguments"],
              },
          }
          for c in self.calls.values()
      ]
    if self.reasoning:
      message["reasoning_content"] = self.reasoning
    return drop_thinking(message, unless=signed)


class OutOfTime(Exception):  # pylint: disable=g-bad-exception-name
  """Raised when retrying a failed model call would exceed the time budget."""


class CutOff(asyncio.TimeoutError):  # pylint: disable=g-bad-exception-name
  """Raised when a streamed reply is cut off by its per-call deadline."""


class StreamBadRequest(openai.OpenAIError):  # pylint: disable=g-bad-exception-name
  """Raised when an SSE stream reports a non-retryable bad request error."""


class StreamCut(openai.OpenAIError):  # pylint: disable=g-bad-exception-name
  """Raised when an SSE stream ends before reporting a finish reason."""


def stream_error(error: Any) -> openai.OpenAIError:
  """Classifies an in-stream error object as a bad request or a truncated stream."""

  def field(name: str) -> Any:
    if isinstance(error, dict):
      return error.get(name)
    return getattr(error, name, None)

  message = str(field("message") or "")
  named = {field("type"), field("code")} & BAD_REQUEST
  if named or CONTEXT_FULL.search(message):
    return StreamBadRequest(message)
  return StreamCut(f"the stream reported an error: {message}")


class LLMRuntime:
  """Stateful streaming runtime with auto-remedy, Responses fallback, and no_think."""

  def __init__(self, client: openai.AsyncOpenAI | None = None):
    self.client = client if client is not None else create_client()
    self.prompt_tokens = 0
    self.cache_prompt_tokens = 0  # prompt and cached tokens of calls that reported usage
    self.completion_tokens_total = 0
    self.cache_hit_tokens = 0
    self.output_ceiling = DEFAULT_MAX_OUTPUT_TOKENS
    self.context_window: int | None = None
    self.max_output = self.output_ceiling
    self.token_limit = "max_completion_tokens"
    self.effort = {"reasoning_effort": EFFORT}
    self.temperature = dict(TEMPERATURE_OPT)
    self.frequency_penalty = dict(FREQ_PENALTY_OPT)
    self.responses = MODEL.lower().startswith(RESPONSES_MODELS)
    self.allow_chat_template_kwargs = True
    self._last_main_used_no_think = False
    # Set by the main loop after a turn spent its whole reasoning cap: low effort, half the cap.
    self.light_think = False
    self._param_lock = asyncio.Lock()
    self._audit_lock = asyncio.Lock()
    self._audit_seq = 0

  async def _log_audit(
      self,
      session: Any,
      *,
      caller: str,
      turn: int,
      messages: list[dict[str, Any]],
      reply: Reply | None,
      elapsed_s: float,
      tool_choice: str,
      tools_count: int,
      no_think: bool,
      error: str = "",
  ) -> None:
    """Appends one bounded per-call audit record to `/tmp/_ple_vault/llm_audit.jsonl`."""
    try:
      role_chars, last_input = _summarize_audit_messages(messages)
      usage = getattr(reply, "usage", None) if reply else None
      ptok = int(getattr(usage, "prompt_tokens", 0) or 0) if usage else 0
      ctok = int(getattr(usage, "completion_tokens", 0) or 0) if usage else 0
      details = getattr(usage, "prompt_tokens_details", None) if usage else None
      cached = int(getattr(details, "cached_tokens", 0) or 0) if details else 0
      raw_text = (reply.text or "") if reply else ""
      vis_text = visible(raw_text) if raw_text else ""
      raw_reas = (reply.reasoning or "") if reply else ""
      vis_reas = visible(raw_reas) if raw_reas else ""
      calls = (
          [
              {
                  "name": c.get("name", ""),
                  "args_chars": len(c.get("arguments") or ""),
                  "args_preview": (c.get("arguments") or "")[:600],
              }
              for c in reply.calls.values()
          ]
          if reply and reply.calls
          else []
      )
      finish = reply.finish if reply else "error"
      async with self._audit_lock:
        self._audit_seq += 1
        rec = {
            "seq": self._audit_seq,
            "t": round(time.time(), 2),
            "caller": caller,
            "turn": int(turn),
            "model": config.MODEL,
            "api": "responses" if self.responses else "chat",
            "no_think": bool(no_think),
            "tool_choice": str(tool_choice),
            "tools_count": int(tools_count),
            "elapsed_s": round(elapsed_s, 2),
            "finish": finish,
            "prompt_tokens": ptok,
            "completion_tokens": ctok,
            "cached_tokens": cached,
            "msg_count": len(messages),
            "role_chars": role_chars,
            "last_input": last_input,
            "response_text_chars": len(vis_text),
            "response_text": vis_text[:2400],
            "reasoning_chars": len(vis_reas),
            "reasoning_preview": vis_reas[:800] if vis_reas else "",
            "tool_calls": calls,
            "error": error[:300] if error else "",
        }
        line = json.dumps(rec, ensure_ascii=False) + "\n"
        await session.write_file(LLM_AUDIT_PATH, line, append=True)
    except Exception:
      pass

  async def _consume_chat_stream(
      self,
      reply: Reply,
      kwargs: dict[str, Any],
      *,
      check_tool_args: bool = True,
      close_on_loop: bool = False,
      max_reasoning_chars: int = 0,
  ) -> None:
    """Streams Chat Completions chunks into `reply` with loop detection."""
    stream = await self.client.chat.completions.create(**kwargs)
    last_chk = 0
    try:
      async for chunk in stream:
        reply.usage = chunk.usage or reply.usage
        if not chunk.choices:
          continue
        delta = chunk.choices[0].delta
        reply.finish = chunk.choices[0].finish_reason or reply.finish
        reply.text += delta.content or ""
        reply.reasoning += (
            getattr(delta, "reasoning_content", None)
            or getattr(delta, "reasoning", None)
            or ""
        )
        reply.extra = merged(reply.extra, extra_fields(delta, DELTA_FIELDS))
        for part in delta.tool_calls or []:
          reply.add_call(part)
        if (
            max_reasoning_chars > 0
            and not reply.text
            and not reply.calls
            and len(reply.reasoning) >= max_reasoning_chars
        ):
          reply.finish = "reasoning_cap"
          with contextlib.suppress(Exception):
            await stream.close()
          break
        call_args_len = (
            sum(len(c["arguments"]) for c in reply.calls.values())
            if check_tool_args
            else 0
        )
        tot = len(reply.text) + len(reply.reasoning) + call_args_len
        if tot >= 400 and tot - last_chk >= 120:
          last_chk = tot
          loop_detected = is_repeating(reply.text) or is_repeating(
              reply.reasoning
          )
          if not loop_detected and check_tool_args:
            loop_detected = any(
                is_repeating_code(c["arguments"].replace("\\n", "\n"))
                for c in reply.calls.values()
            )
          if loop_detected:
            reply.finish = "repetition_loop"
            if close_on_loop:
              with contextlib.suppress(Exception):
                await stream.close()
            break
    finally:
      with contextlib.suppress(Exception):
        await stream.close()

  async def _consume_responses_stream(
      self,
      reply: Reply,
      messages: list[dict[str, Any]],
      tools: list[dict[str, Any]],
      tool_choice: str,
      max_output: int,
      reasoning_effort: str | None = None,
      *,
      require_nonempty_tools: bool = True,
  ) -> None:
    """Streams Responses API events into `reply`."""
    resp_tools = [
        {"type": "function", **t["function"], "strict": False} for t in tools
    ]
    kwargs: dict[str, Any] = {
        "model": MODEL,
        "input": response_input(messages),
        "tools": resp_tools,
        "stream": True,
        "store": False,
        "include": ["reasoning.encrypted_content"],
        "max_output_tokens": max_output,
    }
    if not require_nonempty_tools or tools:
      kwargs["tool_choice"] = tool_choice
    if reasoning_effort:
      kwargs["reasoning"] = {"effort": reasoning_effort}
    stream = await self.client.responses.create(**kwargs)
    try:
      async for event in stream:
        kind = getattr(event, "type", "")
        if kind == "response.output_text.delta":
          reply.text += event.delta or ""
        elif kind in ("error", "response.failed"):
          raise stream_error(
              getattr(getattr(event, "response", None), "error", None) or event
          )
        elif kind in ("response.completed", "response.incomplete"):
          done = event.response
          items = [i.model_dump(exclude_none=True) for i in done.output or []]
          reply.extra = {"output_items": items}
          reply.text = "".join(
              part.get("text", "")
              for item in items
              if item.get("type") == "message"
              for part in item.get("content") or []
              if part.get("type") == "output_text"
          )
          for item in items:
            if item.get("type") == "function_call":
              reply.calls[len(reply.calls)] = {
                  "id": item.get("call_id") or "",
                  "name": item.get("name") or "",
                  "arguments": item.get("arguments") or "",
                  "extra": {},
                  "function_extra": {},
              }
          reply.usage = chat_usage(done.usage)
          reason = getattr(done.incomplete_details, "reason", None)
          if kind == "response.completed":
            reply.finish = "tool_calls" if reply.calls else "stop"
          else:
            reply.finish = reason if reason == "content_filter" else "length"
    finally:
      with contextlib.suppress(Exception):
        await stream.close()

  async def stream_main(
      self,
      session: Any,
      messages: list[dict[str, Any]],
      tools: list[dict[str, Any]],
      tool_choice: str,
      reserve: float,
      head: str | None = None,
      audit_caller: str = "architect",
      audit_turn: int = 0,
      no_think: bool = False,
  ) -> Reply:
    """Streams one main-agent completion up to `reserve` seconds before deadline."""
    left = session.time_left()
    self.max_output = self.output_limit()
    use_no_think = bool(no_think and self.allow_chat_template_kwargs)
    self._last_main_used_no_think = use_no_think
    light = bool(self.light_think or no_think) and not use_no_think
    effort = dict(self.effort)
    if light and effort.get("reasoning_effort") not in (None, "minimal", "low"):
      effort["reasoning_effort"] = "low"
    # light thinking lowers the effort only: a halved cap cut real work and caused most re-caps
    reasoning_cap = 0 if use_no_think else MAX_REASONING_CHARS
    reply = Reply()
    t0 = time.monotonic()

    async def _read() -> None:
      if self.responses:
        await self._consume_responses_stream(
            reply,
            messages,
            tools,
            tool_choice,
            self.max_output,
            reasoning_effort=(
                None if use_no_think else effort.get("reasoning_effort")
            ),
            require_nonempty_tools=False,
        )
        return
      kwargs: dict[str, Any] = {
          "model": MODEL,
          "messages": marked(messages),
          "tools": tools,
          "tool_choice": tool_choice,
          "stream": True,
          "stream_options": {"include_usage": True},
          **self.temperature,
          **self.frequency_penalty,
          self.token_limit: self.max_output,
      }
      if use_no_think:
        kwargs["extra_body"] = {
            "chat_template_kwargs": {"enable_thinking": False}
        }
      else:
        kwargs.update(effort)
      await self._consume_chat_stream(
          reply,
          kwargs,
          check_tool_args=True,
          close_on_loop=True,
          max_reasoning_chars=reasoning_cap,
      )

    try:
      await asyncio.wait_for(_read(), None if left is None else left - reserve)
    except (asyncio.TimeoutError, asyncio.CancelledError) as exc:
      if head is not None:
        session.final_message = visible(head + reply.text) or session.final_message
      if isinstance(exc, asyncio.CancelledError):
        raise
      await self._log_audit(
          session,
          caller=audit_caller,
          turn=audit_turn,
          messages=messages,
          reply=reply,
          elapsed_s=time.monotonic() - t0,
          tool_choice=tool_choice,
          tools_count=len(tools),
          no_think=use_no_think,
          error="CutOff",
      )
      raise CutOff() from None
    except openai.APIError as exc:
      said = {
          "message": getattr(exc, "message", None) or str(exc),
          "type": getattr(exc, "type", None),
          "code": getattr(exc, "code", None),
      }
      await self._log_audit(
          session,
          caller=audit_caller,
          turn=audit_turn,
          messages=messages,
          reply=reply,
          elapsed_s=time.monotonic() - t0,
          tool_choice=tool_choice,
          tools_count=len(tools),
          no_think=use_no_think,
          error=f"{type(exc).__name__}: {said['message']}",
      )
      if isinstance(exc, openai.APIStatusError) or isinstance(
          stream_error(said), StreamCut
      ):
        raise
      raise StreamBadRequest(said["message"]) from exc
    for n, call in reply.calls.items():
      call["id"] = call["id"] or f"call_{n}_{len(messages)}"
      call["name"] = call["name"].split("<|")[0].strip()
    await self._log_audit(
        session,
        caller=audit_caller,
        turn=audit_turn,
        messages=messages,
        reply=reply,
        elapsed_s=time.monotonic() - t0,
        tool_choice=tool_choice,
        tools_count=len(tools),
        no_think=use_no_think,
    )
    return reply

  async def complete(
      self,
      session: Any,
      messages: list[dict[str, Any]],
      tools: list[dict[str, Any]],
      tool_choice: str = "auto",
      reserve: float = 0.0,
      head: str | None = None,
      remedy_fn: Any = None,
      estimate_fn: Any = None,
      audit_caller: str = "architect",
      audit_turn: int = 0,
      no_think: bool = False,
  ) -> Reply:
    """Streams one main-agent completion with retries and auto-remedy."""
    waits = iter(RETRY_WAITS)
    tries = 0
    cf_tries = 0
    while True:
      try:
        reply = await self.stream_main(
            session,
            messages,
            tools,
            tool_choice,
            reserve,
            head,
            audit_caller=audit_caller,
            audit_turn=audit_turn,
            no_think=no_think,
        )
        if reply.finish is None:
          raise StreamCut("the stream ended without a finish reason")
        await self.record(session, reply, estimate_fn)
        return reply
      except openai.APIStatusError as exc:
        err_str = str(exc)
        if exc.status_code == 400 and (
            (remedy_fn and await remedy_fn(err_str))
            or self.drop_chat_template_kwargs(err_str)
        ):
          continue
        if (
            exc.status_code == 400
            and cf_tries < 3
            and _CONTENT_FILTER_RE.search(err_str)
        ):
          cf_tries += 1
          failure = exc
        elif not (exc.status_code in (408, 409, 429) or exc.status_code >= 500):
          raise
        else:
          failure = exc
      except StreamBadRequest as exc:
        err_str = str(exc)
        if (
            (remedy_fn and await remedy_fn(err_str))
            or self.drop_chat_template_kwargs(err_str)
        ):
          continue
        if cf_tries < 3 and _CONTENT_FILTER_RE.search(err_str):
          cf_tries += 1
          failure = exc
        else:
          raise
      except (openai.APIError, StreamCut) as exc:
        failure = exc
      # After the schedule, keep retrying at its longest wait while time remains (an outage or
      # rate limit can outlast four minutes); with no deadline, give up after 10 tries.
      tries += 1
      wait = next(waits, RETRY_WAITS[-1])
      left = session.time_left()
      if left is None and tries >= 10:
        raise failure
      if left is not None and left - wait < reserve:
        await session.log(
            f"model call failed ({str(failure)[:300]}); no time left to wait"
            f" {wait}s"
        )
        raise OutOfTime(str(failure)[:300]) from failure
      await session.log(
          f"model call failed ({str(failure)[:300]}); again in {wait}s"
      )
      await asyncio.sleep(wait)

  async def stream_subagent_turn(
      self,
      session: Any,
      messages: list[dict[str, Any]],
      tools: list[dict[str, Any]],
      tool_choice: str,
      max_output: int,
      timeout_sec: float,
      finish_margin: float,
      reasoning_effort: str | None = None,
      no_think: bool = False,
      audit_caller: str = "subagent",
      audit_turn: int = 0,
  ) -> Reply:
    """Streams one sub-agent completion without mutating main conversation state."""
    deadline = time.monotonic() + max(10.0, float(timeout_sec))
    local_cap = max(MIN_OUTPUT, int(max_output))
    for attempt in range(3):
      rem_batch = deadline - time.monotonic()
      left_now = session.time_left()
      rem_task = (
          rem_batch if left_now is None else left_now - (finish_margin + 10)
      )
      rem_call = min(rem_batch, rem_task)
      if rem_call < 8:
        raise CutOff("sub-agent time budget exhausted")
      reply = Reply()
      t0 = time.monotonic()
      try:
        async def _do_stream() -> None:
          use_no_think = bool(no_think and self.allow_chat_template_kwargs)
          effort_opt: dict[str, Any] = {}
          if not use_no_think and self.effort:
            re_val = "low" if no_think else (reasoning_effort or self.effort.get("reasoning_effort"))
            if re_val:
              effort_opt = {"reasoning_effort": re_val}
          if self.responses:
            re_val = effort_opt.get("reasoning_effort")
            await self._consume_responses_stream(
                reply,
                messages,
                tools,
                tool_choice,
                local_cap,
                reasoning_effort=re_val,
                require_nonempty_tools=True,
            )
            return
          kwargs: dict[str, Any] = {
              "model": MODEL,
              "messages": marked(messages),
              "stream": True,
              "stream_options": {"include_usage": True},
              **self.temperature,
              **self.frequency_penalty,
              self.token_limit: local_cap,
          }
          if use_no_think:
            kwargs["extra_body"] = {
                "chat_template_kwargs": {"enable_thinking": False}
            }
          else:
            kwargs.update(effort_opt)
          if tools:
            kwargs["tools"] = tools
            kwargs["tool_choice"] = tool_choice
          await self._consume_chat_stream(
              reply, kwargs, check_tool_args=True, close_on_loop=False
          )

        try:
          await asyncio.wait_for(_do_stream(), rem_call)
        except asyncio.TimeoutError as exc:
          await self._log_audit(
              session,
              caller=audit_caller,
              turn=audit_turn,
              messages=messages,
              reply=reply,
              elapsed_s=time.monotonic() - t0,
              tool_choice=tool_choice,
              tools_count=len(tools),
              no_think=no_think,
              error="CutOff: sub-agent call timed out",
          )
          raise CutOff("sub-agent call timed out") from exc
        except openai.APIError as exc:
          said = {
              "message": getattr(exc, "message", None) or str(exc),
              "type": getattr(exc, "type", None),
              "code": getattr(exc, "code", None),
          }
          if isinstance(exc, openai.APIStatusError) or isinstance(
              stream_error(said), StreamCut
          ):
            raise
          raise StreamBadRequest(said["message"]) from exc

        if reply.finish is None:
          raise StreamCut("sub-agent stream ended without a finish reason")
        for n, call in reply.calls.items():
          call["id"] = call["id"] or f"subcall_{n}_{len(messages)}"
          call["name"] = call["name"].split("<|")[0].strip()
        await self.report(session, reply)
        await self._log_audit(
            session,
            caller=audit_caller,
            turn=audit_turn,
            messages=messages,
            reply=reply,
            elapsed_s=time.monotonic() - t0,
            tool_choice=tool_choice,
            tools_count=len(tools),
            no_think=no_think,
        )
        return reply
      except (openai.APIStatusError, StreamBadRequest) as exc:
        err_str = str(exc)
        await self._log_audit(
            session,
            caller=audit_caller,
            turn=audit_turn,
            messages=messages,
            reply=reply,
            elapsed_s=time.monotonic() - t0,
            tool_choice=tool_choice,
            tools_count=len(tools),
            no_think=no_think,
            error=f"{type(exc).__name__}: {err_str}",
        )
        is_bad_req = isinstance(exc, StreamBadRequest) or (
            isinstance(exc, openai.APIStatusError) and exc.status_code == 400
        )
        if is_bad_req:
          if CONTEXT_FULL.search(err_str):
            if _trim_local_tool_messages(messages, keep_recent=0, min_chars=350):
              continue
            if local_cap > MIN_OUTPUT:
              local_cap = max(MIN_OUTPUT, local_cap // 2)
              continue
            last_asst = max(
                (
                    i
                    for i, m in enumerate(messages)
                    if m.get("role") == "assistant"
                ),
                default=0,
            )
            clipped_unread = False
            for m in messages[last_asst:]:
              if m.get("role") == "tool" and len(m.get("content") or "") > 2 * UNREAD_KEEP:
                m["content"] = clip_text(
                    m["content"], max(UNREAD_KEEP, len(m["content"]) // 2)
                )
                clipped_unread = True
            if clipped_unread:
              continue
            raise
          async with self._param_lock:
            fixed = bool(
                self.use_responses(err_str)
                or self.use_max_tokens(err_str)
                or self.drop_effort(err_str)
                or self.drop_temperature(err_str)
                or self.drop_frequency_penalty(err_str)
            )
            if (
                not fixed
                and no_think
                and self.allow_chat_template_kwargs
                and (
                    "chat_template_kwargs" in err_str
                    or "enable_thinking" in err_str
                    or UNSUPPORTED.search(err_str)
                )
            ):
              self.allow_chat_template_kwargs = False
              fixed = True
            if (
                not fixed
                and not UNSUPPORTED.search(err_str)
                and re.search(
                    r"max_?(completion_)?tokens|maxOutputTokens|output tokens|at most \d+",
                    err_str,
                    re.I,
                )
                and local_cap > MIN_OUTPUT
            ):
              local_cap = max(MIN_OUTPUT, local_cap // 2)
              fixed = True
          if fixed:
            continue
          if _CONTENT_FILTER_RE.search(err_str) and attempt < 2:
            wait = 5 if attempt == 0 else 12
            if deadline - time.monotonic() > wait + 10:
              await asyncio.sleep(wait)
              continue
          raise
        if isinstance(exc, openai.APIStatusError) and (
            exc.status_code in (408, 409, 429) or exc.status_code >= 500
        ):
          wait = 5 if attempt == 0 else 12
          if deadline - time.monotonic() > wait + 10:
            await asyncio.sleep(wait)
            continue
        raise
      except (openai.APIError, StreamCut) as exc:
        await self._log_audit(
            session,
            caller=audit_caller,
            turn=audit_turn,
            messages=messages,
            reply=reply,
            elapsed_s=time.monotonic() - t0,
            tool_choice=tool_choice,
            tools_count=len(tools),
            no_think=no_think,
            error=f"{type(exc).__name__}: {exc}",
        )
        wait = 5 if attempt == 0 else 12
        if attempt < 2 and deadline - time.monotonic() > wait + 10:
          await asyncio.sleep(wait)
          continue
        raise
    raise StreamCut("sub-agent failed after retries")

  async def call_worker(
      self,
      session: Any,
      system_prompt: str,
      user_prompt: str,
      max_tokens: int = 2048,
      finish_margin: float = 180.0,
      no_think: bool = False,
      remedy_fn: Any = None,
      audit_caller: str = "worker",
      audit_turn: int = 0,
      reasoning_effort: str | None = None,
  ) -> str:
    """Runs a tool-free parallel LLM worker call with loop cutoff and metering."""
    msgs = [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": user_prompt},
    ]
    for attempt in range(3):
      cap = min(max_tokens, self.output_limit())
      reply = Reply()
      t0 = time.monotonic()
      try:
        async def _run_worker() -> None:
          use_no_think = bool(no_think and self.allow_chat_template_kwargs)
          effort_opt: dict[str, Any] = {}
          if not use_no_think and self.effort:
            if reasoning_effort:
              effort_opt = {"reasoning_effort": reasoning_effort}
            elif no_think:
              effort_opt = {"reasoning_effort": "low"}
            else:
              effort_opt = dict(self.effort)
          if self.responses:
            await self._consume_responses_stream(
                reply,
                msgs,
                [],
                "none",
                cap,
                reasoning_effort=effort_opt.get("reasoning_effort"),
                require_nonempty_tools=True,
            )
            return
          call_kwargs: dict[str, Any] = {
              "model": MODEL,
              "messages": marked(msgs),
              "stream": True,
              "stream_options": {"include_usage": True},
              **self.temperature,
              **self.frequency_penalty,
              self.token_limit: cap,
          }
          if use_no_think:
            call_kwargs["extra_body"] = {
                "chat_template_kwargs": {"enable_thinking": False}
            }
          else:
            call_kwargs.update(effort_opt)
          await self._consume_chat_stream(
              reply, call_kwargs, check_tool_args=False, close_on_loop=False
          )

        left_now = session.time_left()
        tmo = (
            480
            if left_now is None
            else max(25, min(480, int(left_now - finish_margin)))
        )
        await asyncio.wait_for(_run_worker(), tmo)
        if reply.finish is None:
          raise StreamCut("worker stream ended without a finish reason")
        await self.report(session, reply)
        await self._log_audit(
            session,
            caller=audit_caller,
            turn=audit_turn,
            messages=msgs,
            reply=reply,
            elapsed_s=time.monotonic() - t0,
            tool_choice="none",
            tools_count=0,
            no_think=no_think,
        )
        text_out = visible(reply.text)
        if not text_out and reply.finish != "repetition_loop":
          text_out = visible(reply.reasoning)[:3500]
          if text_out:
            await session.log(
                f"parallel_worker: fell back to reasoning ({len(text_out)}"
                f" chars, finish={reply.finish})"
            )
        return text_out
      except (openai.APIStatusError, StreamBadRequest) as exc:
        err_str = str(exc)
        await self._log_audit(
            session,
            caller=audit_caller,
            turn=audit_turn,
            messages=msgs,
            reply=reply,
            elapsed_s=time.monotonic() - t0,
            tool_choice="none",
            tools_count=0,
            no_think=no_think,
            error=f"{type(exc).__name__}: {err_str}",
        )
        is_bad = isinstance(exc, StreamBadRequest) or (
            isinstance(exc, openai.APIStatusError) and exc.status_code == 400
        )
        if is_bad:
          if (
              no_think
              and self.allow_chat_template_kwargs
              and (
                  "chat_template_kwargs" in err_str
                  or "enable_thinking" in err_str
                  or UNSUPPORTED.search(err_str)
              )
          ):
            async with self._param_lock:
              self.allow_chat_template_kwargs = False
            continue
          if remedy_fn and await remedy_fn(err_str):
            continue
          async with self._param_lock:
            fixed = bool(
                self.use_responses(err_str)
                or self.use_max_tokens(err_str)
                or self.drop_effort(err_str)
                or self.drop_temperature(err_str)
                or self.drop_frequency_penalty(err_str)
                or self.drop_chat_template_kwargs(err_str)
                or self.shrink_output(err_str)
            )
          if fixed:
            continue
          if _CONTENT_FILTER_RE.search(err_str):
            wait = 5 if attempt == 0 else 15
            left_now = session.time_left()
            if attempt < 2 and (left_now is None or left_now > finish_margin + wait + 15):
              await asyncio.sleep(wait)
              continue
        if isinstance(exc, openai.APIStatusError) and (
            exc.status_code in (408, 409, 429) or exc.status_code >= 500
        ):
          wait = 5 if attempt == 0 else 15
          left_now = session.time_left()
          if attempt < 2 and (left_now is None or left_now > finish_margin + wait + 15):
            await asyncio.sleep(wait)
            continue
        await session.log(
            f"parallel_worker status error: {getattr(exc, 'status_code', 400)} {err_str[:180]}"
        )
        return ""
      except (StreamCut, openai.APIConnectionError, openai.APITimeoutError) as exc:
        await self._log_audit(
            session,
            caller=audit_caller,
            turn=audit_turn,
            messages=msgs,
            reply=reply,
            elapsed_s=time.monotonic() - t0,
            tool_choice="none",
            tools_count=0,
            no_think=no_think,
            error=f"{type(exc).__name__}: {exc}",
        )
        wait = 5 if attempt == 0 else 15
        left_now = session.time_left()
        if attempt < 2 and (left_now is None or left_now > finish_margin + wait + 15):
          await asyncio.sleep(wait)
          continue
        await session.log(
            f"parallel_worker error: {type(exc).__name__}: {str(exc)[:180]}"
        )
        return ""
      except (
          openai.OpenAIError,
          asyncio.TimeoutError,
          ValueError,
      ) as exc:
        await self._log_audit(
            session,
            caller=audit_caller,
            turn=audit_turn,
            messages=msgs,
            reply=reply,
            elapsed_s=time.monotonic() - t0,
            tool_choice="none",
            tools_count=0,
            no_think=no_think,
            error=f"{type(exc).__name__}: {exc}",
        )
        await session.log(
            f"parallel_worker error: {type(exc).__name__}: {str(exc)[:180]}"
        )
        return ""
      except Exception as exc:
        await self._log_audit(
            session,
            caller=audit_caller,
            turn=audit_turn,
            messages=msgs,
            reply=reply,
            elapsed_s=time.monotonic() - t0,
            tool_choice="none",
            tools_count=0,
            no_think=no_think,
            error=f"{type(exc).__name__}: {exc}",
        )
        await session.log(
            f"parallel_worker error: {type(exc).__name__}: {str(exc)[:180]}"
        )
        return ""
    return ""

  def use_responses(self, error: str) -> bool:
    """Switches to the Responses API if a Chat Completions 400 points there."""
    if self.responses or not RESPONSES_ONLY.search(error):
      return False
    self.responses = True
    return True

  def use_max_tokens(self, error: str) -> bool:
    """Switches to `max_tokens` if `error` rejects `max_completion_tokens`."""
    if (
        self.token_limit != "max_completion_tokens"
        or "max_completion_tokens" not in error
        or not UNSUPPORTED.search(error)
    ):
      return False
    self.token_limit = "max_tokens"
    return True

  def drop_effort(self, error: str) -> bool:
    """Stops sending `reasoning_effort` once an endpoint refuses it."""
    if not self.effort or not re.search(r"reasoning[._]effort", error):
      return False
    self.effort = {}
    return True

  def drop_temperature(self, error: str) -> bool:
    """Stops sending `temperature` once an endpoint refuses it."""
    if not self.temperature or not re.search(r"\btemperature\b", error, re.I):
      return False
    self.temperature = {}
    return True

  def drop_frequency_penalty(self, error: str) -> bool:
    """Stops sending `frequency_penalty` once an endpoint refuses it."""
    if not self.frequency_penalty or not re.search(
        r"frequency_penalty", error, re.I
    ):
      return False
    self.frequency_penalty = {}
    return True

  def remedy_param(self, error: str) -> bool:
    """Adjusts incompatible request parameters without touching message history."""
    return bool(
        self.use_responses(error)
        or self.use_max_tokens(error)
        or self.drop_effort(error)
        or self.drop_temperature(error)
        or self.drop_frequency_penalty(error)
        or self.drop_chat_template_kwargs(error)
        or self.shrink_output(error)
    )

  def drop_chat_template_kwargs(self, error: str) -> bool:
    """Stops sending `chat_template_kwargs` once an endpoint refuses it."""
    if not self.allow_chat_template_kwargs:
      return False
    if (
        "chat_template_kwargs" in error
        or "enable_thinking" in error
        or (self._last_main_used_no_think and UNSUPPORTED.search(error))
    ):
      self.allow_chat_template_kwargs = False
      return True
    return False

  def shrink_output(self, error: str) -> bool:
    """Lowers `output_ceiling` when `error` indicates a smaller output limit."""
    if UNSUPPORTED.search(error):
      return False
    limit = re.search(r"(\d+)\s*\(exclusive\)", error)
    stated = re.search(
        r"at most (\d+)|(\d+), which is the maximum|maximum (?:allowed"
        r" )?(?:number of )?(?:output|"
        r"completion) tokens (?:is |of )?(\d+)",
        error,
        re.I,
    )
    if limit:
      new = int(limit.group(1)) - 1
    elif stated:
      new = int(next(g for g in stated.groups() if g))
    elif re.search(
        r"max_?(completion_)?tokens|maxOutputTokens|output tokens", error, re.I
    ):
      new = self.max_output // 2
    else:
      return False
    if new >= self.max_output or new < MIN_OUTPUT:
      return False
    self.output_ceiling = new
    return True

  def learn_context(self, error: str) -> bool:
    """Extracts context window and prompt token counts from `error`."""
    window, prompt = WINDOW_RE.search(error), PROMPT_RE.search(error)
    if window:
      self.context_window = int(next(g for g in window.groups() if g))
    if prompt:
      self.prompt_tokens = int(next(g for g in prompt.groups() if g))
    return bool(prompt and self.context_window)

  def room(self) -> int | None:
    """Returns remaining output token capacity in the known context window."""
    return (
        self.context_window - self.prompt_tokens - CONTEXT_MARGIN
        if self.context_window
        else None
    )

  def output_limit(self) -> int:
    """Computes max output tokens to request on the next completion call."""
    room = self.room()
    return (
        self.output_ceiling
        if room is None
        else max(MIN_OUTPUT, min(self.output_ceiling, room))
    )

  def prefix_cache_active(self) -> bool:
    """True once the provider serves most prompt tokens from its prefix cache.

    Then every edit to old history costs a full-price resend of the whole prompt (seen with
    Gemini: one trim turned a 79k-token call from 95% cached to 4%), so history is left alone
    until it must shrink.
    """
    return self.cache_prompt_tokens >= 20000 and self.cache_hit_tokens >= 0.5 * self.cache_prompt_tokens

  def compact_at(self) -> int:
    """Returns the prompt token threshold at which to trigger compaction."""
    if not self.context_window:
      return COMPACT_AT_TOKENS
    room = min(self.output_ceiling, self.context_window // 2)
    return max(
        self.context_window // 4,
        min(COMPACT_AT_TOKENS, self.context_window - room - CONTEXT_MARGIN),
    )

  async def record(self, session: Any, reply: Reply, estimate_fn: Any) -> None:
    """Updates `prompt_tokens` from `reply` and reports token usage."""
    if reply.usage is None:
      self.prompt_tokens = estimate_fn() if estimate_fn else 0
      return
    self.prompt_tokens = reply.usage.prompt_tokens or 0
    await self.report(session, reply)

  async def report(self, session: Any, reply: Reply) -> None:
    """Reports token usage from `reply` to the evaluator session."""
    usage = reply.usage
    if usage is None:
      return
    cached = (
        getattr(
            getattr(usage, "prompt_tokens_details", None), "cached_tokens", 0
        )
        or 0
    )
    self.cache_prompt_tokens += usage.prompt_tokens or 0
    self.completion_tokens_total += usage.completion_tokens or 0
    self.cache_hit_tokens += cached
    await session.usage(
        config.MODEL,
        usage.prompt_tokens or 0,
        usage.completion_tokens or 0,
        cached,
    )
