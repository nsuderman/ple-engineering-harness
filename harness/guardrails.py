"""Lifecycle guardrails: the single tool-blocking policy (focus lock + anti-loop) and pacing."""

from __future__ import annotations

import base64
import collections
import fnmatch
import hashlib
import json
import os
import posixpath
import re
from typing import Any

import taskbridge

from harness.config import LEAN, STALL_GATE_TURNS, STALL_WARN_TURNS

SCRATCH_SCRIPT_RE = re.compile(
    r"^(?:extract|inspect|debug|dump|peek|probe|read|parse_only|list|scan|find)_.*\.py$",
    re.I,
)
_PARSE_SCRIPT_RE = re.compile(r"^(?:parse|consolidate)_.*\.py$", re.I)
_DELIV_EXT = r"(?:zip|py|ifc|xlsx|xlsm|pdf|docx|csv|json|md|txt|dxf|yaml|yml|inp|idf|xml)"
DELIVERABLE_PATH_RE = re.compile(
    r"(/(?:filesystem|app)/[^\s`'\"<>(),;]+?\." + _DELIV_EXT + r")(?![\w])"
)
# A relative path or bare file name: `output/solution.py`, Memo_v2.docx, Correspondence/Client/x.docx.
RELATIVE_PATH_RE = re.compile(
    r"(?<![\w/.\-])((?:[\w.\-]+/)*[\w\-][\w.\-]*\." + _DELIV_EXT + r")(?![\w/])"
)
# A folder named as the place for the answer: "under `output/`", "into /app/output/".
FOLDER_RE = re.compile(r"\b(?:under|into|in|to)\s+`?((?:/[\w.\-]+)*/?(?:[\w.\-]+/)+)`?", re.I)
DELIVERABLE_CUE_RE = re.compile(
    r"\b(?:writ(?:e|es|ing|ten)|deliver\w*|sav(?:e|ed|es|ing)|creat(?:e|ed|ing)|produc(?:e|ed|ing)"
    r"|submi\w*|output|named|return|issue|put|filed|upload\w*|submission)\b",
    re.I,
)
# Words between the cue and a relative path that mark the path as an input, not the output.
_INPUT_VETO_RE = re.compile(
    r"\b(?:from|against|using|per|see|read|reference|according|template|example|based"
    r"|containing|contains|contain|inside|within|including|includes|include)\b", re.I)
_OUTPUT_DIRS = ("output/", "outputs/", "submission/", "deliverables/")
_INPUT_PREFIXES = ("input/", "inputs/", "docs/", "doc/", "reference/", "references/", "library/",
                   "templates/", "project/")
_CALC_EXTS = (".xlsx", ".xlsm", ".csv", ".dxf", ".ifc", ".json", ".py", ".inp", ".idf", ".xml",
              ".yaml", ".yml", ".step", ".stp", ".dwg")
_DOC_EXTS = (".docx", ".doc", ".pdf", ".md", ".txt", ".rtf", ".html")


def detect_task_mode(expected: list[str], instruction: str, n_mcp_servers: int) -> str:
  """Returns `calc` or `document` from the deliverables, the instruction and MCP presence."""
  exts = [posixpath.splitext(p.lower())[1] for p in expected or []]
  if any(e in _CALC_EXTS for e in exts):
    return "calc"
  low = (instruction or "").lower()
  calc_cues = sum(low.count(c) for c in (".xlsx", ".dxf", ".ifc", ".csv", "workbook", "spreadsheet",
                                          "calculation package", "schedule sheet", "constraint register"))
  if ".zip" in exts:
    return "calc" if calc_cues >= 1 else "document"
  if exts and all(e in _DOC_EXTS for e in exts):
    return "calc" if calc_cues >= 3 else "document"
  if n_mcp_servers > 0:
    return "document"
  return "calc" if calc_cues >= 2 else "document"


def _sentence_before(text: str, pos: int, limit: int = 200) -> str:
  """Returns the text of the current sentence (or line) before `pos`, at most `limit` chars."""
  start = max(0, pos - limit)
  head = text[start:pos]
  cut = max(head.rfind("\n"), head.rfind(". "), head.rfind("? "), head.rfind("! "))
  return head[cut + 1:] if cut >= 0 else head


def _join(workdir: str, rel: str) -> str:
  keep_slash = rel.endswith("/")
  out = posixpath.normpath(posixpath.join(workdir, rel))
  return out + "/" if keep_slash else out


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
    r"(?:\bpython\d*\s+(?:-[uBEsS]+\s+)*(?:\S*/)?[\w.-]+\.py\b|"
    r"\b(?:zip|unzip|mkdir|cp|mv|libreoffice|soffice|pdflatex|pandoc)\b|>\s*\S+)",
    re.I,
)


# Under the focus lock, inline Python commands (python -c / python - <<EOF) count as execution
# steps so the agent can probe APIs without creating throwaway scripts, while read-only source
# browsing stays paused.
SHRINK_MIN_CHARS = 1500
SHRINK_RATIO = 0.5

_GATE_ALLOW_INLINE_RE = re.compile(r"\bpython\d*\s+(?:-c\b|-\s*<<)", re.I)

# The harness's own telemetry, written beside the vault. It holds only the model's earlier calls, but
# reading it costs turns and context (prevents wasting turns and context inspecting internal harness logs).
HARNESS_LOGS_RE = re.compile(r"\b(?:llm_audit|harness_events)\.jsonl\b")

# A shell command that changes files in place. Running the identical one a third time usually
# indicates an edit-and-revert toggle loop.
_MUTATING_BASH_RE = re.compile(r"\bsed\s+-i|\.write\(|\bcat\s*>|\btee\b|\bperl\s+-pi", re.I)
TOGGLE_WINDOW = 16  # recent file-changing calls remembered (not cleared by file progress)
TOGGLE_LIMIT = 2  # identical file-changing calls allowed in the window

_AUTHORED_EXTS = (".py", ".md", ".txt", ".sh", ".js", ".ts", ".tex", ".r", ".jl", ".m")
_SHELL_SPLIT_RE = re.compile(r"&&|\|\||[;|\n]")


def deleted_own_files(command: str, wrote_files: set[str]) -> list[str]:
  """Returns the authored files (code or prose the agent wrote outside /tmp) a shell `rm` would delete.

  Matching is by base name (with shell globs), since the command may `cd` first.
  """
  own = {}
  for p in wrote_files or ():
    if not p.startswith("/tmp/") and p.lower().endswith(_AUTHORED_EXTS):
      own.setdefault(posixpath.basename(p), p)
  if not own:
    return []
  hits: list[str] = []
  for seg in _SHELL_SPLIT_RE.split(command or ""):
    words = seg.split()
    while words and (words[0] in ("sudo", "command", "exec") or "=" in words[0]):
      words = words[1:]
    if not words or posixpath.basename(words[0]) != "rm":
      continue
    for target in words[1:]:
      if target.startswith("-"):
        continue
      pat = posixpath.basename(target.strip("'\"").rstrip("/"))
      for base, full in own.items():
        if fnmatch.fnmatchcase(base, pat) and full not in hits:
          hits.append(full)
  return hits


def is_scratch_extract_file(path: str) -> bool:
  """Returns True for throwaway single-file extract/inspect Python scripts."""
  base = posixpath.basename(str(path or "").strip())
  return bool(SCRATCH_SCRIPT_RE.match(base))


class Guardrails:
  """Encapsulates deliverable discovery, phase inference, and pre/post-turn hooks."""

  def __init__(self) -> None:
    self._shrink_confirmed: set[tuple[str, str]] = set()
    self._baseline: dict[str, Any] = {}
    self._delete_confirm = ""
    self._edits: collections.deque[tuple[str, str]] = collections.deque(maxlen=TOGGLE_WINDOW)

  def expected_deliverables(self, instruction: str, workdir: str = "") -> list[str]:
    """Extracts the deliverables the task prompt asks for, as absolute paths.

    Absolute paths count when they sit under an output folder or follow an output cue.
    Relative paths and bare file names count under the same rules, resolved against `workdir`
    (the folder the model's own relative paths resolve to). A folder named as the place
    for the answer ("Save the files ... under `output/`") is returned with a trailing `/`.
    """
    text = instruction or ""
    paths: list[str] = []

    def add(path: str) -> None:
      if path not in paths:
        paths.append(path)

    for match in DELIVERABLE_PATH_RE.finditer(text):
      path = match.group(1)
      if (
          path.lower().endswith("/task.md")
          or "/project/" in path
          or "/library/" in path
          or "/templates/" in path
      ):
        continue
      ctx = text[max(0, match.start() - 140) : match.start()]
      if (
          "/output/" in path
          or "/submission/" in path
          or DELIVERABLE_CUE_RE.search(ctx)
      ):
        add(path)
    if not workdir:
      return paths
    absolute = list(paths)
    for match in RELATIVE_PATH_RE.finditer(text):
      rel = match.group(1)
      low = rel.lower()
      # A short form of an absolute deliverable already found ("`output/submission.zip`").
      if any(a.endswith("/" + rel) for a in absolute):
        continue
      if low.startswith(_INPUT_PREFIXES) or posixpath.basename(low) == "task.md":
        continue
      if low.startswith(_OUTPUT_DIRS):
        add(_join(workdir, rel))
        continue
      sent = _sentence_before(text, match.start())
      cues = list(DELIVERABLE_CUE_RE.finditer(sent))
      if not cues:
        continue
      between = sent[cues[-1].end():]
      if _INPUT_VETO_RE.search(between):
        continue
      add(_join(workdir, rel))
    for match in FOLDER_RE.finditer(text):
      folder = match.group(1)
      if folder.startswith("/") and not folder.startswith(("/filesystem/", "/app/")):
        continue
      low = folder.lower()
      if low.startswith(_INPUT_PREFIXES) or "/tmp" in low:
        continue
      if not DELIVERABLE_CUE_RE.search(_sentence_before(text, match.start())):
        continue
      if any(("/" + folder.strip("/") + "/") in a for a in absolute):
        continue  # the folder of an absolute deliverable already found
      full = folder if folder.startswith("/") else _join(workdir, folder)
      if not any(p.startswith(full) for p in paths):
        add(full)
    return paths

  async def _signatures(self, session: Any, paths: list[str]) -> dict[str, Any] | None:
    """Returns {path: signature or None} for files and folders; None if the probe failed."""
    code = (
        "import hashlib,json,os,sys\n"
        "paths=json.loads(sys.argv[1]); out={}\n"
        "def sig(p):\n"
        "  st=os.stat(p)\n"
        "  if st.st_size==0: return [0,'']\n"
        "  h=''\n"
        "  if st.st_size<=50*1024*1024:\n"
        "    with open(p,'rb') as f: h=hashlib.sha1(f.read()).hexdigest()\n"
        "  return [st.st_size,h or str(st.st_mtime_ns)]\n"
        "for p in paths:\n"
        "  try:\n"
        "    if p.endswith('/'):\n"
        "      if not os.path.isdir(p): out[p]=None; continue\n"
        "      items={}\n"
        "      for root,dirs,files in os.walk(p):\n"
        "        dirs[:]=[d for d in dirs if not d.startswith(('.','__'))]\n"
        "        for f in files:\n"
        "          if f.startswith('.'): continue\n"
        "          fp=os.path.join(root,f)\n"
        "          try: items[os.path.relpath(fp,p)]=sig(fp)\n"
        "          except OSError: pass\n"
        "          if len(items)>=500: break\n"
        "      out[p]=items\n"
        "    else:\n"
        "      out[p]=sig(p) if os.path.isfile(p) else None\n"
        "  except OSError:\n"
        "    out[p]=None\n"
        "print('SIGS:'+json.dumps(out))\n"
    )
    code_b64 = base64.b64encode(code.encode()).decode()
    arg_b64 = base64.b64encode(json.dumps(paths).encode()).decode()
    cmd = (f"python3 -c \"import base64,sys; sys.argv=['s', base64.b64decode('{arg_b64}').decode()];"
           f" exec(base64.b64decode('{code_b64}').decode())\"")
    try:
      res = await session.exec(cmd, 30)
    except taskbridge.TaskError:
      return None
    for line in reversed((res.get("output") or "").splitlines()):
      if line.startswith("SIGS:"):
        try:
          return json.loads(line[5:])
        except ValueError:
          return None
    return None

  async def record_baseline(self, session: Any, paths: list[str]) -> None:
    """Records what each deliverable looks like at the start (a stub, a prior version, nothing)."""
    if not paths:
      return
    sigs = await self._signatures(session, paths)
    if sigs:
      self._baseline = {p: v for p, v in sigs.items() if v}

  async def missing_deliverables(
      self, session: Any, instruction: str, workdir: str = ""
  ) -> list[str]:
    """Returns the deliverables not yet produced.

    A file is missing if it is absent, empty, or unchanged since the start (a stub the task
    asks to replace). A folder is missing until it holds a non-empty file that is new or
    changed since the start.
    """
    expected = self.expected_deliverables(instruction, workdir)
    if not expected:
      return []
    sigs = await self._signatures(session, expected)
    if sigs is None:
      return await self._missing_by_read(session, expected)
    missing: list[str] = []
    for path in expected:
      cur, base = sigs.get(path), self._baseline.get(path)
      if path.endswith("/"):
        base = base or {}
        fresh = [k for k, v in (cur or {}).items() if v and v[0] > 0 and base.get(k) != v]
        if not fresh:
          missing.append(path)
      elif not cur or cur[0] == 0 or (base is not None and cur == base):
        missing.append(path)
    return missing

  async def _missing_by_read(self, session: Any, expected: list[str]) -> list[str]:
    """Fallback when the probe cannot run: absent or empty files count as missing."""
    missing: list[str] = []
    for path in expected:
      if path.endswith("/"):
        continue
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
      rebuild_lock: bool = False,
      build_lock: bool = False,
      turn_count: int,
      max_turns: int,
      missing_now: list[str],
      wrote_files: set[str],
      recent_actions: collections.deque[tuple[str, str]],
      path_resolver: Any,
      last_written_hashes: dict[str, tuple[str, bool]] | None = None,
      scratch_scripts_written: int = 0,
      written_sizes: dict[str, int] | None = None,
  ) -> tuple[bool, str | None, str | None]:
    """The single tool-blocking policy of the harness.

    1. Focus lock (`gate_read_only`): engaged on a long stall or in the final stretch with
       deliverables missing; released by the next disk progress. While engaged, exploration
       (raw-source read_file, vault_search, read-only bash) is refused with one consistent
       message; writing, running scripts, clause_search, vault_tag, load_skill, and reading
       the agent's own files / vault ledgers stay open.
    2. Anti-loop guards: identical rewrite without running, the same call three times, and the
       same file change a third time within the last TOGGLE_WINDOW edits (toggling).
    1b. Rebuild lock (`rebuild_lock`): engaged after repeated unanswered rebuild requests; released
       only when the deliverables change on disk. Same allow-list as the focus lock, minus
       inline code (re-extracting in python - <<EOF is exactly the loop it stops).
    1c. Build lock (`build_lock`): engaged when two progress boards in a row find no progress
       while deliverables are missing; released when every deliverable exists. Same allow-list as
       the rebuild lock.
    3. A shell `rm` of code or prose the agent wrote is refused once (send it again to confirm).
    4. A write_file that shrinks a file the agent wrote (SHRINK_MIN_CHARS or more) to under
       SHRINK_RATIO of its size is refused once (send it again to confirm) so a full builder
       cannot be accidentally overwritten by a stub or short inspection script.
    """
    del turn_count, max_turns, scratch_scripts_written
    if name in ("bash", "read_file", "view_image") and HARNESS_LOGS_RE.search(json.dumps(args or {})):
      return (
          False,
          "BLOCKED (harness log): llm_audit.jsonl and harness_events.jsonl are the harness's own"
          " telemetry, not task material. Work from the task's files.",
          "harness_log",
      )

    if rebuild_lock or build_lock:
      allowed = name in ("write_file", "write_docx", "edit_file", "load_skill")
      if name in ("read_file", "view_image") and isinstance(args, dict):
        resolved = path_resolver(str(args.get("path", "")))
        allowed = resolved in wrote_files or resolved in _VAULT_LEDGER_PATHS
      elif name == "bash":
        allowed = bool(_GATE_ALLOW_BASH_RE.search(str((args or {}).get("command") or "")))
      if not allowed and build_lock:
        return (
            False,
            f"BLOCKED (build lock): `{name}` reads or re-derives inputs, and that is paused until every"
            f" deliverable exists on disk (missing: {', '.join(missing_now[:6]) or 'none'}). Write the"
            " build script from what you have already read and run it (python3 <script>.py) so each"
            " deliverable exists in a simple, complete form; refine after that.",
            "build_lock",
        )
      if not allowed:
        return (
            False,
            f"BLOCKED (rebuild lock): `{name}` reads or re-derives inputs, and that is paused until the"
            " deliverables change on disk: several rebuild requests went unanswered. Put what you"
            " have worked out into the build scripts and run the builder (python3 <script>.py), or"
            " finish if the deliverables are final. Writing a side file does not lift this lock;"
            " rebuilding the deliverables does.",
            "rebuild_lock",
        )

    if name == "write_file" and written_sizes and isinstance(args, dict) and not args.get("append"):
      wpath = path_resolver(str(args.get("path", "")))
      old_n, new_c = written_sizes.get(wpath, 0), str(args.get("content") or "")
      if old_n >= SHRINK_MIN_CHARS and len(new_c) < SHRINK_RATIO * old_n:
        key = (wpath, hashlib.sha1(new_c.encode("utf-8", "replace")).hexdigest()[:12])
        if key not in self._shrink_confirmed:
          self._shrink_confirmed.add(key)
          return (
              False,
              f"BLOCKED (shrinking rewrite): this replaces your {old_n:,}-character"
              f" {os.path.basename(wpath)} with {len(new_c):,} characters. If it is a builder, the"
              " build it does is lost. To inspect inputs or try something, write a separate script;"
              " to extend the builder, use edit_file. If you do mean to replace it, send the same"
              " write again.",
              "shrinking_rewrite",
          )

    if gate_read_only:
      allowed = name in ("write_file", "write_docx", "edit_file", "vault_tag", "load_skill",
                         "clause_search")
      if name in ("read_file", "view_image") and isinstance(args, dict):
        resolved = path_resolver(str(args.get("path", "")))
        allowed = resolved in wrote_files or resolved in _VAULT_LEDGER_PATHS
      elif name == "bash":
        cmd = str((args or {}).get("command") or "")
        allowed = bool(_GATE_ALLOW_BASH_RE.search(cmd)) or bool(LEAN and _GATE_ALLOW_INLINE_RE.search(cmd))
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

    if name == "bash" and isinstance(args, dict):
      cmd = str(args.get("command") or "")
      doomed = deleted_own_files(cmd, wrote_files)
      key = " ".join(cmd.split())
      if doomed and self._delete_confirm != key:
        self._delete_confirm = key
        return (
            False,
            "NOT RUN (keep drafts): this command deletes file(s) you wrote this run: "
            + ", ".join(doomed[:6])
            + ". Deleting a draft throws away the work in it. Fix it in place with edit_file,"
            " or write the replacement first, ideally straight at the deliverable path,"
            " overwriting it as it improves. If deleting is really intended, send the exact"
            " same command again.",
            "delete_own_draft",
        )
      if doomed:
        self._delete_confirm = ""

    sig: tuple[str, str] | None = None
    if name == "read_file" and isinstance(args, dict):
      sig = ("read_file", path_resolver(str(args.get("path", ""))))
    elif name == "view_image" and isinstance(args, dict):
      sig = ("view_image", json.dumps([path_resolver(str(args.get("path", ""))), args.get("page"),
                                       args.get("region")], default=str))
    elif name == "bash" and isinstance(args, dict):
      # the whole command: two edits that share a long prefix are different calls
      full = " ".join(str(args.get("command", "")).split())
      sig = ("bash", full[:120] + "#" + hashlib.sha1(full.encode("utf-8", "replace")).hexdigest()[:12])
    elif name in ("vault_search", "clause_search") and isinstance(args, dict):
      sig = (name, json.dumps({k: args.get(k) for k in sorted(args)}, sort_keys=True,
                              default=str)[:300])
    edit_sig: tuple[str, str] | None = None
    if name == "bash" and sig is not None and _MUTATING_BASH_RE.search(str((args or {}).get("command", ""))):
      edit_sig = sig
    elif name == "edit_file" and isinstance(args, dict):
      edit_sig = ("edit_file", hashlib.sha1(json.dumps(
          [path_resolver(str(args.get("path", ""))), args.get("old_text"), args.get("new_text")],
          default=str).encode("utf-8", "replace")).hexdigest())
    if edit_sig is not None:
      if sum(1 for x in self._edits if x == edit_sig) >= TOGGLE_LIMIT:
        others = collections.Counter(x for x in self._edits if x != edit_sig)
        other = next((x for x, n in others.most_common(1) if n >= TOGGLE_LIMIT), None)
        other_txt = (f" It alternates with another edit you also keep re-applying: `{other[1][:120]}`."
                     if other and other[0] == "bash" else "")
        return (
            False,
            f"BLOCKED (toggling): you have already made this exact file change {TOGGLE_LIMIT} times"
            f" in your last {TOGGLE_WINDOW} edits, so something keeps undoing it." + other_txt +
            " Stop switching between versions: settle the question once (a small test that tells"
            " the versions apart, or the governing clause), keep the version that wins, note why"
            " in a comment, and move on to the next part of the work.",
            "toggle_edit",
        )
    if sig is not None:
      if sum(1 for x in recent_actions if x == sig) >= 2:
        return (
            False,
            "BLOCKED (repeat): you already ran this exact call twice with no file"
            " progress in between; its result has not changed. Use what it returned.",
            "duplicate_action",
        )
      recent_actions.append(sig)
    if edit_sig is not None:  # recorded only when the call runs
      self._edits.append(edit_sig)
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
