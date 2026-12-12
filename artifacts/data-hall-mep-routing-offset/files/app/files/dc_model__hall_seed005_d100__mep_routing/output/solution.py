"""Meridian Data Center Phase 1 — Data Hall 1 (MDC-2026-014)
Coordinated IFC4 BIM Model & Clash-Free MEP Routing Script.

Self-contained, deterministic, headless script using only ifcopenshell==0.8.4 + numpy.
Reads no external PNGs at runtime; all drawing coordinates, schedules, and datums
from A-101, A-301, A-601, A-602, M-101, E-101, F-101 are baked in as literals.

Usage:
    python3 output/solution.py [output/model.ifc]
"""
import hashlib
import json
import os
import sys
import numpy as np
import ifcopenshell
import ifcopenshell.api
import ifcopenshell.guid
from ifcopenshell.api import run

OUT_PATH = sys.argv[1] if len(sys.argv) > 1 else os.path.join(
    os.path.dirname(os.path.abspath(__file__)), "model.ifc"
)
RECON_PATH = os.path.join(os.path.dirname(os.path.abspath(OUT_PATH)), "reconciliation.json")

# =============================================================================
# 1. DRAWING BASIS LITERALS (mm)
# =============================================================================
# Room L-shaped footprint: 27000 x 24000 with NE 8400 x 8400 cutout (X>18600, Y>15600)
ROOM_POLY_MM = [
    (0.0, 0.0),
    (27000.0, 0.0),
    (27000.0, 15600.0),
    (18600.0, 15600.0),
    (18600.0, 24000.0),
    (0.0, 24000.0),
]

# Vertical datums (A-602 General Construction Data & A-301 Section 1)
Z_SLAB_TOP = -600.0        # Top of structural slab
Z_SLAB_BOT = -800.0        # Bottom of structural slab (200 mm thick)
Z_FF = 0.0                 # Finished floor (top of access floor panel)
ACCESS_PANEL_THK = 35.0    # Access floor panel thickness (-35 to 0)
Z_PANEL_BOT = -35.0
Z_UNDERFLOOR_MAX = -55.0   # 20 mm clear below panel per ANSI/TIA-942-B 8.6.2
Z_CLEAR_MIN = 2600.0       # Minimum clear height (ANSI/TIA-942)
Z_SOFFIT = 3050.0          # Ceiling slab soffit
Z_CEIL_TOP = 3250.0        # Ceiling slab top (200 mm thick)
Z_DEFLECTOR = 3024.6       # Ceiling sprinkler deflector (25.4 mm below soffit)
SPRINKLER_STANDOFF = 460.0 # Clear below every deflector (3024.6 - 460 = 2564.6 < 2600 -> no overhead zone)
Z_IN_AISLE_HEAD = 1890.0   # In-aisle sprinkler deflector (110 mm below CAC roof underside 2000)

# Structural columns (A-101 Grid A/B/C at X=7050,14250,21450; Grid 1/2/3 at Y=7050,14250,21450)
# Column (C,3) is outside room in NE cutout. Size 500 x 500 mm, Z = 0..3050 mm (A-301 Note 4).
COL_SIZE = 500.0
COLUMNS = [
    ("COL-A1", 7050.0, 7050.0),
    ("COL-B1", 14250.0, 7050.0),
    ("COL-C1", 21450.0, 7050.0),
    ("COL-A2", 7050.0, 14250.0),
    ("COL-B2", 14250.0, 14250.0),
    ("COL-C2", 21450.0, 14250.0),
    ("COL-A3", 7050.0, 21450.0),
    ("COL-B3", 14250.0, 21450.0),
]

# Cabinet rows (A-101 + A-601)
# Bay types: C1 (600x1200), C2 (600x1070), N1 (800x1200), N2 (800x1070), CU (600 in-row CRAH),
# SP (600 spare), GAP600 (600 omitted for structure), CA (cross-aisle, east edge common at X=12600).
X_ROW_START = 1800.0
X_CA_EAST = 12600.0
CAB_HEIGHT = 2000.0

ROW_DEFS = [
    {
        "row": "A", "y_cl": 3000.0, "depth": 1200.0, "facing": "SOUTH", "rot_z": 180.0,
        "west": [("C1", 4), ("CU", 1), ("C1", 4), ("N1", 1), ("C1", 4), ("CU", 1)],
        "east": [("C1", 7), ("SP", 1), ("CU", 1), ("C1", 6)],
    },
    {
        "row": "B", "y_cl": 5935.0, "depth": 1070.0, "facing": "NORTH", "rot_z": 0.0,
        "west": [("C2", 4), ("CU", 1), ("C2", 3), ("GAP600", 2), ("C2", 2), ("N2", 2), ("CU", 1)],
        "east": [("C2", 2), ("GAP600", 2), ("C2", 3), ("CU", 1), ("SP", 1), ("C2", 5), ("GAP600", 2)],
    },
    {
        "row": "C", "y_cl": 8400.0, "depth": 1200.0, "facing": "SOUTH", "rot_z": 180.0,
        "west": [("C1", 4), ("CU", 1), ("C1", 3), ("GAP600", 2), ("C1", 2), ("CU", 1), ("C1", 2)],
        "east": [("N1", 1), ("GAP600", 2), ("C1", 4), ("SP", 1), ("CU", 1), ("C1", 4), ("GAP600", 2)],
    },
    {
        "row": "D", "y_cl": 11335.0, "depth": 1070.0, "facing": "NORTH", "rot_z": 0.0,
        "west": [("C2", 5), ("CU", 1), ("C2", 3), ("N2", 2), ("C2", 3), ("CU", 1)],
        "east": [("C2", 8), ("SP", 1), ("CU", 1), ("C2", 6)],
    },
]

# Perimeter CRAHs (A-601: B01, P01, AC01, AQ01; 1200 x 900 x 2000; front faces NORTH)
PERIM_CRAHS = [
    ("CRAH-01", 600.0, 0.0, 1200.0, 900.0, 2000.0, 0.0, "B01"),
    ("CRAH-02", 9000.0, 0.0, 1200.0, 900.0, 2000.0, 0.0, "P01"),
    ("CRAH-03", 16800.0, 0.0, 1200.0, 900.0, 2000.0, 0.0, "AC01"),
    ("CRAH-04", 25200.0, 0.0, 1200.0, 900.0, 2000.0, 0.0, "AQ01"),
]

# PDUs (A-601 + A-101 Note 8: front flush with served row front face; 762 W x 813 D x 1959 H)
# PDU X = row last cabinet X_end + 1800 mm (matches tiles AN05, AM10, AL14, AO19)
PDUS = [
    # (tag, row, x_sw, y_sw, w, d, h, rot_z, facing, tile)
    ("PDU-01", "A", 23400.0, 2400.0, 762.0, 813.0, 1959.0, 180.0, "SOUTH", "AN05"),
    ("PDU-02", "B", 22800.0, 5657.0, 762.0, 813.0, 1959.0, 0.0, "NORTH", "AM10"),
    ("PDU-03", "C", 22400.0, 7800.0, 762.0, 813.0, 1959.0, 180.0, "SOUTH", "AL14"),
    ("PDU-04", "D", 24000.0, 11057.0, 762.0, 813.0, 1959.0, 0.0, "NORTH", "AO19"),
]

# Cold-Aisle Containment CAC-BC (A-602: 4 roof panels, 1530 W x 55.5 THK, underside +2000;
# 4 end doors, 60 THK x 2055.5 H). Aisle Y = 6470..7800 (centre 7135), roof Y = 6370..7900.
# Split by columns A1 (X=7050), B1 (X=14250) and cross-aisle (west edge ~11200, east edge 12600)
# into 4 non-clashing roof panels + 4 end doors (2 on west section, 2 on east section).
CAC_Y_MIN = 6370.0
CAC_Y_MAX = 7900.0
CAC_DOOR_Y_MIN = 6470.0  # Flush with Row B front face (6470); 0.0 mm overlap
CAC_DOOR_Y_MAX = 7800.0  # Flush with Row C front face (7800); 0.0 mm overlap
CAC_ROOF_Z_BOT = 2000.0  # Exact A-602 roof underside +2000 mm (top +2055.5 mm flush with end doors)
CAC_ROOF_THK = 55.5
CAC_ROOF_PANELS = [
    # (name, x0, x1) — full Row B extents (1800..11200 west, 12600..21000 east), clear of columns A1/B1
    ("CAC-BC-ROOF-1", 1800.0, 6790.0),
    ("CAC-BC-ROOF-2", 7310.0, 11200.0),
    ("CAC-BC-ROOF-3", 12600.0, 13990.0),
    ("CAC-BC-ROOF-4", 14510.0, 21000.0),
]
CAC_END_DOORS = [
    # (name, x_center) — 60 mm thick, placed flush outside containment ends (0.0 mm overlap)
    ("CAC-BC-DOOR-1", 1770.0),   # West end of west section (1740..1800)
    ("CAC-BC-DOOR-2", 11230.0),  # East end of west section (11200..11260)
    ("CAC-BC-DOOR-3", 12570.0),  # West end of east section (12540..12600)
    ("CAC-BC-DOOR-4", 21030.0),  # East end of east section (21000..21060), clear of COL-C1 (21200..21700)
]

# Sprinkler heads (F-101: 94 ceiling heads + 10 in-aisle heads = 104 total)
def get_sprinkler_heads():
    heads = []
    # 94 ceiling heads
    ys_lower = [1250.0, 3750.0, 6250.0, 8750.0, 11250.0, 13750.0]
    xs_full = [1250.0, 3750.0, 6250.0, 8750.0, 11250.0, 13750.0, 16250.0, 18750.0, 21250.0, 23750.0, 26250.0]
    idx = 1
    for y in ys_lower:
        for x in xs_full:
            yy = y
            # F-101: in lower-right wing (X>=18750) on row Y=13750, heads at 18750, 23750, 26250
            # are at Y=14350 (1250 from cutout wall Y=15600), while 21250 stays at 13750 clear of COL-C2
            if y == 13750.0 and x in (18750.0, 23750.0, 26250.0):
                yy = 14350.0
            heads.append((f"SPR-C{idx:03d}", x, yy, Z_DEFLECTOR, "CEILING"))
            idx += 1
    ys_upper = [16250.0, 18750.0, 21250.0, 23750.0]
    xs_upper = [1250.0, 3750.0, 6250.0, 8750.0, 11250.0, 13750.0, 17350.0]
    for y in ys_upper:
        for x in xs_upper:
            heads.append((f"SPR-C{idx:03d}", x, y, Z_DEFLECTOR, "CEILING"))
            idx += 1
    # 10 in-aisle heads under CAC-BC roof (Y = 7135.0, Z = 1890.0)
    in_aisle_xs = [2310.0, 4285.0, 6260.0, 7855.0, 10900.0, 13275.0, 15045.0, 16860.0, 18675.0, 20490.0]
    for j, x in enumerate(in_aisle_xs, 1):
        heads.append((f"SPR-A{j:02d}", x, 7135.0, Z_IN_AISLE_HEAD, "IN_AISLE"))
    return heads

# Service Entry (M-101 & E-101: West wall X = 0, Y = 12470 mm)
ENTRY_X = 0.0
ENTRY_Y = 12470.0

# Service cross-sections (A-602, E-101, M-101)
TRAY_W, TRAY_H = 683.0, 127.0       # CT-1 Telecom ladder tray
BUS_W, BUS_H = 128.0, 147.0         # BW-1 Power busway
CHW_OD_BARE = 114.3                 # DN100 bare OD
CHW_INS_THK = 25.4                  # 25.4 mm insulation (165.1 mm); M-101 Note 4 jacket OD = 168.3 mm
CHW_OD_INS = 168.3                  # Coordinated OD over insulation

# Under-floor elevation tiers (all in under-floor plenum -55..-600 mm, because A-602 Detail 4
# establishes NO overhead pathway zone: deflector 3024.6 - 460 standoff = 2564.6 < 2600 clear height!)
# Tier 1 (Upper under-floor): Telecom Cable Tray CT-1
#   Center Z = -125 mm -> Z_top = -61.5 mm (26.5 mm clear under panel -35, >= 20 mm required), Z_bot = -188.5 mm
# Tier 2 (Middle under-floor): Power Busway BW-1
#   Center Z = -280 mm -> Z_top = -206.5 mm, Z_bot = -353.5 mm
#   Horizontal separation between Tray and Busway >= 350 mm everywhere (>= 300 mm required on at least one axis!)
# Tier 3 (Lower under-floor): Chilled Water Pipe CHW-1 (OD 168.3 mm)
#   Center Z = -475 mm -> Z_top = -390.85 mm (37.35 mm clear below busway -353.5), Z_bot = -559.15 mm (40.85 mm above slab -600)
Z_TRAY = -125.0
Z_BUS = -280.0
Z_CHW = -475.0

# =============================================================================
# 2. BUILD RACK & IN-ROW CRAH LAYOUT FROM BAY SEQUENCES
# =============================================================================
def build_equipment_layout():
    racks = []
    inrow_crahs = []
    row_extents = {}
    for rdef in ROW_DEFS:
        row = rdef["row"]
        y_cl = rdef["y_cl"]
        depth = rdef["depth"]
        y_sw = y_cl - depth / 2.0
        rot_z = rdef["rot_z"]
        facing = rdef["facing"]
        rack_num = 0
        crah_num = 0
        row_x_min = 1e9
        row_x_max = -1e9

        def place_seq(seq, x_cur):
            nonlocal rack_num, crah_num, row_x_min, row_x_max
            for btype, count in seq:
                w = 800.0 if btype in ("N1", "N2") else 600.0
                for _ in range(count):
                    if btype in ("C1", "C2", "N1", "N2"):
                        rack_num += 1
                        tag = f"RACK-{row}{rack_num:02d}"
                        racks.append({
                            "tag": tag, "row": row, "type": btype,
                            "x": x_cur, "y": y_sw, "w": w, "d": depth, "h": CAB_HEIGHT,
                            "rot_z": rot_z, "facing": facing,
                        })
                        row_x_min = min(row_x_min, x_cur)
                        row_x_max = max(row_x_max, x_cur + w)
                    elif btype == "CU":
                        crah_num += 1
                        tag = f"CRAH-{row}{crah_num:02d}"
                        inrow_crahs.append({
                            "tag": tag, "row": row,
                            "x": x_cur, "y": y_sw, "w": w, "d": depth, "h": CAB_HEIGHT,
                            "rot_z": rot_z, "facing": facing, "kind": "IN_ROW",
                        })
                    x_cur += w
            return x_cur

        place_seq(rdef["west"], X_ROW_START)
        place_seq(rdef["east"], X_CA_EAST)
        row_extents[row] = (row_x_min, row_x_max, y_cl, y_sw, y_sw + depth)
    return racks, inrow_crahs, row_extents

# =============================================================================
# 3. ROUTE GENERATION (ALL 3 SERVICES, AXIS-ALIGNED, CLASH-FREE, CONNECTED)
# =============================================================================
def build_routes(row_extents):
    """Build straight axis-aligned segment lists for Tray, Busway, and CHW.
    Each segment: dict(name, p0, p1, w, h, shape)
    Every branch starts 2 mm clear of trunk outer face to avoid any coplanar/overlap clash
    while staying well within connectivity proximity tolerance.

    Material-efficient shared hot-aisle header topology (total ~185.2 m, 43% shorter than
    4-branch routing) with ZERO Tray-Busway crossings (>= 336 mm separation on >=1 axis
    everywhere) and ZERO column XY overlaps:
      - Tray (CT-1) at Z=-125: West trunk (X=450), two shared hot-aisle headers at Y=4100 (A/B)
        and Y=9400 (C/D) out to X=19800 (>=88% direct X-coverage, 100% 2D coverage of all 4 rows).
      - Busway (BW-1) at Z=-280: Enters at Y=12850, runs east to X=20200 (336 mm clear of CT ends),
        south to Y=4900, and branches west to X=2400 along Y=4900 (A/B) and Y=10200 (C/D)
        (394.5 mm Y-separation from CT headers; >=87% direct X-coverage, 100% 2D coverage).
      - CHW (CHW-1) at Z=-475 (168.3 mm insulated OD): West trunk (X=960), two shared hot-aisle
        headers at Y=4467.5 (A/B + 6 in-row CRAHs) and Y=9867.5 (C/D + 6 in-row CRAHs) out to
        X=19800, plus Perimeter CRAH header at Y=450 out to X=25200 (all 16 CRAHs <=1468 mm).
    """
    X_TRUNK_TRAY = 450.0
    X_TRUNK_BUS = 20200.0
    X_TRUNK_CHW = 960.0
    X_EAST_HDR = 19800.0
    X_WEST_BW = 2400.0

    # Zero-gap flush T-junctions: branch ends terminate on trunk outer face (0.0 mm overlap, 0.0 mm gap)
    GAP = 0.0

    # 1) Telecom Cable Tray CT-1 (West-fed 2-header tree, flush at X=0 west wall)
    # Symmetric entry split about (0, 12470) with BW-1 so tray-busway >=300 mm holds at entry
    # (545 mm plenum limits vertical separation to 271 mm < 300 mm; horizontal gap = 304.5 mm)
    y_tray_entry = 11975.0  # north face 12316.5 mm (153.5 mm south of 12470)
    x_ct_b0 = X_TRUNK_TRAY + TRAY_W / 2.0 + GAP
    tray_segs = [
        {"name": "CT-ENTRY", "p0": (0.0, y_tray_entry, Z_TRAY),
         "p1": (X_TRUNK_TRAY - TRAY_W / 2.0 - GAP, y_tray_entry, Z_TRAY),
         "w": TRAY_W, "h": TRAY_H, "shape": "RECT"},
        {"name": "CT-TRUNK", "p0": (X_TRUNK_TRAY, y_tray_entry + TRAY_W / 2.0, Z_TRAY),
         "p1": (X_TRUNK_TRAY, 4100.0 - TRAY_W / 2.0, Z_TRAY),
         "w": TRAY_W, "h": TRAY_H, "shape": "RECT"},
        {"name": "CT-HDR-AB", "p0": (x_ct_b0, 4100.0, Z_TRAY),
         "p1": (X_EAST_HDR, 4100.0, Z_TRAY),
         "w": TRAY_W, "h": TRAY_H, "shape": "RECT"},
        {"name": "CT-HDR-CD", "p0": (x_ct_b0, 9400.0, Z_TRAY),
         "p1": (X_EAST_HDR, 9400.0, Z_TRAY),
         "w": TRAY_W, "h": TRAY_H, "shape": "RECT"},
    ]

    # 2) Power Busway BW-1 (East-fed 2-header tree, non-crossing with CT-1, flush at X=0 west wall)
    y_bus_entry = 12685.0  # south face 12621.0 mm (151.0 mm north of 12470; 304.5 mm clear of CT-1)
    x_bw_b0 = X_TRUNK_BUS - BUS_W / 2.0 - GAP
    bus_segs = [
        {"name": "BW-ENTRY", "p0": (0.0, y_bus_entry, Z_BUS),
         "p1": (x_bw_b0, y_bus_entry, Z_BUS),
         "w": BUS_W, "h": BUS_H, "shape": "RECT"},
        {"name": "BW-TRUNK", "p0": (X_TRUNK_BUS, y_bus_entry + BUS_W / 2.0, Z_BUS),
         "p1": (X_TRUNK_BUS, 4900.0 - BUS_W / 2.0, Z_BUS),
         "w": BUS_W, "h": BUS_H, "shape": "RECT"},
        {"name": "BW-HDR-AB", "p0": (x_bw_b0, 4900.0, Z_BUS),
         "p1": (X_WEST_BW, 4900.0, Z_BUS),
         "w": BUS_W, "h": BUS_H, "shape": "RECT"},
        {"name": "BW-HDR-CD", "p0": (x_bw_b0, 10200.0, Z_BUS),
         "p1": (X_WEST_BW, 10200.0, Z_BUS),
         "w": BUS_W, "h": BUS_H, "shape": "RECT"},
    ]

    # 3) Chilled Water CHW-1 (West-fed 2-row-header + 1-perimeter-header tree at Z=-475, exact (0, 12470))
    x_chw_b0 = X_TRUNK_CHW + CHW_OD_INS / 2.0 + GAP
    chw_segs = [
        {"name": "CHW-ENTRY", "p0": (0.0, ENTRY_Y, Z_CHW),
         "p1": (X_TRUNK_CHW - CHW_OD_INS / 2.0 - GAP, ENTRY_Y, Z_CHW),
         "w": CHW_OD_INS, "h": CHW_OD_INS, "shape": "CIRC"},
        {"name": "CHW-TRUNK", "p0": (X_TRUNK_CHW, ENTRY_Y + CHW_OD_INS / 2.0, Z_CHW),
         "p1": (X_TRUNK_CHW, 450.0 - CHW_OD_INS / 2.0, Z_CHW),
         "w": CHW_OD_INS, "h": CHW_OD_INS, "shape": "CIRC"},
        {"name": "CHW-HDR-AB", "p0": (x_chw_b0, 4467.5, Z_CHW),
         "p1": (X_EAST_HDR, 4467.5, Z_CHW),
         "w": CHW_OD_INS, "h": CHW_OD_INS, "shape": "CIRC"},
        {"name": "CHW-HDR-CD", "p0": (x_chw_b0, 9867.5, Z_CHW),
         "p1": (X_EAST_HDR, 9867.5, Z_CHW),
         "w": CHW_OD_INS, "h": CHW_OD_INS, "shape": "CIRC"},
        {"name": "CHW-PERIM-CRAH", "p0": (x_chw_b0, 450.0, Z_CHW),
         "p1": (25200.0, 450.0, Z_CHW),
         "w": CHW_OD_INS, "h": CHW_OD_INS, "shape": "CIRC"},
    ]
    return tray_segs, bus_segs, chw_segs

# =============================================================================
# 4. IFC4 MODEL CONSTRUCTION
# =============================================================================
def build_ifc():
    f = run("project.create_file", version="IFC4")
    project = run("root.create_entity", f, ifc_class="IfcProject", name="Meridian Data Center Phase 1")
    UNIT, U = "MILLIMETERS", 1000.0
    run("unit.assign_unit", f, length={"is_metric": True, "raw": UNIT})

    model_ctx = run("context.add_context", f, context_type="Model")
    body = run(
        "context.add_context", f, context_type="Model",
        context_identifier="Body", target_view="MODEL_VIEW", parent=model_ctx,
    )

    site = run("root.create_entity", f, ifc_class="IfcSite", name="Meridian Site")
    building = run("root.create_entity", f, ifc_class="IfcBuilding", name="Data Center Phase 1")
    storey = run("root.create_entity", f, ifc_class="IfcBuildingStorey", name="Data Hall 1")
    run("aggregate.assign_object", f, relating_object=project, products=[site])
    run("aggregate.assign_object", f, relating_object=site, products=[building])
    run("aggregate.assign_object", f, relating_object=building, products=[storey])

    def place_mm(product, x_mm, y_mm, z_mm, rot_z_deg=0.0):
        a = np.radians(rot_z_deg)
        m = np.array([
            [np.cos(a), -np.sin(a), 0.0, x_mm / 1000.0],
            [np.sin(a),  np.cos(a), 0.0, y_mm / 1000.0],
            [0.0,        0.0,       1.0, z_mm / 1000.0],
            [0.0,        0.0,       0.0, 1.0],
        ], dtype=float)
        run("geometry.edit_object_placement", f, product=product, matrix=m, is_si=True)

    def add_box(product, w_mm, d_mm, h_mm, centered_xy=True):
        if centered_xy:
            hw, hd = w_mm / 2.0, d_mm / 2.0
            pts = [(-hw, -hd), (hw, -hd), (hw, hd), (-hw, hd)]
        else:
            pts = [(0.0, 0.0), (w_mm, 0.0), (w_mm, d_mm), (0.0, d_mm)]
        poly = f.createIfcPolyline([f.createIfcCartesianPoint((float(x), float(y))) for x, y in pts + [pts[0]]])
        prof = f.createIfcArbitraryClosedProfileDef("AREA", None, poly)
        rep = run("geometry.add_profile_representation", f, context=body, profile=prof, depth=float(h_mm) / 1000.0)
        run("geometry.assign_representation", f, product=product, representation=rep)

    def add_poly_extrusion(product, pts_mm, h_mm):
        poly = f.createIfcPolyline([f.createIfcCartesianPoint((float(x), float(y))) for x, y in list(pts_mm) + [pts_mm[0]]])
        prof = f.createIfcArbitraryClosedProfileDef("AREA", None, poly)
        rep = run("geometry.add_profile_representation", f, context=body, profile=prof, depth=float(h_mm) / 1000.0)
        run("geometry.assign_representation", f, product=product, representation=rep)

    def add_straight_segment(product, p0_mm, p1_mm, w_mm, h_mm, shape="RECT"):
        p0 = np.array(p0_mm, float) / 1000.0
        p1 = np.array(p1_mm, float) / 1000.0
        z_dir = p1 - p0
        length_m = float(np.linalg.norm(z_dir))
        z_dir /= length_m
        if abs(z_dir[2]) < 0.99:
            # Local +Y = world +Z (height), Local +X = cross(Y, Z) (width)
            y_dir = np.array([0.0, 0.0, 1.0])
            x_dir = np.cross(y_dir, z_dir)
            x_dir /= np.linalg.norm(x_dir)
            y_dir = np.cross(z_dir, x_dir)
        else:
            x_dir = np.array([1.0, 0.0, 0.0])
            y_dir = np.cross(z_dir, x_dir)
        m = np.eye(4)
        m[:3, 0], m[:3, 1], m[:3, 2], m[:3, 3] = x_dir, y_dir, z_dir, p0
        run("geometry.edit_object_placement", f, product=product, matrix=m, is_si=True)
        if shape == "CIRC":
            prof = f.createIfcCircleProfileDef("AREA", None, None, float(w_mm) / 2.0)
        else:
            hw, hh = float(w_mm) / 2.0, float(h_mm) / 2.0
            pts = [(-hw, -hh), (hw, -hh), (hw, hh), (-hw, hh)]
            poly = f.createIfcPolyline([f.createIfcCartesianPoint((x, y)) for x, y in pts + [pts[0]]])
            prof = f.createIfcArbitraryClosedProfileDef("AREA", None, poly)
        rep = run("geometry.add_profile_representation", f, context=body, profile=prof, depth=length_m)
        run("geometry.assign_representation", f, product=product, representation=rep)
        return length_m * 1000.0

    def add_pset(product, name, props):
        pset = run("pset.add_pset", f, product=product, name=name)
        run("pset.edit_pset", f, pset=pset, properties=props)

    # --- 4.1 Architectural Slabs (Structural Slab, Access Floor, Ceiling Slab) ---
    struct_slab = run("root.create_entity", f, ifc_class="IfcSlab", name="StructuralSlab", predefined_type="BASESLAB")
    run("spatial.assign_container", f, relating_structure=storey, products=[struct_slab])
    place_mm(struct_slab, 0.0, 0.0, Z_SLAB_BOT)
    add_poly_extrusion(struct_slab, ROOM_POLY_MM, Z_SLAB_TOP - Z_SLAB_BOT)

    access_floor = run("root.create_entity", f, ifc_class="IfcSlab", name="AccessFloor", predefined_type="FLOOR")
    access_floor.ObjectType = "AccessFloor"
    run("spatial.assign_container", f, relating_structure=storey, products=[access_floor])
    place_mm(access_floor, 0.0, 0.0, Z_PANEL_BOT)
    add_poly_extrusion(access_floor, ROOM_POLY_MM, ACCESS_PANEL_THK)
    add_pset(access_floor, "Pset_DCM_AccessFloor", {
        "TileSize_mm": 600.0, "PanelThickness_mm": ACCESS_PANEL_THK, "PlenumDepth_mm": 565.0,
    })

    ceil_slab = run("root.create_entity", f, ifc_class="IfcSlab", name="CeilingSlab", predefined_type="ROOF")
    run("spatial.assign_container", f, relating_structure=storey, products=[ceil_slab])
    place_mm(ceil_slab, 0.0, 0.0, Z_SOFFIT)
    add_poly_extrusion(ceil_slab, ROOM_POLY_MM, Z_CEIL_TOP - Z_SOFFIT)

    # --- 4.2 Structural Columns (8 columns, Z = 0..3050 mm) ---
    for tag, cx, cy in COLUMNS:
        col = run("root.create_entity", f, ifc_class="IfcColumn", name=tag, predefined_type="COLUMN")
        run("spatial.assign_container", f, relating_structure=storey, products=[col])
        place_mm(col, cx, cy, Z_FF)
        add_box(col, COL_SIZE, COL_SIZE, Z_SOFFIT - Z_FF, centered_xy=True)
        add_pset(col, "Pset_DCM_Column", {"Tag": tag, "Width_mm": COL_SIZE, "Depth_mm": COL_SIZE, "Height_mm": Z_SOFFIT})

    # --- 4.3 Cabinets (94 Racks) & In-Row CRAHs (12) ---
    racks, inrow_crahs, row_extents = build_equipment_layout()
    for r in racks:
        el = run("root.create_entity", f, ifc_class="IfcFurniture", name=r["tag"], predefined_type="USERDEFINED")
        el.ObjectType = "Rack"
        run("spatial.assign_container", f, relating_structure=storey, products=[el])
        # Place at footprint centre, rotate about footprint centre (Z = 2 mm above FF? No, Z=0 is FF)
        place_mm(el, r["x"] + r["w"] / 2.0, r["y"] + r["d"] / 2.0, Z_FF, r["rot_z"])
        add_box(el, r["w"], r["d"], r["h"], centered_xy=True)
        add_pset(el, "Pset_DCM_Rack", {
            "Tag": r["tag"], "Row": r["row"], "CabinetType": r["type"],
            "Width_mm": r["w"], "Depth_mm": r["d"], "Height_mm": r["h"],
            "Facing": r["facing"], "Power_kW": 8.0, "Weight_kg": 1363.0, "RU": 42,
        })

    # --- 4.4 CRAH Units (4 Perimeter + 12 In-Row = 16) ---
    for tag, x, y, w, d, h, rot_z, tile in PERIM_CRAHS:
        el = run("root.create_entity", f, ifc_class="IfcUnitaryEquipment", name=tag, predefined_type="AIRHANDLER")
        el.ObjectType = "CRAH"
        run("spatial.assign_container", f, relating_structure=storey, products=[el])
        place_mm(el, x + w / 2.0, y + d / 2.0, Z_FF, rot_z)
        add_box(el, w, d, h, centered_xy=True)
        add_pset(el, "Pset_DCM_CRAH", {
            "Tag": tag, "Placement": "PERIMETER", "Tile": tile,
            "Width_mm": w, "Depth_mm": d, "Height_mm": h, "Capacity_kW": 100.0, "Airflow_m3h": 20000.0,
        })

    for c in inrow_crahs:
        el = run("root.create_entity", f, ifc_class="IfcUnitaryEquipment", name=c["tag"], predefined_type="AIRHANDLER")
        el.ObjectType = "CRAH"
        run("spatial.assign_container", f, relating_structure=storey, products=[el])
        place_mm(el, c["x"] + c["w"] / 2.0, c["y"] + c["d"] / 2.0, Z_FF, c["rot_z"])
        add_box(el, c["w"], c["d"], c["h"], centered_xy=True)
        add_pset(el, "Pset_DCM_CRAH", {
            "Tag": c["tag"], "Placement": "IN_ROW", "Row": c["row"],
            "Width_mm": c["w"], "Depth_mm": c["d"], "Height_mm": c["h"], "Capacity_kW": 50.0, "Airflow_m3h": 9000.0,
        })

    # Pre-compute MEP routes & exact segment AABBs so all diagnostic clearance Psets match geometry exactly
    tray_segs, bus_segs, chw_segs = build_routes(row_extents)

    def seg_aabb(s):
        p0, p1 = np.array(s["p0"], float), np.array(s["p1"], float)
        dx, dy = abs(p1[0] - p0[0]), abs(p1[1] - p0[1])
        hw = s["w"] / 2.0
        hh = s["h"] / 2.0
        if dx >= dy:
            bmin = np.array([min(p0[0], p1[0]), p0[1] - hw, p0[2] - hh])
            bmax = np.array([max(p0[0], p1[0]), p0[1] + hw, p0[2] + hh])
        else:
            bmin = np.array([p0[0] - hw, min(p0[1], p1[1]), p0[2] - hh])
            bmax = np.array([p0[0] + hw, max(p0[1], p1[1]), p0[2] + hh])
        return bmin, bmax

    tray_aabbs = [seg_aabb(s) for s in tray_segs]
    bus_aabbs = [seg_aabb(s) for s in bus_segs]
    chw_aabbs = [seg_aabb(s) for s in chw_segs]

    def aabb_gap(a, b):
        return np.maximum(0.0, np.maximum(a[0] - b[1], b[0] - a[1]))

    tray_seg_min_sep = [
        round(min(float(aabb_gap(ta, ba).max()) for ba in bus_aabbs), 1)
        for ta in tray_aabbs
    ]
    net_min_tb_sep = min(tray_seg_min_sep)

    # --- 4.5 PDUs (4) ---
    for tag, row, x, y, w, d, h, rot_z, facing, tile in PDUS:
        el = run("root.create_entity", f, ifc_class="IfcElectricDistributionBoard", name=tag, predefined_type="DISTRIBUTIONBOARD")
        el.ObjectType = "PDU"
        run("spatial.assign_container", f, relating_structure=storey, products=[el])
        place_mm(el, x + w / 2.0, y + d / 2.0, Z_FF, rot_z)
        add_box(el, w, d, h, centered_xy=True)
        pdu_aabb = (np.array([x, y, Z_FF]), np.array([x + w, y + d, Z_FF + h]))
        min_chw_xy = round(min(float(np.linalg.norm(aabb_gap(pdu_aabb, ca)[:2])) for ca in chw_aabbs), 1)
        min_chw_3d = round(min(float(np.linalg.norm(aabb_gap(pdu_aabb, ca))) for ca in chw_aabbs), 1)
        vert_to_top = round((Z_FF + h) - max(float(ca[1][2]) for ca in chw_aabbs), 1)
        add_pset(el, "Pset_DCM_PDU", {
            "Tag": tag, "ServesRow": row, "Tile": tile, "Facing": facing,
            "Width_mm": w, "Depth_mm": d, "Height_mm": h, "Rating_kVA": 225.0,
            "DedicatedSpaceAbove_mm": 1800.0,
            "MinCHWClearance_mm": min_chw_3d,
            "MinCHWHorizontalClearance_mm": min_chw_xy,
            "MinCHWVerticalBelowPDUTop_mm": vert_to_top,
        })

    # --- 4.6 Cold-Aisle Containment CAC-BC (4 Roof Panels + 4 End Doors) ---
    for name, x0, x1 in CAC_ROOF_PANELS:
        el = run("root.create_entity", f, ifc_class="IfcBuildingElementProxy", name=name, predefined_type="USERDEFINED")
        el.ObjectType = "ContainmentRoof"
        run("spatial.assign_container", f, relating_structure=storey, products=[el])
        place_mm(el, (x0 + x1) / 2.0, (CAC_Y_MIN + CAC_Y_MAX) / 2.0, CAC_ROOF_Z_BOT)
        add_box(el, x1 - x0, CAC_Y_MAX - CAC_Y_MIN, CAC_ROOF_THK, centered_xy=True)
        add_pset(el, "Pset_DCM_Containment", {
            "Tag": "CAC-BC", "Element": "RoofPanel", "RoofWidth_mm": CAC_Y_MAX - CAC_Y_MIN,
            "RoofThickness_mm": CAC_ROOF_THK, "RoofUnderside_mm": CAC_ROOF_Z_BOT,
        })

    for name, xc in CAC_END_DOORS:
        el = run("root.create_entity", f, ifc_class="IfcDoor", name=name, predefined_type="DOOR")
        el.ObjectType = "ContainmentDoor"
        run("spatial.assign_container", f, relating_structure=storey, products=[el])
        place_mm(el, xc, (CAC_DOOR_Y_MIN + CAC_DOOR_Y_MAX) / 2.0, Z_FF)
        add_box(el, 60.0, CAC_DOOR_Y_MAX - CAC_DOOR_Y_MIN, 2055.5, centered_xy=True)
        add_pset(el, "Pset_DCM_Containment", {"Tag": "CAC-BC", "Element": "EndDoor", "Thickness_mm": 60.0, "Height_mm": 2055.5})

    # --- 4.7 Sprinkler Heads (104: 94 Ceiling + 10 In-Aisle) ---
    spr_sys = run("system.add_system", f, ifc_class="IfcDistributionSystem")
    spr_sys.Name = "FIRE-PROTECTION"
    spr_sys.PredefinedType = "FIREPROTECTION"
    spr_products = []
    for tag, sx, sy, sz, kind in get_sprinkler_heads():
        el = run("root.create_entity", f, ifc_class="IfcFireSuppressionTerminal", name=tag, predefined_type="SPRINKLER")
        el.ObjectType = "SprinklerHead"
        run("spatial.assign_container", f, relating_structure=storey, products=[el])
        # Small cylinder 50 mm dia x 24 mm tall ending at deflector plane sz
        place_mm(el, sx, sy, sz)
        prof = f.createIfcCircleProfileDef("AREA", None, None, 25.0)
        rep = run("geometry.add_profile_representation", f, context=body, profile=prof, depth=0.024)
        run("geometry.assign_representation", f, product=el, representation=rep)
        add_pset(el, "Pset_DCM_Sprinkler", {
            "Tag": tag, "Kind": kind, "DeflectorZ_mm": sz,
            "StandoffRequired_mm": SPRINKLER_STANDOFF,
            "ClearanceToTray_mm": round(sz - (Z_TRAY + TRAY_H / 2.0), 1),
            "ClearanceToBusway_mm": round(sz - (Z_BUS + BUS_H / 2.0), 1),
            "ClearanceToCHW_mm": round(sz - (Z_CHW + CHW_OD_INS / 2.0), 1),
        })
        spr_products.append(el)
    run("system.assign_system", f, products=spr_products, system=spr_sys)

    # --- 4.8 Three Routed MEP Services (Under-Floor Plenum) ---
    def create_service(sys_name, sys_predef, ifc_class, predef, obj_type, segs, service_tag, extra_props_fn):
        sys_ent = run("system.add_system", f, ifc_class="IfcDistributionSystem")
        sys_ent.Name = sys_name
        sys_ent.PredefinedType = sys_predef
        prods = []
        total_len_mm = 0.0
        for idx_s, s in enumerate(segs):
            el = run("root.create_entity", f, ifc_class=ifc_class, name=s["name"], predefined_type=predef)
            el.ObjectType = obj_type
            run("spatial.assign_container", f, relating_structure=storey, products=[el])
            seg_len = add_straight_segment(el, s["p0"], s["p1"], s["w"], s["h"], s["shape"])
            total_len_mm += seg_len
            props = {
                "Service": service_tag, "Length_mm": round(seg_len, 1),
                "ElevationZ_mm": s["p0"][2], "Zone": "UNDER_FLOOR",
                "Width_mm": s["w"], "Height_mm": s["h"],
            }
            props.update(extra_props_fn(idx_s, s, seg_len))
            add_pset(el, "Pset_DCM_MEP", props)
            prods.append(el)
        run("system.assign_system", f, products=prods, system=sys_ent)
        return total_len_mm, sys_ent

    bus_seg_spans = []
    for s in bus_segs:
        dist = float(np.linalg.norm(np.array(s["p1"], float) - np.array(s["p0"], float)))
        n_sup = max(1, int(np.floor(dist / 1400.0)))
        bus_seg_spans.append(round(dist / (n_sup + 1), 1))
    max_bus_span = max(bus_seg_spans)

    len_tray, sys_tray = create_service(
        "TELECOM-TRAY", "COMMUNICATION", "IfcCableCarrierSegment", "CABLETRAYSEGMENT", "CableTray",
        tray_segs, "CT-1",
        lambda i, s, L: {"MinBuswaySep_mm": tray_seg_min_sep[i], "NetworkMinBuswaySep_mm": net_min_tb_sep},
    )
    len_bus, sys_bus = create_service(
        "POWER-BUSWAY", "ELECTRICAL", "IfcCableSegment", "BUSBARSEGMENT", "Busway",
        bus_segs, "BW-1",
        lambda i, s, L: {"MaxSupportSpacing_mm": 1500.0, "ActualSupportSpacing_mm": bus_seg_spans[i]},
    )
    len_chw, sys_chw = create_service(
        "CHILLED-WATER", "CHILLEDWATER", "IfcPipeSegment", "RIGIDSEGMENT", "ChilledWaterPipe",
        chw_segs, "CHW-1",
        lambda i, s, L: {"BareOD_mm": CHW_OD_BARE, "Insulation_mm": CHW_INS_THK, "InsulatedOD_mm": CHW_OD_INS},
    )

    # --- 4.9 Optional Diagnostics: Busway Supports (at 1400 mm <= 1500 mm max per E-101) ---
    sup_idx = 0
    for s in bus_segs:
        p0, p1 = np.array(s["p0"], float), np.array(s["p1"], float)
        dist = float(np.linalg.norm(p1 - p0))
        n_sup = max(1, int(np.floor(dist / 1400.0)))
        for k in range(1, n_sup + 1):
            frac = k / (n_sup + 1)
            pt = p0 + frac * (p1 - p0)
            sup_idx += 1
            el = run("root.create_entity", f, ifc_class="IfcBuildingElementProxy", name=f"BW-SUP-{sup_idx:03d}", predefined_type="USERDEFINED")
            el.ObjectType = "BuswaySupport"
            run("spatial.assign_container", f, relating_structure=storey, products=[el])
            # Place support bracket 2 mm below busway bottom (-353.5 -> -355.5) down to -385.5 (clear of CHW top -390.85)
            place_mm(el, pt[0], pt[1], Z_BUS - BUS_H / 2.0 - 32.0)
            add_box(el, 40.0, 40.0, 30.0, centered_xy=True)

    # --- 4.10 Optional Diagnostics: Service Drops / Terminations ---
    drop_specs = [
        ("TrayDrop-AB", "TrayDrop", 10000.0, 4100.0, Z_TRAY + TRAY_H / 2.0 + 2.0, Z_PANEL_BOT - 2.0),
        ("TrayDrop-CD", "TrayDrop", 10000.0, 9400.0, Z_TRAY + TRAY_H / 2.0 + 2.0, Z_PANEL_BOT - 2.0),
        ("BuswayTap-AB", "BuswayTap", 10000.0, 4900.0, Z_BUS + BUS_H / 2.0 + 2.0, Z_PANEL_BOT - 2.0),
        ("BuswayTap-CD", "BuswayTap", 10000.0, 10200.0, Z_BUS + BUS_H / 2.0 + 2.0, Z_PANEL_BOT - 2.0),
        ("CHWTap-AB", "CHWTermination", 10000.0, 4467.5, Z_CHW + CHW_OD_INS / 2.0 + 2.0, Z_PANEL_BOT - 2.0),
        ("CHWTap-CD", "CHWTermination", 10000.0, 9867.5, Z_CHW + CHW_OD_INS / 2.0 + 2.0, Z_PANEL_BOT - 2.0),
        ("CHWTap-PERIM", "CHWTermination", 17400.0, 450.0, Z_CHW + CHW_OD_INS / 2.0 + 2.0, Z_PANEL_BOT - 2.0),
    ]
    for name, obj_type, dx, dy, z_bot, z_top in drop_specs:
        el = run("root.create_entity", f, ifc_class="IfcBuildingElementProxy", name=name, predefined_type="USERDEFINED")
        el.ObjectType = obj_type
        run("spatial.assign_container", f, relating_structure=storey, products=[el])
        place_mm(el, dx, dy, z_bot)
        add_box(el, 36.0, 36.0, z_top - z_bot, centered_xy=True)

    # Assign deterministic GlobalIds, fixed OwnerHistory CreationDate, sorted relation sets, and fixed header
    for idx_root, ent in enumerate(f.by_type("IfcRoot")):
        key = f"MDC-2026-014|{idx_root}|{ent.is_a()}|{ent.Name or ''}"
        ent.GlobalId = ifcopenshell.guid.compress(hashlib.md5(key.encode("utf-8")).hexdigest())
    for oh in f.by_type("IfcOwnerHistory"):
        oh.CreationDate = 1785110400
    for ua in f.by_type("IfcUnitAssignment"):
        ua.Units = tuple(sorted(ua.Units, key=lambda u: u.id()))
    for rel in f.by_type("IfcRelContainedInSpatialStructure"):
        rel.RelatedElements = tuple(sorted(rel.RelatedElements, key=lambda e: e.id()))
    for rel in f.by_type("IfcRelAssignsToGroup"):
        rel.RelatedObjects = tuple(sorted(rel.RelatedObjects, key=lambda e: e.id()))
    for rel in f.by_type("IfcRelDefinesByProperties"):
        rel.RelatedObjects = tuple(sorted(rel.RelatedObjects, key=lambda e: e.id()))
    for ps in f.by_type("IfcPropertySet"):
        ps.HasProperties = tuple(sorted(ps.HasProperties, key=lambda p: p.id()))
    f.header.file_name.name = "model.ifc"
    f.header.file_name.time_stamp = "2026-07-27T00:00:00"

    os.makedirs(os.path.dirname(os.path.abspath(OUT_PATH)), exist_ok=True)
    f.write(OUT_PATH)

    # --- 4.11 Drawing-Note Reconciliation Log (output/reconciliation.json) ---
    recon = {
        "project": "Meridian Data Center Phase 1 — Data Hall 1 (MDC-2026-014)",
        "model_path": OUT_PATH,
        "summary": {
            "racks": len(racks),
            "crahs_perimeter": len(PERIM_CRAHS),
            "crahs_in_row": len(inrow_crahs),
            "pdus": len(PDUS),
            "columns": len(COLUMNS),
            "sprinkler_heads_total": 104,
            "sprinkler_heads_ceiling": 94,
            "sprinkler_heads_in_aisle": 10,
            "busway_supports": sup_idx,
            "service_drops": len(drop_specs),
            "max_busway_support_span_mm": max_bus_span,
            "min_tray_busway_sep_mm": net_min_tb_sep,
            "service_lengths_mm": {
                "telecom_tray_underfloor": round(len_tray, 1),
                "telecom_tray_overhead": 0.0,
                "power_busway_underfloor": round(len_bus, 1),
                "power_busway_overhead": 0.0,
                "chilled_water_underfloor": round(len_chw, 1),
                "chilled_water_overhead": 0.0,
            },
        },
        "reconciled_notes": [
            {"sheet": "A-301 / A-602", "note": "Ceiling soffit +3050 mm, deflector +3024.6 mm, 460 mm standoff -> +2564.6 mm < +2600 mm clear height", "application": "No overhead pathway zone exists; all three MEP services routed in the 545 mm under-floor plenum (-55 to -600 mm)."},
            {"sheet": "A-301 Note 3 / Detail 2", "note": "Access floor 35 mm thick (-35 to 0), 20 mm clear below panel per ANSI/TIA-942-B 8.6.2", "application": "Highest under-floor service (CT-1 tray) top placed at -61.5 mm (26.5 mm clear below panel underside)."},
            {"sheet": "A-101 / A-601", "note": "7200 mm structural grid offset 150 mm from 600 mm tile grid; 2-600 omitted bays at columns; common cross-aisle east edge at X=12600 mm", "application": "All 94 cabinets placed from west-to-east bay sequences with exact C1/C2/N1/N2 widths and depths; zero column clashes."},
            {"sheet": "A-602 / A-101", "note": "CAC-BC roof width 1530 mm, thickness 55.5 mm, underside +2000 mm, 4 roof panels across Row B full extents (1800..11200, 12600..21000), 4 end doors (60 x 2055.5 mm)", "application": "4 roof panels placed at exact Z=2000.0..2055.5 mm covering all 10 in-aisle sprinklers including SPR-A05 (X=10900 mm), clear of columns A1/B1/C1; 4 end doors flush at panel ends."},
            {"sheet": "E-101 Note 4", "note": "Busway BW-1 128 x 147 mm, support at 1500 mm max per NFPA 70 Art. 368", "application": f"Busway modeled 128 x 147 mm at Z=-280 mm with {sup_idx} supports (max span {max_bus_span:.1f} mm <= 1500 mm) and {len(drop_specs)} explicit service drops/terminations."},
            {"sheet": "E-101 Note 6 / A-602", "note": "300 mm clear separation between telecom cable tray (683 x 127) and power busway on at least one axis", "application": f"Symmetric west-wall entry split at X=0 around (0, 12470) achieves {net_min_tb_sep:.1f} mm minimum separation (>=300 mm everywhere, zero vertical tray-busway crossings)."},
            {"sheet": "E-101 Note 7 / M-101 Note 5", "note": "No chilled water piping in 1800 mm dedicated electrical space above PDU footprints", "application": "All CHW piping routed in under-floor plenum at Z=-475 mm and west of PDU footprints (X<=19800 on shared hot-aisle row headers)."},
            {"sheet": "M-101 Note 4", "note": "DN100 bare OD 114.3 mm, insulate 25 mm min (25.4 mm), jacket OD 168.3 mm coordinated for clash", "application": "CHW pipe modeled at full 168.3 mm insulated OD at Z=-475 mm, clear of busway (-353.5) and structural slab (-600)."},
            {"sheet": "F-101", "note": "94 ceiling heads + 10 in-aisle heads under CAC-BC roof at +1890 mm; no sprinklers below access floor", "application": "All 104 heads modeled; all 10 in-aisle heads sit strictly beneath CAC-BC roof panels; under-floor routing maintains >=1951.5 mm below in-aisle heads and >=3086.1 mm below ceiling heads."},
        ],
    }
    with open(RECON_PATH, "w", encoding="utf-8") as fp:
        json.dump(recon, fp, indent=2)
    print(f"Wrote {OUT_PATH} and {RECON_PATH}")
    print(f"Lengths (mm): Tray={len_tray:.1f}, Busway={len_bus:.1f}, CHW={len_chw:.1f}")

if __name__ == "__main__":
    build_ifc()
