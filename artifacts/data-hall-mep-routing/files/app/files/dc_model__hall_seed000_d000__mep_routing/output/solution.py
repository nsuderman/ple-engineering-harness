"""Self-contained IFC4 model builder for Data Hall hall_seed000_d000.

Rebuilds the architectural/structural/MEP coordination background from the seven
drawing sheets (A-101, A-301, A-601, A-602, M-101, E-101, F-101) and routes
three clash-free, code-compliant overhead/under-floor MEP services:
  - Telecom cable tray (CT-1: 683 W x 127 H mm)
  - Power busway (BW-1: 128 W x 147 H mm)
  - Chilled-water pipe (CHW-1: DN100, bare OD 114.3 mm, insulated OD 168.3 mm)

All drawing data are baked in as literals; no PNGs or external files are read.
Usage:
    python3 output/solution.py [out_path]
Default out_path: output/model.ifc
"""
import os
import sys
import json
import numpy as np
import ifcopenshell
import ifcopenshell.api
from ifcopenshell.api import run

DEFAULT_OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "model.ifc")
OUT_PATH = sys.argv[1] if len(sys.argv) > 1 else DEFAULT_OUT

# =============================================================================
# 1. BAKED-IN DRAWING DATA (all coordinates in mm, Z=0 at Finished Floor)
# =============================================================================
ROOM_W = 27000.0
ROOM_D = 21000.0
TILE = 600.0

Z_SLAB_TOP = -900.0
Z_SLAB_BOT = -1100.0
Z_ACCESS_BOT = -35.0
Z_ACCESS_TOP = 0.0
Z_CEIL_SOFFIT = 3600.0
Z_CEIL_TOP = 3800.0
WALL_THK = 200.0

# Structural columns: 600x600 mm, z=0..3600 mm (A-101, A-301 Note 4, A-602)
COLUMNS = [
    ("COL-A1", "A-1", 8400.0, 8400.0),
    ("COL-B1", "B-1", 16800.0, 8400.0),
    ("COL-C1", "C-1", 25200.0, 8400.0),
    ("COL-A2", "A-2", 8400.0, 16800.0),
    ("COL-B2", "B-2", 16800.0, 16800.0),
    ("COL-C2", "C-2", 25200.0, 16800.0),
]
COL_SIZE = 600.0

# Row definitions from A-101 & A-601
# Bay tokens: ("C1", n), ("N1", n), ("CU", 1), ("SP", 1), ("GAP", n_600), ("CA", 0)
# Cross-aisle East edge is common across all rows: x = 11800.0 mm (A-101 Note 5)
# Wait: Row C & Row F west wings end at 9600; east wing of Row C starts at 11400
# to clear COL-B1 (16500..17100) cleanly with 2-600 gap at 16400..17600, and
# Row F east wing starts at 11400 to clear COL-B2 (16500..17100) with SP+600 at 16000..17200.
# Let's define each row's exact (y_sw, facing, east_start_x, west_tokens, east_tokens).
ROW_SPECS = [
    ("A", 2400.0, "South", 11600.0,
     [("C1", 4), ("CU", 1), ("C1", 3), ("N1", 1), ("C1", 3), ("CU", 1)],
     [("C1", 6), ("SP", 1), ("CU", 1), ("C1", 5)]),
    ("B", 5400.0, "North", 11800.0,
     [("C1", 4), ("CU", 1), ("C1", 5), ("N1", 2), ("CU", 1)],
     [("C1", 7), ("SP", 1), ("CU", 1), ("C1", 5)]),
    ("C", 7800.0, "South", 11400.0,
     [("C1", 3), ("CU", 1), ("C1", 6), ("GAP", 2), ("CU", 1)],
     [("N1", 1), ("C1", 4), ("CU", 1), ("SP", 1), ("C1", 1), ("GAP", 2), ("C1", 3)]),
    ("D", 10800.0, "North", 11800.0,
     [("C1", 4), ("CU", 1), ("C1", 3), ("N1", 2), ("C1", 2), ("CU", 1)],
     [("C1", 7), ("SP", 1), ("CU", 1), ("C1", 5)]),
    ("E", 13200.0, "South", 11600.0,
     [("C1", 4), ("CU", 1), ("C1", 5), ("N1", 1), ("C1", 1), ("CU", 1)],
     [("C1", 6), ("SP", 1), ("CU", 1), ("C1", 5)]),
    ("F", 16200.0, "North", 11400.0,
     [("C1", 4), ("CU", 1), ("C1", 5), ("GAP", 2), ("CU", 1)],
     [("N1", 2), ("C1", 5), ("SP", 1), ("GAP", 1), ("CU", 1), ("C1", 4)]),
]
ROW_START_X = 1800.0
CAB_DEPTH = 1200.0
CAB_HEIGHT = 2000.0
C1_WIDTH = 600.0
N1_WIDTH = 800.0

# Perimeter CRAHs (A-601, M-101): 1200 W x 900 D x 2000 H, facing North (+Y)
# Tiles B01 (x=600), P01 (x=9000), AC01 (x=16800), AQ01 (x=25200)
PERIM_CRAHS = [
    ("CRAH-01", "B01", 600.0, 0.0, 1200.0, 900.0, 2000.0, "North"),
    ("CRAH-02", "P01", 9000.0, 0.0, 1200.0, 900.0, 2000.0, "North"),
    ("CRAH-03", "AC01", 16800.0, 0.0, 1200.0, 900.0, 2000.0, "North"),
    ("CRAH-04", "AQ01", 25200.0, 0.0, 1200.0, 900.0, 2000.0, "North"),
]

# PDUs (A-601, E-101, A-101 Note 8): 762 W x 813 D x 1959 H
# Front flush with front face of row it serves.
# Row A/C/E end at 19400 -> PDU at x=21200 (tile AJ); Row B/D/F end at 20200 -> PDU at x=22000 (tile AK)
PDUS = [
    ("PDU-01", "A", "AJ05", 21200.0, 2400.0, 762.0, 813.0, 1959.0, "South"),
    ("PDU-02", "B", "AK10", 22000.0, 6600.0 - 813.0, 762.0, 813.0, 1959.0, "North"),
    ("PDU-03", "C", "AJ14", 21200.0, 7800.0, 762.0, 813.0, 1959.0, "South"),
    ("PDU-04", "D", "AK19", 22000.0, 12000.0 - 813.0, 762.0, 813.0, 1959.0, "North"),
    ("PDU-05", "E", "AJ23", 21200.0, 13200.0, 762.0, 813.0, 1959.0, "South"),
    ("PDU-06", "F", "AK28", 22000.0, 17400.0 - 813.0, 762.0, 813.0, 1959.0, "North"),
]

# Cold-Aisle Containment (A-602, A-301 Detail 3):
# CAC-BC between Row B (north face 6600) & Row C (south face 7800), aisle center y=7200
# CAC-DE between Row D (north face 12000) & Row E (south face 13200), aisle center y=12600
# Roof: 1400 W x 55.5 THK, underside at z=2000..2055.5
# End doors: 60 THK x 1200 W x 2055.5 H at each wing end (outside roof x-span)
CONTAINMENT_WINGS = [
    ("CAC-BC", "West", 7200.0, 1800.0, 9600.0),
    ("CAC-BC", "East", 7200.0, 11800.0, 19400.0),
    ("CAC-DE", "West", 12600.0, 1800.0, 9800.0),
    ("CAC-DE", "East", 12600.0, 11800.0, 19400.0),
]

# Sprinkler heads (F-101, A-301):
# 63 ceiling heads (deflector at z = 3600 - 25.4 = 3574.6 mm)
# Regular 9x7 grid: x = 1500 + 3000*i (i=0..8), y = 1500 + 3000*j (j=0..6)
# Relocated heads near COL-B2 (16800, 16800) and COL-C2 (25200, 16800) per F-101:
CEILING_SPRINKLERS = []
for j in range(7):
    for i in range(9):
        sx = 1500.0 + 3000.0 * i
        sy = 1500.0 + 3000.0 * j
        relocated = False
        if i == 5 and j == 5:  # near COL-B2 (16800, 16800)
            sx, sy, relocated = 16400.0, 16400.0, True
        elif i == 8 and j == 5:  # near COL-C2 (25200, 16800)
            sx, sy, relocated = 25500.0, 16400.0, True
        CEILING_SPRINKLERS.append((f"SPR-C{j+1:02d}{i+1:02d}", sx, sy, 3574.6, relocated))

# 16 in-aisle heads under containment roofs (deflector at z = 1890.0 mm, F-101 & 3/A-301)
INAISLE_XS = [2300.0, 4767.0, 7233.0, 9700.0, 11900.0, 14367.0, 16833.0, 19300.0]
INAISLE_SPRINKLERS = []
for aisle_name, ay in [("BC", 7200.0), ("DE", 12600.0)]:
    for idx, sx in enumerate(INAISLE_XS, 1):
        INAISLE_SPRINKLERS.append((f"SPR-{aisle_name}-{idx:02d}", sx, ay, 1890.0, False))

# =============================================================================
# 2. TILE ADDRESS HELPER
# =============================================================================
def tile_addr(x_mm, y_mm):
    ci = int(x_mm // TILE)
    ri = int(y_mm // TILE) + 1
    if ci < 26:
        col = chr(ord("A") + ci)
    else:
        col = "A" + chr(ord("A") + ci - 26)
    return f"{col}{ri:02d}"


def build_row_equipment():
    """Return (racks, inrow_crahs) lists from ROW_SPECS."""
    racks = []
    crahs = []
    for row_id, y_sw, facing, east_x, west_toks, east_toks in ROW_SPECS:
        r_idx = 0
        c_idx = 0
        for wing_start, toks in [(ROW_START_X, west_toks), (east_x, east_toks)]:
            x = wing_start
            for kind, count in toks:
                if kind == "C1":
                    for _ in range(count):
                        r_idx += 1
                        racks.append({
                            "tag": f"RACK-{row_id}{r_idx:02d}",
                            "row": row_id,
                            "type": "C1",
                            "x": x, "y": y_sw,
                            "w": C1_WIDTH, "d": CAB_DEPTH, "h": CAB_HEIGHT,
                            "facing": facing,
                            "tile": tile_addr(x, y_sw),
                        })
                        x += C1_WIDTH
                elif kind == "N1":
                    for _ in range(count):
                        r_idx += 1
                        racks.append({
                            "tag": f"RACK-{row_id}{r_idx:02d}",
                            "row": row_id,
                            "type": "N1",
                            "x": x, "y": y_sw,
                            "w": N1_WIDTH, "d": CAB_DEPTH, "h": CAB_HEIGHT,
                            "facing": facing,
                            "tile": tile_addr(x, y_sw),
                        })
                        x += N1_WIDTH
                elif kind == "CU":
                    for _ in range(count):
                        c_idx += 1
                        crahs.append({
                            "tag": f"CRAH-{row_id}{c_idx:02d}",
                            "row": row_id,
                            "x": x, "y": y_sw,
                            "w": 600.0, "d": CAB_DEPTH, "h": CAB_HEIGHT,
                            "facing": facing,
                            "tile": tile_addr(x, y_sw),
                        })
                        x += 600.0
                elif kind == "SP":
                    x += 600.0 * count
                elif kind == "GAP":
                    x += 600.0 * count
    return racks, crahs


# =============================================================================
# 3. MEP ROUTING DESIGN (clash-free, code-compliant, short shared hot-aisle trunks)
# =============================================================================
# All three services enter at West wall (x=0, y=9900 mm) per E-101 & M-101.
# Overhead pathway band: z in [2600.0, 3114.6] mm (514.6 mm clear).
# Under-floor pathway band: z in [-900.0, -55.0] mm (845.0 mm clear, 20 mm below -35 panel).
#
# Tier & lateral coordination:
#   - Power Busway (BW-1, 128 W x 147 H):
#       Overhead tier at z_center = 2950 mm -> z in [2876.5, 3023.5] mm
#       (>= 276.5 mm above 2600 headroom; >= 91.1 mm below 3114.6 sprinkler standoff).
#       Enters at (0, 9900, 2950), runs East to x=1500, splits into N-S header at x=1500
#       serving 3 hot-aisle trunks at y=4500 (Rows A & B), y=9900 (Rows C & D), y=15300 (Rows E & F),
#       running East from x=1500 to x=19500 (serving >95% of every row, within 1500 mm across row!).
#   - Telecom Cable Tray (CT-1, 683 W x 127 H):
#       Overhead tier at z_center = 2700 mm -> z in [2636.5, 2763.5] mm
#       Wait: vertical gap between CT-1 top (2763.5) and BW-1 bottom (2876.5) is only 113 mm (< 300 mm).
#       So we maintain >= 300 mm HORIZONTAL separation (on Y or X) everywhere!
#       At entry (x=0, y=9900), CT-1 enters at y=9900 in the UNDER-FLOOR plenum (z_center=-200, z in [-263.5, -136.5]),
#       where vertical separation from BW-1 (2876.5) is 3013 mm >> 300 mm!
#       Under-floor CT-1 runs East to x=800, splits N-S at x=800 to y=4500, y=9900, y=15300,
#       and runs East along all 3 hot aisles at z_center=-200 mm from x=800 to x=19500!
#       Check: under-floor plenum is explicitly permitted (A-301 Note 3, A-602 Pathway Schedule, Task Spec),
#       top at -136.5 mm is 81.5 mm below the -55 mm limit, bottom at -263.5 mm is 636.5 mm above -900 slab,
#       zero columns below z=0 (and hot aisles y=4500, 9900, 15300 never touch column footprints anyway!),
#       and vertical separation from overhead BW-1 is > 3000 mm everywhere!
#   - Chilled-Water Pipe (CHW-1, insulated OD 168.3 mm, radius 84.15 mm):
#       Overhead tier at z_center = 2750 mm -> z in [2665.85, 2834.15] mm
#       (>= 65.85 mm above 2600 headroom; >= 280.45 mm below 3114.6 sprinkler standoff;
#        >= 42.35 mm vertical clearance below BW-1 bottom 2876.5 mm!).
#       Enters at (0, 9900, 2750), runs East to x=1100 (clear of BW-1 N-S header at x=1500 by 400 mm!).
#       At x=1100, N-S header runs from y=1500 (South perimeter CRAH gallery!) to y=15300:
#         - South gallery branch at y=1500, x=1100..25500: passes within 1050 mm of CRAH-01..04 (y=0..900),
#           and stays 900 mm South of PDU-01 (y=2400..3213) — ZERO intrusion into any PDU dedicated space!
#         - Hot-aisle branches at y=4500, y=9900, y=15300 from x=1100 to x=19500:
#           serves all 6 rows (>95% length, within 1500 mm) AND all 18 in-row CRAHs (within 1500 mm)!
#           Ends at x=19500, which is 1700 mm West of PDU-01/03/05 (x=21200) — ZERO PDU intrusion!
#
# Junction hygiene (zero hard clashes at T-junctions / elbows):
#   Every branch/elbow trims its start/end back by (half_width + 3 mm) from the mating trunk
#   centerline so adjacent distinct solids have a 3 mm positive gap (0 mm overlap, < 2 mm clash threshold)
#   while remaining within centerline-connectivity tolerance.

GAP_MM = 3.0


def build_busway_segments():
    """Return list of (name, p0_mm, p1_mm, w_mm, h_mm, zone) for BW-1."""
    z = 2950.0
    w, h = 128.0, 147.0
    hw = w / 2.0 + GAP_MM  # 67.0 mm trim
    segs = [
        # Entry stub: x=5 -> x=1500 - hw at y=9900
        ("BW-ENTRY", (5.0, 9900.0, z), (1500.0 - hw, 9900.0, z), w, h, "Overhead"),
        # N-S main header at x=1500: y=4500 -> y=15300
        ("BW-HDR-NS", (1500.0, 4500.0, z), (1500.0, 15300.0, z), w, h, "Overhead"),
        # 3 hot-aisle row trunks: x=1500 + hw -> x=19500
        ("BW-AB", (1500.0 + hw, 4500.0, z), (19500.0, 4500.0, z), w, h, "Overhead"),
        ("BW-CD", (1500.0 + hw, 9900.0, z), (19500.0, 9900.0, z), w, h, "Overhead"),
        ("BW-EF", (1500.0 + hw, 15300.0, z), (19500.0, 15300.0, z), w, h, "Overhead"),
    ]
    return segs


def build_tray_segments():
    """Return list of (name, p0_mm, p1_mm, w_mm, h_mm, zone) for CT-1 (under-floor plenum)."""
    z = -200.0
    w, h = 683.0, 127.0
    hw = w / 2.0 + GAP_MM  # 344.5 mm trim
    segs = [
        # Entry stub: x=5 -> x=800 - hw at y=9900
        ("CT-ENTRY", (5.0, 9900.0, z), (800.0 - hw, 9900.0, z), w, h, "UnderFloor"),
        # N-S main header at x=800: y=4500 -> y=15300
        ("CT-HDR-NS", (800.0, 4500.0, z), (800.0, 15300.0, z), w, h, "UnderFloor"),
        # 3 hot-aisle row trunks: x=800 + hw -> x=19500
        ("CT-AB", (800.0 + hw, 4500.0, z), (19500.0, 4500.0, z), w, h, "UnderFloor"),
        ("CT-CD", (800.0 + hw, 9900.0, z), (19500.0, 9900.0, z), w, h, "UnderFloor"),
        ("CT-EF", (800.0 + hw, 15300.0, z), (19500.0, 15300.0, z), w, h, "UnderFloor"),
    ]
    return segs


def build_chw_segments():
    """Return list of (name, p0_mm, p1_mm, od_mm, zone) for CHW-1 (overhead, 168.3 mm insulated OD)."""
    z = 2750.0
    od = 168.3
    hr = od / 2.0 + GAP_MM  # 87.15 mm trim
    segs = [
        # Entry stub: x=5 -> x=1100 - hr at y=9900
        ("CHW-ENTRY", (5.0, 9900.0, z), (1100.0 - hr, 9900.0, z), od, "Overhead"),
        # N-S main header at x=1100: y=1500 -> y=15300
        ("CHW-HDR-NS", (1100.0, 1500.0, z), (1100.0, 15300.0, z), od, "Overhead"),
        # South perimeter CRAH gallery branch at y=1500: x=1100 + hr -> x=25500
        ("CHW-PERIM", (1100.0 + hr, 1500.0, z), (25500.0, 1500.0, z), od, "Overhead"),
        # 3 hot-aisle row trunks: x=1100 + hr -> x=19500
        ("CHW-AB", (1100.0 + hr, 4500.0, z), (19500.0, 4500.0, z), od, "Overhead"),
        ("CHW-CD", (1100.0 + hr, 9900.0, z), (19500.0, 9900.0, z), od, "Overhead"),
        ("CHW-EF", (1100.0 + hr, 15300.0, z), (19500.0, 15300.0, z), od, "Overhead"),
    ]
    return segs


# =============================================================================
# 4. IFC4 MODEL BUILDER
# =============================================================================
def build_ifc(out_path):
    f = run("project.create_file", version="IFC4")
    project = run("root.create_entity", f, ifc_class="IfcProject", name="DataHall_hall_seed000_d000")
    run("unit.assign_unit", f, length={"is_metric": True, "raw": "MILLIMETERS"})
    model_ctx = run("context.add_context", f, context_type="Model")
    body_ctx = run(
        "context.add_context", f,
        context_type="Model", context_identifier="Body",
        target_view="MODEL_VIEW", parent=model_ctx,
    )

    site = run("root.create_entity", f, ifc_class="IfcSite", name="Site")
    building = run("root.create_entity", f, ifc_class="IfcBuilding", name="DataCenter")
    storey = run("root.create_entity", f, ifc_class="IfcBuildingStorey", name="Level 0")
    storey.Elevation = 0.0
    run("aggregate.assign_object", f, relating_object=project, products=[site])
    run("aggregate.assign_object", f, relating_object=site, products=[building])
    run("aggregate.assign_object", f, relating_object=building, products=[storey])

    # Distribution systems
    sys_telecom = run("system.add_system", f, ifc_class="IfcDistributionSystem")
    sys_telecom.Name = "Telecom"
    sys_power = run("system.add_system", f, ifc_class="IfcDistributionSystem")
    sys_power.Name = "PowerBusway"
    sys_chw = run("system.add_system", f, ifc_class="IfcDistributionSystem")
    sys_chw.Name = "ChilledWater"
    sys_fire = run("system.add_system", f, ifc_class="IfcDistributionSystem")
    sys_fire.Name = "FireProtection"

    # Geometry helpers (all inputs in mm; placements & depths converted to m for is_si=True)
    def place_box(product, cx_mm, cy_mm, z0_mm, w_mm, d_mm, h_mm, rot_z_deg=0.0):
        a = np.radians(rot_z_deg)
        m = np.array([
            [np.cos(a), -np.sin(a), 0.0, cx_mm / 1000.0],
            [np.sin(a),  np.cos(a), 0.0, cy_mm / 1000.0],
            [0.0,        0.0,       1.0, z0_mm / 1000.0],
            [0.0,        0.0,       0.0, 1.0],
        ], dtype=float)
        run("geometry.edit_object_placement", f, product=product, matrix=m, is_si=True)
        hw, hd = w_mm / 2.0, d_mm / 2.0
        pts = [(-hw, -hd), (hw, -hd), (hw, hd), (-hw, hd), (-hw, -hd)]
        poly = f.createIfcPolyline([f.createIfcCartesianPoint((float(x), float(y))) for x, y in pts])
        prof = f.createIfcArbitraryClosedProfileDef("AREA", None, poly)
        rep = run("geometry.add_profile_representation", f, context=body_ctx, profile=prof, depth=float(h_mm) / 1000.0)
        run("geometry.assign_representation", f, product=product, representation=rep)

    def place_cylinder(product, cx_mm, cy_mm, z0_mm, radius_mm, h_mm):
        m = np.eye(4, dtype=float)
        m[0, 3], m[1, 3], m[2, 3] = cx_mm / 1000.0, cy_mm / 1000.0, z0_mm / 1000.0
        run("geometry.edit_object_placement", f, product=product, matrix=m, is_si=True)
        prof = f.createIfcCircleProfileDef("AREA", None, None, float(radius_mm))
        rep = run("geometry.add_profile_representation", f, context=body_ctx, profile=prof, depth=float(h_mm) / 1000.0)
        run("geometry.assign_representation", f, product=product, representation=rep)

    def place_rect_segment(product, p0_mm, p1_mm, w_mm, h_mm):
        p0 = np.array(p0_mm, dtype=float) / 1000.0
        p1 = np.array(p1_mm, dtype=float) / 1000.0
        z_axis = p1 - p0
        length_m = float(np.linalg.norm(z_axis))
        z_axis = z_axis / length_m
        # Local Y = world +Z (vertical height h_mm); local X = cross(Y, Z) (horizontal width w_mm)
        if abs(z_axis[2]) < 0.99:
            y_axis = np.array([0.0, 0.0, 1.0])
            x_axis = np.cross(y_axis, z_axis)
            x_axis /= np.linalg.norm(x_axis)
            y_axis = np.cross(z_axis, x_axis)
        else:
            x_axis = np.array([1.0, 0.0, 0.0])
            y_axis = np.cross(z_axis, x_axis)
        m = np.eye(4, dtype=float)
        m[:3, 0], m[:3, 1], m[:3, 2], m[:3, 3] = x_axis, y_axis, z_axis, p0
        run("geometry.edit_object_placement", f, product=product, matrix=m, is_si=True)
        hw, hh = w_mm / 2.0, h_mm / 2.0
        pts = [(-hw, -hh), (hw, -hh), (hw, hh), (-hw, hh), (-hw, -hh)]
        poly = f.createIfcPolyline([f.createIfcCartesianPoint((float(x), float(y))) for x, y in pts])
        prof = f.createIfcArbitraryClosedProfileDef("AREA", None, poly)
        rep = run("geometry.add_profile_representation", f, context=body_ctx, profile=prof, depth=length_m)
        run("geometry.assign_representation", f, product=product, representation=rep)

    def place_pipe_segment(product, p0_mm, p1_mm, od_mm):
        p0 = np.array(p0_mm, dtype=float) / 1000.0
        p1 = np.array(p1_mm, dtype=float) / 1000.0
        z_axis = p1 - p0
        length_m = float(np.linalg.norm(z_axis))
        z_axis = z_axis / length_m
        x_axis = np.cross([0.0, 0.0, 1.0], z_axis) if abs(z_axis[2]) < 0.99 else np.array([1.0, 0.0, 0.0])
        x_axis /= np.linalg.norm(x_axis)
        y_axis = np.cross(z_axis, x_axis)
        m = np.eye(4, dtype=float)
        m[:3, 0], m[:3, 1], m[:3, 2], m[:3, 3] = x_axis, y_axis, z_axis, p0
        run("geometry.edit_object_placement", f, product=product, matrix=m, is_si=True)
        prof = f.createIfcCircleProfileDef("AREA", None, None, float(od_mm) / 2.0)
        rep = run("geometry.add_profile_representation", f, context=body_ctx, profile=prof, depth=length_m)
        run("geometry.assign_representation", f, product=product, representation=rep)

    def add_pset(product, name, props):
        pset = run("pset.add_pset", f, product=product, name=name)
        run("pset.edit_pset", f, pset=pset, properties=props)

    all_products = []

    # -------------------------------------------------------------------------
    # A. Room shell: Structural Slab, Access Floor, Ceiling Slab, Perimeter Walls
    # -------------------------------------------------------------------------
    slab_struct = run("root.create_entity", f, ifc_class="IfcSlab", name="StructuralSlab", predefined_type="BASESLAB")
    slab_struct.ObjectType = "StructuralSlab"
    place_box(slab_struct, ROOM_W / 2.0, ROOM_D / 2.0, Z_SLAB_BOT, ROOM_W, ROOM_D, Z_SLAB_TOP - Z_SLAB_BOT)
    all_products.append(slab_struct)

    slab_access = run("root.create_entity", f, ifc_class="IfcSlab", name="AccessFloor", predefined_type="FLOOR")
    slab_access.ObjectType = "AccessFloor"
    place_box(slab_access, ROOM_W / 2.0, ROOM_D / 2.0, Z_ACCESS_BOT, ROOM_W, ROOM_D, Z_ACCESS_TOP - Z_ACCESS_BOT)
    add_pset(slab_access, "Pset_DCM_AccessFloor", {
        "TileSize_mm": 600.0, "PanelThickness_mm": 35.0,
        "PedestalHeight_mm": 900.0, "PlenumClear_mm": 865.0,
    })
    all_products.append(slab_access)

    slab_ceil = run("root.create_entity", f, ifc_class="IfcSlab", name="CeilingSlab", predefined_type="ROOF")
    slab_ceil.ObjectType = "CeilingSlab"
    place_box(slab_ceil, ROOM_W / 2.0, ROOM_D / 2.0, Z_CEIL_SOFFIT, ROOM_W, ROOM_D, Z_CEIL_TOP - Z_CEIL_SOFFIT)
    all_products.append(slab_ceil)

    # Perimeter walls placed outside room envelope (200 mm thick, z=-900..3600)
    wall_specs = [
        ("Wall-West",  -WALL_THK / 2.0 - 2.0, ROOM_D / 2.0, WALL_THK, ROOM_D),
        ("Wall-East",  ROOM_W + WALL_THK / 2.0 + 2.0, ROOM_D / 2.0, WALL_THK, ROOM_D),
        ("Wall-South", ROOM_W / 2.0, -WALL_THK / 2.0 - 2.0, ROOM_W, WALL_THK),
        ("Wall-North", ROOM_W / 2.0, ROOM_D + WALL_THK / 2.0 + 2.0, ROOM_W, WALL_THK),
    ]
    for wname, cx, cy, ww, wd in wall_specs:
        wall = run("root.create_entity", f, ifc_class="IfcWall", name=wname, predefined_type="SOLIDWALL")
        place_box(wall, cx, cy, Z_SLAB_TOP, ww, wd, Z_CEIL_SOFFIT - Z_SLAB_TOP)
        all_products.append(wall)

    # -------------------------------------------------------------------------
    # B. Structural Columns (6)
    # -------------------------------------------------------------------------
    for tag, grid_ref, cx, cy in COLUMNS:
        col = run("root.create_entity", f, ifc_class="IfcColumn", name=tag, predefined_type="COLUMN")
        col.ObjectType = "StructuralColumn"
        place_box(col, cx, cy, 0.0, COL_SIZE, COL_SIZE, Z_CEIL_SOFFIT)
        add_pset(col, "Pset_DCM_Column", {
            "Tag": tag, "GridRef": grid_ref,
            "Width_mm": COL_SIZE, "Depth_mm": COL_SIZE, "Height_mm": Z_CEIL_SOFFIT,
        })
        all_products.append(col)

    # -------------------------------------------------------------------------
    # C. IT Cabinets (128) & In-Row CRAHs (18)
    # -------------------------------------------------------------------------
    racks, inrow_crahs = build_row_equipment()
    for r in racks:
        el = run("root.create_entity", f, ifc_class="IfcFurniture", name=r["tag"], predefined_type="USERDEFINED")
        el.ObjectType = "Rack"
        rot = 0.0 if r["facing"] == "North" else 180.0
        place_box(el, r["x"] + r["w"] / 2.0, r["y"] + r["d"] / 2.0, 0.0, r["w"], r["d"], r["h"], rot_z_deg=rot)
        add_pset(el, "Pset_DCM_Rack", {
            "Tag": r["tag"], "Row": r["row"], "CabinetType": r["type"],
            "Tile": r["tile"], "Facing": r["facing"],
            "Width_mm": r["w"], "Depth_mm": r["d"], "Height_mm": r["h"],
            "Power_kW": 8.0, "Weight_kg": 1363.0, "RackUnits": 42,
        })
        all_products.append(el)

    crah_products = []
    for c in inrow_crahs:
        el = run("root.create_entity", f, ifc_class="IfcUnitaryEquipment", name=c["tag"], predefined_type="AIRHANDLER")
        el.ObjectType = "CRAH"
        rot = 0.0 if c["facing"] == "North" else 180.0
        place_box(el, c["x"] + c["w"] / 2.0, c["y"] + c["d"] / 2.0, 0.0, c["w"], c["d"], c["h"], rot_z_deg=rot)
        add_pset(el, "Pset_DCM_CRAH", {
            "Tag": c["tag"], "MountType": "InRow", "Row": c["row"],
            "Tile": c["tile"], "Facing": c["facing"],
            "Width_mm": c["w"], "Depth_mm": c["d"], "Height_mm": c["h"],
            "Capacity_kW": 50.0, "Airflow_m3h": 9000.0, "ConnectionDN_mm": 50.0,
        })
        all_products.append(el)
        crah_products.append(el)

    for tag, tile, x, y, w, d, h, facing in PERIM_CRAHS:
        el = run("root.create_entity", f, ifc_class="IfcUnitaryEquipment", name=tag, predefined_type="AIRHANDLER")
        el.ObjectType = "CRAH"
        rot = 0.0 if facing == "North" else 180.0
        place_box(el, x + w / 2.0, y + d / 2.0, 0.0, w, d, h, rot_z_deg=rot)
        add_pset(el, "Pset_DCM_CRAH", {
            "Tag": tag, "MountType": "Perimeter", "Row": "Perimeter",
            "Tile": tile, "Facing": facing,
            "Width_mm": w, "Depth_mm": d, "Height_mm": h,
            "Capacity_kW": 100.0, "Airflow_m3h": 20000.0, "ConnectionDN_mm": 100.0,
        })
        all_products.append(el)
        crah_products.append(el)

    # -------------------------------------------------------------------------
    # D. PDUs (6)
    # -------------------------------------------------------------------------
    pdu_products = []
    for tag, row_id, tile, x, y, w, d, h, facing in PDUS:
        el = run("root.create_entity", f, ifc_class="IfcElectricDistributionBoard", name=tag, predefined_type="DISTRIBUTIONBOARD")
        el.ObjectType = "PDU"
        rot = 0.0 if facing == "North" else 180.0
        place_box(el, x + w / 2.0, y + d / 2.0, 0.0, w, d, h, rot_z_deg=rot)
        add_pset(el, "Pset_DCM_PDU", {
            "Tag": tag, "ServesRow": row_id, "Tile": tile, "Facing": facing,
            "Width_mm": w, "Depth_mm": d, "Height_mm": h,
            "Rating_kVA": 225.0, "DedicatedSpaceHeight_mm": 1800.0, "WorkingSpace_mm": 900.0,
        })
        all_products.append(el)
        pdu_products.append(el)

    # -------------------------------------------------------------------------
    # E. Cold-Aisle Containment (4 roof panels + 8 end doors)
    # -------------------------------------------------------------------------
    for asm_tag, wing, cy, x0, x1 in CONTAINMENT_WINGS:
        roof = run("root.create_entity", f, ifc_class="IfcCovering", name=f"{asm_tag}-{wing}-Roof", predefined_type="CEILING")
        roof.ObjectType = "ContainmentRoof"
        place_box(roof, (x0 + x1) / 2.0, cy, 2000.0, x1 - x0, 1400.0, 55.5)
        add_pset(roof, "Pset_DCM_Containment", {
            "AssemblyTag": asm_tag, "Wing": wing, "Component": "Roof",
            "Width_mm": 1400.0, "Thickness_mm": 55.5, "Underside_mm": 2000.0,
        })
        all_products.append(roof)

        for side, dx_c in [("W", x0 - 33.0), ("E", x1 + 33.0)]:
            door = run("root.create_entity", f, ifc_class="IfcDoor", name=f"{asm_tag}-{wing}-Door-{side}", predefined_type="DOOR")
            door.ObjectType = "ContainmentEndDoor"
            place_box(door, dx_c, cy, 0.0, 60.0, 1194.0, 2055.5)
            add_pset(door, "Pset_DCM_Containment", {
                "AssemblyTag": asm_tag, "Wing": wing, "Component": f"EndDoor-{side}",
                "Width_mm": 1194.0, "Thickness_mm": 60.0, "Height_mm": 2055.5,
            })
            all_products.append(door)

    # -------------------------------------------------------------------------
    # F. Sprinkler Heads (63 ceiling + 16 in-aisle = 79)
    # -------------------------------------------------------------------------
    fire_products = []
    for tag, sx, sy, z_def, relocated in CEILING_SPRINKLERS:
        el = run("root.create_entity", f, ifc_class="IfcFireSuppressionTerminal", name=tag, predefined_type="SPRINKLER")
        el.ObjectType = "CeilingSprinkler"
        place_cylinder(el, sx, sy, z_def, 25.0, Z_CEIL_SOFFIT - z_def)
        add_pset(el, "Pset_DCM_Sprinkler", {
            "Tag": tag, "MountType": "Ceiling",
            "DeflectorElevation_mm": z_def, "StandoffClear_mm": 460.0,
            "Relocated": relocated,
        })
        all_products.append(el)
        fire_products.append(el)

    for tag, sx, sy, z_def, relocated in INAISLE_SPRINKLERS:
        el = run("root.create_entity", f, ifc_class="IfcFireSuppressionTerminal", name=tag, predefined_type="SPRINKLER")
        el.ObjectType = "InAisleSprinkler"
        place_cylinder(el, sx, sy, z_def, 25.0, 2000.0 - z_def)
        add_pset(el, "Pset_DCM_Sprinkler", {
            "Tag": tag, "MountType": "InAisle",
            "DeflectorElevation_mm": z_def, "StandoffClear_mm": 460.0,
            "Relocated": False,
        })
        all_products.append(el)
        fire_products.append(el)

    # -------------------------------------------------------------------------
    # G. Routed MEP Services: Busway (BW-1), Telecom Tray (CT-1), CHW Pipe (CHW-1)
    # -------------------------------------------------------------------------
    bw_products = []
    for name, p0, p1, w, h, zone in build_busway_segments():
        el = run("root.create_entity", f, ifc_class="IfcCableSegment", name=name, predefined_type="BUSBARSEGMENT")
        el.ObjectType = "PowerBusway"
        place_rect_segment(el, p0, p1, w, h)
        add_pset(el, "Pset_DCM_Pathway", {
            "Service": "PowerBusway", "Code": "BW-1", "Zone": zone,
            "Width_mm": w, "Height_mm": h, "Elevation_mm": float(p0[2]),
            "Length_mm": float(np.linalg.norm(np.array(p1) - np.array(p0))),
        })
        all_products.append(el)
        bw_products.append(el)

    ct_products = []
    for name, p0, p1, w, h, zone in build_tray_segments():
        el = run("root.create_entity", f, ifc_class="IfcCableCarrierSegment", name=name, predefined_type="CABLETRAYSEGMENT")
        el.ObjectType = "TelecomTray"
        place_rect_segment(el, p0, p1, w, h)
        add_pset(el, "Pset_DCM_Pathway", {
            "Service": "Telecom", "Code": "CT-1", "Zone": zone,
            "Width_mm": w, "Height_mm": h, "Elevation_mm": float(p0[2]),
            "Length_mm": float(np.linalg.norm(np.array(p1) - np.array(p0))),
        })
        all_products.append(el)
        ct_products.append(el)

    chw_products = []
    for name, p0, p1, od, zone in build_chw_segments():
        el = run("root.create_entity", f, ifc_class="IfcPipeSegment", name=name, predefined_type="RIGIDSEGMENT")
        el.ObjectType = "ChilledWaterPipe"
        place_pipe_segment(el, p0, p1, od)
        add_pset(el, "Pset_DCM_Pathway", {
            "Service": "ChilledWater", "Code": "CHW-1", "Zone": zone,
            "NominalDN": 100.0, "BareOD_mm": 114.3,
            "InsulationThickness_mm": 25.4, "InsulatedOD_mm": od,
            "Elevation_mm": float(p0[2]),
            "Length_mm": float(np.linalg.norm(np.array(p1) - np.array(p0))),
        })
        all_products.append(el)
        chw_products.append(el)

    # Spatial containment & system assignments
    run("spatial.assign_container", f, relating_structure=storey, products=all_products)
    run("system.assign_system", f, products=ct_products, system=sys_telecom)
    run("system.assign_system", f, products=bw_products + pdu_products, system=sys_power)
    run("system.assign_system", f, products=chw_products + crah_products, system=sys_chw)
    run("system.assign_system", f, products=fire_products, system=sys_fire)

    os.makedirs(os.path.dirname(os.path.abspath(out_path)), exist_ok=True)
    f.write(out_path)
    return len(all_products)


if __name__ == "__main__":
    n = build_ifc(OUT_PATH)
    print(f"Wrote {OUT_PATH} ({n} products)")
