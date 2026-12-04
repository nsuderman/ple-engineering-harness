"""Development only: save the harness's state at workflow step changes and resume from it.

Testing a change to a late phase (build, audit, finish) means sitting through the early ones
first: on a local model, reading and planning can take half an hour. With HARNESS_CHECKPOINT=1
the harness saves, at each workflow step change, its conversation and counters (state.json)
and the files it made in the task container (files.tgz) under /logs/artifacts/ple_ckpt/,
which Harbor copies into the run folder. A later run of the same task, with HARNESS_RESUME_DIR
pointing at a folder of saved checkpoints inside the entry and HARNESS_RESUME_STEP naming the
step, restores them and starts at that step.

Both switches are off unless set, and a checkpoint is only used for the task whose statement
it was saved from (matched by hash). Never ship checkpoints or these settings in the entry:
`tools/checkpoints.py` copies them only into scratch copies.
"""

from __future__ import annotations

import collections
import hashlib
import json
import os
import shlex
from typing import Any

_ON = ("1", "true", "yes", "on")
CHECKPOINT = os.environ.get("HARNESS_CHECKPOINT", "0").strip().lower() in _ON
RESUME_DIR = os.environ.get("HARNESS_RESUME_DIR", "").strip()
if RESUME_DIR and not os.path.isabs(RESUME_DIR):  # relative to the entry folder (serve.py's)
  RESUME_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), RESUME_DIR)
RESUME_STEP = os.environ.get("HARNESS_RESUME_STEP", "").strip()
OUT_DIR = "/logs/artifacts/ple_ckpt"
MARKER = "/tmp/_ple_ckpt_start"
SCRATCH_DIRS = ("/tmp/_ple_vault", "/tmp/_ple_sub", "/tmp/_ple_audit")

# Live objects, and values tied to this run's clock or connection, are never saved.
_AGENT_SKIP = {
    "session", "llm", "telemetry", "vault", "guardrails", "workflow", "subagents", "tools",
    "mcp", "pending_images", "run_start_left", "finish_margin", "vision", "_wrote_this_turn",
}
_LLM_SKIP = {"client"}


def task_key(instruction: str) -> str:
  return hashlib.sha256((instruction or "").encode("utf-8")).hexdigest()[:16]


def _snapshot(obj: Any, skip: set[str]) -> dict[str, Any]:
  out = {}
  for k, v in vars(obj).items():
    if k in skip or callable(v):
      continue
    if isinstance(v, (set, frozenset)):
      v = {"__set__": sorted(v, key=str)}
    elif isinstance(v, collections.deque):
      v = {"__deque__": list(v)}
    try:
      json.dumps(v)
    except (TypeError, ValueError):
      continue
    out[k] = v
  return out


def _apply(obj: Any, data: dict[str, Any]) -> None:
  for k, v in data.items():
    cur = getattr(obj, k, None)
    if isinstance(v, dict) and "__set__" in v:
      v = set(v["__set__"])
    elif isinstance(v, dict) and "__deque__" in v:
      v = collections.deque(v["__deque__"], maxlen=getattr(cur, "maxlen", None))
    setattr(obj, k, v)


async def mark_start(session: Any) -> None:
  """Marks the run start, so a checkpoint saves only project files changed since."""
  if CHECKPOINT:
    await session.exec(f"touch {MARKER}", 10)


async def save(agent: Any, step: str) -> None:
  """Saves state.json and files.tgz for `step` under /logs/artifacts/ple_ckpt/<task>/<step>/."""
  if not CHECKPOINT:
    return
  d = f"{OUT_DIR}/{task_key(agent.session.instruction)}/{step}"
  state = {
      "version": 1,
      "task_key": task_key(agent.session.instruction),
      "step": step,
      "turn": agent.turn_count,
      "agent": _snapshot(agent, _AGENT_SKIP),
      "llm": _snapshot(agent.llm, _LLM_SKIP),
      "workflow": _snapshot(agent.workflow, set()),
      "guardrails": _snapshot(agent.guardrails, set()),
  }
  proj = shlex.quote(agent.project_dir)
  scratch = " ".join(SCRATCH_DIRS)
  res = await agent.session.exec(
      f"mkdir -p {shlex.quote(d)} && cd / && {{ find {proj} -newer {MARKER} -type f"
      " -not -path '*/__pycache__/*' 2>/dev/null;"
      f" find {scratch} -type f 2>/dev/null; }} | sed 's#^/##' | sort -u"
      f" | tar czf {shlex.quote(d)}/files.tgz -T - 2>&1 | tail -3; du -sh {shlex.quote(d)}/files.tgz",
      180)
  await agent.session.write_file(f"{d}/state.json", json.dumps(state))
  await agent.session.log(
      f"checkpoint: saved step {step!r} at turn {agent.turn_count} ->"
      f" {d} ({((res.get('output') or '').strip().split() or ['?'])[0]})")


async def save_package(agent: Any, label: str) -> None:
  """Dev only: keeps a copy of the deliverables as they stand, with the turn and tokens spent.

  Saved under /logs/artifacts/ple_ckpt/<task>/packages/ each time the checker passes and at
  exit, so `tools/grade_packages.py` can grade every version afterwards and show how the score
  moves with turns and tokens (the write-up's score-against-compute plot).
  """
  if not CHECKPOINT:
    return
  try:
    paths = [p.rstrip("/") for p in agent.expected_deliverables()]
    if not paths:
      return
    key = task_key(agent.session.instruction)
    d = f"{OUT_DIR}/{key}/packages"
    name = f"turn{agent.turn_count:03d}-{label}"
    rel = " ".join(shlex.quote(p.lstrip("/")) for p in paths)
    res = await agent.session.exec(
        f"mkdir -p {shlex.quote(d)} && cd / && tar czf {shlex.quote(d)}/{name}.tgz"
        f" --ignore-failed-read {rel} 2>&1 | tail -2", 120)
    left = agent.session.time_left()
    start = getattr(agent, "run_start_left", None)
    meta = {
        "turn": agent.turn_count,
        "label": label,
        "deliverables": paths,
        "input_tokens": getattr(agent.llm, "cache_prompt_tokens", 0),
        "output_tokens": getattr(agent.llm, "completion_tokens_total", 0),
        "elapsed_s": (round(start - left, 1) if (left is not None and start) else None),
        "step": agent.workflow.current_step if agent.workflow.enabled else "",
    }
    await agent.session.write_file(f"{d}/{name}.json", json.dumps(meta))
    await agent.session.log(f"checkpoint: package {name} saved"
                            + (f" ({(res.get('output') or '').strip()[:120]})"
                               if (res.get("output") or "").strip() else ""))
  except Exception as exc:  # pylint: disable=broad-except
    try:
      await agent.session.log(f"checkpoint: package {label} failed: {exc!r}"[:300])
    except Exception:  # pylint: disable=broad-except
      pass


async def maybe_resume(agent: Any) -> bool:
  """Restores the saved step for this task when HARNESS_RESUME_DIR/STEP name one."""
  if not (RESUME_DIR and RESUME_STEP):
    return False
  base = os.path.join(RESUME_DIR, task_key(agent.session.instruction), RESUME_STEP)
  state_path, files_path = os.path.join(base, "state.json"), os.path.join(base, "files.tgz")
  if not os.path.isfile(state_path):
    await agent.session.log(f"resume: no checkpoint for this task at {base}; running normally")
    return False
  with open(state_path, encoding="utf-8") as f:
    state = json.load(f)
  if state.get("task_key") != task_key(agent.session.instruction):
    await agent.session.log("resume: checkpoint is for another task; running normally")
    return False
  if os.path.isfile(files_path):
    with open(files_path, "rb") as f:
      await agent.session.write_file("/tmp/_ple_resume.tgz", f.read())
    res = await agent.session.exec("tar xzf /tmp/_ple_resume.tgz -C / && rm -f /tmp/_ple_resume.tgz", 180)
    if res.get("exit_code"):
      await agent.session.log(f"resume: unpacking files failed: {(res.get('output') or '')[:200]}")
      return False
  _apply(agent, state["agent"])
  _apply(agent.llm, state["llm"])
  _apply(agent.workflow, state["workflow"])
  _apply(agent.guardrails, state["guardrails"])
  await agent.session.log(
      f"resume: restored step {state['step']!r} saved at turn {state['turn']}"
      f" ({len(agent.messages)} messages)")
  return True
