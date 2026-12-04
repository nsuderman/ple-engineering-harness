"""Structured JSONL telemetry emitter compatible with ple-dashboard/app.py."""

from __future__ import annotations

import json
import time
from typing import Any


class Telemetry:
  """Writes sanitized lifecycle events to `/tmp/_ple_vault/harness_events.jsonl`."""

  EVENTS_PATH = "/tmp/_ple_vault/harness_events.jsonl"

  def __init__(self, session: Any):
    self.session = session

  async def emit(self, kind: str, **fields: Any) -> None:
    """Appends one telemetry JSON line without raising on write failure."""
    rec = {"t": round(time.time(), 3), "kind": kind, **fields}
    line = json.dumps(rec, ensure_ascii=False) + "\n"
    try:
      await self.session.write_file(self.EVENTS_PATH, line, append=True)
    except Exception:
      pass
