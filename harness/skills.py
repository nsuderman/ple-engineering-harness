"""On-demand generic engineering step and format micro-skill registry."""

from __future__ import annotations

from pathlib import Path
import re

SKILL_DIR = Path(__file__).resolve().parent / "skills"

STEP_SKILLS: dict[str, str] = {
    "contract": "01_contract",
    "draft": "02_draft_package",
    "refine": "03_refine_calc",
    "audit_fix": "04_audit_and_fix",
}

# Document-mode tasks (memos, reviews, replies, MCP app work) swap these step skills.
DOCUMENT_STEP_SKILLS: dict[str, str] = {
    "draft": "02_draft_document",
    "refine": "03_refine_document",
}


def step_skill_name(step_id: str, mode: str = "calc") -> str:
  if mode == "document" and step_id in DOCUMENT_STEP_SKILLS:
    return DOCUMENT_STEP_SKILLS[step_id]
  return STEP_SKILLS.get(step_id, "")

FORMAT_SKILLS: dict[str, str] = {
    "dxf": "fmt_dxf_ezdxf",
    "ifc": "fmt_ifc_ifcopenshell",
    "xlsx": "fmt_excel_openpyxl",
    "xlsm": "fmt_excel_openpyxl",
    "csv": "fmt_csv_md_zip",
    "md": "fmt_csv_md_zip",
    "zip": "fmt_csv_md_zip",
    "pdf": "fmt_csv_md_zip",
}

_FORMAT_PATTERNS: tuple[tuple[str, re.Pattern[str]], ...] = (
    ("fmt_dxf_ezdxf", re.compile(r"\.dxf\b|\bez?dxf\b|\bcad\s+drawing", re.I)),
    ("fmt_ifc_ifcopenshell", re.compile(r"\.ifc\b|\bifcopenshell\b|\bIFC\s?[24]", re.I)),
    (
        "fmt_excel_openpyxl",
        re.compile(r"\.xlsx?\b|\.xlsm\b|\bopenpyxl\b|\bworkbook\b", re.I),
    ),
    (
        "fmt_csv_md_zip",
        re.compile(r"\.(?:csv|zip|md|pdf|docx)\b|\bconstraint_register\b", re.I),
    ),
)


def list_skills() -> list[str]:
  """Returns sorted available skill names (without `.md` extension)."""
  if not SKILL_DIR.is_dir():
    return []
  return sorted(p.stem for p in SKILL_DIR.glob("*.md") if p.is_file())


def load_skill(name: str) -> str:
  """Loads one Markdown skill by name (with or without `.md`), or lists valid names."""
  avail = list_skills()
  raw = str(name or "").strip()
  if not raw:
    return (
        "error: skill `name` is required. Available skills: "
        + ", ".join(avail)
    )
  cleaned = Path(raw).stem if raw.endswith(".md") else raw
  cleaned = re.sub(r"[^A-Za-z0-9_-]", "", cleaned)
  if cleaned not in avail:
    return (
        f"error: unknown skill {name!r}. Available skills: "
        + ", ".join(avail)
    )
  path = SKILL_DIR / f"{cleaned}.md"
  try:
    return path.read_text(encoding="utf-8").strip()
  except OSError as exc:
    return f"error: failed to read skill {cleaned!r}: {exc}"


def detect_formats(text: str) -> list[str]:
  """Scans spec/contract text for deliverable format micro-skills to auto-load."""
  blob = str(text or "")
  found: list[str] = []
  for skill_name, pat in _FORMAT_PATTERNS:
    if pat.search(blob) and skill_name not in found:
      found.append(skill_name)
  return sorted(found)


def format_step_skill_block(
    step_id: str,
    detected_formats: list[str] | None = None,
    *,
    include_body: bool = True,
    mode: str = "calc",
) -> str:
  """Formats the active step skill and (for `draft`) matching format micro-skills."""
  skill_name = step_skill_name(step_id, mode)
  if not skill_name:
    return ""
  if not include_body:
    return (
        f"[ACTIVE STEP SKILL: `{skill_name}`"
        " — call `load_skill` if you need its checklist again.]"
    )
  parts = [f"[ACTIVE STEP SKILL: `{skill_name}`]\n{load_skill(skill_name)}"]
  if step_id == "draft" and detected_formats:
    for fmt_skill in detected_formats:
      body = load_skill(fmt_skill)
      if not body.startswith("error:"):
        parts.append(f"[AUTO-LOADED FORMAT SKILL: `{fmt_skill}`]\n{body}")
  return "\n\n".join(parts)


def role_skill_hint(
    role: str,
    detected_formats: list[str] | None = None,
) -> str:
  """Returns concise role-appropriate skill guidance for tool-using sub-agents."""
  r = str(role or "").strip().lower()
  if r == "extractor":
    return (
        "[Role Skill — extractor]: Parse raw binary tables defensively"
        " (clean non-numeric quality flags with regex, inspect units from"
        " headers, import ONLY installed packages, write verified JSON to"
        " $SUB_DIR)."
    )
  if r in ("analyst", "optimizer"):
    return (
        f"[Role Skill — {r}]: Build modular tested Python code + JSON in"
        " $SUB_DIR; enforce physical conservation & unit conversions, check all"
        " CONTRACT.json hard constraints, sweep feasible parameters for O',"
        " and avoid `import random` or silent `except:` fallbacks."
    )
  if r == "engineer":
    hints = [
        "[Role Skill — engineer]: Generate format-compliant artifacts in"
        " $SUB_DIR from `results.json`/`CONTRACT.json`, then round-trip read"
        " every file back in Python before returning."
    ]
    for fmt_skill in detected_formats or []:
      body = load_skill(fmt_skill)
      if not body.startswith("error:"):
        hints.append(f"[{fmt_skill}]\n{body}")
    return "\n\n".join(hints)
  return ""
