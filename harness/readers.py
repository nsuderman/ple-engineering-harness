"""Standard-library readers for project files the text index did not cover.

`READERS_SRC` is Python source pasted into the scripts that run inside the task container
(the full-text build and the vault audit), so it may use the standard library only. It
defines `EXTRA_EXTS` and `extra_text(path, ext, limit)`.

Formats: email (.eml), calendars (.ics), PowerPoint (.pptx), FreeCAD (.fcstd), STEP and IFC
(.step, .stp, .ifc: header, entity counts and the lines that carry names and values), DXF
drawings (units, layers, text in reading order, dimensions, inserts, geometry), Excel 97-2003
(.xls, BIFF8: every sheet, with dates shown as dates), HTML,
and plain-text engineering formats (.sec, .ies, .ldt, .sql, .idf, .inp, .ini, .cfg, .conf,
.log, .tex, .tsv, .geojson, .kml, .svg, .rtf).
"""

READERS_SRC = r'''
import collections as _rc, email as _email, email.policy as _epol, html as _html, re as _re, zipfile as _zf
import xml.etree.ElementTree as _ET

PLAIN_TEXT_EXTS = {".sec", ".ies", ".ldt", ".sql", ".idf", ".inp", ".ini", ".cfg", ".conf", ".log",
                   ".tex", ".tsv", ".geojson", ".kml", ".svg", ".rtf"}
EXTRA_EXTS = {".eml", ".ics", ".pptx", ".fcstd", ".step", ".stp", ".ifc", ".htm", ".html", ".dxf", ".xls"} | PLAIN_TEXT_EXTS


def _strip_html(s):
    s = _re.sub(r"(?is)<(script|style)\b.*?</\1>", " ", s)
    s = _re.sub(r"(?i)<br\s*/?>|</p>|</div>|</tr>|</h\d>|</li>", "\n", s)
    s = _re.sub(r"<[^>]+>", " ", s)
    s = _html.unescape(s)
    return "\n".join(" ".join(l.split()) for l in s.splitlines() if l.strip())


def _part_text(part):
    try:
        c = part.get_content()
        if isinstance(c, bytes):
            return c.decode(part.get_content_charset() or "utf-8", "replace")
        return str(c or "")
    except Exception:
        raw = part.get_payload(decode=True) or b""
        return raw.decode(part.get_content_charset() or "utf-8", "replace")


def _extract_email_msg(msg, depth=0):
    out = []
    for h in ("From", "To", "Cc", "Bcc", "Reply-To", "Date", "Subject"):
        if msg.get(h):
            out.append(f"{h}: {msg.get(h)}")
    plain_body, html_body, attach, forwarded = "", "", [], []
    stack = [msg]
    while stack:
        part = stack.pop()
        if part is not msg and part.get_content_type() == "message/rfc822":
            payload = part.get_payload()
            sub_msgs = payload if isinstance(payload, list) else ([payload] if payload else [])
            for sm in sub_msgs[:3]:
                if hasattr(sm, "is_multipart") and depth < 2:
                    forwarded.append(_extract_email_msg(sm, depth + 1))
            continue
        if part.is_multipart():
            children = part.get_payload()
            if isinstance(children, list):
                stack.extend(reversed(children))
            continue
        name = part.get_filename()
        ctype = part.get_content_type()
        if name or part.get_content_disposition() == "attachment":
            size = len(part.get_payload(decode=True) or b"")
            attach.append(f"{name or '(unnamed)'} ({ctype}, {size} bytes)")
            continue
        if ctype == "text/plain" and not plain_body.strip():
            plain_body = _part_text(part)
        elif ctype == "text/html" and not html_body.strip():
            html_body = _strip_html(_part_text(part))
    body = plain_body if plain_body.strip() else html_body
    out.append("")
    out.append(body.strip())
    if attach:
        out.append("")
        out.append("Attachments: " + "; ".join(attach))
    for fwd in forwarded:
        if fwd.strip():
            out.append("")
            out.append("--- Forwarded Message ---")
            out.append(fwd.strip())
    return "\n".join(out)


def _eml_text(path, limit):
    with open(path, "rb") as f:
        msg = _email.message_from_binary_file(f, policy=_epol.default)
    return _extract_email_msg(msg)[:limit]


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
                ntext = ["".join(t.text or "" for t in p.iter(A + "t")) for p in nroot.iter(A + "p")]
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


_INSUNITS = {"0": "unitless", "1": "inches", "2": "feet", "3": "miles", "4": "millimeters", "5": "centimeters",
             "6": "meters", "7": "kilometers", "10": "yards", "14": "decimeters"}


def _num(v):
    try:
        return f"{float(v):.6g}"
    except Exception:
        return str(v)


def _mtext_clean(s):
    s = s.replace("\\P", "\n").replace("\\~", " ")
    s = _re.sub(r"\\[ACcFfHhQTWp][^;\\{}]*;?", "", s)
    s = _re.sub(r"\\[LlOoKk]", "", s)
    s = s.replace("{", "").replace("}", "")
    return s.replace("%%c", "Ø").replace("%%C", "Ø").replace("%%d", "°").replace("%%D", "°") \
            .replace("%%p", "±").replace("%%P", "±")


def _dxf_text(path, limit):
    """ASCII DXF: header units and extents, layers, entity counts, text in reading order,
    dimensions, block inserts, then entity geometry until the limit."""
    with open(path, "rb") as f:
        head = f.read(22)
    if head.startswith(b"AutoCAD Binary DXF"):
        return "[Binary DXF: not readable as text; convert it or parse it with a DXF library]"
    with open(path, "r", encoding="utf-8", errors="replace") as f:
        lines = f.read(80_000_000).lstrip("\ufeff").splitlines()
    pairs = [(lines[i].strip(), lines[i + 1].rstrip()) for i in range(0, len(lines) - 1, 2)]
    header, layers, ents = {}, [], []
    section, var, cur, block = None, None, None, None
    for code, val in pairs:
        if code == "0":
            if cur is not None:
                ents.append(cur)
                cur = None
            v = val.strip()
            if v == "SECTION":
                section = "?"
            elif v == "ENDSEC":
                section = None
            elif v == "BLOCK" and section == "BLOCKS":
                block = ""
            elif v == "ENDBLK":
                block = None
            elif section in ("ENTITIES", "BLOCKS") and v not in ("BLOCK", "ENDBLK"):
                cur = {"type": v, "block": block, "g": []}
            elif section == "TABLES" and v == "LAYER":
                cur = {"type": "_LAYER", "block": None, "g": []}
            continue
        if section == "?" and code == "2":
            section = val.strip()
            continue
        if section == "HEADER":
            if code == "9":
                var = val.strip()
                header[var] = []
            elif var:
                header[var].append(val.strip())
            continue
        if section == "BLOCKS" and block == "" and code == "2":
            block = val.strip()
        if cur is not None:
            cur["g"].append((code, val))
    if cur is not None:
        ents.append(cur)

    def first(e, c, default=None):
        for k, v in e["g"]:
            if k == c:
                return v
        return default

    def pt(e, cx="10", cy="20"):
        x, y = first(e, cx), first(e, cy)
        return f"({_num(x)}, {_num(y)})" if x is not None and y is not None else "(?)"

    layers = [first(e, "2", "?").strip() for e in ents if e["type"] == "_LAYER"]
    ents = [e for e in ents if e["type"] != "_LAYER"]
    model = [e for e in ents if e["block"] is None and first(e, "67", "0").strip() != "1"]
    paper = [e for e in ents if e["block"] is None and first(e, "67", "0").strip() == "1"]
    units = (header.get("$INSUNITS") or ["?"])[0]
    xs, ys = [], []
    for e in model:  # extents from the geometry: the header's are often stale or unset
        allow_secondary = e["type"] not in ("TEXT", "MTEXT")
        for k, v in e["g"]:
            try:
                if k == "10" or (allow_secondary and k == "11"):
                    xs.append(float(v))
                elif k == "20" or (allow_secondary and k == "21"):
                    ys.append(float(v))
            except ValueError:
                pass
    ext = f"; drawn extents ({_num(min(xs))}, {_num(min(ys))}) to ({_num(max(xs))}, {_num(max(ys))})" if xs and ys else ""
    out = [f"[DXF {(header.get('$ACADVER') or ['?'])[0]}; units: {_INSUNITS.get(units, units)} ($INSUNITS={units}){ext}]"]
    out.append(f"[Layers ({len(layers)}): {', '.join(layers[:80])}]")
    for label, group in (("model space", model), ("paper space", paper)):
        if group:
            out.append(f"[Entities in {label}: "
                       + ", ".join(f"{k} x{v}" for k, v in _rc.Counter(e["type"] for e in group).most_common(20))
                       + "; by layer: "
                       + ", ".join(f"{k} x{v}" for k, v in _rc.Counter(first(e, "8", "0").strip() for e in group).most_common(25))
                       + "]")
    blocks = _rc.Counter(e["block"] for e in ents if e["block"] and not e["block"].startswith("*"))
    if blocks:
        out.append("[Blocks defined: " + ", ".join(f"{k} ({v} entities)" for k, v in blocks.most_common(30)) + "]")

    def text_of(e):
        if e["type"] == "MTEXT":
            return _mtext_clean("".join(v for k, v in e["g"] if k == "3") + (first(e, "1", "") or ""))
        return _mtext_clean(first(e, "1", "") or "")

    texts = []
    for e in ents:
        if e["type"] in ("TEXT", "MTEXT", "ATTRIB", "ATTDEF"):
            t = text_of(e).strip()
            if not t:
                continue
            try:
                y, x = float(first(e, "20", 0)), float(first(e, "10", 0))
            except ValueError:
                y = x = 0.0
            where = f"block {e['block']}" if e["block"] is not None else (
                "paper" if first(e, "67", "0").strip() == "1" else "model")
            tag = f"{first(e, '2', '').strip()}=" if e["type"] in ("ATTRIB", "ATTDEF") else ""
            texts.append((where != "model", where, -y, x,
                          f"{first(e, '8', '0').strip()} @ {pt(e)}{'' if where == 'model' else f' [{where}]'}: {tag}{t}"))
    texts.sort(key=lambda r: r[:4])
    out.append("")
    out.append(f"Text ({len(texts)} items, top to bottom; layer @ insertion point):")
    out += [r[4] for r in texts]
    dims = [e for e in ents if e["type"] == "DIMENSION" and e["block"] is None]
    if dims:
        out.append("")
        out.append(f"Dimensions ({len(dims)}; measured value, shown text, between points):")
        for e in dims:
            shown = _mtext_clean(first(e, "1", "") or "").strip()
            out.append(f"{first(e, '8', '0').strip()}: {_num(first(e, '42', '?'))}"
                       + (f" shown as '{shown}'" if shown and shown != "<>" else "")
                       + f" from {pt(e, '13', '23')} to {pt(e, '14', '24')}")
    inserts = [e for e in ents if e["type"] == "INSERT" and e["block"] is None]
    if inserts:
        out.append("")
        out.append(f"Block inserts ({len(inserts)}):")
        for e in inserts[:300]:
            out.append(f"{first(e, '2', '?').strip()} on {first(e, '8', '0').strip()} at {pt(e)}"
                       + (f" rot {_num(first(e, '50'))}" if first(e, "50") else "")
                       + (f" scale {_num(first(e, '41'))}" if first(e, "41") not in (None, "1", "1.0") else ""))
    out.append("")
    out.append("Geometry (model space; layer, coordinates):")
    size = sum(len(x) for x in out)
    for e in model:
        t, lay = e["type"], first(e, "8", "0").strip()
        if t == "LINE":
            line = f"LINE {lay} {pt(e)} to {pt(e, '11', '21')}"
        elif t in ("CIRCLE", "ARC"):
            line = f"{t} {lay} center {pt(e)} r {_num(first(e, '40', '?'))}" + (
                f" from {_num(first(e, '50'))} to {_num(first(e, '51'))} deg" if t == "ARC" else "")
        elif t == "LWPOLYLINE":
            xs = [v for k, v in e["g"] if k == "10"]
            ys = [v for k, v in e["g"] if k == "20"]
            closed = int(float(first(e, "70", "0") or 0)) & 1
            line = f"LWPOLYLINE {lay}{' closed' if closed else ''} " + " ".join(
                f"({_num(x)}, {_num(y)})" for x, y in zip(xs[:60], ys[:60])) + (" ..." if len(xs) > 60 else "")
        elif t in ("POINT", "SOLID", "HATCH", "SPLINE", "ELLIPSE", "POLYLINE"):
            line = f"{t} {lay} at {pt(e)}"
        else:
            continue
        out.append(line)
        size += len(line) + 1
        if size > limit:
            out.append("[... more geometry: parse the DXF itself (group codes 10/20 = x/y) ...]")
            break
    return "\n".join(out)[:limit]


class _Segs:
    """Reads across a BIFF record and its CONTINUE records."""

    def __init__(self, segs, pos=0):
        self.segs, self.i, self.p = segs, 0, pos

    def take(self, n):
        out = b""
        while n > 0:
            while self.i < len(self.segs) and self.p >= len(self.segs[self.i]):
                self.i, self.p = self.i + 1, 0
            if self.i >= len(self.segs):
                raise EOFError("SST ended early")
            b = self.segs[self.i][self.p:self.p + n]
            self.p += len(b)
            n -= len(b)
            out += b
        return out

    def chars(self, cch, high):
        out = []
        while cch > 0:
            if self.p >= len(self.segs[self.i]):
                self.i, self.p = self.i + 1, 0
                if self.i >= len(self.segs):
                    raise EOFError("SST ended early")
                high = self.segs[self.i][0] & 1  # a string continued in a CONTINUE gets a new flags byte
                self.p = 1
            w = 2 if high else 1
            k = min(cch, (len(self.segs[self.i]) - self.p) // w)
            if k == 0:
                self.p = len(self.segs[self.i])
                continue
            b = self.segs[self.i][self.p:self.p + k * w]
            self.p += k * w
            cch -= k
            out.append(b.decode("utf-16-le" if high else "latin-1"))
        return "".join(out)


def _ole_stream(data, wanted=("Workbook", "Book")):
    import struct
    if data[:8] != b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1":
        raise ValueError("not an OLE2 compound file (maybe HTML or CSV saved as .xls: open it as text)")
    ss = 1 << struct.unpack_from("<H", data, 0x1E)[0]
    mss = 1 << struct.unpack_from("<H", data, 0x20)[0]
    nfat, dir0, _txn, cutoff, minifat0, _nmini, difat0, _ndifat = struct.unpack_from("<8I", data, 0x2C)

    def sector(i):
        return data[(i + 1) * ss:(i + 2) * ss]

    difat = list(struct.unpack_from("<109I", data, 0x4C))
    s, guard = difat0, 0
    while s < 0xFFFFFFFA and guard < 10000:
        vals = struct.unpack(f"<{ss // 4}I", sector(s))
        difat += vals[:-1]
        s, guard = vals[-1], guard + 1
    fat = []
    for f in [x for x in difat if x < 0xFFFFFFFA][:nfat]:
        fat += struct.unpack(f"<{ss // 4}I", sector(f))

    def chain(start, table):
        s, seen = start, 0
        while s < 0xFFFFFFFA and s < len(table) and seen <= len(table):
            yield s
            s, seen = table[s], seen + 1

    dirs = b"".join(sector(s) for s in chain(dir0, fat))
    entries = []
    for off in range(0, len(dirs) - 127, 128):
        e = dirs[off:off + 128]
        nlen = struct.unpack_from("<H", e, 0x40)[0]
        name = e[:max(nlen - 2, 0)].decode("utf-16-le", "replace")
        entries.append((name, e[0x42], struct.unpack_from("<I", e, 0x74)[0], struct.unpack_from("<I", e, 0x78)[0]))
    if any(n == "EncryptedPackage" for n, *_ in entries):
        raise ValueError("encrypted workbook")
    for name, typ, start, size in entries:
        if typ == 2 and name in wanted:
            if size < cutoff:
                minifat = []
                for s in chain(minifat0, fat):
                    minifat += struct.unpack(f"<{ss // 4}I", sector(s))
                ministream = b"".join(sector(s) for s in chain(entries[0][2], fat))
                return b"".join(ministream[s * mss:(s + 1) * mss] for s in chain(start, minifat))[:size]
            return b"".join(sector(s) for s in chain(start, fat))[:size]
    raise ValueError("no Workbook stream (not an Excel 97-2003 file)")


_XL_DATE_IDS = set(range(14, 23)) | {45, 46, 47}


def _xls_text(path, limit):
    """Excel 97-2003 (.xls, BIFF8): every sheet as rows of ' | '-joined cells, like the .xlsx text."""
    import datetime, struct
    with open(path, "rb") as f:
        wb = _ole_stream(f.read())
    recs, i = [], 0
    while i + 4 <= len(wb):
        t, n = struct.unpack_from("<HH", wb, i)
        recs.append((i, t, wb[i + 4:i + 4 + n]))
        i += 4 + n
    if not recs or recs[0][1] != 0x809 or struct.unpack_from("<H", recs[0][2], 0)[0] != 0x600:
        raise ValueError("not BIFF8 (Excel 5.0/95 or older): convert the file or use a library")

    def ustr(b, pos, lenbytes=2):
        cch = b[pos] if lenbytes == 1 else struct.unpack_from("<H", b, pos)[0]
        flags = b[pos + lenbytes]
        pos += lenbytes + 1
        if flags & 1:
            return b[pos:pos + 2 * cch].decode("utf-16-le", "replace")
        return b[pos:pos + cch].decode("latin-1")

    sheets, sst, xfs, fmts = {}, [], [], {}
    for k, (off, t, d) in enumerate(recs):
        if t == 0x2F:
            raise ValueError("password-protected workbook")
        if t == 0x85:
            sheets[struct.unpack_from("<I", d, 0)[0]] = ustr(d, 6, 1)
        elif t == 0x41E:
            fmts[struct.unpack_from("<H", d, 0)[0]] = ustr(d, 2)
        elif t == 0xE0:
            xfs.append(struct.unpack_from("<H", d, 2)[0])
        elif t == 0xFC:
            segs = [d]
            for _o, t2, d2 in recs[k + 1:]:
                if t2 != 0x3C:
                    break
                segs.append(d2)
            rd = _Segs(segs, 8)
            for _ in range(struct.unpack_from("<I", d, 4)[0]):
                try:
                    cch = struct.unpack("<H", rd.take(2))[0]
                    flags = rd.take(1)[0]
                    runs = struct.unpack("<H", rd.take(2))[0] if flags & 8 else 0
                    ext = struct.unpack("<I", rd.take(4))[0] if flags & 4 else 0
                    sst.append(rd.chars(cch, flags & 1))
                    rd.take(4 * runs + ext)
                except EOFError:
                    break

    def is_date(xf):
        if xf >= len(xfs):
            return False
        f = xfs[xf]
        if f in _XL_DATE_IDS:
            return True
        code = _re.sub(r'"[^"]*"|\[[^\]]*\]|\\.', "", fmts.get(f, "")).lower()
        return bool(code) and bool(_re.search(r"[dy]|h+:m|m+:s", code))

    def show(v, xf):
        if isinstance(v, float):
            if is_date(xf) and 0 < v < 2958466:
                dt = datetime.datetime(1899, 12, 30) + datetime.timedelta(days=v)
                return dt.strftime("%Y-%m-%d %H:%M:%S" if v % 1 else "%Y-%m-%d")
            return str(int(v)) if v.is_integer() and abs(v) < 1e15 else repr(v)
        return str(v)

    def rk(v):
        if v & 2:
            x = float(struct.unpack("<i", struct.pack("<I", v & 0xFFFFFFFC))[0] >> 2)
        else:
            x = struct.unpack("<d", b"\0\0\0\0" + struct.pack("<I", v & 0xFFFFFFFC))[0]
        return x / 100 if v & 1 else x

    out, cells, name, pending = [], None, None, None
    size = 0

    def flush():
        nonlocal size
        if cells is None:
            return
        out.append(f"--- Sheet: {name} ---")
        rows = {}
        for (r, c), v in cells.items():
            rows.setdefault(r, {})[c] = v
        for r in sorted(rows):
            row = rows[r]
            line = " | ".join(row.get(c, "") for c in range(max(row) + 1))
            if line.strip(" |"):
                out.append(line)
                size += len(line) + 1
            if size > limit:
                out.append("[... rows truncated ...]")
                break

    for off, t, d in recs[1:]:
        if t == 0x809 and off in sheets:
            flush()
            cells, name = {}, sheets[off]
            continue
        if cells is None or len(d) < 6:
            if t == 0x207 and pending and cells is not None:
                cells[pending[0]] = ustr(d, 0)
                pending = None
            continue
        r, c, xf = struct.unpack_from("<HHH", d, 0)
        if t == 0xFD:
            idx = struct.unpack_from("<I", d, 6)[0]
            cells[(r, c)] = sst[idx] if idx < len(sst) else ""
        elif t == 0x203:
            cells[(r, c)] = show(struct.unpack_from("<d", d, 6)[0], xf)
        elif t == 0x27E:
            cells[(r, c)] = show(rk(struct.unpack_from("<I", d, 6)[0]), xf)
        elif t == 0xBD:
            last = struct.unpack_from("<H", d, len(d) - 2)[0]
            for j in range(last - c + 1):
                x, v = struct.unpack_from("<HI", d, 4 + 6 * j)
                cells[(r, c + j)] = show(rk(v), x)
        elif t == 0x204:
            cells[(r, c)] = ustr(d, 6)
        elif t == 0x205:
            val, kind = d[6], d[7]
            cells[(r, c)] = ("TRUE" if val else "FALSE") if kind == 0 else \
                {0: "#NULL!", 7: "#DIV/0!", 15: "#VALUE!", 23: "#REF!", 29: "#NAME?", 36: "#NUM!", 42: "#N/A"}.get(val, "#ERR")
        elif t == 0x06:
            res = d[6:14]
            if res[6:8] == b"\xff\xff":
                kind = res[0]
                if kind == 0:
                    pending = ((r, c),)
                elif kind == 1:
                    cells[(r, c)] = "TRUE" if res[2] else "FALSE"
                elif kind == 2:
                    cells[(r, c)] = "#ERR"
            else:
                cells[(r, c)] = show(struct.unpack("<d", res)[0], xf)
        elif t == 0x207 and pending:
            cells[pending[0]] = ustr(d, 0)
            pending = None
    flush()
    note = "[Excel 97-2003 workbook: cell values as stored; formulas show their last calculated results]"
    return (note + "\n" + "\n".join(out))[:limit]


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
    if ext == ".dxf":
        return _dxf_text(path, limit)
    if ext == ".xls":
        return _xls_text(path, limit)
    with open(path, "r", encoding="utf-8", errors="replace") as f:
        txt = f.read(limit)
    if ext in (".htm", ".html"):
        return _strip_html(txt)
    if ext == ".rtf":
        txt = _re.sub(r"\\[a-z]+-?\d* ?|[{}]", "", txt)
    return txt
'''
