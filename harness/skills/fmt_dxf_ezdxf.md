# Format Micro-Skill: CAD DXF Drawings (`ezdxf`)

Use this checklist whenever `/tmp/_ple_vault/TASK_SPEC.md` requires `.dxf` deliverables:

1. **Safe Layer & Drawing APIs (`ezdxf`):**
   - Create drawing: `doc = ezdxf.new("R2010")`.
   - Create layers safely:
     ```python
     for name in required_layers:
       if name not in doc.layers:
         doc.layers.add(name)
     ```
   - **NEVER** pass `dxftype='LAYER'` to `doc.layers.new(...)` or `doc.layers.add(...)` (raises `TypeError`).
   - Add modelspace entities explicitly with `dxfattribs={"layer": layer_name}`:
     - Polylines/outlines: `msp.add_lwpolyline([(x1, y1), ...], close=True, dxfattribs={"layer": ...})`
     - Text/schedule lines: `msp.add_text(line, height=..., dxfattribs={"layer": ...}).set_placement((x, y))` (or `insert=(x, y)` inside `dxfattribs`).
2. **Schedule Layer & Row-Tag Contract:**
   - Re-read `TASK_SPEC.md` for exact layer names, entity types (`TEXT`/`MTEXT`, `LWPOLYLINE`, `INSERT`), schedule row tags (e.g., unit-level rows AND plant/summary total rows), and coordinate/dimension units (`ft`, `in`, `mm`, `m`).
   - Each drawing for a distinct building/plant/zone MUST reflect that specific entity's computed dimensions, tags, and schedule numbers — NEVER copy-paste identical DXFs.
3. **Mandatory Round-Trip Verification:**
   ```python
   check = ezdxf.readfile(dxf_path)
   layers = {layer.dxf.name for layer in check.layers}
   texts = [e.plain_text() if e.dxftype() == "MTEXT" else e.dxf.text for e in check.modelspace() if e.dxftype() in ("TEXT", "MTEXT")]
   ```
   Confirm every required layer, required row prefix/tag, entity count, and distinct values across sibling DXFs BEFORE returning.
