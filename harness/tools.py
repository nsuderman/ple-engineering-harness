"""Declarative tool registry, scoped toolsets, path sandboxing, spillover, and AST checks."""

from __future__ import annotations

import ast
import json
import posixpath
import re
from typing import Any

import taskbridge

from harness.config import (
    SUBAGENT_MAX_TURNS,
    TOOL_RESULT_CHARS,
    TOOL_SPILL_CHARS,
    WORKER_CAP_TOKENS,
    WORKER_DEFAULT_TOKENS,
)

COMMON_MODULE_NAMES = frozenset({
    "json",
    "math",
    "os",
    "sys",
    "re",
    "csv",
    "zipfile",
    "pathlib",
    "io",
    "datetime",
    "collections",
    "itertools",
    "functools",
    "statistics",
    "time",
    "shutil",
    "subprocess",
    "hashlib",
    "base64",
    "np",
    "scipy",
    "openpyxl",
    "ezdxf",
    "pdfplumber",
    "pypdf",
    "reportlab",
    "shapely",
})

_PLACEHOLDER_PATTERNS = (
    "# this is a placeholder",
    "# dummy",
    "create_dummy",
    "pass # placeholder",
    "1234567",
    "for the sake of the deadline",
    "placeholder value",
    "dummy data",
    "hardcoded estimate",
)


def tool(
    name: str, description: str, required: list[str], /, **properties: Any
) -> dict[str, Any]:
  """Builds an OpenAI function-tool definition dictionary."""
  return {
      "type": "function",
      "function": {
          "name": name,
          "description": description,
          "parameters": {
              "type": "object",
              "properties": properties,
              "required": required,
          },
      },
  }


TOOLS = [
    tool(
        "bash",
        "Run a bash command in the task container and return its exit code and"
        " output. Each call starts a new shell in the working directory: only"
        " files persist between calls.",
        ["command"],
        command={"type": "string"},
        timeout_sec={
            "type": "integer",
            "description": (
                "Stop the command after this many seconds (default 120)."
            ),
        },
    ),
    tool(
        "read_file",
        "Read a text file from the task container.",
        ["path"],
        path={"type": "string"},
    ),
    tool(
        "view_image",
        "Look at an image file (png, jpg, gif, webp, bmp, tif) or a page of a PDF: drawings,"
        " sheets, photos, scanned pages. The picture is shown to you on your next turn."
        " Large sheets are downscaled; use `region` to zoom into part of one.",
        ["path"],
        path={"type": "string"},
        page={"type": "integer", "description": "PDF page number, starting at 1 (default 1)."},
        region={
            "type": "string",
            "description": (
                "Optional crop as fractions of width and height: 'x0,y0,x1,y1'."
                " Example: '0.5,0,1,0.5' is the top-right quarter."
            ),
        },
    ),
    tool(
        "write_docx",
        "Write a Word document (.docx) from Markdown: # headings, paragraphs, **bold**,"
        " *italic*, - bullets, 1. numbered lists, | pipe | tables |, and a line \\pagebreak."
        " A line ending in two spaces keeps its line break. The Markdown source is saved in"
        " /tmp/_ple_vault/docx_src/<name>.md: edit that file and call write_docx with `source`"
        " to rebuild after changes.",
        ["path"],
        path={"type": "string", "description": "Where to write the .docx."},
        markdown={"type": "string", "description": "The document as Markdown."},
        source={"type": "string", "description": "Instead of `markdown`: a Markdown file to build from."},
        title={"type": "string", "description": "Optional document title (file properties)."},
    ),
    tool(
        "write_file",
        "Create or overwrite a file in the task container; parent directories"
        " are created.",
        ["path", "content"],
        path={"type": "string"},
        content={"type": "string"},
        append={
            "type": "boolean",
            "description": (
                "Add to the end of the file instead (write a large file in"
                " parts)."
            ),
        },
    ),
    tool(
        "edit_file",
        "Replace exact text in a file. old_text must occur exactly once unless"
        " replace_all is true.",
        ["path", "old_text", "new_text"],
        path={"type": "string"},
        old_text={"type": "string"},
        new_text={"type": "string"},
        replace_all={"type": "boolean"},
    ),
    tool(
        "parallel_workers",
        "Run 2 to 4 independent tool-using specialist engineering sub-agents in"
        " parallel (or 1-shot text workers when use_tools=false) across Ingest"
        " (`extractor`), Solving/Optimization (`analyst`/`optimizer`), and"
        " Deliverable Building (`engineer`). Each sub-agent gets `bash`,"
        " `read_file`, `write_file`, `edit_file`, `vault_search`, and"
        " `load_skill` inside its own isolated `/tmp/_ple_sub/` scratch"
        " directory so concurrent workers can parse raw data, build/test"
        " solver modules & design sweeps, or build & validate DXF/XLSX/CSV"
        " deliverables without colliding. Writes outside scratch are blocked.",
        ["tasks"],
        tasks={
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "name": {
                        "type": "string",
                        "description": "Short label for this sub-task.",
                    },
                    "prompt": {
                        "type": "string",
                        "description": "Exact self-contained sub-task instructions.",
                    },
                    "role": {
                        "type": "string",
                        "enum": ["extractor", "analyst", "engineer", "optimizer"],
                        "description": "Optional specialist preset.",
                    },
                    "files": {
                        "type": "array",
                        "items": {"type": "string"},
                        "description": (
                            "Optional container file paths (e.g."
                            " /tmp/_ple_audit/*.txt or task files) to supply as"
                            " read-only context."
                        ),
                    },
                    "max_tokens": {
                        "type": "integer",
                        "description": (
                            "Optional max output tokens per worker call"
                            f" (default {WORKER_DEFAULT_TOKENS}, max {WORKER_CAP_TOKENS})."
                        ),
                    },
                    "use_tools": {
                        "type": "boolean",
                        "description": (
                            "Default true: run as a multi-turn tool-using"
                            " sub-agent (`bash`, `read_file`, `write_file`,"
                            " `edit_file`, `vault_search`). Set false for a"
                            " fast 1-shot text-only worker."
                        ),
                    },
                    "no_think": {
                        "type": "boolean",
                        "description": (
                            "Optional override to disable reasoning/thinking"
                            " tokens for faster extraction turns."
                        ),
                    },
                    "max_turns": {
                        "type": "integer",
                        "description": (
                            "Optional max tool turns for this sub-agent"
                            f" (1..{SUBAGENT_MAX_TURNS}, default"
                            f" {SUBAGENT_MAX_TURNS})."
                        ),
                    },
                },
                "required": ["name", "prompt"],
            },
        },
    ),
    tool(
        "vault_search",
        "Search the Obsidian-style Project Vault (/tmp/_ple_vault/) by #tags,"
        " status (active/superseded/conflicted/verified), wikilink connections,"
        " keywords/regex, document ID/filename, or override edges.",
        [],
        query={
            "type": "string",
            "description": (
                "Keyword or regex to search across full extracted project notes."
            ),
        },
        tags={
            "type": "array",
            "items": {"type": "string"},
            "description": (
                "Optional Obsidian #tags to filter by (e.g. ['#rfi',"
                " '#status/active', '#discipline/mechanical'])."
            ),
        },
        tag={
            "type": "string",
            "description": (
                "Optional single Obsidian #tag to filter by (merged with tags)."
            ),
        },
        status={
            "type": "string",
            "enum": ["active", "superseded", "conflicted", "verified", ""],
            "description": (
                "Optional document status filter: active, superseded,"
                " conflicted, or verified."
            ),
        },
        links_to={
            "type": "string",
            "description": (
                "Optional doc ID or filename substring to find all connected"
                " notes via links, backlinks, or supersedes edges."
            ),
        },
        doc={
            "type": "string",
            "description": (
                "Optional doc ID or filename substring to inspect metadata,"
                " backlinks, and content."
            ),
        },
        overrides_only={
            "type": "boolean",
            "description": (
                "If true, list detected override/superseding edges across"
                " project documents."
            ),
        },
        limit={
            "type": "integer",
            "description": "Maximum matching results to return (default 8, max 20).",
        },
    ),
    tool(
        "clause_search",
        "Search the FULL text of every project document (standards, criteria,"
        " specs, correspondence, schedules) for requirements. Each hit shows the"
        " document, its status (active / superseded / brief), the nearest clause,"
        " section, table or appendix heading, the page, and a snippet: use these"
        " for exact document + clause citations (registers, design basis,"
        " conflict resolutions). outline=true with doc=... lists a document's"
        " clause headings. Superseded documents are hidden unless"
        " include_superseded=true.",
        [],
        query={
            "type": "string",
            "description": (
                "Keywords (all ranked together), a \"quoted phrase\", or a regex."
            ),
        },
        doc={
            "type": "string",
            "description": "Optional document id or filename substring to search within.",
        },
        outline={
            "type": "boolean",
            "description": "List the clause/section/table headings of `doc` instead of searching.",
        },
        include_superseded={
            "type": "boolean",
            "description": "Also search superseded/cancelled documents (flagged in results).",
        },
        limit={
            "type": "integer",
            "description": "Maximum hits to show (default 8, max 25).",
        },
    ),
    tool(
        "vault_tag",
        "Update Obsidian #tags, verification status, or notes on a vault"
        " document, or append timestamped entries to DECISIONS.md or"
        " CONFLICTS.md (persisted across context compaction).",
        ["target"],
        target={
            "type": "string",
            "description": (
                "Vault doc ID/filename substring, or 'DECISIONS.md' /"
                " 'CONFLICTS.md'."
            ),
        },
        add_tags={
            "type": "array",
            "items": {"type": "string"},
            "description": (
                "Optional #tags to add (e.g. ['#verified', '#conflict/resolved'])."
            ),
        },
        remove_tags={
            "type": "array",
            "items": {"type": "string"},
            "description": "Optional #tags to remove (e.g. ['#conflict/open']).",
        },
        status={
            "type": "string",
            "enum": ["active", "superseded", "conflicted", "verified", ""],
            "description": "Optional new status for a vault document.",
        },
        note={
            "type": "string",
            "description": (
                "Optional concise note or locked parameter/resolution entry to"
                " record."
            ),
        },
    ),
    tool(
        "load_skill",
        "Load an on-demand workflow step or deliverable-format engineering"
        " skill checklist (`01_contract`, `02_draft_package`,"
        " `02_draft_document`, `03_refine_calc`, `03_refine_document`,"
        " `04_audit_and_fix`, `fmt_dxf_ezdxf`, `fmt_excel_openpyxl`,"
        " `fmt_csv_md_zip`).",
        ["name"],
        name={
            "type": "string",
            "description": (
                "Skill name to load (e.g. 'fmt_dxf_ezdxf', '03_refine_calc')."
            ),
        },
    ),
    tool(
        "run_auditor",
        "Launch independent tool-using engineering auditor sub-agents"
        " (spec_and_schema, physics_and_math, optional code_and_repro) in"
        " isolated /tmp/_ple_audit/ workspaces to verify deliverables against"
        " /tmp/_ple_vault/TASK_SPEC.md, CONFLICTS.md, and physical conservation"
        " laws, writing /tmp/_ple_vault/AUDIT_REPORT.md (#audit/pass or"
        " #audit/fail).",
        [],
        auditors={
            "type": "array",
            "items": {
                "type": "string",
                "enum": ["spec_and_schema", "physics_and_math", "code_and_repro"],
            },
            "description": (
                "Optional subset of auditors to run (default:"
                " ['spec_and_schema', 'physics_and_math'])."
            ),
        },
        focus={
            "type": "string",
            "description": (
                "Optional focus guidance or specific checks for the auditors."
            ),
        },
    ),
]

SUBAGENT_ALLOWED_TOOLS = frozenset({
    "bash",
    "read_file",
    "write_file",
    "edit_file",
    "vault_search",
    "clause_search",
    "load_skill",
})
SUBAGENT_TOOLS = [
    t for t in TOOLS if t["function"]["name"] in SUBAGENT_ALLOWED_TOOLS
]
AUDITOR_ALLOWED_TOOLS = frozenset(
    {"bash", "read_file", "write_file", "vault_search", "clause_search"}
)
AUDITOR_TOOLS = [
    t for t in TOOLS if t["function"]["name"] in AUDITOR_ALLOWED_TOOLS
]
TOOLSETS = {
    "architect": TOOLS,
    "specialist": SUBAGENT_TOOLS,
    "auditor": AUDITOR_TOOLS,
}
MCP_TOOLS = [
    tool(
        "mcp_find",
        "Show the description and parameters of the task's own tools that match"
        " a query.",
        ["query"],
        query={
            "type": "string",
            "description": "A tool name, or words describing what you need.",
        },
    ),
    tool(
        "mcp_call",
        "Run one of the task's own tools.",
        ["tool", "arguments"],
        tool={"type": "string", "description": "The tool's name as listed."},
        arguments={"type": "object"},
    ),
]


class MCPServer(taskbridge.MCPClient):
  """Client wrapper for a single task MCP server and its discovered tools."""

  def __init__(self, session: taskbridge.Session, spec: dict[str, Any]):
    super().__init__(session, spec["url"], client="custom-harness")
    self.name = spec["name"]
    self.tools: list[dict[str, Any]] = []

  async def start(self) -> None:
    """Initializes the MCP session and fetches the server's tool list."""
    await self.initialize()
    self.tools = await self.list_tools()

  async def call(
      self, name: str, arguments: dict[str, Any], images: list[dict[str, str]] | None = None
  ) -> str:
    """Calls tool `name` on the MCP server and formats the result as text.

    Image content goes to `images` (as {data, mimeType}) when a list is given, so the
    caller can show it to the model; otherwise it is noted as not shown.
    """
    result = await self.call_tool(name, arguments)
    parts = []
    content = (
        result.get("content") if isinstance(result.get("content"), list) else []
    )
    for item in content:
      kind = item.get("type") if isinstance(item, dict) else None
      if kind == "text":
        parts.append(str(item.get("text", "")))
      elif kind == "resource":
        parts.append(json.dumps(item.get("resource"))[:TOOL_RESULT_CHARS])
      elif kind == "resource_link":
        parts.append(json.dumps(item)[:TOOL_RESULT_CHARS])
      elif kind == "image" and images is not None and item.get("data"):
        images.append({"data": str(item["data"]), "mimeType": str(item.get("mimeType") or "")})
        parts.append(f"[image #{len(images)} from {name}]")
      else:
        parts.append(f"[{kind or 'unknown'} content not shown]")
    if not parts and result.get("structuredContent") is not None:
      parts.append(json.dumps(result["structuredContent"]))
    text = "\n".join(parts) or "(no content)"
    return f"error: {text}" if result.get("isError") else text


def clip(text: str, limit: int = TOOL_RESULT_CHARS) -> str:
  """Truncates `text` in the middle if it exceeds `limit` characters."""
  if len(text) <= limit:
    return text
  head = limit * 2 // 3
  return (
      f"{text[:head]}\n[... {len(text) - limit} characters cut"
      f" ...]\n{text[-(limit - head):]}"
  )


def _contained_path(base_dir: str, raw_path: str) -> str | None:
  """Resolves `raw_path` strictly inside `base_dir`, or returns `None`."""
  if not isinstance(raw_path, str):
    return None
  cleaned = raw_path.strip()
  if not cleaned:
    return None
  base = posixpath.normpath(base_dir)
  target = (
      posixpath.normpath(cleaned)
      if cleaned.startswith("/")
      else posixpath.normpath(posixpath.join(base, cleaned))
  )
  if not target.startswith(base + "/"):
    return None
  return target


def subagent_path(scratch_dir: str, raw_path: str) -> str | None:
  """Resolves a write/edit path strictly inside `scratch_dir`, or `None`."""
  return _contained_path(scratch_dir, raw_path)


def auditor_path(audit_dir: str, raw_path: str) -> str | None:
  """Resolves an auditor write path strictly inside `audit_dir`, or `None`."""
  return _contained_path(audit_dir, raw_path)


async def spill_or_clip(
    session: Any,
    text: str,
    limit: int = TOOL_SPILL_CHARS,
    turn: int = 0,
    tool_name: str = "tool",
    seq: int = 0,
) -> str:
  """Writes oversized tool outputs to `/tmp/_ple_vault/tool_logs/` and returns a bounded view."""
  if len(text) <= limit:
    return text
  clipped = clip(text, limit)
  safe_tool = re.sub(r"[^A-Za-z0-9_.-]+", "_", tool_name or "tool")[:32] or "tool"
  spill_path = f"/tmp/_ple_vault/tool_logs/t{turn}_{safe_tool}_{seq}.log"
  try:
    await session.write_file(spill_path, text, append=False)
  except Exception:
    return clipped
  return (
      f"{clipped}\n[Full output ({len(text)} chars) spilled to {spill_path}"
      " — inspect via bash/read_file if needed]"
  )


def _collect_bound_names(tree: ast.AST) -> set[str]:
  """Collects imported, defined, and assigned variable names in a Python AST."""
  bound: set[str] = set()
  for node in ast.walk(tree):
    if isinstance(node, ast.Import):
      for alias in node.names:
        bound.add(alias.asname or alias.name.split(".")[0])
    elif isinstance(node, ast.ImportFrom):
      for alias in node.names:
        if alias.name != "*":
          bound.add(alias.asname or alias.name)
    elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
      bound.add(node.name)
      args = node.args
      for arg in (
          list(args.posonlyargs)
          + list(args.args)
          + list(args.kwonlyargs)
      ):
        bound.add(arg.arg)
      if args.vararg:
        bound.add(args.vararg.arg)
      if args.kwarg:
        bound.add(args.kwarg.arg)
    elif isinstance(node, ast.Lambda):
      args = node.args
      for arg in (
          list(args.posonlyargs)
          + list(args.args)
          + list(args.kwonlyargs)
      ):
        bound.add(arg.arg)
      if args.vararg:
        bound.add(args.vararg.arg)
      if args.kwarg:
        bound.add(args.kwarg.arg)
    elif isinstance(node, ast.ClassDef):
      bound.add(node.name)
    elif isinstance(node, ast.Name) and isinstance(node.ctx, ast.Store):
      bound.add(node.id)
    elif isinstance(node, ast.ExceptHandler) and isinstance(node.name, str):
      bound.add(node.name)
    elif isinstance(node, (ast.Global, ast.Nonlocal)):
      bound.update(node.names)
    elif isinstance(node, ast.MatchAs) and node.name:
      bound.add(node.name)
    elif isinstance(node, ast.MatchStar) and node.name:
      bound.add(node.name)
    elif isinstance(node, ast.MatchMapping) and node.rest:
      bound.add(node.rest)
  return bound


def _is_empty_fallback_value(node: ast.AST) -> bool:
  """Returns True if `node` is a trivial empty/zero literal fallback."""
  if isinstance(node, ast.Constant):
    return node.value in (None, "", 0, 0.0, False)
  if isinstance(node, (ast.Dict, ast.List, ast.Tuple, ast.Set)):
    if isinstance(node, ast.Dict):
      return not node.keys
    return not node.elts
  return False


def _is_silent_empty_except(handler: ast.ExceptHandler) -> bool:
  """Detects bare/broad except blocks that silently pass or assign empty fallbacks."""
  is_broad = handler.type is None or (
      isinstance(handler.type, ast.Name)
      and handler.type.id in ("Exception", "BaseException")
  )
  if not is_broad or not handler.body:
    return False
  for stmt in handler.body:
    if isinstance(stmt, ast.Pass):
      continue
    if isinstance(stmt, ast.Assign) and _is_empty_fallback_value(stmt.value):
      continue
    return False
  return True


def inspect_python_write(
    path: str,
    content: str,
    append: bool = False,
    installed_packages: list[str] | None = None,
    missing_packages: list[str] | None = None,
) -> str:
  """Returns syntax, unavailable-import, NameError, API, and stub warnings for `.py` writes."""
  if not path.lower().endswith(".py") or append:
    return ""
  warnings: list[str] = []
  try:
    tree = ast.parse(content)
  except SyntaxError as exc:
    return (
        f"\nWARNING: Python SyntaxError at line {exc.lineno}: {exc.msg}."
        " Fix immediately before running."
    )

  imported_roots: set[str] = set()
  for node in ast.walk(tree):
    if isinstance(node, ast.Import):
      for alias in node.names:
        imported_roots.add(alias.name.split(".")[0])
    elif isinstance(node, ast.ImportFrom):
      if node.level == 0 and node.module:
        imported_roots.add(node.module.split(".")[0])

  missing_set = set(missing_packages or [])
  bad_imports = sorted(imported_roots & missing_set)
  if bad_imports:
    inst_txt = (
        ", ".join(installed_packages)
        if installed_packages
        else "stdlib (csv, json, math, zipfile)"
    )
    warnings.append(
        f"WARNING: Imported package(s) NOT installed in container: {', '.join(bad_imports)}."
        f" Replace them using installed packages ({inst_txt}) or Python stdlib before running."
    )

  if "random" in imported_roots:
    warnings.append(
        "WARNING: Script imports 'random' — deterministic engineering"
        " calculations and deliverables must be computed from real project"
        " data files, never fabricated with random values."
    )

  bound_names = _collect_bound_names(tree)
  unbound_modules: set[str] = set()
  ezdxf_dxftype_bug = False
  silent_except_bug = False
  for node in ast.walk(tree):
    if (
        isinstance(node, ast.Attribute)
        and isinstance(node.value, ast.Name)
        and isinstance(node.value.ctx, ast.Load)
        and node.value.id in COMMON_MODULE_NAMES
        and node.value.id not in bound_names
    ):
      unbound_modules.add(node.value.id)
    if (
        isinstance(node, ast.Call)
        and isinstance(node.func, ast.Attribute)
        and node.func.attr in ("new", "add")
        and isinstance(node.func.value, ast.Attribute)
        and node.func.value.attr in ("layers", "linetypes", "styles", "dimstyles")
        and any(kw.arg == "dxftype" for kw in node.keywords)
    ):
      ezdxf_dxftype_bug = True
    if isinstance(node, ast.ExceptHandler) and _is_silent_empty_except(node):
      silent_except_bug = True

  if unbound_modules:
    warnings.append(
        f"WARNING: Undefined module name(s) referenced without import (will raise NameError): "
        f"{', '.join(sorted(unbound_modules))}. Add the missing `import` statement(s)."
    )

  if ezdxf_dxftype_bug:
    warnings.append(
        "WARNING: ezdxf Table.new()/add() does NOT accept `dxftype=` —"
        " use `doc.layers.add('NAME')` or `doc.layers.new('NAME', dxfattribs={...})`."
    )

  if silent_except_bug:
    warnings.append(
        "WARNING: Broad/bare except block silently swallows errors with an"
        " empty fallback — let parse/load errors surface or handle specific"
        " exceptions explicitly so missing inputs never become hardcoded stubs."
    )

  low = content.lower()
  if any(pat in low for pat in _PLACEHOLDER_PATTERNS):
    warnings.append(
        "WARNING: Script appears to contain placeholder/dummy code or"
        " fabricated constants — replace with real calculations from the"
        " project data files."
    )

  return ("\n" + "\n".join(warnings)) if warnings else ""
