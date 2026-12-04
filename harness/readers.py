"""Standard-library readers for project files the text index did not cover (T-022).

`READERS_SRC` is Python source pasted into the scripts that run inside the task container
(the full-text build and the vault audit), so it may use the standard library only. It
defines `EXTRA_EXTS` and `extra_text(path, ext, limit)`.

Formats: email (.eml), calendars (.ics), PowerPoint (.pptx), FreeCAD (.fcstd), STEP and IFC
(.step, .stp, .ifc: header, entity counts and the lines that carry names and values), HTML,
and plain-text engineering formats (.sec, .ies, .ldt, .sql, .idf, .inp, .ini, .cfg, .conf,
.log, .tex, .tsv, .geojson, .kml, .svg, .rtf).
"""

READERS_SRC = r'''
import collections as _rc, email as _email, email.policy as _epol, html as _html, re as _re, zipfile as _zf
import xml.etree.ElementTree as _ET

PLAIN_TEXT_EXTS = {".sec", ".ies", ".ldt", ".sql", ".idf", ".inp", ".ini", ".cfg", ".conf", ".log",
                   ".tex", ".tsv", ".geojson", ".kml", ".svg", ".rtf"}
EXTRA_EXTS = {".eml", ".ics", ".pptx", ".fcstd", ".step", ".stp", ".ifc", ".htm", ".html"} | PLAIN_TEXT_EXTS


def _strip_html(s):
    s = _re.sub(r"(?is)<(script|style)\b.*?</\1>", " ", s)
    s = _re.sub(r"(?i)<br\s*/?>|</p>|</div>|</tr>|</h\d>|</li>", "\n", s)
    s = _re.sub(r"<[^>]+>", " ", s)
    s = _html.unescape(s)
    return "\n".join(" ".join(l.split()) for l in s.splitlines() if l.strip())


def _eml_text(path, limit):
    with open(path, "rb") as f:
        msg = _email.message_from_binary_file(f, policy=_epol.default)
    out = []
    for h in ("From", "To", "Cc", "Date", "Subject"):
        if msg.get(h):
            out.append(f"{h}: {msg.get(h)}")
    body, attach = None, []
    for part in msg.walk():
        if part.is_multipart():
            continue
        name = part.get_filename()
        ctype = part.get_content_type()
        if name or part.get_content_disposition() == "attachment":
            size = len(part.get_payload(decode=True) or b"")
            attach.append(f"{name or '(unnamed)'} ({ctype}, {size} bytes)")
            continue
        if ctype == "text/plain" and body is None:
            body = part.get_content()
        elif ctype == "text/html" and body is None:
            body = _strip_html(part.get_content())
    out.append("")
    out.append((body or "").strip())
    if attach:
        out.append("")
        out.append("Attachments: " + "; ".join(attach))
    return "\n".join(out)[:limit]


def _ics_text(path, limit):
    with open(path, "r", encoding="utf-8", errors="replace") as f:
        raw = f.read(limit)
    lines = []
    for ln in raw.splitlines():  # unfold continuation lines
        if ln[:1] in (" ", "\t") and lines:
            lines[-1] += ln[1:]
        else:
            lines.append(ln)
    out, keep = [], ("SUMMARY", "DTSTART", "DTEND", "DUE", "LOCATION", "ORGANIZER", "ATTENDEE",
                     "DESCRIPTION", "STATUS", "RRULE", "CATEGORIES")
    for ln in lines:
        key = ln.split(":", 1)[0].split(";", 1)[0].upper()
        if ln.upper().startswith("BEGIN:V") and ln.upper() != "BEGIN:VCALENDAR":
            out.append("")
            out.append(f"[{ln.split(':', 1)[1].strip()}]")
        elif key in keep and ":" in ln:
            val = ln.split(":", 1)[1].replace("\\n", "\n").replace("\\,", ",").replace("\\;", ";")
            out.append(f"{key}: {val}")
    return "\n".join(out).strip()[:limit]


def _slide_no(name):
    m = _re.search(r"(\d+)\.xml$", name)
    return int(m.group(1)) if m else 0


def _pptx_text(path, limit):
    A = "{http://schemas.openxmlformats.org/drawingml/2006/main}"
    out = []
    with _zf.ZipFile(path) as z:
        names = z.namelist()
        slides = sorted((n for n in names if _re.match(r"ppt/slides/slide\d+\.xml$", n)), key=_slide_no)
        for n in slides:
            root = _ET.fromstring(z.read(n))
            paras = ["".join(t.text or "" for t in p.iter(A + "t")) for p in root.iter(A + "p")]
            out.append(f"[Slide {_slide_no(n)}]")
            out += [p for p in paras if p.strip()]
            note = f"ppt/notesSlides/notesSlide{_slide_no(n)}.xml"
            if note in names:
                nroot = _ET.fromstring(z.read(note))
                ntext = [" ".join(t.text or "" for t in p.iter(A + "t")) for p in nroot.iter(A + "p")]
                ntext = [t for t in ntext if t.strip() and not t.strip().isdigit()]
                if ntext:
                    out.append("Notes: " + " ".join(ntext))
            if sum(len(x) for x in out) > limit:
                break
    return "\n".join(out)[:limit]


def _fcstd_text(path, limit):
    out = []
    with _zf.ZipFile(path) as z:
        if "Document.xml" not in z.namelist():
            return "[FreeCAD file without Document.xml]"
        root = _ET.fromstring(z.read("Document.xml"))
    types = {o.get("name"): o.get("type") for o in root.iter("Object") if o.get("type")}
    out.append(f"[FreeCAD document: {len(types)} objects; types: "
               + ", ".join(f"{t} x{c}" for t, c in _rc.Counter(types.values()).most_common(15)) + "]")
    data = root.find("ObjectData")
    for obj in (data if data is not None else []):
        name = obj.get("name")
        props = []
        for prop in obj.iter("Property"):
            pname = prop.get("name")
            for child in prop:
                val = child.get("value")
                if val is None and child.tag == "PropertyPlacement":
                    val = f"pos=({child.get('Px')},{child.get('Py')},{child.get('Pz')})"
                if val not in (None, "") and len(str(val)) < 200:
                    props.append(f"{pname}={val}")
                break
        out.append(f"{name} ({types.get(name, '?')}): " + "; ".join(props[:25]))
        if sum(len(x) for x in out) > limit:
            break
    return "\n".join(out)[:limit]


_P21_ENTITY = _re.compile(r"^#\d+\s*=\s*([A-Z0-9_]+)\s*\(", _re.M)
_GUID = _re.compile(r"[0-9A-Za-z_$]{22}")


def _p21_text(path, limit):
    """ISO 10303-21 (STEP, IFC): header, entity counts, then entity lines that carry text."""
    with open(path, "r", encoding="utf-8", errors="replace") as f:
        raw = f.read(60_000_000)
    head = raw[:raw.find("ENDSEC;") + 7] if "ENDSEC;" in raw[:20000] else raw[:3000]
    counts = _rc.Counter(_P21_ENTITY.findall(raw))
    out = [head.strip(), "",
           f"[{sum(counts.values())} entities; most common: "
           + ", ".join(f"{k} x{v}" for k, v in counts.most_common(30)) + "]", ""]
    size = sum(len(x) for x in out)
    for ln in raw.splitlines():
        if ln.startswith("#") and "'" in ln:
            # keep lines with real text, not only an IFC GlobalId (22 chars of base-64 alphabet)
            if any(len(x) >= 2 and not _GUID.fullmatch(x) for x in _re.findall(r"'([^']*)'", ln)):
                out.append(ln[:400])
                size += len(out[-1])
                if size > limit:
                    out.append("[... more entities: parse the file itself (e.g. with a STEP/IFC library or regex) ...]")
                    break
    return "\n".join(out)[:limit]


def extra_text(path, ext, limit=4_000_000):
    """Returns the text of a file in one of EXTRA_EXTS (raises on unreadable input)."""
    if ext == ".eml":
        return _eml_text(path, limit)
    if ext == ".ics":
        return _ics_text(path, limit)
    if ext == ".pptx":
        return _pptx_text(path, limit)
    if ext == ".fcstd":
        return _fcstd_text(path, limit)
    if ext in (".step", ".stp", ".ifc"):
        return _p21_text(path, limit)
    with open(path, "r", encoding="utf-8", errors="replace") as f:
        txt = f.read(limit)
    if ext in (".htm", ".html"):
        return _strip_html(txt)
    if ext == ".rtf":
        txt = _re.sub(r"\\[a-z]+-?\d* ?|[{}]", "", txt)
    return txt
'''
