"""When a run stops, the same way for every model (STOP_RULE=progress).

A fixed turn budget means different things on different models: 60 turns is half an hour of
Qwen on Spark and four minutes of Gemini Flash. In Iteration 15 Flash built a placeholder package
at turn 14, then spent turns 15 to 85 on the real calculation in throwaway commands and was
stopped at its turn budget with the placeholder still on disk (score 0). Turn count measured
neither cost nor progress.

So under this rule:
  * the model decides when it is done (finishing still needs the checks to pass);
  * cost is bounded by tokens (prompt + completion, as the provider reports them), which mean
    the same thing on every model;
  * progress is measured on the deliverables themselves: once they exist, a run that keeps
    working without rebuilding them is asked to rebuild them from its current results or finish,
    every REBUILD_NUDGE_TURNS turns without a rebuild. It is not stopped for that: a model that
    builds a skeleton first and reads for a long time before the real build is still working
    (Flash did exactly that and an earlier stale-stop cut it off at turn 56). STALE_STOP_NUDGES > 0
    stops a run after that many ignored requests; the default 0 never does;
  * a finish while the deliverables are that stale is refused once, with the same request;
  * the task's time limit and a far-off turn backstop remain, for safety only.
"""

from __future__ import annotations

from typing import Any


class ProgressStop:
  """Per-run state for the progress rule."""

  def __init__(self, token_ceiling: int, rebuild_nudge_turns: int, stale_stop_nudges: int = 0) -> None:
    self.token_ceiling = token_ceiling
    self.rebuild_nudge_turns = rebuild_nudge_turns
    self.stale_stop_nudges = stale_stop_nudges
    self.built_fp = ""
    self.built_turn = 0
    self.nudges = 0  # rebuild requests since the last rebuild
    self.last_nudge_turn = 0
    self.finish_gated_fp = ""
    self.token_warned = False

  def note_deliverables(self, turn: int, fingerprint: str) -> None:
    """Records the deliverables' fingerprint; a change counts as a rebuild."""
    if fingerprint and fingerprint != self.built_fp:
      self.built_fp, self.built_turn, self.nudges, self.last_nudge_turn = fingerprint, turn, 0, 0

  def stale_for(self, turn: int) -> int:
    return turn - self.built_turn if self.built_fp else 0

  @staticmethod
  def tokens(llm: Any) -> int:
    return int(getattr(llm, "cache_prompt_tokens", 0) or 0) + int(
        getattr(llm, "completion_tokens_total", 0) or 0)

  def turn_note(self, turn: int, minutes_left: int | None, llm: Any) -> str:
    """The status line appended after each turn (no turn total: there is none to pace against)."""
    parts = [f"Turn {turn}"]
    if minutes_left is not None:
      parts.append(f"{minutes_left} min left")
    if self.token_ceiling > 0:
      parts.append(f"{self.tokens(llm) / 1e6:.1f}M of {self.token_ceiling / 1e6:.0f}M tokens used")
    return " | ".join(parts)

  def after_turn(self, turn: int, llm: Any, deliverables_ready: bool) -> tuple[str, str]:
    """Returns (action, message). action: "" | "note" | "stop_tokens" | "stop_stale"."""
    used = self.tokens(llm)
    if self.token_ceiling > 0 and used >= self.token_ceiling:
      return "stop_tokens", f"Reached the token ceiling ({used / 1e6:.1f}M of {self.token_ceiling / 1e6:.0f}M)."
    notes = []
    if self.token_ceiling > 0 and not self.token_warned and used >= 0.85 * self.token_ceiling:
      self.token_warned = True
      notes.append(
          f"[TOKENS — {used / 1e6:.1f}M of the {self.token_ceiling / 1e6:.0f}M-token ceiling used. Make"
          " sure the deliverables on disk hold your current results, then finish.]")
    stale = self.stale_for(turn) if deliverables_ready else 0
    since = turn - (self.last_nudge_turn or self.built_turn)
    if stale and since >= self.rebuild_nudge_turns:
      if self.stale_stop_nudges and self.nudges >= self.stale_stop_nudges:
        return "stop_stale", (
            f"Stopped: {self.nudges} rebuild requests went unanswered (deliverables last rebuilt at"
            f" turn {self.built_turn}).")
      self.nudges += 1
      self.last_nudge_turn = turn
      notes.append(self.rebuild_message(turn, closing=False))
    return ("note" if notes else ""), "\n".join(notes)

  def rebuild_message(self, turn: int, closing: bool) -> str:
    lead = "[BEFORE FINISHING" if closing else (
        "[REBUILD OR FINISH" + (f" — request {self.nudges}" if self.nudges > 1 else ""))
    return (
        f"{lead} — the deliverables on disk were last rebuilt at turn {self.built_turn},"
        f" {turn - self.built_turn} turns ago. If anything you have worked out since changes a value,"
        " a table, a drawing or a conclusion in them, rebuild them now from your current results"
        " (one script that writes every deliverable), re-run the checks, then finish. If they are"
        " already final, " + ("reply again to finish." if closing else "finish now with your summary.")
        + "]")

  def finish_gate(self, turn: int) -> str:
    """A refusal message for a finish while the deliverables are stale (once per build), or ""."""
    if (self.built_fp and self.stale_for(turn) >= self.rebuild_nudge_turns
        and self.finish_gated_fp != self.built_fp):
      self.finish_gated_fp = self.built_fp
      return self.rebuild_message(turn, closing=True)
    return ""
