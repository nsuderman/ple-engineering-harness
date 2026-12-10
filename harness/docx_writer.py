"""Builds Word documents from Markdown in the serve container.

Memos, letters and review packages are often due as `.docx`, and only some task containers
install python-docx. The `write_docx` tool takes Markdown, builds the document here and writes
the bytes into the task container. The Markdown source is kept in the vault so the model can
edit it and rebuild.

Supported Markdown: `#`..`######` headings, paragraphs, **bold**, *italic*, `code`, bullet
lists (`-`, `*`, `+`, nested by two spaces), numbered lists (`1.`), pipe tables with a header
separator row, `---` horizontal rule, and a line `\\pagebreak` for a page break.
"""

from __future__ import annotations

import io
import re
from typing import Any

_INLINE_RE = re.compile(
    r"(\*\*[^*]+\*\*|__[^_]+__|(?<!\w)\*[^*\s][^*]*\*(?!\w)|(?<!\w)_[^_\s][^_]*_(?!\w)|`[^`]+`)"
)
_TABLE_SEP_RE = re.compile(r"^\s*\|?\s*:?-{1,}:?\s*(\|\s*:?-{1,}:?\s*)*\|?\s*$")
_BULLET_RE = re.compile(r"^(\s*)[-*+]\s+(.*)$")
_NUMBER_RE = re.compile(r"^(\s*)\d+[.)]\s+(.*)$")
_HEADING_RE = re.compile(r"^(#{1,6})\s+(.*?)\s*#*\s*$")
_LABEL_RE = re.compile(r"^(\*\*|__)[^*_]{1,40}:(\*\*|__)|^(\*\*|__)[^*_]{1,40}(\*\*|__):")


def _add_inline(paragraph: Any, text: str, force_bold: bool = False) -> None:
  """Adds `text` to `paragraph`, turning **bold**, *italic* and `code` into runs."""
  pos = 0
  for m in _INLINE_RE.finditer(text):
    if m.start() > pos:
      run = paragraph.add_run(text[pos:m.start()])
      if force_bold:
        run.bold = True
    tok = m.group(0)
    if tok.startswith(("**", "__")):
      paragraph.add_run(tok[2:-2]).bold = True
    elif tok.startswith("`"):
      run = paragraph.add_run(tok[1:-1])
      run.font.name = "Consolas"
      if force_bold:
        run.bold = True
    else:
      run = paragraph.add_run(tok[1:-1])
      run.italic = True
      if force_bold:
        run.bold = True
    pos = m.end()
  if pos < len(text):
    run = paragraph.add_run(text[pos:])
    if force_bold:
      run.bold = True


def _cells(line: str) -> list[str]:
  line = line.strip()
  if line.startswith("|"):
    line = line[1:]
  if line.endswith("|"):
    line = line[:-1]
  return [c.strip() for c in re.split(r"(?<!\\)\|", line)]


def _style(doc: Any, name: str, fallback: str = "Normal") -> str:
  try:
    doc.styles[name]  # pylint: disable=pointless-statement
    return name
  except KeyError:
    return fallback


def build(markdown: str, title: str = "") -> tuple[bytes, dict[str, int]]:
  """Returns the .docx bytes for `markdown` and counts of what was built."""
  import docx  # pylint: disable=import-outside-toplevel
  from docx.enum.text import WD_BREAK  # pylint: disable=import-outside-toplevel
  from docx.shared import Pt  # pylint: disable=import-outside-toplevel

  doc = docx.Document()
  if title:
    doc.core_properties.title = title
  normal = doc.styles["Normal"]
  normal.font.name = "Calibri"
  normal.font.size = Pt(11)
  stats = {"headings": 0, "paragraphs": 0, "list_items": 0, "tables": 0, "page_breaks": 0}
  lines = (markdown or "").replace("\r\n", "\n").split("\n")
  i, para_buf = 0, []

  def flush() -> None:
    """Writes the buffered lines as one paragraph, keeping hard line breaks.

    A line ending in two spaces or a backslash, or a next line that opens with a bold label
    ("**To:** ..."), starts a new line inside the paragraph, as memo headers need.
    """
    if not para_buf:
      return
    p = doc.add_paragraph()
    for n, raw in enumerate(para_buf):
      text = raw.strip().rstrip("\\").rstrip()
      if n:
        prev = para_buf[n - 1]
        if prev.endswith(("  ", "\\")) or _LABEL_RE.match(raw.strip()):
          p.add_run().add_break()
        else:
          p.add_run(" ")
      _add_inline(p, text)
    stats["paragraphs"] += 1
    para_buf.clear()

  while i < len(lines):
    line = lines[i]
    stripped = line.strip()
    if not stripped:
      flush()
      i += 1
      continue
    if stripped in ("\\pagebreak", "\\newpage", "<!-- pagebreak -->"):
      flush()
      doc.add_paragraph().add_run().add_break(WD_BREAK.PAGE)
      stats["page_breaks"] += 1
      i += 1
      continue
    if stripped.startswith("```"):
      flush()
      i += 1
      code_lines = []
      while i < len(lines) and not lines[i].strip().startswith("```"):
        code_lines.append(lines[i])
        i += 1
      if i < len(lines):
        i += 1
      p = doc.add_paragraph()
      run = p.add_run("\n".join(code_lines))
      run.font.name = "Consolas"
      stats["paragraphs"] += 1
      continue
    m = _HEADING_RE.match(stripped)
    if m:
      flush()
      doc.add_heading(m.group(2), level=len(m.group(1)))
      stats["headings"] += 1
      i += 1
      continue
    if re.fullmatch(r"(-{3,}|\*{3,}|_{3,})", stripped):
      flush()
      i += 1
      continue
    if "|" in stripped and i + 1 < len(lines) and _TABLE_SEP_RE.match(lines[i + 1]):
      flush()
      header = _cells(stripped)
      rows = []
      i += 2
      while i < len(lines) and "|" in lines[i] and lines[i].strip():
        rows.append(_cells(lines[i]))
        i += 1
      ncol = max([len(header)] + [len(r) for r in rows])
      table = doc.add_table(rows=1 + len(rows), cols=ncol)
      table.style = _style(doc, "Table Grid", table.style.name if table.style else "Normal")
      for c, text in enumerate(header + [""] * (ncol - len(header))):
        cell = table.rows[0].cells[c]
        _add_inline(cell.paragraphs[0], text.replace("\\|", "|"), force_bold=True)
      for r, row in enumerate(rows, 1):
        for c, text in enumerate(row + [""] * (ncol - len(row))):
          cell = table.rows[r].cells[c]
          _add_inline(cell.paragraphs[0], text.replace("\\|", "|"))
      stats["tables"] += 1
      continue
    mb, mn = _BULLET_RE.match(line), _NUMBER_RE.match(line)
    if mb or mn:
      flush()
      m = mb or mn
      depth = min(len(m.group(1).replace("\t", "  ")) // 2, 2)
      base = "List Bullet" if mb else "List Number"
      name = base if depth == 0 else f"{base} {depth + 1}"
      _add_inline(doc.add_paragraph(style=_style(doc, name, _style(doc, base))), m.group(2))
      stats["list_items"] += 1
      i += 1
      continue
    para_buf.append(line)
    i += 1
  flush()
  buf = io.BytesIO()
  doc.save(buf)
  return buf.getvalue(), stats


def text_of(data: bytes) -> str:
  """Returns the plain text of a .docx (paragraphs and table cells), for checks and tests."""
  import docx  # pylint: disable=import-outside-toplevel

  d = docx.Document(io.BytesIO(data))
  out = [p.text for p in d.paragraphs]
  for t in d.tables:
    for row in t.rows:
      out.append(" | ".join(c.text for c in row.cells))
  return "\n".join(out)
