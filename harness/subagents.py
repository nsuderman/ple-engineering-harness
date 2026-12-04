"""Concurrent bounded tool-using and 1-shot specialist sub-agent runner."""

from __future__ import annotations

import asyncio
import base64
import re
import shlex
import time
from typing import Any

import openai
import taskbridge

from harness import fulltext

from harness.agents import (
    SPECIALIST_PRESETS,
    SUBAGENT_SYSTEM,
    WORKER_SYSTEM,
    format_env_packages,
)
from harness.config import (
    SUBAGENT_MAX_TURNS,
    SUBAGENT_MAX_WORKERS,
    SUBAGENT_NO_THINK,
    SUBAGENT_REASONING_EFFORT,
    SUBAGENT_TIMEOUT_SEC,
    WORKER_CAP_TOKENS,
    WORKER_DEFAULT_TOKENS,
)
from harness.llm import (
    CutOff,
    StreamCut,
    _trim_local_tool_messages,
    parse_arguments,
    visible,
)
from harness.skills import load_skill, role_skill_hint
from harness.tools import (
    SUBAGENT_ALLOWED_TOOLS,
    SUBAGENT_TOOLS,
    clip,
    inspect_python_write,
    subagent_path,
)

_SUBAGENT_WRITE_BASH_RE = re.compile(
    r"(?:\$SUB_DIR|/tmp/_ple_sub/|json\.dump|to_csv|saveas|wb\.save|write_text|open\([^)]*['\"][wa]|>\s*\S+)",
    re.I,
)


class SubagentRunner:
  """Manages concurrent scratch-isolated specialist sub-agents."""

  def __init__(self) -> None:
    self._subagent_seq = 0

  async def _load_worker_files(
      self,
      agent: Any,
      raw_files: Any,
      total_limit: int,
      per_file_limit: int,
      binary_hint: bool = True,
  ) -> list[str]:
    """Loads bounded reference text snippets and binary hints for a sub-agent."""
    if isinstance(raw_files, str):
      raw_files = [raw_files]
    if not isinstance(raw_files, list):
      return []
    blocks: list[str] = []
    total_chars = 0
    for fp in raw_files:
      fp_str = str(fp).strip()
      if not fp_str or total_chars >= total_limit:
        continue
      try:
        data = await agent.session.read_file(agent.path(fp_str))
      except taskbridge.TaskError as exc:
        blocks.append(f"--- FILE {fp_str}: read error ({exc}) ---")
        continue
      if b"\0" in data[:8192]:
        if binary_hint:
          blocks.append(
              f"--- BINARY FILE {fp_str} ({len(data)}B): parse directly using"
              " bash + python3 ---"
          )
        else:
          blocks.append(
              f"--- FILE {fp_str}: binary file ({len(data)} bytes), cannot"
              " read as text ---"
          )
        continue
      txt = data.decode("utf-8", "replace")
      allow = min(per_file_limit, total_limit - total_chars)
      snippet = txt[:allow]
      total_chars += len(snippet)
      blocks.append(f"--- FILE {fp_str} ({len(data)}B) ---\n{snippet}")
    return blocks

  async def _run_subagent_tool(
      self,
      agent: Any,
      name: str,
      args: dict[str, Any],
      scratch_dir: str,
      sub_wrote: set[str],
      batch_deadline: float,
  ) -> tuple[str, bool]:
    """Executes one tool call inside a scratch-isolated sub-agent session."""
    if name not in SUBAGENT_ALLOWED_TOOLS:
      return (
          f"error: tool {name!r} is disabled inside sub-agents (allowed:"
          f" {', '.join(sorted(SUBAGENT_ALLOWED_TOOLS))})"
      ), False
    try:
      if name == "bash":
        cmd = args.get("command")
        if not isinstance(cmd, str) or not cmd.strip():
          return "error: command must be a non-empty string", False
        try:
          req_tmo = int(args.get("timeout_sec") or 60)
        except (TypeError, ValueError):
          req_tmo = 60
        req_tmo = max(5, min(90, req_tmo))
        now = time.monotonic()
        rem_batch = batch_deadline - now
        left_now = agent.session.time_left()
        rem_task = (
            rem_batch
            if left_now is None
            else left_now - (agent.finish_margin + 15)
        )
        rem_budget = min(rem_batch, rem_task)
        if rem_budget < 5:
          return (
              "error: sub-agent time budget nearly exhausted; stop calling"
              " bash and return your final findings now."
          ), False
        cmd_tmo = max(5, min(90, req_tmo, int(rem_budget)))
        prefix = (
            f"cd {shlex.quote(agent.project_dir)} && "
            if agent.project_dir != agent.session.workdir
            else ""
        )
        wrapped = (
            f"{prefix}mkdir -p {shlex.quote(scratch_dir)} && "
            f"export SUB_DIR={shlex.quote(scratch_dir)}\n{cmd}"
        )
        res = await agent.session.exec(wrapped, cmd_tmo)
        note = " (timed out)" if res.get("timed_out") else ""
        out = (
            f"exit code {res['exit_code']}{note}\n"
            f"{res['output'] or '(no output)'}"
        )
        return clip(out, 14_000), True

      if name == "read_file":
        raw_p = str(args.get("path") or "").strip()
        if not raw_p:
          return "error: path is required", False
        scratch_cand = (
            None
            if raw_p.startswith("/")
            else subagent_path(scratch_dir, raw_p)
        )
        target = (
            scratch_cand
            if scratch_cand and scratch_cand in sub_wrote
            else agent.path(raw_p)
        )
        try:
          data = await agent.session.read_file(target)
        except taskbridge.TaskError:
          if scratch_cand and target != scratch_cand:
            data = await agent.session.read_file(scratch_cand)
          else:
            raise
        if b"\0" in data[:8192]:
          return (
              f"{raw_p} is a binary file ({len(data)} bytes); parse it in"
              " Python via bash (e.g. openpyxl, pypdf, pdfplumber, ezdxf)."
          ), False
        return (
            clip(data.decode("utf-8", "replace") or "(empty file)", 14_000),
            False,
        )

      if name == "write_file":
        raw_p = str(args.get("path") or "").strip()
        target = subagent_path(scratch_dir, raw_p)
        if not target:
          return (
              f"error: sub-agents may only write inside scratch dir"
              f" {scratch_dir!r} (blocked path {raw_p!r}). Use relative paths"
              f" or {scratch_dir}/... paths."
          ), False
        content = args.get("content")
        if not isinstance(content, str):
          return "error: content must be a string", False
        append = bool(args.get("append", False))
        size = await agent.session.write_file(target, content, append=append)
        sub_wrote.add(target)
        msg = f"{target} now holds {size} bytes" + inspect_python_write(
            target,
            content,
            append,
            installed_packages=agent.installed_packages,
            missing_packages=agent.missing_packages,
        )
        return clip(msg, 14_000), False

      if name == "edit_file":
        raw_p = str(args.get("path") or "").strip()
        target = subagent_path(scratch_dir, raw_p)
        if not target:
          return (
              f"error: sub-agents may only edit files inside scratch dir"
              f" {scratch_dir!r} (blocked path {raw_p!r})."
          ), False
        old_text = args.get("old_text")
        new_text = args.get("new_text")
        if not isinstance(old_text, str) or not isinstance(new_text, str):
          return "error: old_text and new_text must be strings", False
        replace_all = bool(args.get("replace_all", False))
        text = (await agent.session.read_file(target)).decode("utf-8")
        count = text.count(old_text) if old_text else 0
        if count == 0:
          return f"error: old_text was not found in {target}", False
        if count > 1 and not replace_all:
          return (
              f"error: old_text occurs {count} times in {target}; add context"
              " to make it unique, or set replace_all"
          ), False
        updated = text.replace(old_text, new_text, -1 if replace_all else 1)
        await agent.session.write_file(target, updated)
        sub_wrote.add(target)
        msg = (
            f"replaced {count if replace_all else 1} occurrence(s) in {target}"
            + inspect_python_write(
                target,
                updated,
                False,
                installed_packages=agent.installed_packages,
                missing_packages=agent.missing_packages,
            )
        )
        return clip(msg, 14_000), False

      if name == "vault_search":
        out = await agent.vault.vault_search(
            query=str(args.get("query") or ""),
            tags=args.get("tags"),
            tag=str(args.get("tag") or ""),
            status=str(args.get("status") or ""),
            links_to=str(args.get("links_to") or ""),
            doc=str(args.get("doc") or ""),
            overrides_only=bool(args.get("overrides_only", False)),
            limit=args.get("limit", 8),
        )
        return clip(out, 14_000), False

      if name == "clause_search":
        out = await fulltext.clause_search(
            agent.session,
            query=str(args.get("query") or ""),
            doc=str(args.get("doc") or ""),
            outline=bool(args.get("outline", False)),
            include_superseded=bool(args.get("include_superseded", False)),
            limit=args.get("limit", 8),
        )
        return clip(out, 14_000), False

      if name == "load_skill":
        return clip(load_skill(str(args.get("name") or "")), 14_000), False
    except taskbridge.TaskError as exc:
      return f"error: {exc}", False
    except (
        AttributeError,
        KeyError,
        TypeError,
        ValueError,
        RuntimeError,
    ) as exc:
      return f"error: {type(exc).__name__}: {exc}", False
    return f"error: unhandled tool {name}", False

  async def _run_tool_subagent(
      self,
      agent: Any,
      idx: int,
      item: dict[str, Any],
      batch_seq: int,
      batch_deadline: float,
  ) -> dict[str, Any]:
    """Runs a scratch-isolated, multi-turn tool-using engineering sub-agent."""
    raw_name = str(item.get("name") or f"worker_{idx + 1}").strip()
    name = raw_name or f"worker_{idx + 1}"
    prompt = str(item.get("prompt") or "").strip()
    role = str(item.get("role") or "").strip().lower()
    no_think = bool(item.get("no_think", SUBAGENT_NO_THINK))
    slug = (
        re.sub(r"[^A-Za-z0-9_-]+", "_", name).strip("_")[:20] or f"w{idx + 1}"
    )
    scratch_dir = (
        f"/tmp/_ple_sub/t{agent.turn_count}_{batch_seq}_{idx + 1}_{slug}"
    )
    t0 = time.monotonic()

    try:
      mt_turns = int(item.get("max_turns") or SUBAGENT_MAX_TURNS)
    except (TypeError, ValueError):
      mt_turns = SUBAGENT_MAX_TURNS
    max_t = max(1, min(SUBAGENT_MAX_TURNS, mt_turns))

    try:
      mt_tok = int(item.get("max_tokens") or WORKER_DEFAULT_TOKENS)
    except (TypeError, ValueError):
      mt_tok = WORKER_DEFAULT_TOKENS
    cap = min(WORKER_CAP_TOKENS, max(512, mt_tok))

    turns_used = 0
    tool_calls_cnt = 0
    tools_used: set[str] = set()
    sub_wrote: set[str] = set()
    used_bash = False
    saved_in_scratch = False
    status = "done"
    final_text = ""

    if not prompt:
      status = "error"
      final_text = "error: empty prompt for sub-task"
      await agent.telemetry.emit(
          "subagent_done",
          turn=agent.turn_count,
          worker=name[:40],
          turns_used=0,
          tool_calls=0,
          tools=[],
          files_count=0,
          elapsed_s=0.0,
          status=status,
      )
      return {
          "name": name,
          "status": status,
          "turns_used": 0,
          "max_turns": max_t,
          "tool_calls": 0,
          "tools": [],
          "files": [],
          "elapsed_s": 0.0,
          "output": final_text,
      }

    file_blocks = await self._load_worker_files(
        agent, item.get("files") or [], 16_000, 8_000, binary_hint=True
    )
    preset_line = SPECIALIST_PRESETS.get(role, "")
    wf = getattr(agent, "workflow", None)
    detected_fmts = getattr(wf, "detected_formats", None)
    skill_hint = role_skill_hint(role, detected_fmts)
    user_msg = f"Sub-task: {name}"
    if preset_line:
      user_msg += f"\n{preset_line}"
    if skill_hint:
      user_msg += f"\n\n{skill_hint}"
    user_msg += f"\n\nInstructions:\n{prompt}"
    if file_blocks:
      user_msg += "\n\nReference files:\n" + "\n\n".join(file_blocks)

    env_pkg_str = format_env_packages(
        agent.installed_packages, agent.missing_packages
    )
    msgs: list[dict[str, Any]] = [
        {
            "role": "system",
            "content": SUBAGENT_SYSTEM.format(
                workdir=agent.project_dir,
                scratch_dir=scratch_dir,
                max_turns=max_t,
                env_packages=env_pkg_str,
            ),
        },
        {"role": "user", "content": user_msg},
    ]

    try:
      for step in range(1, max_t + 1):
        rem_batch = batch_deadline - time.monotonic()
        left_now = agent.session.time_left()
        rem_task = (
            rem_batch
            if left_now is None
            else left_now - (agent.finish_margin + 30)
        )
        rem_sec = min(rem_batch, rem_task)
        if rem_sec < 12:
          status = "timeout"
          break
        turns_used = step
        reply = await agent.llm.stream_subagent_turn(
            agent.session,
            msgs,
            SUBAGENT_TOOLS,
            "auto",
            cap,
            rem_sec,
            agent.finish_margin,
            reasoning_effort=SUBAGENT_REASONING_EFFORT,
            no_think=no_think,
            audit_caller=f"subagent:{name}",
            audit_turn=step,
        )
        if reply.finish == "repetition_loop":
          status = "loop_break"
          final_text = (
              visible(reply.text) or visible(reply.reasoning)[:2500]
          ).strip()
          break
        arguments = [parse_arguments(call) for call in reply.calls.values()]
        asst_msg = reply.message()
        if asst_msg.get("content") or asst_msg.get("tool_calls"):
          msgs.append(asst_msg)
        if not reply.calls:
          final_text = (
              visible(reply.text) or visible(reply.reasoning)[:3000]
          ).strip()
          status = "done"
          break
        for call, args in zip(reply.calls.values(), arguments):
          cname = call["name"]
          tools_used.add(cname)
          tool_calls_cnt += 1
          if isinstance(args, dict):
            if (
                step >= 4
                and not saved_in_scratch
                and not sub_wrote
                and cname == "bash"
            ):
              cmd_s = str(args.get("command") or "")
              if (
                  not _SUBAGENT_WRITE_BASH_RE.search(cmd_s)
                  and scratch_dir not in cmd_s
              ):
                res_txt = (
                    f"BLOCKED (sub-agent save gate): Turn {step}/{max_t} with"
                    f" zero files written to {scratch_dir}. Write your verified"
                    f" JSON/Python artifact directly into {scratch_dir} via"
                    " write_file or python3 now (do not run more read-only"
                    " exploration)."
                )
                ran_bash = False
              else:
                res_txt, ran_bash = await self._run_subagent_tool(
                    agent, cname, args, scratch_dir, sub_wrote, batch_deadline
                )
            else:
              res_txt, ran_bash = await self._run_subagent_tool(
                  agent, cname, args, scratch_dir, sub_wrote, batch_deadline
              )
            if ran_bash:
              used_bash = True
            if sub_wrote or (
                ran_bash
                and res_txt.startswith("exit code 0\n")
                and (
                    _SUBAGENT_WRITE_BASH_RE.search(
                        str(args.get("command") or "")
                    )
                    or scratch_dir in str(args.get("command") or "")
                )
            ):
              saved_in_scratch = True
          else:
            res_txt = args
          msgs.append(
              {"role": "tool", "tool_call_id": call["id"], "content": res_txt}
          )
        msgs[-1]["content"] += f"\n[Sub-agent turn {step}/{max_t}]"
        if step == 2 and not saved_in_scratch and not sub_wrote:
          msgs[-1]["content"] += (
              f"\n[MANDATORY SAVE CHECK — Turn 2/{max_t}: Zero files saved in"
              f" {scratch_dir} yet. On your NEXT turn, write your verified"
              f" JSON/Python artifact directly into {scratch_dir} via"
              " write_file or python3.]"
          )
        if step == max_t - 1:
          msgs[-1]["content"] += (
              " (Next turn is your LAST turn: summarize verified findings"
              f" and saved {scratch_dir} paths without calling tools.)"
          )
        _trim_local_tool_messages(msgs, keep_recent=4, min_chars=1400)
      else:
        status = "turn_limit"
        rem_wrap = batch_deadline - time.monotonic()
        left_now = agent.session.time_left()
        if left_now is not None:
          rem_wrap = min(rem_wrap, left_now - (agent.finish_margin + 15))
        if rem_wrap >= 15:
          msgs.append({
              "role": "user",
              "content": (
                  f"Sub-agent turn budget reached ({max_t}/{max_t}). Stop"
                  " calling tools now and reply in plain text ONLY with your"
                  " verified findings, numbers/units, source citations, and"
                  f" exact file paths saved in {scratch_dir}."
              ),
          })
          try:
            wrap_reply = await agent.llm.stream_subagent_turn(
                agent.session,
                msgs,
                SUBAGENT_TOOLS,
                "auto",
                cap,
                rem_wrap,
                agent.finish_margin,
                reasoning_effort=SUBAGENT_REASONING_EFFORT,
                no_think=no_think,
                audit_caller=f"subagent:{name}:wrap",
                audit_turn=max_t,
            )
            final_text = (
                visible(wrap_reply.text)
                or visible(wrap_reply.reasoning)[:3000]
            ).strip()
          except (
              CutOff,
              openai.OpenAIError,
              StreamCut,
              asyncio.TimeoutError,
          ):
            pass
    except CutOff:
      status = "timeout"
    except (
        openai.OpenAIError,
        StreamCut,
        taskbridge.TaskError,
        ValueError,
    ) as exc:
      status = "error"
      final_text = f"error: {type(exc).__name__}: {str(exc)[:220]}"

    files_found: list[tuple[str, int]] = []
    if used_bash or sub_wrote:
      list_code = (
          "import os\n"
          f"root = {scratch_dir!r}\n"
          "if os.path.isdir(root):\n"
          "  for cur, dirs, files in os.walk(root):\n"
          "    dirs[:] = [d for d in sorted(dirs) if d != '__pycache__' and not d.startswith('.')]\n"
          "    for f in sorted(files):\n"
          "      if f.endswith('.pyc') or f.startswith('.'): continue\n"
          "      p = os.path.join(cur, f)\n"
          "      try: print(f'FILE:{os.path.getsize(p)}:{p}')\n"
          "      except OSError: pass\n"
      )
      b64_list = base64.b64encode(list_code.encode("utf-8")).decode("ascii")
      try:
        res = await agent.session.exec(
            f"python3 -c \"import base64; exec(base64.b64decode({b64_list!r}).decode())\"",
            5,
        )
        for line in (res.get("output") or "").splitlines():
          if line.startswith("FILE:"):
            parts = line.split(":", 2)
            if len(parts) == 3:
              try:
                files_found.append((parts[2], int(parts[1])))
              except ValueError:
                pass
      except Exception:
        pass
      if not files_found and sub_wrote:
        files_found = [(p, 0) for p in sorted(sub_wrote)]

    worker_written_files = list(files_found)

    if not final_text:
      for m in reversed(msgs):
        if m.get("role") == "assistant":
          cand = visible(m.get("content") or "") or visible(
              m.get("reasoning_content") or ""
          )[:2000]
          if cand.strip():
            final_text = cand.strip()
            break
    if not final_text:
      final_text = (
          "(sub-agent stopped at turn/time limit before final summary;"
          " inspect listed scratch files)"
          if worker_written_files
          else "(no output returned)"
      )

    if (
        not worker_written_files
        and len(final_text) >= 150
        and not final_text.startswith(
            ("error:", "(sub-agent stopped", "(no output")
        )
    ):
      summary_path = f"{scratch_dir}/{slug}_summary.md"
      try:
        await agent.session.write_file(summary_path, final_text, append=False)
        final_text += f"\n[Auto-saved summary to {summary_path}]"
      except Exception:
        pass

    elapsed_s = round(time.monotonic() - t0, 1)
    await agent.telemetry.emit(
        "subagent_done",
        turn=agent.turn_count,
        worker=name[:40],
        turns_used=turns_used,
        tool_calls=tool_calls_cnt,
        tools=sorted(tools_used),
        files_count=len(worker_written_files),
        elapsed_s=elapsed_s,
        status=status,
    )
    return {
        "name": name,
        "status": status,
        "turns_used": turns_used,
        "max_turns": max_t,
        "tool_calls": tool_calls_cnt,
        "tools": sorted(tools_used),
        "files": worker_written_files[:25],
        "elapsed_s": elapsed_s,
        "output": final_text,
    }

  async def run_parallel_workers(self, agent: Any, tasks: Any) -> str:
    """Runs 2 to 3 concurrent specialist sub-agents (tool-using by default)."""
    if agent.workers_called_since_action:
      return (
          "error: parallel_workers was already called without writing or running"
          " any code on disk. Use the previous sub-agent outputs to"
          " write/edit/run Python scripts via write_file or bash before calling"
          " parallel_workers again."
      )
    if not isinstance(tasks, list) or not tasks:
      return "error: tasks must be a non-empty list of {name, prompt} objects"
    max_w = max(1, min(4, SUBAGENT_MAX_WORKERS))
    chosen = [t for t in tasks[:max_w] if isinstance(t, dict)]
    if not chosen:
      return "error: tasks must contain valid {name, prompt} objects"

    self._subagent_seq += 1
    batch_seq = self._subagent_seq
    batch_deadline = time.monotonic() + SUBAGENT_TIMEOUT_SEC
    any_tools = any(bool(item.get("use_tools", True)) for item in chosen)
    await agent.telemetry.emit(
        "subagent_start",
        turn=agent.turn_count,
        workers=len(chosen),
        tools_enabled=any_tools,
        max_turns=SUBAGENT_MAX_TURNS,
    )

    async def _run_one_shot(idx: int, item: dict[str, Any]) -> dict[str, Any]:
      wt0 = time.monotonic()
      name = (
          str(item.get("name") or f"worker_{idx + 1}").strip()
          or f"worker_{idx + 1}"
      )
      prompt = str(item.get("prompt") or "").strip()
      if not prompt:
        return {
            "name": name,
            "status": "error",
            "mode": "1-shot",
            "turns_used": 0,
            "max_turns": 1,
            "tool_calls": 0,
            "files": [],
            "elapsed_s": 0.0,
            "output": "error: empty prompt for sub-task",
        }
      file_blocks = await self._load_worker_files(
          agent, item.get("files") or [], 28_000, 14_000, binary_hint=False
      )
      worker_prompt = f"Sub-task: {name}\n\nInstructions:\n{prompt}"
      if file_blocks:
        worker_prompt += "\n\nReference files:\n" + "\n\n".join(file_blocks)
      try:
        mt_raw = int(item.get("max_tokens") or WORKER_DEFAULT_TOKENS)
      except (TypeError, ValueError):
        mt_raw = WORKER_DEFAULT_TOKENS
      mt = min(WORKER_CAP_TOKENS, max(512, mt_raw))
      out = await agent.llm.call_worker(
          agent.session,
          WORKER_SYSTEM,
          worker_prompt,
          max_tokens=mt,
          finish_margin=agent.finish_margin,
          no_think=bool(item.get("no_think", False)),
          remedy_fn=agent.remedy,
          audit_caller=f"worker:{name}",
          audit_turn=1,
      )
      return {
          "name": name,
          "status": "done",
          "mode": "1-shot",
          "turns_used": 1,
          "max_turns": 1,
          "tool_calls": 0,
          "files": [],
          "elapsed_s": round(time.monotonic() - wt0, 1),
          "output": (
              out.strip() if out and out.strip() else "(no output returned)"
          ),
      }

    t0 = time.monotonic()
    coros = [
        self._run_tool_subagent(agent, i, item, batch_seq, batch_deadline)
        if bool(item.get("use_tools", True))
        else _run_one_shot(i, item)
        for i, item in enumerate(chosen)
    ]
    results = await asyncio.gather(*coros, return_exceptions=True)
    nonempty_files = sum(
        1
        for r in results
        if isinstance(r, dict)
        for _, sz in (r.get("files") or [])
        if int(sz or 0) > 2
    )
    total_files = sum(
        len(r.get("files") or [])
        for r in results
        if isinstance(r, dict)
    )
    agent._last_subagent_files = (
        nonempty_files if nonempty_files > 0 else total_files
    )
    elapsed = time.monotonic() - t0
    await agent.session.log(
        f"parallel_workers: {len(coros)} concurrent sub-agents"
        f" (tools={any_tools}) finished in {elapsed:.1f}s"
    )
    sections = []
    for i, res in enumerate(results):
      if isinstance(res, Exception):
        wname = str(chosen[i].get("name") or f"worker_{i + 1}")
        sections.append(
            f"=== SUB-AGENT {i + 1}: {wname} (status=error) ===\nerror: {res}"
        )
      else:
        wname = res["name"]
        mode_tag = ", mode=1-shot" if res.get("mode") == "1-shot" else ""
        hdr = (
            f"=== SUB-AGENT {i + 1}: {wname} (status={res['status']},"
            f" turns={res['turns_used']}/{res['max_turns']},"
            f" tools={res['tool_calls']}{mode_tag},"
            f" {res['elapsed_s']:.1f}s) ==="
        )
        lines_out = [hdr]
        if res.get("files"):
          fdesc = ", ".join(f"{fp} ({sz}B)" for fp, sz in res["files"])
          lines_out.append(f"Scratch files: {fdesc}")
        lines_out.append(res["output"])
        sections.append("\n".join(lines_out))
    agent.workers_called_since_action = True
    return (
        "\n\n".join(sections)
        + "\n\n[Next step: integrate these sub-agent outputs/scratch files and"
        " write or run verified Python scripts in your workspace via"
        " write_file/bash before calling parallel_workers again.]"
    )
