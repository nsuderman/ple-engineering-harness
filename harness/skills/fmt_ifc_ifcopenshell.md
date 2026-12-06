# Format Micro-Skill: IFC models (`ifcopenshell`)

Use this when a deliverable is an `.ifc` file. Readers and graders run the schema validator first and
reject the whole file on any violation, so a valid file matters more than any detail inside it.

1. **Build with `ifcopenshell.api`, not raw `create_entity`.** The API fills required attributes
   (GlobalId, OwnerHistory, ContextOfItems, directions) that hand-built entities leave as `$`.
   Check a call's arguments with `help(ifcopenshell.api.<module>.<function>)` instead of guessing;
   e.g. `system.add_system` takes only `ifc_class` (set `.Name` afterwards).
2. **Units: use the project length unit the task asks for (METERS if it names none), and know
   which API values are scaled.** Whatever the project unit, the placement matrix (`is_si=True`)
   and the `depth` of `geometry.add_profile_representation` take **metres**, and the API converts
   them. Values you create directly (profile points, circle radius, `IfcCartesianPoint`s) are
   stored as given, so they must be in **project units**. Checked on 0.8.4 with `"MILLIMETERS"`:
   a placement of 10.0 is stored as 10000, a depth of 2.0 as 2000, and profile points must be
   written in mm. The template below takes every length in metres and scales the raw values
   by `U`.
3. **Profiles are 2D.** Points of a profile curve (`IfcPolyline` inside `IfcArbitraryClosedProfileDef`)
   take `(x, y)` only. 3D points break rule `IfcArbitraryClosedProfileDef.WR1`. Height comes from the
   extrusion depth, and position and direction come from the product's placement.
4. **Verified template** (ifcopenshell 0.8.x; validates with 0 errors including EXPRESS rules):
   ```python
   import numpy as np, ifcopenshell, ifcopenshell.api, ifcopenshell.validate
   from ifcopenshell.api import run
   f = run("project.create_file", version="IFC4")
   project = run("root.create_entity", f, ifc_class="IfcProject", name="Project")
   UNIT, U = "METERS", 1.0   # project unit; use "MILLIMETERS", 1000.0 if the task asks for mm
   run("unit.assign_unit", f, length={"is_metric": True, "raw": UNIT})
   model = run("context.add_context", f, context_type="Model")
   body = run("context.add_context", f, context_type="Model", context_identifier="Body",
              target_view="MODEL_VIEW", parent=model)
   site = run("root.create_entity", f, ifc_class="IfcSite", name="Site")
   building = run("root.create_entity", f, ifc_class="IfcBuilding", name="Building")
   storey = run("root.create_entity", f, ifc_class="IfcBuildingStorey", name="Level 0")
   run("aggregate.assign_object", f, relating_object=project, products=[site])
   run("aggregate.assign_object", f, relating_object=site, products=[building])
   run("aggregate.assign_object", f, relating_object=building, products=[storey])

   def place(product, x, y, z, rot_z_deg=0.0):
       a = np.radians(rot_z_deg)
       m = np.array([[np.cos(a), -np.sin(a), 0, x], [np.sin(a), np.cos(a), 0, y], [0, 0, 1, z], [0, 0, 0, 1.0]])
       run("geometry.edit_object_placement", f, product=product, matrix=m, is_si=True)

   def extrude_outline(product, pts_xy, depth):  # metres; 2D outline in the local frame, up local +Z
       prof = f.createIfcArbitraryClosedProfileDef("AREA", None, f.createIfcPolyline(
           [f.createIfcCartesianPoint((float(x) * U, float(y) * U)) for x, y in list(pts_xy) + [pts_xy[0]]]))
       rep = run("geometry.add_profile_representation", f, context=body, profile=prof, depth=float(depth))
       run("geometry.assign_representation", f, product=product, representation=rep)

   def straight_run(product, p0, p1, diameter):  # metres; round segment p0 -> p1, local Z along the run
       p0, p1 = np.array(p0, float), np.array(p1, float)
       z = p1 - p0; length = float(np.linalg.norm(z)); z /= length
       x = np.cross([0, 0, 1.0], z) if abs(z[2]) < 0.99 else np.array([1.0, 0, 0])
       x /= np.linalg.norm(x); y = np.cross(z, x)
       m = np.eye(4); m[:3, 0], m[:3, 1], m[:3, 2], m[:3, 3] = x, y, z, p0
       run("geometry.edit_object_placement", f, product=product, matrix=m, is_si=True)
       prof = f.createIfcCircleProfileDef("AREA", None, None, float(diameter) / 2 * U)
       rep = run("geometry.add_profile_representation", f, context=body, profile=prof, depth=length)
       run("geometry.assign_representation", f, product=product, representation=rep)

   slab = run("root.create_entity", f, ifc_class="IfcSlab", name="Slab-01", predefined_type="FLOOR")
   run("spatial.assign_container", f, relating_structure=storey, products=[slab])
   place(slab, 0, 0, 0); extrude_outline(slab, [(0, 0), (6, 0), (6, 4), (0, 4)], 0.2)
   seg = run("root.create_entity", f, ifc_class="IfcPipeSegment", name="P-001", predefined_type="RIGIDSEGMENT")
   run("spatial.assign_container", f, relating_structure=storey, products=[seg])
   straight_run(seg, (0.5, 0.5, 3.0), (5.5, 0.5, 3.0), 0.15)
   pset = run("pset.add_pset", f, product=seg, name="Pset_Custom")
   run("pset.edit_pset", f, pset=pset, properties={"Tag": "P-001", "Diameter_mm": 150.0})
   system = run("system.add_system", f, ifc_class="IfcDistributionSystem"); system.Name = "SYS-1"
   run("system.assign_system", f, products=[seg], system=system)
   f.write(out_path)
   ```
   Use the IFC classes, names, property sets and systems the task asks for. The ones above are
   placeholders.
5. **Validate before you finish** (the harness also does this after each build):
   ```python
   g = ifcopenshell.open(out_path); log = ifcopenshell.validate.json_logger()
   ifcopenshell.validate.validate(g, log, express_rules=True)
   errs = [s for s in log.statements if s.get("level", "error") == "error"]
   ```
   Fix the builder until `errs` is empty. To check where things ended up, use
   `ifcopenshell.geom.settings()` with `set("use-world-coords", True)` and
   `ifcopenshell.geom.create_shape(settings, product).geometry.verts`, which gives metres in world
   coordinates whatever the project unit.
6. **Test geometric requirements on that geometry.** Gaps, connectivity, clearances, clashes and
   coverage in `check_deliverables.py` must be measured from the world-coordinate solids read back
   from the written file, not from coordinates or property values your builder also stored: those
   agree with the builder even when the geometry is wrong (for example, a unit slip that scales
   the solids by 1000).
7. **Full-model clash hygiene:** Run clash detection across **every** `IfcProduct` with geometry in
   the written file (including `IfcBuildingElementProxy` supports, fittings, and terminations), not
   only primary runs or conduits. Check both solid overlaps and zero-gap coplanar touching
   (`clearance <= 0`) between non-joined elements: leave an explicit positive separation (e.g.
   `>= 2–5 mm`) between adjacent distinct solids so coplanar faces cannot trip a mesh/BVH
   hard-clash gate, and avoid adding unrequested proxy geometry that can introduce clashes.
   - At every T-junction or branch connection, trim the branch segment endpoint back to the **outer face**
     of the trunk (`± half_width` or `± radius`, plus `>= 2 mm` clearance if required) — never start
     a branch at the trunk centerline, or the overlapping solids will fail hard-clash gates.
   - Keep `>= 2–5 mm` clearance between equipment/enclosures and adjacent walls, columns, or slabs so
     coplanar faces cannot register as zero-clearance (`0 mm`) BVH clashes.
