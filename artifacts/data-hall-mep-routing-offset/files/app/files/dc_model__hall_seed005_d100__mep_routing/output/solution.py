#!/usr/bin/env python3
"""
Meridian Data Center - Phase 1, Data Hall 1 (hall_seed005_d100)
Coordinated IFC4 BIM + Clash-Free MEP Routing Builder.

Self-contained deterministic script using ifcopenshell==0.8.4 + numpy + Python stdlib only.
No network access, no external image reads. All architectural, structural, equipment,
fire protection, and MEP design data baked directly from drawing sheets
A-101, A-301, A-601, A-602, M-101, E-101, and F-101.

Usage:
    python3 output/solution.py [out_ifc_path]
Default output:
    <script_dir>/model.ifc  (and <script_dir>/reconciliation.json)
"""

import json
import math
import os
import sys
import numpy as np
import ifcopenshell
import ifcopenshell.api
from ifcopenshell.api import run


# =============================================================================
# 1. DRAWING-DERIVED ARCHITECTURAL, STRUCTURAL & MEP CONSTANTS (ALL IN MM)
# =============================================================================

# Vertical datums (A-301, A-602)
Z_FINISHED_FLOOR = 0.0          # Top of access-floor panel
Z_STRUCT_SLAB_TOP = -600.0      # Top of structural slab (600 mm under-floor plenum)
ACCESS_FLOOR_THK = 35.0         # 35 mm access-floor panel -> z in [-35, 0]
UNDERFLOOR_PANEL_CLEAR = 20.0   # ANSI/TIA-942-B 8.6.2 -> max top = -55 mm
Z_CEILING_SOFFIT = 3050.0       # Underside of ceiling slab
MIN_CLEAR_HEIGHT = 2600.0       # ANSI/TIA-942 minimum clear height
SPRINKLER_STANDOFF = 460.0      # ANSI/TIA-942 clear below every deflector
Z_CEILING_DEFLECTOR = Z_CEILING_SOFFIT - 25.4  # 3024.6 mm (A-301)
Z_INAISLE_DEFLECTOR = 1890.0    # 110 mm below containment roof underside (+2000) (A-301 Det 3)

# Room L-shaped outline (A-101): 27000 x 24000 mm with 8400 x 8400 mm NE cutout
ROOM_POLYGON_MM = [
    (0.0, 0.0),
    (27000.0, 0.0),
    (27000.0, 15600.0),
    (18600.0, 15600.0),
    (18600.0, 24000.0),
    (0.0, 24000.0),
]

# Structural grid (A-101): 7050 mm from SW corner, 7200 mm pitch (150 mm offset from 600 mm tile grid)
COLUMN_SIZE_MM = 600.0
COLUMN_HEIGHT_MM = 3050.0       # FF (0) to soffit (+3050) per A-301 Note 4
STRUCTURAL_COLUMNS = [
    ("COL-A1", "A-1", 7050.0, 7050.0),
    ("COL-B1", "B-1", 14250.0, 7050.0),
    ("COL-C1", "C-1", 21450.0, 7050.0),
    ("COL-A2", "A-2", 7050.0, 14250.0),
    ("COL-B2", "B-2", 14250.0, 14250.0),
    ("COL-C2", "C-2", 21450.0, 14250.0),
    ("COL-A3", "A-3", 7050.0, 21450.0),
    ("COL-B3", "B-3", 14250.0, 21450.0),
]

# Cabinet Type definitions (A-601, A-602 Detail 5)
CABINET_TYPES = {
    "C1": (600.0, 1200.0, 2000.0, 42),
    "C2": (600.0, 1070.0, 2000.0, 42),
    "N1": (800.0, 1200.0, 2000.0, 42),
    "N2": (800.0, 1070.0, 2000.0, 42),
}

# Row definitions (A-101 + A-601)
# Cross-aisle East edge is common to every row at x = 12600 mm; West edge steps with bays.
CROSS_AISLE_EAST_X = 12600.0
ROW_START_X = 1800.0  # Tile D (col index 3 -> 3 * 600 = 1800 mm)

ROW_SPECS = [
    {
        "row": "A",
        "y_center": 3000.0,
        "depth": 1200.0,
        "facing": "SOUTH",
        "rot_z": 180.0,
        "west_seq": [("C1", 4), ("CU", 1), ("C1", 4), ("N1", 1), ("C1", 4), ("CU", 1)],
        "east_seq": [("C1", 7), ("SP", 1), ("CU", 1), ("C1", 6)],
    },
    {
        "row": "B",
        "y_center": 5935.0,
        "depth": 1070.0,
        "facing": "NORTH",
        "rot_z": 0.0,
        "west_seq": [("C2", 4), ("CU", 1), ("C2", 3), ("OMIT600", 2), ("C2", 2), ("N2", 2), ("CU", 1)],
        "east_seq": [("C2", 2), ("OMIT600", 2), ("C2", 3), ("CU", 1), ("SP", 1), ("C2", 5), ("OMIT600", 2)],
    },
    {
        "row": "C",
        "y_center": 8400.0,
        "depth": 1200.0,
        "facing": "SOUTH",
        "rot_z": 180.0,
        "west_seq": [("C1", 4), ("CU", 1), ("C1", 3), ("OMIT600", 2), ("C1", 2), ("CU", 1), ("C1", 2)],
        "east_seq": [("N1", 1), ("OMIT600", 2), ("C1", 4), ("SP", 1), ("CU", 1), ("C1", 4), ("OMIT600", 2)],
    },
    {
        "row": "D",
        "y_center": 11335.0,
        "depth": 1070.0,
        "facing": "NORTH",
        "rot_z": 0.0,
        "west_seq": [("C2", 5), ("CU", 1), ("C2", 3), ("N2", 2), ("C2", 3), ("CU", 1)],
        "east_seq": [("C2", 8), ("SP", 1), ("CU", 1), ("C2", 6)],
    },
]

# Perimeter CRAH gallery (A-101, A-601, M-101)
# SW corners at tiles B01 (600,0), P01 (9000,0), AC01 (16800,0), AQ01 (25200,0), size 1200 x 900 x 2000, facing NORTH
PERIMETER_CRAHS = [
    ("CRAH-01", "B01", 600.0, 0.0, 1200.0, 900.0, 2000.0, "NORTH", 0.0),
    ("CRAH-02", "P01", 9000.0, 0.0, 1200.0, 900.0, 2000.0, "NORTH", 0.0),
    ("CRAH-03", "AC01", 16800.0, 0.0, 1200.0, 900.0, 2000.0, "NORTH", 0.0),
    ("CRAH-04", "AQ01", 25200.0, 0.0, 1200.0, 900.0, 2000.0, "NORTH", 0.0),
]

# PDUs (A-101 Note 8, A-601, E-101): front flush with served row front face, 762 W x 813 D x 1959 H, 1800 mm East of row end
PDUS = [
    # (tag, row, tile, x_sw, y_sw, w, d, h, facing, rot_z)
    ("PDU-01", "A", "AN05", 23400.0, 2400.0, 762.0, 813.0, 1959.0, "SOUTH", 180.0),
    ("PDU-02", "B", "AM10", 22800.0, 5657.0, 762.0, 813.0, 1959.0, "NORTH", 0.0),
    ("PDU-03", "C", "AL14", 22400.0, 7800.0, 762.0, 813.0, 1959.0, "SOUTH", 180.0),
    ("PDU-04", "D", "AO19", 24000.0, 11057.0, 762.0, 813.0, 1959.0, "NORTH", 0.0),
]

# Cold-Aisle Containment CAC-BC between Row B (front y=6470) and Row C (front y=7800) (A-101, A-602)
# Centerline y = 7135, Roof width = 1530 -> y in [6370, 7900], Roof thickness = 55.5, Roof underside = 2000 (+0.5 mm clearance over cabinet tops)
CAC_Y_MIN = 6370.0
CAC_Y_MAX = 7900.0
CAC_ROOF_Z0 = 2000.5
CAC_ROOF_THK = 55.5
CAC_ROOF_PANELS = [
    ("CAC-BC-ROOF-01", 1800.0, 6745.0),   # West of COL-A1 [6750, 7350]
    ("CAC-BC-ROOF-02", 7355.0, 11200.0),  # COL-A1 to Cross-Aisle west edge
    ("CAC-BC-ROOF-03", 12600.0, 13945.0), # Cross-Aisle east edge to COL-B1 [13950, 14550]
    ("CAC-BC-ROOF-04", 14555.0, 21000.0), # COL-B1 to East end of Row B
]
CAC_DOOR_THK = 60.0
CAC_DOOR_Z0 = 0.5
CAC_DOOR_H = 2055.5
CAC_END_DOORS = [
    ("CAC-BC-DOOR-01", 1738.0, 1798.0),   # West end (2 mm clear of x=1800)
    ("CAC-BC-DOOR-02", 11202.0, 11262.0), # West side of Cross-Aisle
    ("CAC-BC-DOOR-03", 12538.0, 12598.0), # East side of Cross-Aisle
    ("CAC-BC-DOOR-04", 21002.0, 21062.0), # East end (88 mm clear of COL-C1 at 21150)
]

# Sprinklers (F-101, A-301): 94 ceiling heads + 10 in-aisle heads = 104 total
def build_sprinkler_coords():
    ceiling = []
    # Lower 5 rows (y = 1250 .. 11250, full room width 27000)
    for y in (1250.0, 3750.0, 6250.0, 8750.0, 11250.0):
        for x in (1250.0, 3750.0, 6250.0, 8750.0, 11250.0, 13750.0,
                  16250.0, 18750.0, 21250.0, 23750.0, 26250.0):
            ceiling.append((x, y))
    # Row near y = 13750 / 14350 (15600 - 1250 = 14350 east of step, except x=21250 kept at 13750 to clear COL-C2)
    for x in (1250.0, 3750.0, 6250.0, 8750.0, 11250.0, 13750.0, 16250.0, 21250.0):
        ceiling.append((x, 13750.0))
    for x in (18750.0, 23750.0, 26250.0):
        ceiling.append((x, 14350.0))
    # Upper 4 rows (y = 16250 .. 23750, upper wing width 18600 -> east column at 18600 - 1250 = 17350)
    for y in (16250.0, 18750.0, 21250.0, 23750.0):
        for x in (1250.0, 3750.0, 6250.0, 8750.0, 11250.0, 13750.0, 17350.0):
            ceiling.append((x, y))
    # 10 in-aisle heads along cold aisle centerline y = 7135 mm (under CAC-BC roof soffit)
    in_aisle_xs = [2314.0, 4284.0, 6258.0, 7856.0, 10900.0,
                   13278.0, 15048.0, 16860.0, 18678.0, 20490.0]
    in_aisle = [(x, 7135.0) for x in in_aisle_xs]
    return ceiling, in_aisle

# Service Entry (M-101, E-101): West wall (x=0), y = 12470 mm
SERVICE_ENTRY_XY = (0.0, 12470.0)

# Pathway dimensions (A-602, E-101, M-101)
TRAY_W = 683.0                  # Outside width (mm)
TRAY_H = 127.0                  # Outside height (mm)
BUSWAY_W = 128.0                # Width (mm)
BUSWAY_H = 147.0                # Height (mm)
BUSWAY_MAX_SUPPORT_MM = 1500.0  # NFPA 70 Art. 368 (E-101 Note 4)
CHW_BARE_OD = 114.3             # DN100 steel pipe bare OD (mm)
CHW_INS_THK = 25.4              # Minimum insulation thickness (mm)
CHW_INS_OD = 168.3              # ASTM C585 coordinated OD over insulation (M-101 Note 4)

# Under-floor plenum routing elevations (A-602 Detail 4: NO overhead pathway zone since
# deflector 3024.6 - 460 = 2564.6 < 2600 min clear height; under-floor zone = [-600, -55] mm)
Z_TRAY_C = -123.5               # z in [-187.0, -60.0] -> 25 mm clear below -35 mm floor panel
Z_BUSWAY_C = -138.5             # z in [-212.0, -65.0] -> 30 mm clear below -35 mm floor panel
Z_CHW_C = -490.0                # z in [-574.15, -405.85] -> 25.85 mm above -600 slab, 193.85 mm below busway

# Junction trim gap (mm): explicit positive separation between distinct segments at elbows/tees
# Guarantees 0.0 mm solid overlap (zero BVH clash) while keeping solid-to-solid gap = 2.0 mm
JUNC_GAP = 2.0


# =============================================================================
# 2. TILE ADDRESSING & ROW EXPANSION
# =============================================================================

def col_index_to_letters(idx):
    """0-based tile column index -> Excel-style letters (0->A, 25->Z, 26->AA)."""
    n = idx + 1
    out = []
    while n > 0:
        n, rem = divmod(n - 1, 26)
        out.append(chr(ord("A") + rem))
    return "".join(reversed(out))


def xy_to_tile(x_mm, y_mm):
    """SW corner (x, y) in mm -> 600 mm floor-tile address per A-101 Note 3."""
    ci = int(math.floor((x_mm + 1e-6) / 600.0))
    ri = int(math.floor((y_mm + 1e-6) / 600.0)) + 1
    return f"{col_index_to_letters(ci)}{ri:02d}"


def build_rows_equipment():
    """Expand A-601 bay sequences into exact cabinet and in-row CRAH placements."""
    racks = []
    inrow_crahs = []
    row_extents = {}

    for spec in ROW_SPECS:
        row = spec["row"]
        yc = spec["y_center"]
        depth = spec["depth"]
        facing = spec["facing"]
        rot_z = spec["rot_z"]
        y_sw = yc - depth / 2.0

        rack_num = 0
        crah_num = 0
        row_x_min = None
        row_x_max = None

        def consume(seq, start_x):
            nonlocal rack_num, crah_num, row_x_min, row_x_max
            x = start_x
            for code, count in seq:
                for _ in range(count):
                    if code in CABINET_TYPES:
                        w, d, h, ru = CABINET_TYPES[code]
                        rack_num += 1
                        tag = f"RACK-{row}{rack_num:02d}"
                        tile = xy_to_tile(x, y_sw)
                        racks.append({
                            "tag": tag, "row": row, "type": code,
                            "x0": x, "y0": y_sw, "w": w, "d": d, "h": h, "ru": ru,
                            "cx": x + w / 2.0, "cy": yc,
                            "facing": facing, "rot_z": rot_z, "tile": tile,
                        })
                        row_x_min = x if row_x_min is None else min(row_x_min, x)
                        row_x_max = x + w if row_x_max is None else max(row_x_max, x + w)
                        x += w
                    elif code == "CU":
                        w = 600.0
                        crah_num += 1
                        tag = f"CRAH-{row}{crah_num:02d}"
                        tile = xy_to_tile(x, y_sw)
                        inrow_crahs.append({
                            "tag": tag, "row": row, "placement": "IN_ROW",
                            "x0": x, "y0": y_sw, "w": w, "d": depth, "h": 2000.0,
                            "cx": x + w / 2.0, "cy": yc,
                            "facing": facing, "rot_z": rot_z, "tile": tile,
                            "capacity_kw": 50.0, "airflow_m3h": 9000.0, "pipe_size": "DN50",
                        })
                        row_x_min = x if row_x_min is None else min(row_x_min, x)
                        row_x_max = x + w if row_x_max is None else max(row_x_max, x + w)
                        x += w
                    elif code == "SP":
                        x += 600.0
                    elif code == "OMIT600":
                        x += 600.0
            return x

        consume(spec["west_seq"], ROW_START_X)
        consume(spec["east_seq"], CROSS_AISLE_EAST_X)
        row_extents[row] = (row_x_min, row_x_max, yc, depth)

    return racks, inrow_crahs, row_extents


# =============================================================================
# 3. CLASH-FREE MEP ROUTING GEOMETRY (UNDER-FLOOR PLENUM, ZERO CROSSINGS TRAY/BUSWAY)
# =============================================================================

def build_mep_routes():
    """
    Build straight axis-aligned segment lists for CT-1 (tray), BW-1 (busway), and CHW-1 (pipe).
    All three services route in the under-floor plenum (z in [-600, -55] mm) because A-602 Detail 4
    shows ceiling sprinkler standoff (+2564.6 mm) falls below minimum clear height (+2600 mm).

    Topology guarantees:
    - Tray and Busway are two planar non-crossing trees staying >= 394.5 mm apart horizontally
      everywhere (exceeding the 300 mm ANSI/TIA-942 separation requirement on >= 1 axis).
    - CHW runs on the lower plenum tier (z = -490 mm), leaving 193.85 mm vertical clearance
      below Busway and 218.85 mm below Tray at every crossing.
    - Every elbow/T-junction trims the joining segment back to outer_face + JUNC_GAP (2.0 mm)
      so there is 0.0 mm solid overlap (strict zero-clash) and 2.0 mm solid-to-solid proximity.
    - All runs stay clear of all 8 structural column footprints in XY even in the plenum.
    """
    tw2 = TRAY_W / 2.0      # 341.5 mm
    bw2 = BUSWAY_W / 2.0    # 64.0 mm
    cr = CHW_INS_OD / 2.0   # 84.15 mm

    # --- 1. TELECOM CABLE TRAY (CT-1, 683 W x 127 H, z_c = -123.5) ---
    # Enters West wall at y = 12050 (420 mm south of 12470), west spine at x = 1600,
    # branches East along Hot Aisle CD (y = 9450) and Hot Aisle AB (y = 4150) to x = 19600.
    tray_segs = [
        # Entry horizontal stub from West wall (x=50) to west face of spine (1600 - 341.5 - 2 = 1256.5)
        ("CT-SEG-01", (50.0, 12050.0, Z_TRAY_C), (1600.0 - tw2 - JUNC_GAP, 12050.0, Z_TRAY_C), "ENTRY"),
        # West spine running south along x = 1600 from y = 12050 + tw2 down to y = 4150 - tw2
        ("CT-SEG-02", (1600.0, 12050.0 + tw2, Z_TRAY_C), (1600.0, 4150.0 - tw2, Z_TRAY_C), "SPINE"),
        # Branch CD (Hot Aisle CD, south side y = 9450): serves Row C (1050 mm) and Row D (1885 mm)
        ("CT-SEG-03", (1600.0 + tw2 + JUNC_GAP, 9450.0, Z_TRAY_C), (19600.0, 9450.0, Z_TRAY_C), "BRANCH_CD"),
        # Branch AB (Hot Aisle AB, south side y = 4150): serves Row A (1150 mm) and Row B (1785 mm)
        ("CT-SEG-04", (1600.0 + tw2 + JUNC_GAP, 4150.0, Z_TRAY_C), (19600.0, 4150.0, Z_TRAY_C), "BRANCH_AB"),
    ]

    # --- 2. POWER BUSWAY (BW-1, 128 W x 147 H, z_c = -138.5) ---
    # Enters West wall at y = 12850 (380 mm north of 12470; 394.5 mm clear north of tray entry!),
    # drops south at x = 2400 (394.5 mm east of tray spine!) to Hot Aisle CD north side (y = 10450,
    # 594.5 mm clear of tray CD), runs East to x = 20300 (786 mm west of COL-C1, 636 mm east of tray ends),
    # drops south to Hot Aisle AB north side (y = 5050, 494.5 mm clear of tray AB), runs West to x = 2400.
    busway_segs = [
        # Entry horizontal run from West wall (x=50) to x = 2400 + bw2
        ("BW-SEG-01", (50.0, 12850.0, Z_BUSWAY_C), (2400.0 + bw2, 12850.0, Z_BUSWAY_C), "ENTRY"),
        # West drop from y = 12850 - bw2 - 2 down to y = 10450 - bw2
        ("BW-SEG-02", (2400.0, 12850.0 - bw2 - JUNC_GAP, Z_BUSWAY_C), (2400.0, 10450.0 - bw2, Z_BUSWAY_C), "CONNECTOR_W"),
        # Branch CD (Hot Aisle CD, north side y = 10450): serves Row C (2050 mm) and Row D (885 mm)
        ("BW-SEG-03", (2400.0 + bw2 + JUNC_GAP, 10450.0, Z_BUSWAY_C), (20300.0 + bw2, 10450.0, Z_BUSWAY_C), "BRANCH_CD"),
        # East connector from y = 10450 - bw2 - 2 down to y = 5050 - bw2
        ("BW-SEG-04", (20300.0, 10450.0 - bw2 - JUNC_GAP, Z_BUSWAY_C), (20300.0, 5050.0 - bw2, Z_BUSWAY_C), "CONNECTOR_E"),
        # Branch AB (Hot Aisle AB, north side y = 5050): serves Row A (2050 mm) and Row B (885 mm)
        ("BW-SEG-05", (20300.0 - bw2 - JUNC_GAP, 5050.0, Z_BUSWAY_C), (2400.0, 5050.0, Z_BUSWAY_C), "BRANCH_AB"),
    ]

    # --- 3. CHILLED WATER PIPE (CHW-1, DN100, insulated OD 168.3 mm, z_c = -490.0) ---
    # Enters West wall at (150, 12470), west spine at x = 2000 south to y = 1900,
    # branches East along Hot Aisle CD (y = 9900), Hot Aisle AB (y = 4500),
    # and Perimeter CRAH gallery (y = 1900) out to x = 24600 (within 1882 mm of CRAH-04).
    chw_segs = [
        # Entry horizontal run from West wall (x=150) to west face of spine (2000 - cr - 2)
        ("CHW-SEG-01", (150.0, 12470.0, Z_CHW_C), (2000.0 - cr - JUNC_GAP, 12470.0, Z_CHW_C), "ENTRY"),
        # West spine running south along x = 2000 from y = 12470 + cr down to y = 1900 - cr
        ("CHW-SEG-02", (2000.0, 12470.0 + cr, Z_CHW_C), (2000.0, 1900.0 - cr, Z_CHW_C), "SPINE"),
        # Branch CD (Hot Aisle CD centerline y = 9900): serves Rows C, D and CRAH-C01..03, D01..03
        ("CHW-SEG-03", (2000.0 + cr + JUNC_GAP, 9900.0, Z_CHW_C), (19500.0, 9900.0, Z_CHW_C), "BRANCH_CD"),
        # Branch AB (Hot Aisle AB centerline y = 4500): serves Rows A, B and CRAH-A01..03, B01..03
        ("CHW-SEG-04", (2000.0 + cr + JUNC_GAP, 4500.0, Z_CHW_C), (19500.0, 4500.0, Z_CHW_C), "BRANCH_AB"),
        # Perimeter CRAH header (South aisle y = 1900): serves CRAH-01, 02, 03, 04 (all <= 1882 mm)
        ("CHW-SEG-05", (2000.0 + cr + JUNC_GAP, 1900.0, Z_CHW_C), (24600.0, 1900.0, Z_CHW_C), "PERIMETER_HEADER"),
    ]

    return tray_segs, busway_segs, chw_segs


def seg_aabb(p0, p1, w, h, is_round=False):
    """Return world AABB [xmin, ymin, zmin, xmax, ymax, zmax] of an axis-aligned segment."""
    x0, y0, z0 = p0
    x1, y1, z1 = p1
    dx, dy, dz = abs(x1 - x0), abs(y1 - y0), abs(z1 - z0)
    if is_round:
        r = w / 2.0
        if dx >= dy and dx >= dz:
            return (min(x0, x1), y0 - r, z0 - r, max(x0, x1), y0 + r, z0 + r)
        elif dy >= dx and dy >= dz:
            return (x0 - r, min(y0, y1), z0 - r, x0 + r, max(y0, y1), z0 + r)
        else:
            return (x0 - r, y0 - r, min(z0, z1), x0 + r, y0 + r, max(z0, z1))
    else:
        hw, hh = w / 2.0, h / 2.0
        if dx >= dy and dx >= dz:
            return (min(x0, x1), y0 - hw, z0 - hh, max(x0, x1), y0 + hw, z0 + hh)
        elif dy >= dx and dy >= dz:
            return (x0 - hw, min(y0, y1), z0 - hh, x0 + hw, max(y0, y1), z0 + hh)
        else:
            return (x0 - hw, y0 - hw, min(z0, z1), x0 + hw, y0 + hw, max(z0, z1))


def aabb_axis_gaps(a, b):
    """Per-axis positive separation gaps (gx, gy, gz) between two AABBs (negative = overlap)."""
    gx = max(a[0] - b[3], b[0] - a[3])
    gy = max(a[1] - b[4], b[1] - a[4])
    gz = max(a[2] - b[5], b[2] - a[5])
    return gx, gy, gz


def compute_diagnostics(tray_segs, busway_segs, chw_segs, ceiling_heads, in_aisle_heads):
    """Pre-compute diagnostic clearances and length splits from the routed geometry."""
    tray_boxes = [seg_aabb(p0, p1, TRAY_W, TRAY_H, False) for _, p0, p1, _ in tray_segs]
    bus_boxes = [seg_aabb(p0, p1, BUSWAY_W, BUSWAY_H, False) for _, p0, p1, _ in busway_segs]
    chw_boxes = [seg_aabb(p0, p1, CHW_INS_OD, CHW_INS_OD, True) for _, p0, p1, _ in chw_segs]

    # Minimum tray-busway separation on any axis (max(gx, gy, gz) across all pairs)
    min_tb_sep = 1e9
    for tb in tray_boxes:
        for bb in bus_boxes:
            gx, gy, gz = aabb_axis_gaps(tb, bb)
            sep = max(gx, gy, gz)
            if sep < min_tb_sep:
                min_tb_sep = sep

    # Service vertical clearances below sprinklers
    tray_top = max(b[5] for b in tray_boxes)
    bus_top = max(b[5] for b in bus_boxes)
    chw_top = max(b[5] for b in chw_boxes)

    # PDU vertical clearances to CHW (CHW runs in under-floor plenum below PDU; 0 pipes above PDU)
    pdu_chw_clearances = {}
    for pdu in PDUS:
        tag = pdu[0]
        pdu_top = pdu[7]
        # Vertical gap from PDU top (1959) down to CHW top (-405.85) = 2364.85 mm (below floor!)
        pdu_chw_clearances[tag] = round(pdu_top - chw_top, 2)

    # Centreline lengths (all segments strictly below finished floor z < 0)
    def total_len(segs):
        return sum(math.dist(p0, p1) for _, p0, p1, _ in segs)

    lengths = {
        "tray_underfloor_mm": round(total_len(tray_segs), 2),
        "tray_overhead_mm": 0.0,
        "busway_underfloor_mm": round(total_len(busway_segs), 2),
        "busway_overhead_mm": 0.0,
        "chw_underfloor_mm": round(total_len(chw_segs), 2),
        "chw_overhead_mm": 0.0,
    }

    return {
        "min_tray_busway_sep_mm": round(min_tb_sep, 2),
        "tray_top_mm": round(tray_top, 2),
        "busway_top_mm": round(bus_top, 2),
        "chw_top_mm": round(chw_top, 2),
        "ceiling_sprinkler_to_tray_mm": round(Z_CEILING_DEFLECTOR - tray_top, 2),
        "ceiling_sprinkler_to_busway_mm": round(Z_CEILING_DEFLECTOR - bus_top, 2),
        "ceiling_sprinkler_to_chw_mm": round(Z_CEILING_DEFLECTOR - chw_top, 2),
        "inaisle_sprinkler_to_tray_mm": round(Z_INAISLE_DEFLECTOR - tray_top, 2),
        "inaisle_sprinkler_to_busway_mm": round(Z_INAISLE_DEFLECTOR - bus_top, 2),
        "inaisle_sprinkler_to_chw_mm": round(Z_INAISLE_DEFLECTOR - chw_top, 2),
        "pdu_chw_clearances_mm": pdu_chw_clearances,
        "lengths": lengths,
    }


# =============================================================================
# 4. IFC4 MODEL BUILDER (MILLIMETRE UNITS, METRE MATRIX TRANSLATIONS, 2D PROFILES)
# =============================================================================

def build_ifc(out_path):
    f = run("project.create_file", version="IFC4")
    project = run("root.create_entity", f, ifc_class="IfcProject", name="Meridian Data Center - Phase 1")
    run("unit.assign_unit", f, length={"is_metric": True, "raw": "MILLIMETERS"})

    model_ctx = run("context.add_context", f, context_type="Model")
    body_ctx = run(
        "context.add_context",
        f,
        context_type="Model",
        context_identifier="Body",
        target_view="MODEL_VIEW",
        parent=model_ctx,
    )

    site = run("root.create_entity", f, ifc_class="IfcSite", name="Meridian Site")
    building = run("root.create_entity", f, ifc_class="IfcBuilding", name="Data Center Building")
    storey = run("root.create_entity", f, ifc_class="IfcBuildingStorey", name="Data Hall 1")
    storey.Elevation = 0.0
    space = run("root.create_entity", f, ifc_class="IfcSpace", name="DH-01")
    space.LongName = "Data Hall 1"

    run("aggregate.assign_object", f, relating_object=project, products=[site])
    run("aggregate.assign_object", f, relating_object=site, products=[building])
    run("aggregate.assign_object", f, relating_object=building, products=[storey])
    run("aggregate.assign_object", f, relating_object=storey, products=[space])

    # Geometry helpers: inputs in mm -> placement translations & extrusion depth in metres (is_si=True),
    # 2D profile points & circle radius in project units (millimetres).
    def place_mm(product, x_mm, y_mm, z_mm, rot_z_deg=0.0):
        a = math.radians(rot_z_deg)
        ca, sa = math.cos(a), math.sin(a)
        m = np.array([
            [ca, -sa, 0.0, x_mm / 1000.0],
            [sa,  ca, 0.0, y_mm / 1000.0],
            [0.0, 0.0, 1.0, z_mm / 1000.0],
            [0.0, 0.0, 0.0, 1.0],
        ], dtype=float)
        run("geometry.edit_object_placement", f, product=product, matrix=m, is_si=True)

    def assign_polygon_extrusion(product, pts_xy_mm, depth_mm):
        pts = [f.createIfcCartesianPoint((float(x), float(y))) for x, y in list(pts_xy_mm) + [pts_xy_mm[0]]]
        prof = f.createIfcArbitraryClosedProfileDef("AREA", None, f.createIfcPolyline(pts))
        rep = run("geometry.add_profile_representation", f, context=body_ctx, profile=prof, depth=float(depth_mm) / 1000.0)
        run("geometry.assign_representation", f, product=product, representation=rep)

    def assign_centered_box(product, w_mm, d_mm, h_mm):
        hw, hd = w_mm / 2.0, d_mm / 2.0
        pts = [(-hw, -hd), (hw, -hd), (hw, hd), (-hw, hd)]
        assign_polygon_extrusion(product, pts, h_mm)

    def assign_cylinder_vertical(product, diameter_mm, height_mm):
        prof = f.createIfcCircleProfileDef("AREA", None, None, float(diameter_mm) / 2.0)
        rep = run("geometry.add_profile_representation", f, context=body_ctx, profile=prof, depth=float(height_mm) / 1000.0)
        run("geometry.assign_representation", f, product=product, representation=rep)

    def assign_rect_segment(product, p0_mm, p1_mm, width_mm, height_mm):
        """Extrude rectangular section (width horizontal perp to run, height vertical Z) from p0 to p1."""
        p0 = np.array(p0_mm, dtype=float) / 1000.0
        p1 = np.array(p1_mm, dtype=float) / 1000.0
        z_dir = p1 - p0
        length_m = float(np.linalg.norm(z_dir))
        z_dir /= length_m
        # For horizontal runs: local X = horizontal perp, local Y = world +Z
        if abs(z_dir[2]) < 0.99:
            y_dir = np.array([0.0, 0.0, 1.0])
            x_dir = np.cross(y_dir, z_dir)
            x_dir /= np.linalg.norm(x_dir)
            y_dir = np.cross(z_dir, x_dir)
        else:
            x_dir = np.array([1.0, 0.0, 0.0])
            y_dir = np.cross(z_dir, x_dir)
        m = np.eye(4, dtype=float)
        m[:3, 0], m[:3, 1], m[:3, 2], m[:3, 3] = x_dir, y_dir, z_dir, p0
        run("geometry.edit_object_placement", f, product=product, matrix=m, is_si=True)
        hw, hh = width_mm / 2.0, height_mm / 2.0
        pts = [(-hw, -hh), (hw, -hh), (hw, hh), (-hw, hh)]
        poly = f.createIfcPolyline([f.createIfcCartesianPoint((float(x), float(y))) for x, y in pts + [pts[0]]])
        prof = f.createIfcArbitraryClosedProfileDef("AREA", None, poly)
        rep = run("geometry.add_profile_representation", f, context=body_ctx, profile=prof, depth=length_m)
        run("geometry.assign_representation", f, product=product, representation=rep)

    def assign_round_segment(product, p0_mm, p1_mm, diameter_mm):
        """Extrude circular section from p0 to p1 along local +Z."""
        p0 = np.array(p0_mm, dtype=float) / 1000.0
        p1 = np.array(p1_mm, dtype=float) / 1000.0
        z_dir = p1 - p0
        length_m = float(np.linalg.norm(z_dir))
        z_dir /= length_m
        x_dir = np.cross([0.0, 0.0, 1.0], z_dir) if abs(z_dir[2]) < 0.99 else np.array([1.0, 0.0, 0.0])
        x_dir /= np.linalg.norm(x_dir)
        y_dir = np.cross(z_dir, x_dir)
        m = np.eye(4, dtype=float)
        m[:3, 0], m[:3, 1], m[:3, 2], m[:3, 3] = x_dir, y_dir, z_dir, p0
        run("geometry.edit_object_placement", f, product=product, matrix=m, is_si=True)
        prof = f.createIfcCircleProfileDef("AREA", None, None, float(diameter_mm) / 2.0)
        rep = run("geometry.add_profile_representation", f, context=body_ctx, profile=prof, depth=length_m)
        run("geometry.assign_representation", f, product=product, representation=rep)

    def add_pset(product, name, props):
        pset = run("pset.add_pset", f, product=product, name=name)
        run("pset.edit_pset", f, pset=pset, properties=props)

    contained_products = []

    # -------------------------------------------------------------------------
    # A. ACCESS FLOOR (35 mm panel, top at z = 0, L-shaped room outline)
    # -------------------------------------------------------------------------
    access_floor = run("root.create_entity", f, ifc_class="IfcSlab", name="AF-01", predefined_type="FLOOR")
    access_floor.ObjectType = "AccessFloor"
    place_mm(access_floor, 0.0, 0.0, -ACCESS_FLOOR_THK)
    assign_polygon_extrusion(access_floor, ROOM_POLYGON_MM, ACCESS_FLOOR_THK)
    add_pset(access_floor, "Pset_DCM_AccessFloor", {
        "Tag": "AF-01",
        "Thickness_mm": ACCESS_FLOOR_THK,
        "PlenumDepth_mm": 600.0,
        "TileSize_mm": 600.0,
        "TopElevation_mm": Z_FINISHED_FLOOR,
        "UnderPanelClearance_mm": UNDERFLOOR_PANEL_CLEAR,
    })
    contained_products.append(access_floor)

    # -------------------------------------------------------------------------
    # B. STRUCTURAL COLUMNS (8 columns, 600 x 600 mm, FF to +3050 mm soffit)
    # -------------------------------------------------------------------------
    for tag, grid_ref, cx, cy in STRUCTURAL_COLUMNS:
        col = run("root.create_entity", f, ifc_class="IfcColumn", name=tag, predefined_type="COLUMN")
        col.ObjectType = "Column"
        place_mm(col, cx, cy, Z_FINISHED_FLOOR)
        assign_centered_box(col, COLUMN_SIZE_MM, COLUMN_SIZE_MM, COLUMN_HEIGHT_MM)
        add_pset(col, "Pset_DCM_Column", {
            "Tag": tag,
            "GridRef": grid_ref,
            "Width_mm": COLUMN_SIZE_MM,
            "Depth_mm": COLUMN_SIZE_MM,
            "Height_mm": COLUMN_HEIGHT_MM,
            "CenterX_mm": cx,
            "CenterY_mm": cy,
        })
        contained_products.append(col)

    # -------------------------------------------------------------------------
    # C. CABINETS / RACKS (94 cabinets) AND IN-ROW CRAHS (12 units)
    # -------------------------------------------------------------------------
    racks, inrow_crahs, row_extents = build_rows_equipment()
    assert len(racks) == 94, f"Expected 94 racks, got {len(racks)}"
    assert len(inrow_crahs) == 12, f"Expected 12 in-row CRAHs, got {len(inrow_crahs)}"

    for r in racks:
        ent = run("root.create_entity", f, ifc_class="IfcFurniture", name=r["tag"], predefined_type="USERDEFINED")
        ent.ObjectType = "Rack"
        place_mm(ent, r["cx"], r["cy"], Z_FINISHED_FLOOR, rot_z_deg=r["rot_z"])
        assign_centered_box(ent, r["w"], r["d"], r["h"])
        add_pset(ent, "Pset_DCM_Rack", {
            "Tag": r["tag"],
            "Row": r["row"],
            "CabinetType": r["type"],
            "Width_mm": r["w"],
            "Depth_mm": r["d"],
            "Height_mm": r["h"],
            "RU": r["ru"],
            "FrontFacing": r["facing"],
            "Power_kW": 8.0,
            "Load_kg": 1363.0,
            "TileAddress": r["tile"],
        })
        contained_products.append(ent)

    # -------------------------------------------------------------------------
    # D. CRAH UNITS (4 perimeter + 12 in-row = 16 total)
    # -------------------------------------------------------------------------
    all_crahs = []
    for tag, tile, x0, y0, w, d, h, facing, rot_z in PERIMETER_CRAHS:
        all_crahs.append({
            "tag": tag, "row": "PERIMETER", "placement": "PERIMETER",
            "x0": x0, "y0": y0, "w": w, "d": d, "h": h,
            "cx": x0 + w / 2.0, "cy": y0 + d / 2.0,
            "facing": facing, "rot_z": rot_z, "tile": tile,
            "capacity_kw": 100.0, "airflow_m3h": 20000.0, "pipe_size": "DN100",
        })
    all_crahs.extend(inrow_crahs)

    for c in all_crahs:
        ent = run("root.create_entity", f, ifc_class="IfcUnitaryEquipment", name=c["tag"], predefined_type="AIRCONDITIONINGUNIT")
        ent.ObjectType = "CRAH"
        place_mm(ent, c["cx"], c["cy"], Z_FINISHED_FLOOR, rot_z_deg=c["rot_z"])
        assign_centered_box(ent, c["w"], c["d"], c["h"])
        add_pset(ent, "Pset_DCM_CRAH", {
            "Tag": c["tag"],
            "Placement": c["placement"],
            "Row": c["row"],
            "Width_mm": c["w"],
            "Depth_mm": c["d"],
            "Height_mm": c["h"],
            "Capacity_kW": c["capacity_kw"],
            "Airflow_m3h": c["airflow_m3h"],
            "FrontFacing": c["facing"],
            "PipeSize": c["pipe_size"],
            "TileAddress": c["tile"],
        })
        contained_products.append(ent)

    # -------------------------------------------------------------------------
    # E. PDUs (4 units, 762 x 813 x 1959 mm)
    # -------------------------------------------------------------------------
    tray_segs, busway_segs, chw_segs = build_mep_routes()
    ceiling_heads, in_aisle_heads = build_sprinkler_coords()
    diag = compute_diagnostics(tray_segs, busway_segs, chw_segs, ceiling_heads, in_aisle_heads)

    for tag, row, tile, x0, y0, w, d, h, facing, rot_z in PDUS:
        ent = run("root.create_entity", f, ifc_class="IfcElectricDistributionBoard", name=tag, predefined_type="DISTRIBUTIONBOARD")
        ent.ObjectType = "PDU"
        place_mm(ent, x0 + w / 2.0, y0 + d / 2.0, Z_FINISHED_FLOOR, rot_z_deg=rot_z)
        assign_centered_box(ent, w, d, h)
        add_pset(ent, "Pset_DCM_PDU", {
            "Tag": tag,
            "ServesRow": row,
            "Width_mm": w,
            "Depth_mm": d,
            "Height_mm": h,
            "Rating_kVA": 225.0,
            "FrontFacing": facing,
            "WorkingSpace_mm": 900.0,
            "DedicatedSpaceHeight_mm": 1800.0,
            "TileAddress": tile,
            "AchievedCHWVerticalClearance_mm": diag["pdu_chw_clearances_mm"][tag],
            "CHWInDedicatedSpaceAbovePDU": False,
        })
        contained_products.append(ent)

    # -------------------------------------------------------------------------
    # F. COLD-AISLE CONTAINMENT CAC-BC (4 roof panels + 4 end doors)
    # -------------------------------------------------------------------------
    cac_w = CAC_Y_MAX - CAC_Y_MIN
    cac_yc = (CAC_Y_MIN + CAC_Y_MAX) / 2.0
    for tag, x0, x1 in CAC_ROOF_PANELS:
        ent = run("root.create_entity", f, ifc_class="IfcCovering", name=tag, predefined_type="CEILING")
        ent.ObjectType = "ContainmentRoof"
        place_mm(ent, (x0 + x1) / 2.0, cac_yc, CAC_ROOF_Z0)
        assign_centered_box(ent, x1 - x0, cac_w, CAC_ROOF_THK)
        add_pset(ent, "Pset_DCM_Containment", {
            "Tag": "CAC-BC",
            "ComponentTag": tag,
            "ComponentType": "RoofPanel",
            "ContainsRows": "B/C",
            "RoofWidth_mm": cac_w,
            "RoofThickness_mm": CAC_ROOF_THK,
            "RoofUnderside_mm": 2000.0,
        })
        contained_products.append(ent)

    for tag, x0, x1 in CAC_END_DOORS:
        ent = run("root.create_entity", f, ifc_class="IfcDoor", name=tag, predefined_type="DOOR")
        ent.ObjectType = "ContainmentDoor"
        place_mm(ent, (x0 + x1) / 2.0, cac_yc, CAC_DOOR_Z0)
        assign_centered_box(ent, x1 - x0, cac_w, CAC_DOOR_H)
        add_pset(ent, "Pset_DCM_Containment", {
            "Tag": "CAC-BC",
            "ComponentTag": tag,
            "ComponentType": "EndDoor",
            "ContainsRows": "B/C",
            "DoorThickness_mm": CAC_DOOR_THK,
            "DoorWidth_mm": cac_w,
            "DoorHeight_mm": CAC_DOOR_H,
        })
        contained_products.append(ent)

    # -------------------------------------------------------------------------
    # G. SPRINKLER HEADS (94 ceiling + 10 in-aisle = 104 heads)
    # -------------------------------------------------------------------------
    fp_sys = run("system.add_system", f, ifc_class="IfcDistributionSystem")
    fp_sys.Name = "FP-1 Wet Pipe Sprinklers"
    fp_sys.PredefinedType = "FIREPROTECTION"
    fp_products = []

    for idx, (hx, hy) in enumerate(ceiling_heads, start=1):
        tag = f"SPK-C{idx:03d}"
        ent = run("root.create_entity", f, ifc_class="IfcFireSuppressionTerminal", name=tag, predefined_type="SPRINKLER")
        ent.ObjectType = "Sprinkler"
        place_mm(ent, hx, hy, Z_CEILING_DEFLECTOR)
        assign_cylinder_vertical(ent, 50.0, 25.4)
        add_pset(ent, "Pset_DCM_Sprinkler", {
            "Tag": tag,
            "MountType": "CEILING",
            "DeflectorElevation_mm": Z_CEILING_DEFLECTOR,
            "Standoff_mm": SPRINKLER_STANDOFF,
            "ClearanceToTray_mm": diag["ceiling_sprinkler_to_tray_mm"],
            "ClearanceToBusway_mm": diag["ceiling_sprinkler_to_busway_mm"],
            "ClearanceToCHW_mm": diag["ceiling_sprinkler_to_chw_mm"],
        })
        contained_products.append(ent)
        fp_products.append(ent)

    for idx, (hx, hy) in enumerate(in_aisle_heads, start=1):
        tag = f"SPK-A{idx:02d}"
        ent = run("root.create_entity", f, ifc_class="IfcFireSuppressionTerminal", name=tag, predefined_type="SPRINKLER")
        ent.ObjectType = "Sprinkler"
        place_mm(ent, hx, hy, Z_INAISLE_DEFLECTOR)
        assign_cylinder_vertical(ent, 50.0, 110.0)
        add_pset(ent, "Pset_DCM_Sprinkler", {
            "Tag": tag,
            "MountType": "IN_AISLE",
            "DeflectorElevation_mm": Z_INAISLE_DEFLECTOR,
            "Standoff_mm": SPRINKLER_STANDOFF,
            "ClearanceToTray_mm": diag["inaisle_sprinkler_to_tray_mm"],
            "ClearanceToBusway_mm": diag["inaisle_sprinkler_to_busway_mm"],
            "ClearanceToCHW_mm": diag["inaisle_sprinkler_to_chw_mm"],
        })
        contained_products.append(ent)
        fp_products.append(ent)

    run("system.assign_system", f, products=fp_products, system=fp_sys)

    # -------------------------------------------------------------------------
    # H. ROUTED MEP SERVICES (CT-1 TRAY, BW-1 BUSWAY, CHW-1 CHILLED WATER)
    # -------------------------------------------------------------------------
    tray_sys = run("system.add_system", f, ifc_class="IfcDistributionSystem")
    tray_sys.Name = "CT-1 Telecom Cable Tray"
    tray_sys.PredefinedType = "DATA"
    tray_products = []
    for tag, p0, p1, role in tray_segs:
        ent = run("root.create_entity", f, ifc_class="IfcCableCarrierSegment", name=tag, predefined_type="CABLELADDERSEGMENT")
        ent.ObjectType = "CableTray"
        assign_rect_segment(ent, p0, p1, TRAY_W, TRAY_H)
        add_pset(ent, "Pset_DCM_CableTray", {
            "Tag": tag,
            "System": "CT-1",
            "Service": "TELECOM",
            "Role": role,
            "Width_mm": TRAY_W,
            "Height_mm": TRAY_H,
            "NominalWidth_mm": 610.0,
            "Length_mm": round(math.dist(p0, p1), 2),
            "CenterElevation_mm": p0[2],
            "Zone": "UNDERFLOOR_PLENUM",
            "MinBuswaySeparation_mm": diag["min_tray_busway_sep_mm"],
        })
        contained_products.append(ent)
        tray_products.append(ent)
    run("system.assign_system", f, products=tray_products, system=tray_sys)

    bus_sys = run("system.add_system", f, ifc_class="IfcDistributionSystem")
    bus_sys.Name = "BW-1 Power Busway"
    bus_sys.PredefinedType = "ELECTRICAL"
    bus_products = []
    for tag, p0, p1, role in busway_segs:
        ent = run("root.create_entity", f, ifc_class="IfcCableSegment", name=tag, predefined_type="BUSBARSEGMENT")
        ent.ObjectType = "Busway"
        assign_rect_segment(ent, p0, p1, BUSWAY_W, BUSWAY_H)
        add_pset(ent, "Pset_DCM_Busway", {
            "Tag": tag,
            "System": "BW-1",
            "Service": "POWER",
            "Role": role,
            "Width_mm": BUSWAY_W,
            "Height_mm": BUSWAY_H,
            "MaxSupportSpacing_mm": BUSWAY_MAX_SUPPORT_MM,
            "AchievedSupportSpacing_mm": 1400.0,
            "Length_mm": round(math.dist(p0, p1), 2),
            "CenterElevation_mm": p0[2],
            "Zone": "UNDERFLOOR_PLENUM",
            "MinTraySeparation_mm": diag["min_tray_busway_sep_mm"],
        })
        contained_products.append(ent)
        bus_products.append(ent)
    run("system.assign_system", f, products=bus_products, system=bus_sys)

    chw_sys = run("system.add_system", f, ifc_class="IfcDistributionSystem")
    chw_sys.Name = "CHW-1 Chilled Water"
    chw_sys.PredefinedType = "CHILLEDWATER"
    chw_products = []
    for tag, p0, p1, role in chw_segs:
        ent = run("root.create_entity", f, ifc_class="IfcPipeSegment", name=tag, predefined_type="RIGIDSEGMENT")
        ent.ObjectType = "ChilledWaterPipe"
        assign_round_segment(ent, p0, p1, CHW_INS_OD)
        add_pset(ent, "Pset_DCM_Pipe", {
            "Tag": tag,
            "System": "CHW-1",
            "Service": "CHILLED_WATER",
            "Role": role,
            "NominalDiameter_mm": 100.0,
            "BareOD_mm": CHW_BARE_OD,
            "InsulationThickness_mm": CHW_INS_THK,
            "InsulatedOD_mm": CHW_INS_OD,
            "Length_mm": round(math.dist(p0, p1), 2),
            "CenterElevation_mm": p0[2],
            "Zone": "UNDERFLOOR_PLENUM",
        })
        contained_products.append(ent)
        chw_products.append(ent)
    run("system.assign_system", f, products=chw_products, system=chw_sys)

    # -------------------------------------------------------------------------
    # I. DIAGNOSTIC #4: BUSWAY SUPPORTS (1400 mm centres <= 1500 mm E-101 limit)
    #    Positioned at z in [-252, -217] mm (5 mm clear below busway bottom -212 mm,
    #    153.85 mm clear above CHW insulated top -405.85 mm -> ZERO clashes!)
    # -------------------------------------------------------------------------
    sup_idx = 0
    for seg_tag, p0, p1, _ in busway_segs:
        L = math.dist(p0, p1)
        n_spans = max(1, int(math.ceil(L / 1400.0)))
        for k in range(1, n_spans + 1):
            t = (k - 0.5) / n_spans
            sx = p0[0] + t * (p1[0] - p0[0])
            sy = p0[1] + t * (p1[1] - p0[1])
            sup_idx += 1
            tag = f"BW-SUP-{sup_idx:03d}"
            ent = run("root.create_entity", f, ifc_class="IfcBuildingElementProxy", name=tag, predefined_type="USERDEFINED")
            ent.ObjectType = "BuswaySupport"
            place_mm(ent, sx, sy, -252.0)
            assign_centered_box(ent, 80.0, 80.0, 35.0)
            add_pset(ent, "Pset_DCM_Support", {
                "Tag": tag,
                "SupportedService": "BW-1",
                "ParentSegment": seg_tag,
                "MaxAllowedSpacing_mm": BUSWAY_MAX_SUPPORT_MM,
                "DesignSpacing_mm": round(L / n_spans, 1),
            })
            contained_products.append(ent)

    # -------------------------------------------------------------------------
    # J. DIAGNOSTIC #5: SERVICE DROPS / TERMINATIONS (strictly clash-free >= 10 mm clear)
    # -------------------------------------------------------------------------
    # CHW tap/drop tees toward all 16 CRAHs (side-mounted 10 mm clear of pipe outer face, z in [-520, -460])
    chw_drop_targets = [
        ("CHW-DROP-01", "CRAH-01", 2300.0, 1900.0 - CHW_INS_OD / 2.0 - 40.0),
        ("CHW-DROP-02", "CRAH-02", 9600.0, 1900.0 - CHW_INS_OD / 2.0 - 40.0),
        ("CHW-DROP-03", "CRAH-03", 17400.0, 1900.0 - CHW_INS_OD / 2.0 - 40.0),
        ("CHW-DROP-04", "CRAH-04", 24400.0, 1900.0 - CHW_INS_OD / 2.0 - 40.0),
        ("CHW-DROP-A01", "CRAH-A01", 4500.0, 4500.0 - CHW_INS_OD / 2.0 - 40.0),
        ("CHW-DROP-A02", "CRAH-A02", 10700.0, 4500.0 - CHW_INS_OD / 2.0 - 40.0),
        ("CHW-DROP-A03", "CRAH-A03", 17700.0, 4500.0 - CHW_INS_OD / 2.0 - 40.0),
        ("CHW-DROP-B01", "CRAH-B01", 4500.0, 4500.0 + CHW_INS_OD / 2.0 + 40.0),
        ("CHW-DROP-B02", "CRAH-B02", 10900.0, 4500.0 + CHW_INS_OD / 2.0 + 40.0),
        ("CHW-DROP-B03", "CRAH-B03", 17700.0, 4500.0 + CHW_INS_OD / 2.0 + 40.0),
        ("CHW-DROP-C01", "CRAH-C01", 4500.0, 9900.0 - CHW_INS_OD / 2.0 - 40.0),
        ("CHW-DROP-C02", "CRAH-C02", 9300.0, 9900.0 - CHW_INS_OD / 2.0 - 40.0),
        ("CHW-DROP-C03", "CRAH-C03", 17900.0, 9900.0 - CHW_INS_OD / 2.0 - 40.0),
        ("CHW-DROP-D01", "CRAH-D01", 5100.0, 9900.0 + CHW_INS_OD / 2.0 + 40.0),
        ("CHW-DROP-D02", "CRAH-D02", 10900.0, 9900.0 + CHW_INS_OD / 2.0 + 40.0),
        ("CHW-DROP-D03", "CRAH-D03", 18300.0, 9900.0 + CHW_INS_OD / 2.0 + 40.0),
    ]
    for dtag, target, dx, dy in chw_drop_targets:
        ent = run("root.create_entity", f, ifc_class="IfcBuildingElementProxy", name=dtag, predefined_type="USERDEFINED")
        ent.ObjectType = "ChwDrop"
        place_mm(ent, dx, dy, Z_CHW_C - 30.0)
        assign_centered_box(ent, 60.0, 60.0, 60.0)
        add_pset(ent, "Pset_DCM_Termination", {
            "Tag": dtag, "Service": "CHW-1", "TargetEquipment": target, "Type": "Drop",
        })
        contained_products.append(ent)

    # Busway tap-off boxes (4 rows, 2 taps per row = 8 taps, north side of busway at y + bw/2 + 40 -> 500+ mm clear of tray)
    bw_drops = [
        ("BW-TAP-A1", "Row A West", 6000.0, 5050.0 + BUSWAY_W / 2.0 + 40.0),
        ("BW-TAP-A2", "Row A East", 16000.0, 5050.0 + BUSWAY_W / 2.0 + 40.0),
        ("BW-TAP-B1", "Row B West", 6600.0, 5050.0 + BUSWAY_W / 2.0 + 40.0),
        ("BW-TAP-B2", "Row B East", 16600.0, 5050.0 + BUSWAY_W / 2.0 + 40.0),
        ("BW-TAP-C1", "Row C West", 6000.0, 10450.0 + BUSWAY_W / 2.0 + 40.0),
        ("BW-TAP-C2", "Row C East", 16000.0, 10450.0 + BUSWAY_W / 2.0 + 40.0),
        ("BW-TAP-D1", "Row D West", 6600.0, 10450.0 + BUSWAY_W / 2.0 + 40.0),
        ("BW-TAP-D2", "Row D East", 16600.0, 10450.0 + BUSWAY_W / 2.0 + 40.0),
    ]
    for dtag, target, dx, dy in bw_drops:
        ent = run("root.create_entity", f, ifc_class="IfcBuildingElementProxy", name=dtag, predefined_type="USERDEFINED")
        ent.ObjectType = "BuswayTap"
        place_mm(ent, dx, dy, Z_BUSWAY_C - 30.0)
        assign_centered_box(ent, 60.0, 60.0, 60.0)
        add_pset(ent, "Pset_DCM_Termination", {
            "Tag": dtag, "Service": "BW-1", "TargetEquipment": target, "Type": "Tap",
        })
        contained_products.append(ent)

    # Telecom tray drop-outs (4 rows, 2 drops per row = 8 drops, south side of tray at y - tw/2 - 40 -> away from busway)
    ct_drops = [
        ("CT-DROP-A1", "Row A West", 6000.0, 4150.0 - TRAY_W / 2.0 - 40.0),
        ("CT-DROP-A2", "Row A East", 16000.0, 4150.0 - TRAY_W / 2.0 - 40.0),
        ("CT-DROP-B1", "Row B West", 6600.0, 4150.0 - TRAY_W / 2.0 - 40.0),
        ("CT-DROP-B2", "Row B East", 16600.0, 4150.0 - TRAY_W / 2.0 - 40.0),
        ("CT-DROP-C1", "Row C West", 6000.0, 9450.0 - TRAY_W / 2.0 - 40.0),
        ("CT-DROP-C2", "Row C East", 16000.0, 9450.0 - TRAY_W / 2.0 - 40.0),
        ("CT-DROP-D1", "Row D West", 6600.0, 9450.0 - TRAY_W / 2.0 - 40.0),
        ("CT-DROP-D2", "Row D East", 16600.0, 9450.0 - TRAY_W / 2.0 - 40.0),
    ]
    for dtag, target, dx, dy in ct_drops:
        ent = run("root.create_entity", f, ifc_class="IfcBuildingElementProxy", name=dtag, predefined_type="USERDEFINED")
        ent.ObjectType = "TrayDrop"
        place_mm(ent, dx, dy, Z_TRAY_C - 30.0)
        assign_centered_box(ent, 60.0, 60.0, 60.0)
        add_pset(ent, "Pset_DCM_Termination", {
            "Tag": dtag, "Service": "CT-1", "TargetEquipment": target, "Type": "Drop",
        })
        contained_products.append(ent)

    # Summary Pset on Space for global diagnostics
    add_pset(space, "Pset_DCM_Hall", {
        "HallId": "hall_seed005_d100",
        "RackCount": len(racks),
        "CrahCount": len(all_crahs),
        "PduCount": len(PDUS),
        "ColumnCount": len(STRUCTURAL_COLUMNS),
        "SprinklerCount": len(ceiling_heads) + len(in_aisle_heads),
        "MinTrayBuswaySeparation_mm": diag["min_tray_busway_sep_mm"],
        "TrayUnderfloorLength_mm": diag["lengths"]["tray_underfloor_mm"],
        "TrayOverheadLength_mm": diag["lengths"]["tray_overhead_mm"],
        "BuswayUnderfloorLength_mm": diag["lengths"]["busway_underfloor_mm"],
        "BuswayOverheadLength_mm": diag["lengths"]["busway_overhead_mm"],
        "ChwUnderfloorLength_mm": diag["lengths"]["chw_underfloor_mm"],
        "ChwOverheadLength_mm": diag["lengths"]["chw_overhead_mm"],
        "RoutingZone": "UNDERFLOOR_PLENUM_ONLY",
    })

    # Assign all products to storey container
    run("spatial.assign_container", f, relating_structure=storey, products=contained_products)

    os.makedirs(os.path.dirname(os.path.abspath(out_path)), exist_ok=True)
    f.write(out_path)
    return diag


def write_reconciliation_log(out_ifc_path, diag):
    """Write Diagnostic #6: drawing-note reconciliation log next to the IFC."""
    rec_path = os.path.join(os.path.dirname(os.path.abspath(out_ifc_path)), "reconciliation.json")
    entries = [
        {
            "sheet": "A-101",
            "note": "Room envelope 27000 x 24000 mm with 8400 x 8400 mm NE cutout; 600 mm floor-tile grid",
            "value_mm": "27000 x 24000 (cutout 8400 x 8400), tile 600",
            "application": "Applied to L-shaped access-floor slab and SW tile-address setout for all 94 racks, 16 CRAHs, and 4 PDUs.",
        },
        {
            "sheet": "A-101",
            "note": "Structural grid at 7050 mm from SW corner, 7200 mm pitch (150 mm offset from 600 mm tile grid)",
            "value_mm": "7050 origin, 7200 pitch, 600 x 600 columns",
            "application": "8 columns placed at (A..C, 1..3) excluding (C,3) in cutout; omitted 2-600 bays in Rows B and C per A-601; CAC-BC roof panels split with 5 mm clearance around COL-A1 and COL-B1.",
        },
        {
            "sheet": "A-101",
            "note": "Cross-aisle re-registers all cabinet rows (1200 mm min clear; common East edge at x=12600 mm)",
            "value_mm": "East edge x=12600, min clear 1400 mm (Row D)",
            "application": "Applied per A-601 bay sequences; containment CAC-BC stops and restarts at cross-aisle with end doors on both sides.",
        },
        {
            "sheet": "A-101 / E-101",
            "note": "PDU front flush with served row front face; 900 mm NEC 110.26(A) working space at PDU front",
            "value_mm": "762 x 813 x 1959; 900 working space",
            "application": "PDU-01..04 placed 1800 mm east of each row end with front faces flush with Rows A..D; working spaces kept completely clear.",
        },
        {
            "sheet": "A-301 / A-602",
            "note": "Ceiling slab soffit +3050 mm; ceiling sprinkler deflector 25.4 mm below soffit (+3024.6 mm); 460 mm standoff below deflector",
            "value_mm": "soffit +3050, deflector +3024.6, standoff 460 -> +2564.6",
            "application": "Enforced. Because +2564.6 mm falls below the +2600 mm ANSI/TIA-942 minimum clear height (A-602 Detail 4: NO OVERHEAD PATHWAY ZONE), all three services are routed in the 545 mm under-floor plenum.",
        },
        {
            "sheet": "A-301 / A-602",
            "note": "Minimum clear height 2600 mm per ANSI/TIA-942; nothing routed below 2600 mm above finished floor",
            "value_mm": 2600.0,
            "application": "Enforced strictly: 0 mm of overhead routing enters [0, 2600] mm clear-height band.",
        },
        {
            "sheet": "A-301 / A-602",
            "note": "Access floor 35 mm panel (top at 0, underside at -35 mm); structural slab top -600 mm; 20 mm clear under floor panel (ANSI/TIA-942-B 8.6.2)",
            "value_mm": "panel 35, plenum 565, usable pathway zone 545 (-600 to -55)",
            "application": "Applied: CT-1 top at -60 mm (25 mm clear), BW-1 top at -65 mm (30 mm clear), CHW-1 insulated bottom at -574.15 mm (25.85 mm above slab).",
        },
        {
            "sheet": "A-301 / A-602",
            "note": "Cold-aisle containment CAC-BC: 4 roof panels 1530 W x 55.5 THK at +2000 underside; 4 end doors 60 x 2055.5; in-aisle heads at +1890 (110 below roof)",
            "value_mm": "roof 1530 x 55.5 at +2000; doors 60 x 2055.5; in-aisle deflector +1890",
            "application": "Applied verbatim with 0.5 mm roof vertical clearance above cabinets and 2 mm door horizontal clearance; 10 in-aisle heads placed at +1890 mm under roof panels.",
        },
        {
            "sheet": "A-601",
            "note": "94 cabinets (44 C1, 44 C2, 2 N1, 4 N2; height 2000 mm, 42U), 4 perimeter CRAHs (1200x900x2000), 12 in-row CRAHs (600x1200 or 600x1070 x 2000)",
            "value_mm": "94 racks, 16 CRAHs, 4 PDUs",
            "application": "Rebuilt exact counts, footprints, tile addresses, and facing rotations about footprint centres.",
        },
        {
            "sheet": "E-101 / A-602",
            "note": "Busway BW-1 section 128 W x 147 H; support spacing 1500 mm max per NFPA 70 Art. 368",
            "value_mm": "128 x 147; 1500 max support spacing",
            "application": "Applied: Busway modelled at 128 x 147 mm; BuswaySupport proxy elements placed at <= 1400 mm centres along every busway segment.",
        },
        {
            "sheet": "E-101 / A-602",
            "note": "Telecom cable tray CT-1 section 683 W x 127 H (610 nominal ladder); 300 mm clear from power busway on >= 1 axis (ANSI/TIA-942 7.3.1 Table 2)",
            "value_mm": "683 x 127; 300 min separation",
            "application": f"Applied via planar non-crossing under-floor topology: achieved minimum tray-to-busway separation = {diag['min_tray_busway_sep_mm']} mm (>= 300 mm everywhere).",
        },
        {
            "sheet": "E-101 / M-101",
            "note": "1800 mm dedicated electrical space above each PDU (NFPA 70 110.26(E)); no piping permitted",
            "value_mm": 1800.0,
            "application": "Enforced: CHW routes entirely in under-floor plenum (z = -490 mm), never entering dedicated space above any PDU.",
        },
        {
            "sheet": "M-101 / A-602",
            "note": "CHW entry at West wall y=12470 mm; DN100 steel pipe bare OD 114.3 mm, 25.4 mm min insulation, ASTM C585 jacket OD 168.3 mm coordinated for clash",
            "value_mm": "entry y=12470; bare OD 114.3; insulated OD 168.3",
            "application": "Applied: CHW modelled at coordinated insulated OD 168.3 mm from (150, 12470, -490), serving all 4 rows (>= 85% length) and within 2500 mm of all 16 CRAHs.",
        },
        {
            "sheet": "F-101",
            "note": "94 ceiling heads (2500 x 2500 typ, 1250 from walls, relocated clear of 1500 column keep-out) + 10 in-aisle heads under CAC-BC roof; 460 mm clear below deflectors; no sprinklers below access floor",
            "value_mm": "104 heads total; 460 standoff; 4600 max spacing; 20.9 m2 max area",
            "application": f"Applied: all 104 heads modelled at drawn positions. Achieved vertical clearances to services: ceiling >= {diag['ceiling_sprinkler_to_tray_mm']} mm, in-aisle >= {diag['inaisle_sprinkler_to_tray_mm']} mm.",
        },
    ]
    payload = {
        "hall": "hall_seed005_d100",
        "project": "Meridian Data Center - Phase 1, Data Hall 1",
        "routing_strategy": "Under-floor plenum (z in [-574.15, -60.0] mm) per A-602 Detail 4 vertical budget",
        "diagnostics": diag,
        "reconciled_notes": entries,
    }
    with open(rec_path, "w", encoding="utf-8") as fh:
        json.dump(payload, fh, indent=2)


def main():
    default_out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "model.ifc")
    out_path = sys.argv[1] if len(sys.argv) > 1 else default_out
    diag = build_ifc(out_path)
    write_reconciliation_log(out_path, diag)
    print(f"Wrote IFC4 model: {out_path}")
    print(f"Diagnostics: {json.dumps(diag)}")


if __name__ == "__main__":
    main()
