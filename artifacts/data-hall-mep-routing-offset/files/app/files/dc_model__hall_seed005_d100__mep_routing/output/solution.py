"""Coordinated IFC4 BIM model & clash-free MEP routing for dc_model hall_seed005_d100.

Meridian Data Center — Phase 1 — Data Hall 1 (Project No. MDC-2026-014).
All architectural, structural, equipment, fire-protection, and service-entry data
were extracted from the seven-sheet drawing set (A-101, A-301, A-601, A-602,
M-101, E-101, F-101) and baked into this script as literals.

Usage:
    python3 output/solution.py [OUT_IFC_PATH]
Default output: output/model.ifc (plus sibling reconciliation.json).
"""

from __future__ import annotations

import json
import math
import os
import sys
import uuid
from pathlib import Path

import ifcopenshell
import ifcopenshell.api
import ifcopenshell.guid
import numpy as np

# ---------------------------------------------------------------------------
# Deterministic GUID helper (reproducible across runs)
# ---------------------------------------------------------------------------
_GUID_NS = uuid.UUID("7f3b9c12-4e21-4a8e-9b10-dc005d100001")


def det_guid(key: str) -> str:
    return ifcopenshell.guid.compress(uuid.uuid5(_GUID_NS, key).hex)


def set_guid(entity, key: str) -> None:
    entity.GlobalId = det_guid(key)


# ---------------------------------------------------------------------------
# Baked-in hall geometry & schedules (all linear dimensions in millimetres)
# ---------------------------------------------------------------------------

# Room outline (A-101): 27000 x 24000 mm with 8400 x 8400 mm NE notch ("NO SLAB")
ROOM_POLYGON_MM = [
    (0.0, 0.0),
    (27000.0, 0.0),
    (27000.0, 15600.0),
    (18600.0, 15600.0),
    (18600.0, 24000.0),
    (0.0, 24000.0),
]

# Vertical datums (A-301, A-602)
Z_FINISHED_FLOOR = 0.0
Z_PANEL_THK = 35.0
Z_PANEL_UNDERSIDE = -35.0
Z_UNDER_PANEL_CLEAR = 20.0          # ANSI/TIA-942-B 8.6.2 -> Z <= -55 mm
Z_STRUCT_SLAB_TOP = -600.0
Z_CEILING_SOFFIT = 3050.0
Z_MIN_CLEAR_HEIGHT = 2600.0         # ANSI/TIA-942
Z_SPRINKLER_DEFLECTOR = 3050.0 - 25.4  # 3024.6 mm (25.4 mm below soffit)
SPRINKLER_STANDOFF = 460.0
Z_IN_AISLE_DEFLECTOR = 1890.0       # 110 mm below containment roof underside (+2000)

# Structural columns (A-101, A-301, F-101 Detail 2):
# 7200 mm structural grid offset 150 mm from 600 mm tile grid -> 7050, 14250, 21450.
# 600 x 600 mm columns, running from finished floor (0) to soffit (+3050).
# Grid C3 (21450, 21450) lies outside the L-shaped room (NE notch).
COLUMN_SIZE_MM = 600.0
COLUMNS_DATA = [
    ("COL-A1", "A1", 7050.0, 7050.0),
    ("COL-B1", "B1", 14250.0, 7050.0),
    ("COL-C1", "C1", 21450.0, 7050.0),
    ("COL-A2", "A2", 7050.0, 14250.0),
    ("COL-B2", "B2", 14250.0, 14250.0),
    ("COL-C2", "C2", 21450.0, 14250.0),
    ("COL-A3", "A3", 7050.0, 21450.0),
    ("COL-B3", "B3", 14250.0, 21450.0),
]

# Cabinet & In-Row CRAH Bay Sequences (A-101, A-601, M-101)
# Cross-aisle common East edge = 12600 mm (tile V, 1200 mm clear East of max West end 11200,
# snapped to 600 mm floor tile grid -> matches ALL FOUR LAST TILE values on A-601 & 20400 overall).
CROSS_AISLE_EAST_X = 12600.0
ROW_START_X = 1800.0  # Tile column D (0-based index 3 -> 1800 mm; West service strip = 0..1800)

CABINET_TYPES = {
    "C1": ("Server Cabinet, 600 Wide", 600.0, 1200.0),
    "C2": ("Server Cabinet, 600 Wide, Shallow", 600.0, 1070.0),
    "N1": ("Distributor Cabinet, 800 Wide", 800.0, 1200.0),
    "N2": ("Distributor Cabinet, 800 Wide, Shallow", 800.0, 1070.0),
}

# (row_id, y_sw, depth_mm, y_centerline, facing, bay_sequence)
ROW_SPECS = [
    ("A", 2400.0, 1200.0, 3000.0, "SOUTH",
     "4C1·CU·4C1·N1·4C1·CU·CA·7C1·SP·CU·6C1"),
    ("B", 5400.0, 1070.0, 5935.0, "NORTH",
     "4C2·CU·3C2·2-600·2C2·2N2·CU·CA·2C2·2-600·3C2·CU·SP·5C2·2-600"),
    ("C", 7800.0, 1200.0, 8400.0, "SOUTH",
     "4C1·CU·3C1·2-600·2C1·CU·2C1·CA·N1·2-600·4C1·SP·CU·4C1·2-600"),
    ("D", 10800.0, 1070.0, 11335.0, "NORTH",
     "5C2·CU·3C2·2N2·3C2·CU·CA·8C2·SP·CU·6C2"),
]

# Perimeter CRAH Gallery (A-101, A-601, M-101):
# 1200 W x 900 D x 2000 H, front faces NORTH (+Y), 100 kW, 20000 m3/h, DN100
PERIMETER_CRAHS = [
    ("CRAH-01", "B01", 600.0, 0.0, 1200.0, 900.0, 2000.0, "NORTH"),
    ("CRAH-02", "P01", 9000.0, 0.0, 1200.0, 900.0, 2000.0, "NORTH"),
    ("CRAH-03", "AC01", 16800.0, 0.0, 1200.0, 900.0, 2000.0, "NORTH"),
    ("CRAH-04", "AQ01", 25200.0, 0.0, 1200.0, 900.0, 2000.0, "NORTH"),
]

# Power Distribution Units (A-101 Note 8, A-601, E-101):
# 762 W x 813 D x 1959 H, 225 kVA, front flush with served row front face,
# set 1800 mm East of each row's last installed cabinet (matching tiles AN05/AM10/AL14/AO19).
PDUS_DATA = [
    ("PDU-01", "A", "AN05", 23400.0, 2400.0, 762.0, 813.0, 1959.0, "SOUTH"),
    ("PDU-02", "B", "AM10", 22800.0, 5657.0, 762.0, 813.0, 1959.0, "NORTH"),
    ("PDU-03", "C", "AL14", 22400.0, 7800.0, 762.0, 813.0, 1959.0, "SOUTH"),
    ("PDU-04", "D", "AO19", 24000.0, 11057.0, 762.0, 813.0, 1959.0, "NORTH"),
]

# Cold-Aisle Containment CAC-BC (A-101 Note 5 & Detail 2, A-301 Detail 3, A-602):
# Cold aisle between Row B (north face Y=6470) and Row C (south face Y=7800), center Y=7135.
# 4 roof panels: width 1530 (Y=[6370, 7900]), thk 55.5 (Z=[2000, 2055.5]), split cleanly
# at columns A1 [6750, 7350], B1 [13950, 14550] and cross-aisle [11400, 12600].
# 4 end doors: thk 60, width 1530 (Y=[6370, 7900]), height 2055.5 (Z=[0, 2055.5]),
# placed flush outside each enclosed aisle end (zero clash with racks, roofs, or columns).
CAC_Y_MIN = 6370.0
CAC_Y_MAX = 7900.0
CAC_ROOF_Z_MIN = 2000.0
CAC_ROOF_THK = 55.5
CAC_DOOR_THK = 60.0
CAC_DOOR_H = 2055.5

CAC_ROOF_PANELS = [
    ("CAC-BC-Roof-01", 1800.0, 6750.0),
    ("CAC-BC-Roof-02", 7350.0, 11400.0),
    ("CAC-BC-Roof-03", 12600.0, 13950.0),
    ("CAC-BC-Roof-04", 14550.0, 21000.0),
]

CAC_END_DOORS = [
    ("CAC-BC-Door-01", 1740.0, 1800.0),
    ("CAC-BC-Door-02", 11400.0, 11460.0),
    ("CAC-BC-Door-03", 12540.0, 12600.0),
    ("CAC-BC-Door-04", 21000.0, 21060.0),
]

# Sprinkler Heads (F-101, A-301): 94 ceiling heads + 10 in-aisle heads = 104 total
SPRINKLER_RADIUS_MM = 25.0


def build_sprinkler_lists():
    ceiling = []
    # Rows Y = 1250, 3750, 6250, 8750, 11250: 11 heads each (55)
    for y in (1250.0, 3750.0, 6250.0, 8750.0, 11250.0):
        for i in range(11):
            ceiling.append((1250.0 + 2500.0 * i, y))
    # Row Y = 13750 / 14350 (adjusted to notch wall Y=15600-1250=14350, and relocated
    # at X=21250 back to Y=13750 to clear column C2 at (21450, 14250)): 11 heads
    for x in (1250.0, 3750.0, 6250.0, 8750.0, 11250.0, 13750.0, 16250.0, 21250.0):
        ceiling.append((x, 13750.0))
    for x in (18750.0, 23750.0, 26250.0):
        ceiling.append((x, 14350.0))
    # Rows Y = 16250, 18750, 21250, 23750 (West of notch X=18600; last column shifted
    # to X=18600-1250=17350): 4 x 7 = 28 heads
    for y in (16250.0, 18750.0, 21250.0, 23750.0):
        for x in (1250.0, 3750.0, 6250.0, 8750.0, 11250.0, 13750.0, 17350.0):
            ceiling.append((x, y))
    ceiling.sort(key=lambda p: (p[1], p[0]))
    assert len(ceiling) == 94

    # 10 in-aisle heads centered under the 4 CAC-BC roof panels (Y = 7135.0, Z = 1890.0)
    in_aisle_xs = [
        2300.0, 4275.0, 6250.0,             # Panel 1 [1800, 6750]
        7850.0, 10900.0,                    # Panel 2 [7350, 11400]
        13275.0,                            # Panel 3 [12600, 13950]
        15050.0, 16866.7, 18683.3, 20500.0, # Panel 4 [14550, 21000]
    ]
    in_aisle = [(x, 7135.0) for x in in_aisle_xs]
    assert len(in_aisle) == 10
    return ceiling, in_aisle


# Service entry point (E-101, M-101)
SERVICE_ENTRY_XY = (0.0, 12470.0)

# Pathway section dimensions (A-602, E-101, M-101)
TRAY_W, TRAY_H = 683.0, 127.0       # CT-1: 683 W x 127 H outside (610 nominal ladder)
BUSWAY_W, BUSWAY_H = 128.0, 147.0   # BW-1: 128 W x 147 H, support @ 1500 mm max
CHW_BARE_OD = 114.3                 # CHW-1: DN100 (NPS 4) bare OD
CHW_INSUL_THK = 25.4                # 25.4 mm min insulation
CHW_INSUL_OD = 168.3                # ASTM C585 jacketed OD coordinated for clash (M-101 Note 4)
CHW_R = CHW_INSUL_OD / 2.0          # 84.15 mm

# Under-floor plenum Z-tier assignments (A-602 Detail 4: NO overhead pathway zone
# because deflector +3024.6 - 460 standoff = +2564.6 < 2600 min clear height;
# under-floor pathway zone = 545 mm from -600 slab top to -55 clear under panel):
Z_TRAY = -128.5    # Z in [-192.0, -65.0]  -> 30.0 mm clear below -35 panel (>= 20 mm req)
Z_BUSWAY = -278.5  # Z in [-352.0, -205.0] -> 13.0 mm below tray bottom; also >= 344.5 mm XY sep
Z_CHW = -485.0     # Z in [-569.15, -400.85] -> 48.85 mm below busway, 30.85 mm above -600 slab
                   # Even if externally padded +25.4 mm: [-594.55, -375.45], still clear of slab & busway!

# Small nominal contact overlap at same-service flush butt-joints so tessellated solids
# make positive contact (connected even at 0 mm gap tolerance) while staying far below
# the 2.0 mm hard-clash threshold (0.05 mm rect; 0.80 mm pipe covers 0.493 mm chord inset).
JOINT_OV_RECT = 0.05
JOINT_OV_PIPE = 0.80


# ---------------------------------------------------------------------------
# Coordinate & tile-address helpers
# ---------------------------------------------------------------------------
def tile_address(x_mm: float, y_mm: float) -> str:
    """Return 1-based Excel-style access-floor tile address of SW corner (600 mm grid)."""
    col_idx = int(math.floor((x_mm + 1e-6) / 600.0)) + 1
    row_idx = int(math.floor((y_mm + 1e-6) / 600.0)) + 1
    letters = ""
    n = col_idx
    while n > 0:
        n, rem = divmod(n - 1, 26)
        letters = chr(ord("A") + rem) + letters
    return f"{letters}{row_idx:02d}"


def expand_rows():
    """Expand A-601 bay sequences into exact cabinets (94) and in-row CRAHs (12)."""
    racks = []
    inrow_crahs = []
    row_extents = {}
    bay_widths = {"C1": 600.0, "C2": 600.0, "N1": 800.0, "N2": 800.0, "CU": 600.0, "SP": 600.0}

    for row_id, y_sw, depth, y_cl, facing, seq in ROW_SPECS:
        x = ROW_START_X
        cab_num = 0
        crah_num = 0
        x_min_inst = None
        x_max_inst = None
        for tok in seq.split("·"):
            if tok == "CA":
                x = CROSS_AISLE_EAST_X
                continue
            if "-" in tok:
                cnt_s, w_s = tok.split("-")
                x += int(cnt_s) * float(w_s)
                continue
            if tok in ("CU", "SP"):
                kind, cnt = tok, 1
            else:
                idx = 0
                while idx < len(tok) and tok[idx].isdigit():
                    idx += 1
                cnt = int(tok[:idx]) if idx > 0 else 1
                kind = tok[idx:]
            w = bay_widths[kind]
            for _ in range(cnt):
                if kind == "CU":
                    crah_num += 1
                    tag = f"CRAH-{row_id}{crah_num:02d}"
                    inrow_crahs.append({
                        "tag": tag,
                        "row": row_id,
                        "placement": "IN-ROW",
                        "tile": tile_address(x, y_sw),
                        "x0": x, "y0": y_sw, "w": w, "d": depth, "h": 2000.0,
                        "facing": facing,
                        "capacity_kw": 50.0,
                        "airflow_m3h": 9000.0,
                        "service": "CHILLED WATER, DN50",
                    })
                elif kind == "SP":
                    pass  # Spare bay, not in contract
                else:
                    cab_num += 1
                    tag = f"RACK-{row_id}{cab_num:02d}"
                    desc, cw, cd = CABINET_TYPES[kind]
                    assert abs(cw - w) < 1e-6 and abs(cd - depth) < 1e-6
                    racks.append({
                        "tag": tag,
                        "row": row_id,
                        "ctype": kind,
                        "desc": f"{kind} - {desc}",
                        "tile": tile_address(x, y_sw),
                        "x0": x, "y0": y_sw, "w": w, "d": depth, "h": 2000.0,
                        "facing": facing,
                    })
                    if x_min_inst is None:
                        x_min_inst = x
                    x_max_inst = x + w
                x += w
        row_extents[row_id] = {
            "y0": y_sw, "y1": y_sw + depth, "y_cl": y_cl,
            "x_min": x_min_inst, "x_max": x_max_inst, "facing": facing,
        }

    assert len(racks) == 94, f"Expected 94 racks, got {len(racks)}"
    assert len(inrow_crahs) == 12, f"Expected 12 in-row CRAHs, got {len(inrow_crahs)}"
    return racks, inrow_crahs, row_extents


# ---------------------------------------------------------------------------
# Coordinated clash-free under-floor MEP routes (optimized planar topology)
# ---------------------------------------------------------------------------
def build_routes():
    """Return axis-aligned segment definitions for Tray, Busway, and CHW.

    Each segment dict specifies:
        name, service, axis ('X' or 'Y'),
        x0, y0, z0, x1, y1, z1  (exact world AABB in mm),
        cx, cy, cz, length, width, height
    Topology highlights:
      - All three services run in the 545 mm under-floor plenum (Z in [-600, -55]),
        complying with A-602 Detail 4 ("NO OVERHEAD PATHWAY ZONE IN THIS HALL").
      - Tray (4 segments, Z=[-192,-65]) and Busway (5 segments, Z=[-352,-205]) form
        strictly non-crossing nested planar networks with >= 344.5 mm clear horizontal
        separation between EVERY (tray, busway) segment pair (>= 300 mm required).
      - CHW (5 segments, Z=[-569.15,-400.85], 168.3 mm insulated OD) runs cleanly
        below both Tray and Busway, serving all 4 rows and all 16 CRAHs (including
        the 4 South perimeter CRAHs) while staying >= 815 mm clear of every PDU in XY.
      - Every service avoids all 8 structural column footprints in XY by > 1000 mm.
    """
    # Optimal coordinates from constrained optimization
    bw_x_w = 200.0
    tray_x_w = 1100.0
    chw_x_w = 650.0

    bw_y_ent = 12120.0
    tray_y_ent = 12870.0
    chw_y_ent = 12470.0

    bw_y_lo = 4050.0
    tray_y_lo = 4800.0
    tray_y_hi = 9500.0
    bw_y_hi = 10250.0

    tray_x_end = 19500.0
    bw_x_east = 20000.0
    bw_x_hi_w = 1850.0

    chw_y_perim = 1500.0
    chw_y_mid = 4500.0
    chw_y_hi = 9900.0
    chw_x_end = 19500.0
    chw_x_perim = 25200.0

    def rect_seg(name, service, axis, x0, y0, x1, y1, zc, w, h):
        z0, z1 = zc - h / 2.0, zc + h / 2.0
        length = (x1 - x0) if axis == "X" else (y1 - y0)
        return {
            "name": name, "service": service, "axis": axis,
            "x0": x0, "y0": y0, "z0": z0, "x1": x1, "y1": y1, "z1": z1,
            "cx": 0.5 * (x0 + x1), "cy": 0.5 * (y0 + y1), "cz": zc,
            "length": length, "width": w, "height": h,
        }

    def pipe_seg(name, axis, x0, y0, x1, y1, zc, r):
        z0, z1 = zc - r, zc + r
        length = (x1 - x0) if axis == "X" else (y1 - y0)
        return {
            "name": name, "service": "CHILLED_WATER", "axis": axis,
            "x0": x0, "y0": y0, "z0": z0, "x1": x1, "y1": y1, "z1": z1,
            "cx": 0.5 * (x0 + x1), "cy": 0.5 * (y0 + y1), "cz": zc,
            "length": length, "radius": r, "width": 2.0 * r, "height": 2.0 * r,
        }

    # --- TELECOM CABLE TRAY (CT-1: 683 W x 127 H, Z = -128.5) ---
    tw2 = TRAY_W / 2.0
    tray_segs = [
        rect_seg("CT-01-Entry", "TELECOM", "X",
                 0.0, tray_y_ent - tw2,
                 tray_x_w + tw2, tray_y_ent + tw2,
                 Z_TRAY, TRAY_W, TRAY_H),
        rect_seg("CT-02-WestTrunk", "TELECOM", "Y",
                 tray_x_w - tw2, tray_y_lo - tw2,
                 tray_x_w + tw2, tray_y_ent - tw2 + JOINT_OV_RECT,
                 Z_TRAY, TRAY_W, TRAY_H),
        rect_seg("CT-03-HeaderCD", "TELECOM", "X",
                 tray_x_w + tw2 - JOINT_OV_RECT, tray_y_hi - tw2,
                 tray_x_end, tray_y_hi + tw2,
                 Z_TRAY, TRAY_W, TRAY_H),
        rect_seg("CT-04-HeaderAB", "TELECOM", "X",
                 tray_x_w + tw2 - JOINT_OV_RECT, tray_y_lo - tw2,
                 tray_x_end, tray_y_lo + tw2,
                 Z_TRAY, TRAY_W, TRAY_H),
    ]

    # --- POWER BUSWAY (BW-1: 128 W x 147 H, Z = -278.5) ---
    bw2 = BUSWAY_W / 2.0
    busway_segs = [
        rect_seg("BW-01-Entry", "POWER", "X",
                 0.0, bw_y_ent - bw2,
                 bw_x_w + bw2, bw_y_ent + bw2,
                 Z_BUSWAY, BUSWAY_W, BUSWAY_H),
        rect_seg("BW-02-WestTrunk", "POWER", "Y",
                 bw_x_w - bw2, bw_y_lo - bw2,
                 bw_x_w + bw2, bw_y_ent - bw2 + JOINT_OV_RECT,
                 Z_BUSWAY, BUSWAY_W, BUSWAY_H),
        rect_seg("BW-03-HeaderAB", "POWER", "X",
                 bw_x_w + bw2 - JOINT_OV_RECT, bw_y_lo - bw2,
                 bw_x_east + bw2, bw_y_lo + bw2,
                 Z_BUSWAY, BUSWAY_W, BUSWAY_H),
        rect_seg("BW-04-EastLink", "POWER", "Y",
                 bw_x_east - bw2, bw_y_lo + bw2 - JOINT_OV_RECT,
                 bw_x_east + bw2, bw_y_hi + bw2,
                 Z_BUSWAY, BUSWAY_W, BUSWAY_H),
        rect_seg("BW-05-HeaderCD", "POWER", "X",
                 bw_x_hi_w, bw_y_hi - bw2,
                 bw_x_east - bw2 + JOINT_OV_RECT, bw_y_hi + bw2,
                 Z_BUSWAY, BUSWAY_W, BUSWAY_H),
    ]

    # --- CHILLED WATER PIPE (CHW-1: DN100, insulated OD 168.3, Z = -485.0) ---
    chw_segs = [
        pipe_seg("CHW-01-Entry", "X",
                 0.0, chw_y_ent - CHW_R,
                 chw_x_w + CHW_R, chw_y_ent + CHW_R,
                 Z_CHW, CHW_R),
        pipe_seg("CHW-02-WestTrunk", "Y",
                 chw_x_w - CHW_R, chw_y_perim - CHW_R,
                 chw_x_w + CHW_R, chw_y_ent - CHW_R + JOINT_OV_PIPE,
                 Z_CHW, CHW_R),
        pipe_seg("CHW-03-HeaderCD", "X",
                 chw_x_w + CHW_R - JOINT_OV_PIPE, chw_y_hi - CHW_R,
                 chw_x_end, chw_y_hi + CHW_R,
                 Z_CHW, CHW_R),
        pipe_seg("CHW-04-HeaderAB", "X",
                 chw_x_w + CHW_R - JOINT_OV_PIPE, chw_y_mid - CHW_R,
                 chw_x_end, chw_y_mid + CHW_R,
                 Z_CHW, CHW_R),
        pipe_seg("CHW-05-PerimeterCRAH", "X",
                 chw_x_w + CHW_R - JOINT_OV_PIPE, chw_y_perim - CHW_R,
                 chw_x_perim, chw_y_perim + CHW_R,
                 Z_CHW, CHW_R),
    ]

    return {"tray": tray_segs, "busway": busway_segs, "chw": chw_segs}


# ---------------------------------------------------------------------------
# Diagnostic geometry helpers: clearances, supports, drops
# ---------------------------------------------------------------------------
def aabb_axis_separation(a, b) -> float:
    """Maximum clear separation on any axis between two AABBs (positive = clear)."""
    seps = []
    for i in range(3):
        if a[i] >= b[i + 3]:
            seps.append(a[i] - b[i + 3])
        elif b[i] >= a[i + 3]:
            seps.append(b[i] - a[i + 3])
        else:
            seps.append(-(min(a[i + 3], b[i + 3]) - max(a[i], b[i])))
    return max(seps)


def seg_aabb(seg):
    return (seg["x0"], seg["y0"], seg["z0"], seg["x1"], seg["y1"], seg["z1"])


def build_busway_supports(busway_segs, chw_segs):
    """Place under-floor busway supports at <= 1450 mm centres (<= 1500 mm per E-101 Note 4).

    Pedestals span Z in [-596, -356] (4 mm clear above -600 slab, 4 mm clear below -352 busway)
    with 80 x 80 mm plan footprint, automatically shifted clear of the single CHW crossing at
    (650, 4050) while preserving max unsupported span <= 1500 mm.
    """
    supports = []
    sup_w = 80.0
    z0, z1 = -596.0, -356.0
    max_achieved_span = 0.0

    def clears_chw(cx, cy):
        sx0, sy0, sx1, sy1 = cx - sup_w / 2.0, cy - sup_w / 2.0, cx + sup_w / 2.0, cy + sup_w / 2.0
        for cs in chw_segs:
            # Pad CHW by 60 mm horizontally (> 25.4 mm extra insulation + margin)
            if sx1 > cs["x0"] - 60.0 and sx0 < cs["x1"] + 60.0 and sy1 > cs["y0"] - 60.0 and sy0 < cs["y1"] + 60.0:
                return False
        return True

    idx = 0
    for seg in busway_segs:
        axis = seg["axis"]
        if axis == "X":
            p_start, p_end = seg["x0"] + 64.0, seg["x1"] - 64.0
            fixed = seg["cy"]
        else:
            p_start, p_end = seg["y0"] + 64.0, seg["y1"] - 64.0
            fixed = seg["cx"]
        span_len = max(0.0, p_end - p_start)
        if span_len <= 10.0:
            positions = [0.5 * (seg["x0"] + seg["x1"]) if axis == "X" else 0.5 * (seg["y0"] + seg["y1"])]
        else:
            n_spans = max(1, int(math.ceil(span_len / 1350.0)))
            step = span_len / n_spans
            positions = [p_start + k * step for k in range(n_spans + 1)]
            # Shift any support colliding with CHW by +-200 mm
            adjusted = []
            for p in positions:
                cx, cy = (p, fixed) if axis == "X" else (fixed, p)
                if not clears_chw(cx, cy):
                    for delta in (220.0, -220.0, 320.0, -320.0):
                        cand = p + delta
                        ccx, ccy = (cand, fixed) if axis == "X" else (fixed, cand)
                        if p_start <= cand <= p_end and clears_chw(ccx, ccy):
                            p = cand
                            break
                adjusted.append(p)
            positions = adjusted
            for a, b in zip(positions, positions[1:]):
                max_achieved_span = max(max_achieved_span, abs(b - a))

        for p in positions:
            cx, cy = (p, fixed) if axis == "X" else (fixed, p)
            # Keep strictly inside room bounds [0..27000]
            if cx - sup_w / 2.0 < 1.0 or cy - sup_w / 2.0 < 1.0:
                continue
            # Avoid duplicating corner supports closer than 120 mm to existing supports
            if any(math.hypot(cx - s["cx"], cy - s["cy"]) < 120.0 for s in supports):
                continue
            idx += 1
            supports.append({
                "name": f"BW-SUP-{idx:03d}",
                "segment": seg["name"],
                "cx": cx, "cy": cy, "z0": z0, "z1": z1, "w": sup_w, "d": sup_w,
            })

    return supports, max_achieved_span


def build_service_drops(routes, all_crahs):
    """Create explicit under-floor drop/tap termination proxies for each row & CRAH.

    All drops sit cleanly in the under-floor plenum with generous air clearance to
    their parent service, adjacent services, floor panel (-35), and slab (-600):
      - Tray drops (8): 2 per row (West & East sub-runs), ObjectType='TrayDrop'
      - Busway taps (8): 2 per row (West & East sub-runs), ObjectType='BuswayTap'
      - CHW drops (16): 1 per CRAH (4 perimeter + 12 in-row), ObjectType='CHWDrop'
    """
    drops = []
    dw, dd, dh = 60.0, 60.0, 40.0

    # Tray drops (8): facing each row served, 5 mm clear of tray edge with 30 mm depth
    # HeaderAB at Y=4800 (Y in [4458.5, 5141.5]), HeaderCD at Y=9500 (Y in [9158.5, 9841.5])
    # Busway lower Y_max=4114, upper Y_min=10186 -> keeps >= 309.5 mm (>= 300 mm) clear to Busway!
    dd_tray = 30.0
    tray_drop_specs = [
        ("DROP-CT-A-W", "Row A (West)", 6000.0, 4458.5 - 5.0 - dd_tray / 2.0),
        ("DROP-CT-A-E", "Row A (East)", 16000.0, 4458.5 - 5.0 - dd_tray / 2.0),
        ("DROP-CT-B-W", "Row B (West)", 6000.0, 5141.5 + 5.0 + dd_tray / 2.0),
        ("DROP-CT-B-E", "Row B (East)", 16000.0, 5141.5 + 5.0 + dd_tray / 2.0),
        ("DROP-CT-C-W", "Row C (West)", 6000.0, 9158.5 - 5.0 - dd_tray / 2.0),
        ("DROP-CT-C-E", "Row C (East)", 16000.0, 9158.5 - 5.0 - dd_tray / 2.0),
        ("DROP-CT-D-W", "Row D (West)", 6000.0, 9841.5 + 5.0 + dd_tray / 2.0),
        ("DROP-CT-D-E", "Row D (East)", 16000.0, 9841.5 + 5.0 + dd_tray / 2.0),
    ]
    for name, target, cx, cy in tray_drop_specs:
        drops.append({
            "name": name, "object_type": "TrayDrop", "service": "TELECOM",
            "target": target, "cx": cx, "cy": cy,
            "z0": Z_TRAY - dh / 2.0, "z1": Z_TRAY + dh / 2.0, "w": dw, "d": dd_tray,
        })

    # Busway taps (8): placed on the side AWAY from Tray (South of Y=4050 and North of Y=10250)
    # so they preserve > 400 mm horizontal separation from Tray!
    bw_drop_specs = [
        ("TAP-BW-A-W", "Row A (West)", 5500.0, 4050.0 - BUSWAY_W / 2.0 - 10.0 - dd / 2.0),
        ("TAP-BW-A-E", "Row A (East)", 15500.0, 4050.0 - BUSWAY_W / 2.0 - 10.0 - dd / 2.0),
        ("TAP-BW-B-W", "Row B (West)", 6500.0, 4050.0 - BUSWAY_W / 2.0 - 10.0 - dd / 2.0),
        ("TAP-BW-B-E", "Row B (East)", 16500.0, 4050.0 - BUSWAY_W / 2.0 - 10.0 - dd / 2.0),
        ("TAP-BW-C-W", "Row C (West)", 5500.0, 10250.0 + BUSWAY_W / 2.0 + 10.0 + dd / 2.0),
        ("TAP-BW-C-E", "Row C (East)", 15500.0, 10250.0 + BUSWAY_W / 2.0 + 10.0 + dd / 2.0),
        ("TAP-BW-D-W", "Row D (West)", 6500.0, 10250.0 + BUSWAY_W / 2.0 + 10.0 + dd / 2.0),
        ("TAP-BW-D-E", "Row D (East)", 16500.0, 10250.0 + BUSWAY_W / 2.0 + 10.0 + dd / 2.0),
    ]
    for name, target, cx, cy in bw_drop_specs:
        drops.append({
            "name": name, "object_type": "BuswayTap", "service": "POWER",
            "target": target, "cx": cx, "cy": cy,
            "z0": Z_BUSWAY - dh / 2.0, "z1": Z_BUSWAY + dh / 2.0, "w": dw, "d": dd,
        })

    # CHW drops (16): one per CRAH (4 perimeter + 12 in-row), placed 40 mm off the
    # 168.3 mm insulated pipe edge (so even with +25.4 mm extra padding, 14.6 mm clear!)
    chw_offset = CHW_R + 40.0 + dd / 2.0
    for crah in all_crahs:
        cx_crah = crah["x0"] + crah["w"] / 2.0
        if crah["placement"] == "PERIMETER":
            # South gallery header at Y = 1500, CRAH is South at Y = 0..900
            cx = min(cx_crah, 25150.0)
            cy = 1500.0 - chw_offset
        elif crah["row"] == "A":
            cx, cy = cx_crah, 4500.0 - chw_offset
        elif crah["row"] == "B":
            cx, cy = cx_crah, 4500.0 + chw_offset
        elif crah["row"] == "C":
            cx, cy = cx_crah, 9900.0 - chw_offset
        else:  # Row D
            cx, cy = cx_crah, 9900.0 + chw_offset
        drops.append({
            "name": f"DROP-CHW-{crah['tag']}", "object_type": "CHWDrop",
            "service": "CHILLED_WATER", "target": crah["tag"],
            "cx": cx, "cy": cy,
            "z0": Z_CHW - dh / 2.0, "z1": Z_CHW + dh / 2.0, "w": dw, "d": dd,
        })

    return drops


# ---------------------------------------------------------------------------
# IFC4 geometry & placement builders (2D profile points, metre placements!)
# ---------------------------------------------------------------------------
def placement_matrix_m(x_mm: float, y_mm: float, z_mm: float, yaw_deg: float = 0.0) -> np.ndarray:
    """4x4 placement matrix with translations in METRES (for edit_object_placement is_si=True)."""
    rad = math.radians(yaw_deg)
    c, s = math.cos(rad), math.sin(rad)
    M = np.eye(4, dtype=float)
    M[0, 0], M[0, 1] = c, -s
    M[1, 0], M[1, 1] = s, c
    M[0, 3] = x_mm / 1000.0
    M[1, 3] = y_mm / 1000.0
    M[2, 3] = z_mm / 1000.0
    return M


def axial_placement_matrix_m(axis: str, x0_mm: float, y0_mm: float, z0_mm: float) -> np.ndarray:
    """Right-handed (det=+1) placement matrix aligning local +Z along 'X' or 'Y' run axis."""
    M = np.eye(4, dtype=float)
    if axis == "X":
        # Local X -> World +Y, Local Y -> World +Z, Local Z -> World +X (det = +1)
        M[:3, :3] = np.array([
            [0.0, 0.0, 1.0],
            [1.0, 0.0, 0.0],
            [0.0, 1.0, 0.0],
        ])
    elif axis == "Y":
        # Local X -> World -X, Local Y -> World +Z, Local Z -> World +Y (det = +1)
        M[:3, :3] = np.array([
            [-1.0, 0.0, 0.0],
            [0.0, 0.0, 1.0],
            [0.0, 1.0, 0.0],
        ])
    else:
        raise ValueError(f"Unsupported axis: {axis}")
    M[0, 3] = x0_mm / 1000.0
    M[1, 3] = y0_mm / 1000.0
    M[2, 3] = z0_mm / 1000.0
    return M


def make_rect_extrusion(model, body_ctx, w_mm: float, d_mm: float, h_mm: float):
    """Centered 2D IfcRectangleProfileDef extruded along local +Z."""
    pos2d = model.createIfcAxis2Placement2D(model.createIfcCartesianPoint((0.0, 0.0)))
    profile = model.createIfcRectangleProfileDef("AREA", None, pos2d, float(w_mm), float(d_mm))
    pos3d = model.createIfcAxis2Placement3D(model.createIfcCartesianPoint((0.0, 0.0, 0.0)))
    solid = model.createIfcExtrudedAreaSolid(
        profile, pos3d, model.createIfcDirection((0.0, 0.0, 1.0)), float(h_mm)
    )
    return model.createIfcShapeRepresentation(body_ctx, "Body", "SweptSolid", [solid])


def make_circle_extrusion(model, body_ctx, r_mm: float, h_mm: float):
    """Centered 2D IfcCircleProfileDef extruded along local +Z."""
    pos2d = model.createIfcAxis2Placement2D(model.createIfcCartesianPoint((0.0, 0.0)))
    profile = model.createIfcCircleProfileDef("AREA", None, pos2d, float(r_mm))
    pos3d = model.createIfcAxis2Placement3D(model.createIfcCartesianPoint((0.0, 0.0, 0.0)))
    solid = model.createIfcExtrudedAreaSolid(
        profile, pos3d, model.createIfcDirection((0.0, 0.0, 1.0)), float(h_mm)
    )
    return model.createIfcShapeRepresentation(body_ctx, "Body", "SweptSolid", [solid])


def make_polygon_extrusion(model, body_ctx, pts_2d, h_mm: float):
    """2D closed polygon profile (reusing pts[0] to close cleanly in ifcopenshell 0.8.4)."""
    cpts = [model.createIfcCartesianPoint((float(x), float(y))) for x, y in pts_2d]
    cpts.append(cpts[0])  # CRITICAL: reuse exact first entity to avoid stray origin vertex!
    poly = model.createIfcPolyline(cpts)
    profile = model.createIfcArbitraryClosedProfileDef("AREA", None, poly)
    pos3d = model.createIfcAxis2Placement3D(model.createIfcCartesianPoint((0.0, 0.0, 0.0)))
    solid = model.createIfcExtrudedAreaSolid(
        profile, pos3d, model.createIfcDirection((0.0, 0.0, 1.0)), float(h_mm)
    )
    return model.createIfcShapeRepresentation(body_ctx, "Body", "SweptSolid", [solid])


def add_pset(model, product, pset_name: str, props: dict, guid_key: str) -> None:
    pset = ifcopenshell.api.run("pset.add_pset", model, product=product, name=pset_name)
    set_guid(pset, f"pset.{guid_key}.{pset_name}")
    ifcopenshell.api.run("pset.edit_pset", model, pset=pset, properties=props)


# ---------------------------------------------------------------------------
# Main IFC4 model builder
# ---------------------------------------------------------------------------
def build_model(out_path: str) -> None:
    racks, inrow_crahs, row_extents = expand_rows()
    ceiling_sprinklers, aisle_sprinklers = build_sprinkler_lists()
    routes = build_routes()

    all_crahs = []
    for tag, tile, x0, y0, w, d, h, facing in PERIMETER_CRAHS:
        all_crahs.append({
            "tag": tag, "row": "PERIMETER", "placement": "PERIMETER", "tile": tile,
            "x0": x0, "y0": y0, "w": w, "d": d, "h": h, "facing": facing,
            "capacity_kw": 100.0, "airflow_m3h": 20000.0, "service": "CHILLED WATER, DN100",
        })
    all_crahs.extend(inrow_crahs)

    supports, max_bw_support_span = build_busway_supports(routes["busway"], routes["chw"])
    drops = build_service_drops(routes, all_crahs)

    # Precompute diagnostic clearances
    tray_aabbs = [seg_aabb(s) for s in routes["tray"]]
    bw_aabbs = [seg_aabb(s) for s in routes["busway"]]
    chw_aabbs = [seg_aabb(s) for s in routes["chw"]]

    min_tb_sep_global = min(
        aabb_axis_separation(ta, ba) for ta in tray_aabbs for ba in bw_aabbs
    )
    tray_len_uf = sum(s["length"] for s in routes["tray"])
    bw_len_uf = sum(s["length"] for s in routes["busway"])
    chw_len_uf = sum(s["length"] for s in routes["chw"])

    # --- Initialize IFC4 file & millimetre project units ---
    model = ifcopenshell.api.run("project.create_file", version="IFC4")
    # Deterministic header metadata
    model.header.file_name.name = os.path.basename(out_path)
    model.header.file_name.time_stamp = "2026-07-27T00:00:00"
    model.header.file_name.author = ("MEP Coordinator",)
    model.header.file_name.organization = ("Meridian Digital Infrastructure",)

    project = ifcopenshell.api.run(
        "root.create_entity", model, ifc_class="IfcProject", name="Meridian Data Center - Phase 1"
    )
    set_guid(project, "IfcProject.MDC-2026-014")
    project.LongName = "Meridian Data Center Phase 1 - Data Hall 1 (MDC-2026-014)"

    ifcopenshell.api.run(
        "unit.assign_unit", model, length={"is_metric": True, "raw": "MILLIMETRE"}
    )
    # Sort IfcUnitAssignment.Units deterministically (avoid PYTHONHASHSEED set ordering)
    ua = project.UnitsInContext
    ua.Units = tuple(sorted(ua.Units, key=lambda u: getattr(u, "UnitType", "")))

    model_ctx = ifcopenshell.api.run("context.add_context", model, context_type="Model")
    body_ctx = ifcopenshell.api.run(
        "context.add_context", model,
        context_type="Model", context_identifier="Body",
        target_view="MODEL_VIEW", parent=model_ctx,
    )

    # --- Spatial Structure: Project -> Site -> Building -> Storey -> Space ---
    site = ifcopenshell.api.run("root.create_entity", model, ifc_class="IfcSite", name="Meridian Data Center")
    set_guid(site, "IfcSite.Meridian")
    ifcopenshell.api.run("geometry.edit_object_placement", model, product=site, matrix=np.eye(4))

    building = ifcopenshell.api.run("root.create_entity", model, ifc_class="IfcBuilding", name="Phase 1")
    set_guid(building, "IfcBuilding.Phase1")
    ifcopenshell.api.run("geometry.edit_object_placement", model, product=building, matrix=np.eye(4))

    storey = ifcopenshell.api.run("root.create_entity", model, ifc_class="IfcBuildingStorey", name="Level 1")
    set_guid(storey, "IfcBuildingStorey.Level1")
    storey.Elevation = 0.0
    ifcopenshell.api.run("geometry.edit_object_placement", model, product=storey, matrix=np.eye(4))

    space = ifcopenshell.api.run(
        "root.create_entity", model, ifc_class="IfcSpace",
        name="Data Hall 1", predefined_type="INTERNAL",
    )
    set_guid(space, "IfcSpace.DataHall1")
    space.LongName = "Data Hall 1"
    space.CompositionType = "ELEMENT"
    ifcopenshell.api.run("geometry.edit_object_placement", model, product=space, matrix=np.eye(4))

    ifcopenshell.api.run("aggregate.assign_object", model, products=[site], relating_object=project)
    ifcopenshell.api.run("aggregate.assign_object", model, products=[building], relating_object=site)
    ifcopenshell.api.run("aggregate.assign_object", model, products=[storey], relating_object=building)
    ifcopenshell.api.run("aggregate.assign_object", model, products=[space], relating_object=storey)

    add_pset(model, space, "Pset_DCM_Hall", {
        "ProjectNo": "MDC-2026-014",
        "HallName": "Data Hall 1",
        "Length_mm": 27000.0,
        "Width_mm": 24000.0,
        "NotchWidth_mm": 8400.0,
        "NotchDepth_mm": 8400.0,
        "FloorArea_m2": 577.44,
        "TilePitch_mm": 600.0,
        "StructuralGridPitch_mm": 7200.0,
        "StructuralGridOffset_mm": 150.0,
        "FinishedFloorElevation_mm": Z_FINISHED_FLOOR,
        "StructuralSlabElevation_mm": Z_STRUCT_SLAB_TOP,
        "AccessFloorThickness_mm": Z_PANEL_THK,
        "CeilingSoffitElevation_mm": Z_CEILING_SOFFIT,
        "MinClearHeight_mm": Z_MIN_CLEAR_HEIGHT,
        "SprinklerDeflectorElevation_mm": Z_SPRINKLER_DEFLECTOR,
        "SprinklerStandoff_mm": SPRINKLER_STANDOFF,
        "UnderFloorPathwayZone_mm": 545.0,
        "CabinetCount": 94,
        "ColumnCount": 8,
        "CRAHCount": 16,
        "PDUCount": 4,
        "SprinklerHeadCount": 104,
        "TrayLengthUnderFloor_mm": round(tray_len_uf, 2),
        "TrayLengthOverhead_mm": 0.0,
        "BuswayLengthUnderFloor_mm": round(bw_len_uf, 2),
        "BuswayLengthOverhead_mm": 0.0,
        "CHWLengthUnderFloor_mm": round(chw_len_uf, 2),
        "CHWLengthOverhead_mm": 0.0,
        "MinTrayBuswaySeparation_mm": round(min_tb_sep_global, 2),
        "BuswaySupportCount": len(supports),
        "MaxBuswaySupportSpan_mm": round(max_bw_support_span, 2),
        "ServiceDropCount": len(drops),
    }, "DataHall1")

    # --- Distribution Systems ---
    sys_tray = ifcopenshell.api.run("system.add_system", model, ifc_class="IfcDistributionSystem")
    set_guid(sys_tray, "System.TelecomTray")
    sys_tray.Name = "Telecom Cable Tray (CT-1)"
    sys_tray.PredefinedType = "DATA"

    sys_busway = ifcopenshell.api.run("system.add_system", model, ifc_class="IfcDistributionSystem")
    set_guid(sys_busway, "System.PowerBusway")
    sys_busway.Name = "Power Busway (BW-1)"
    sys_busway.PredefinedType = "ELECTRICAL"

    sys_chw = ifcopenshell.api.run("system.add_system", model, ifc_class="IfcDistributionSystem")
    set_guid(sys_chw, "System.ChilledWater")
    sys_chw.Name = "Chilled Water (CHW-1)"
    sys_chw.PredefinedType = "CHILLEDWATER"

    sys_fp = ifcopenshell.api.run("system.add_system", model, ifc_class="IfcDistributionSystem")
    set_guid(sys_fp, "System.FireProtection")
    sys_fp.Name = "Wet-Pipe Sprinkler System"
    sys_fp.PredefinedType = "FIREPROTECTION"

    storey_elems = []
    space_elems = []
    tray_entities = []
    busway_entities = []
    chw_entities = []
    fp_entities = []

    # --- 1. Access Floor (35 mm panel, Z = [-35, 0], L-shaped room outline) ---
    access_floor = ifcopenshell.api.run(
        "root.create_entity", model, ifc_class="IfcSlab",
        name="AccessFloor", predefined_type="FLOOR",
    )
    set_guid(access_floor, "IfcSlab.AccessFloor")
    access_floor.Description = "35 mm raised access floor panel on 600 mm grid (top at +/-0)"
    ifcopenshell.api.run(
        "geometry.edit_object_placement", model, product=access_floor,
        matrix=placement_matrix_m(0.0, 0.0, Z_PANEL_UNDERSIDE),
    )
    ifcopenshell.api.run(
        "geometry.assign_representation", model, product=access_floor,
        representation=make_polygon_extrusion(model, body_ctx, ROOM_POLYGON_MM, Z_PANEL_THK),
    )
    add_pset(model, access_floor, "Pset_DCM_AccessFloor", {
        "TilePitch_mm": 600.0,
        "PanelThickness_mm": Z_PANEL_THK,
        "TopElevation_mm": Z_FINISHED_FLOOR,
        "UndersideElevation_mm": Z_PANEL_UNDERSIDE,
        "PlenumClearDepth_mm": 565.0,
        "MinClearUnderPanel_mm": Z_UNDER_PANEL_CLEAR,
        "StructuralSlabElevation_mm": Z_STRUCT_SLAB_TOP,
    }, "AccessFloor")
    storey_elems.append(access_floor)

    # --- 2. Structural Columns (8 columns, 600x600, Z = [0, 3050]) ---
    for cname, grid_ref, cx, cy in COLUMNS_DATA:
        col = ifcopenshell.api.run(
            "root.create_entity", model, ifc_class="IfcColumn",
            name=cname, predefined_type="COLUMN",
        )
        set_guid(col, f"IfcColumn.{cname}")
        col.Tag = cname
        col.Description = f"Structural column at grid {grid_ref} ({COLUMN_SIZE_MM:.0f}x{COLUMN_SIZE_MM:.0f}x{Z_CEILING_SOFFIT:.0f} mm)"
        ifcopenshell.api.run(
            "geometry.edit_object_placement", model, product=col,
            matrix=placement_matrix_m(cx, cy, 0.0),
        )
        ifcopenshell.api.run(
            "geometry.assign_representation", model, product=col,
            representation=make_rect_extrusion(model, body_ctx, COLUMN_SIZE_MM, COLUMN_SIZE_MM, Z_CEILING_SOFFIT),
        )
        add_pset(model, col, "Pset_DCM_Column", {
            "Tag": cname,
            "GridRef": grid_ref,
            "Width_mm": COLUMN_SIZE_MM,
            "Depth_mm": COLUMN_SIZE_MM,
            "Height_mm": Z_CEILING_SOFFIT,
            "CenterX_mm": cx,
            "CenterY_mm": cy,
        }, cname)
        storey_elems.append(col)

    # --- 3. Server & Distributor Cabinets (94 racks = IfcFurniture/USERDEFINED/"Rack") ---
    for rk in racks:
        e = ifcopenshell.api.run(
            "root.create_entity", model, ifc_class="IfcFurniture",
            name=rk["tag"], predefined_type="USERDEFINED",
        )
        set_guid(e, f"IfcFurniture.{rk['tag']}")
        e.ObjectType = "Rack"
        e.Tag = rk["tag"]
        e.Description = rk["desc"]
        cx = rk["x0"] + rk["w"] / 2.0
        cy = rk["y0"] + rk["d"] / 2.0
        yaw = 0.0 if rk["facing"] == "NORTH" else 180.0
        ifcopenshell.api.run(
            "geometry.edit_object_placement", model, product=e,
            matrix=placement_matrix_m(cx, cy, 0.0, yaw),
        )
        ifcopenshell.api.run(
            "geometry.assign_representation", model, product=e,
            representation=make_rect_extrusion(model, body_ctx, rk["w"], rk["d"], rk["h"]),
        )
        add_pset(model, e, "Pset_DCM_Rack", {
            "Tag": rk["tag"],
            "Row": rk["row"],
            "CabinetType": rk["ctype"],
            "TileAddress": rk["tile"],
            "Width_mm": rk["w"],
            "Depth_mm": rk["d"],
            "Height_mm": rk["h"],
            "RackUnits": 42,
            "Facing": rk["facing"],
            "FacingRotation_deg": yaw,
            "DesignLoad_kW": 8.0,
            "Weight_kg": 1363.0,
        }, rk["tag"])
        space_elems.append(e)

    # --- 4. CRAHs (4 Perimeter + 12 In-Row = 16 units) ---
    for cr in all_crahs:
        e = ifcopenshell.api.run(
            "root.create_entity", model, ifc_class="IfcUnitaryEquipment",
            name=cr["tag"], predefined_type="AIRHANDLER",
        )
        set_guid(e, f"IfcUnitaryEquipment.{cr['tag']}")
        e.Tag = cr["tag"]
        e.Description = f"{cr['placement']} CRAH ({cr['capacity_kw']:.0f} kW, {cr['service']})"
        cx = cr["x0"] + cr["w"] / 2.0
        cy = cr["y0"] + cr["d"] / 2.0
        yaw = 0.0 if cr["facing"] == "NORTH" else 180.0
        ifcopenshell.api.run(
            "geometry.edit_object_placement", model, product=e,
            matrix=placement_matrix_m(cx, cy, 0.0, yaw),
        )
        ifcopenshell.api.run(
            "geometry.assign_representation", model, product=e,
            representation=make_rect_extrusion(model, body_ctx, cr["w"], cr["d"], cr["h"]),
        )
        # Compute exact 2D & 3D distance to nearest CHW segment
        min_d2 = min(
            math.hypot(max(b[0] - cx, 0.0, cx - b[3]), max(b[1] - cy, 0.0, cy - b[4]))
            for b in chw_aabbs
        )
        add_pset(model, e, "Pset_DCM_CRAH", {
            "Tag": cr["tag"],
            "PlacementType": cr["placement"],
            "Row": cr["row"],
            "TileAddress": cr["tile"],
            "Width_mm": cr["w"],
            "Depth_mm": cr["d"],
            "Height_mm": cr["h"],
            "Facing": cr["facing"],
            "FacingRotation_deg": yaw,
            "CoolingCapacity_kW": cr["capacity_kw"],
            "Airflow_m3h": cr["airflow_m3h"],
            "Service": cr["service"],
            "ServiceClearance_mm": 914.0 if cr["placement"] == "IN-ROW" else 1500.0,
            "DistanceToCHW_mm": round(min_d2, 2),
        }, cr["tag"])
        space_elems.append(e)
        chw_entities.append(e)

    # --- 5. Power Distribution Units (4 PDUs) ---
    for tag, row_s, tile, x0, y0, w, d, h, facing in PDUS_DATA:
        e = ifcopenshell.api.run(
            "root.create_entity", model, ifc_class="IfcElectricDistributionBoard",
            name=tag, predefined_type="DISTRIBUTIONBOARD",
        )
        set_guid(e, f"IfcElectricDistributionBoard.{tag}")
        e.Tag = tag
        e.Description = f"Power Distribution Unit 225 kVA serving Row {row_s}"
        cx = x0 + w / 2.0
        cy = y0 + d / 2.0
        yaw = 0.0 if facing == "NORTH" else 180.0
        ifcopenshell.api.run(
            "geometry.edit_object_placement", model, product=e,
            matrix=placement_matrix_m(cx, cy, 0.0, yaw),
        )
        ifcopenshell.api.run(
            "geometry.assign_representation", model, product=e,
            representation=make_rect_extrusion(model, body_ctx, w, d, h),
        )
        # Vertical clearance from top of PDU (+1959) to nearest CHW pipe (and XY clearance)
        min_xy_chw = min(
            math.hypot(max(x0 - b[3], 0.0, b[0] - (x0 + w)), max(y0 - b[4], 0.0, b[1] - (y0 + d)))
            for b in chw_aabbs
        )
        # Nearest CHW pipe top is at Z = -400.85 -> signed delta below PDU top = 2359.85 mm (no CHW above!)
        max_chw_top = max(b[5] for b in chw_aabbs)
        add_pset(model, e, "Pset_DCM_PDU", {
            "Tag": tag,
            "ServesRow": row_s,
            "TileAddress": tile,
            "Width_mm": w,
            "Depth_mm": d,
            "Height_mm": h,
            "Rating_kVA": 225.0,
            "Facing": facing,
            "FacingRotation_deg": yaw,
            "WorkingSpaceFront_mm": 900.0,
            "DedicatedElectricalSpaceAbove_mm": 1800.0,
            "CHWInDedicatedSpaceAbove": False,
            "VerticalClearanceTopToNearestCHW_mm": round(h - max_chw_top, 2),
            "HorizontalClearanceToNearestCHW_mm": round(min_xy_chw, 2),
        }, tag)
        space_elems.append(e)
        busway_entities.append(e)

    # --- 6. Cold-Aisle Containment CAC-BC (4 Roof Panels + 4 End Doors) ---
    cac_w = CAC_Y_MAX - CAC_Y_MIN  # 1530.0 mm
    cac_cy = 0.5 * (CAC_Y_MIN + CAC_Y_MAX)  # 7135.0 mm
    for rname, rx0, rx1 in CAC_ROOF_PANELS:
        rlen = rx1 - rx0
        e = ifcopenshell.api.run(
            "root.create_entity", model, ifc_class="IfcCovering",
            name=rname, predefined_type="ROOFING",
        )
        set_guid(e, f"IfcCovering.{rname}")
        e.Tag = rname
        e.Description = f"Cold-aisle containment CAC-BC roof panel ({rlen:.0f}x{cac_w:.0f}x{CAC_ROOF_THK} mm)"
        ifcopenshell.api.run(
            "geometry.edit_object_placement", model, product=e,
            matrix=placement_matrix_m(0.5 * (rx0 + rx1), cac_cy, CAC_ROOF_Z_MIN),
        )
        ifcopenshell.api.run(
            "geometry.assign_representation", model, product=e,
            representation=make_rect_extrusion(model, body_ctx, rlen, cac_w, CAC_ROOF_THK),
        )
        add_pset(model, e, "Pset_DCM_Containment", {
            "Tag": "CAC-BC",
            "ComponentName": rname,
            "ComponentType": "RoofPanel",
            "ContainsRows": "B / C",
            "PanelLength_mm": rlen,
            "RoofWidth_mm": cac_w,
            "RoofThickness_mm": CAC_ROOF_THK,
            "RoofUnderside_mm": CAC_ROOF_Z_MIN,
        }, rname)
        space_elems.append(e)

    for dname, dx0, dx1 in CAC_END_DOORS:
        e = ifcopenshell.api.run(
            "root.create_entity", model, ifc_class="IfcDoor",
            name=dname, predefined_type="DOOR",
        )
        set_guid(e, f"IfcDoor.{dname}")
        e.Tag = dname
        e.OverallHeight = CAC_DOOR_H
        e.OverallWidth = cac_w
        e.Description = f"Cold-aisle containment CAC-BC end door ({CAC_DOOR_THK:.0f}x{cac_w:.0f}x{CAC_DOOR_H} mm)"
        ifcopenshell.api.run(
            "geometry.edit_object_placement", model, product=e,
            matrix=placement_matrix_m(0.5 * (dx0 + dx1), cac_cy, 0.0),
        )
        ifcopenshell.api.run(
            "geometry.assign_representation", model, product=e,
            representation=make_rect_extrusion(model, body_ctx, CAC_DOOR_THK, cac_w, CAC_DOOR_H),
        )
        add_pset(model, e, "Pset_DCM_Containment", {
            "Tag": "CAC-BC",
            "ComponentName": dname,
            "ComponentType": "EndDoor",
            "ContainsRows": "B / C",
            "DoorThickness_mm": CAC_DOOR_THK,
            "DoorWidth_mm": cac_w,
            "DoorHeight_mm": CAC_DOOR_H,
        }, dname)
        space_elems.append(e)

    # --- 7. Sprinkler Heads (94 Ceiling + 10 In-Aisle = 104 Heads) ---
    def head_service_clearance(hx, hy, defl_z, seg_boxes):
        """Vertical clearance from deflector down to top of any segment passing beneath (within 1500 mm XY, or hall min)."""
        under = [defl_z - b[5] for b in seg_boxes if b[0] <= hx <= b[3] and b[1] <= hy <= b[4]]
        if under:
            return round(min(under), 2)
        # No segment passes directly beneath head in XY; report minimum vertical clearance to service tier
        return round(min(defl_z - b[5] for b in seg_boxes), 2)

    for idx, (hx, hy) in enumerate(ceiling_sprinklers, 1):
        sname = f"SPR-C{idx:03d}"
        e = ifcopenshell.api.run(
            "root.create_entity", model, ifc_class="IfcFireSuppressionTerminal",
            name=sname, predefined_type="SPRINKLER",
        )
        set_guid(e, f"IfcFireSuppressionTerminal.{sname}")
        e.Tag = sname
        e.Description = "Ceiling pendent sprinkler head (deflector +3024.6 mm)"
        ifcopenshell.api.run(
            "geometry.edit_object_placement", model, product=e,
            matrix=placement_matrix_m(hx, hy, Z_SPRINKLER_DEFLECTOR),
        )
        ifcopenshell.api.run(
            "geometry.assign_representation", model, product=e,
            representation=make_circle_extrusion(model, body_ctx, SPRINKLER_RADIUS_MM, Z_CEILING_SOFFIT - Z_SPRINKLER_DEFLECTOR),
        )
        add_pset(model, e, "Pset_DCM_Sprinkler", {
            "Tag": sname,
            "Zone": "CEILING",
            "CenterX_mm": hx,
            "CenterY_mm": hy,
            "DeflectorElevation_mm": Z_SPRINKLER_DEFLECTOR,
            "StandoffRequired_mm": SPRINKLER_STANDOFF,
            "TrayClearanceBelowDeflector_mm": head_service_clearance(hx, hy, Z_SPRINKLER_DEFLECTOR, tray_aabbs),
            "BuswayClearanceBelowDeflector_mm": head_service_clearance(hx, hy, Z_SPRINKLER_DEFLECTOR, bw_aabbs),
            "CHWClearanceBelowDeflector_mm": head_service_clearance(hx, hy, Z_SPRINKLER_DEFLECTOR, chw_aabbs),
        }, sname)
        space_elems.append(e)
        fp_entities.append(e)

    for idx, (hx, hy) in enumerate(aisle_sprinklers, 1):
        sname = f"SPR-A{idx:02d}"
        e = ifcopenshell.api.run(
            "root.create_entity", model, ifc_class="IfcFireSuppressionTerminal",
            name=sname, predefined_type="SPRINKLER",
        )
        set_guid(e, f"IfcFireSuppressionTerminal.{sname}")
        e.Tag = sname
        e.Description = "In-aisle pendent sprinkler head under CAC-BC roof (deflector +1890 mm)"
        ifcopenshell.api.run(
            "geometry.edit_object_placement", model, product=e,
            matrix=placement_matrix_m(hx, hy, Z_IN_AISLE_DEFLECTOR),
        )
        ifcopenshell.api.run(
            "geometry.assign_representation", model, product=e,
            representation=make_circle_extrusion(model, body_ctx, SPRINKLER_RADIUS_MM, CAC_ROOF_Z_MIN - Z_IN_AISLE_DEFLECTOR),
        )
        add_pset(model, e, "Pset_DCM_Sprinkler", {
            "Tag": sname,
            "Zone": "IN-AISLE",
            "CenterX_mm": hx,
            "CenterY_mm": hy,
            "DeflectorElevation_mm": Z_IN_AISLE_DEFLECTOR,
            "StandoffRequired_mm": SPRINKLER_STANDOFF,
            "TrayClearanceBelowDeflector_mm": head_service_clearance(hx, hy, Z_IN_AISLE_DEFLECTOR, tray_aabbs),
            "BuswayClearanceBelowDeflector_mm": head_service_clearance(hx, hy, Z_IN_AISLE_DEFLECTOR, bw_aabbs),
            "CHWClearanceBelowDeflector_mm": head_service_clearance(hx, hy, Z_IN_AISLE_DEFLECTOR, chw_aabbs),
        }, sname)
        space_elems.append(e)
        fp_entities.append(e)

    # --- 8. Telecom Cable Tray (IfcCableCarrierSegment / CABLELADDERSEGMENT) ---
    for seg in routes["tray"]:
        e = ifcopenshell.api.run(
            "root.create_entity", model, ifc_class="IfcCableCarrierSegment",
            name=seg["name"], predefined_type="CABLELADDERSEGMENT",
        )
        set_guid(e, f"IfcCableCarrierSegment.{seg['name']}")
        e.Tag = seg["name"]
        e.Description = f"Telecom ladder cable tray CT-1 ({TRAY_W:.0f}x{TRAY_H:.0f} mm, under-floor)"
        sx = seg["x0"] if seg["axis"] == "X" else seg["cx"]
        sy = seg["cy"] if seg["axis"] == "X" else seg["y0"]
        ifcopenshell.api.run(
            "geometry.edit_object_placement", model, product=e,
            matrix=axial_placement_matrix_m(seg["axis"], sx, sy, seg["cz"]),
        )
        ifcopenshell.api.run(
            "geometry.assign_representation", model, product=e,
            representation=make_rect_extrusion(model, body_ctx, seg["width"], seg["height"], seg["length"]),
        )
        sa = seg_aabb(seg)
        min_sep_bw = min(aabb_axis_separation(sa, ba) for ba in bw_aabbs)
        add_pset(model, e, "Pset_DCM_Route", {
            "Service": "TELECOM",
            "PathwayTag": "CT-1",
            "Axis": seg["axis"],
            "Width_mm": TRAY_W,
            "Height_mm": TRAY_H,
            "NominalLadderWidth_mm": 610.0,
            "Length_mm": round(seg["length"], 2),
            "ElevationZone": "UNDER_FLOOR",
            "CenterlineZ_mm": seg["cz"],
            "TopZ_mm": seg["z1"],
            "BottomZ_mm": seg["z0"],
            "ClearanceBelowFloorPanel_mm": round(Z_PANEL_UNDERSIDE - seg["z1"], 2),
            "MinSeparationToBusway_mm": round(min_sep_bw, 2),
        }, seg["name"])
        space_elems.append(e)
        tray_entities.append(e)

    # --- 9. Power Busway (IfcCableSegment / BUSBARSEGMENT) ---
    for seg in routes["busway"]:
        e = ifcopenshell.api.run(
            "root.create_entity", model, ifc_class="IfcCableSegment",
            name=seg["name"], predefined_type="BUSBARSEGMENT",
        )
        set_guid(e, f"IfcCableSegment.{seg['name']}")
        e.Tag = seg["name"]
        e.Description = f"Power busway BW-1 ({BUSWAY_W:.0f}x{BUSWAY_H:.0f} mm, under-floor)"
        sx = seg["x0"] if seg["axis"] == "X" else seg["cx"]
        sy = seg["cy"] if seg["axis"] == "X" else seg["y0"]
        ifcopenshell.api.run(
            "geometry.edit_object_placement", model, product=e,
            matrix=axial_placement_matrix_m(seg["axis"], sx, sy, seg["cz"]),
        )
        ifcopenshell.api.run(
            "geometry.assign_representation", model, product=e,
            representation=make_rect_extrusion(model, body_ctx, seg["width"], seg["height"], seg["length"]),
        )
        sa = seg_aabb(seg)
        min_sep_tr = min(aabb_axis_separation(sa, ta) for ta in tray_aabbs)
        add_pset(model, e, "Pset_DCM_Route", {
            "Service": "POWER",
            "PathwayTag": "BW-1",
            "Axis": seg["axis"],
            "Width_mm": BUSWAY_W,
            "Height_mm": BUSWAY_H,
            "Length_mm": round(seg["length"], 2),
            "ElevationZone": "UNDER_FLOOR",
            "CenterlineZ_mm": seg["cz"],
            "TopZ_mm": seg["z1"],
            "BottomZ_mm": seg["z0"],
            "MaxSupportSpacing_mm": 1500.0,
            "AchievedMaxSupportSpan_mm": round(max_bw_support_span, 2),
            "MinSeparationToTray_mm": round(min_sep_tr, 2),
        }, seg["name"])
        space_elems.append(e)
        busway_entities.append(e)

    # --- 10. Chilled Water Pipe (IfcPipeSegment / RIGIDSEGMENT, coordinated insulated OD 168.3 mm) ---
    for seg in routes["chw"]:
        e = ifcopenshell.api.run(
            "root.create_entity", model, ifc_class="IfcPipeSegment",
            name=seg["name"], predefined_type="RIGIDSEGMENT",
        )
        set_guid(e, f"IfcPipeSegment.{seg['name']}")
        e.Tag = seg["name"]
        e.Description = f"Chilled-water steel pipe CHW-1 DN100 (bare OD 114.3 mm, insulated OD 168.3 mm)"
        sx = seg["x0"] if seg["axis"] == "X" else seg["cx"]
        sy = seg["cy"] if seg["axis"] == "X" else seg["y0"]
        ifcopenshell.api.run(
            "geometry.edit_object_placement", model, product=e,
            matrix=axial_placement_matrix_m(seg["axis"], sx, sy, seg["cz"]),
        )
        ifcopenshell.api.run(
            "geometry.assign_representation", model, product=e,
            representation=make_circle_extrusion(model, body_ctx, seg["radius"], seg["length"]),
        )
        add_pset(model, e, "Pset_DCM_Route", {
            "Service": "CHILLED_WATER",
            "PathwayTag": "CHW-1",
            "NominalSize": "DN100",
            "Axis": seg["axis"],
            "BareOD_mm": CHW_BARE_OD,
            "InsulationThickness_mm": CHW_INSUL_THK,
            "InsulatedOD_mm": CHW_INSUL_OD,
            "Length_mm": round(seg["length"], 2),
            "ElevationZone": "UNDER_FLOOR",
            "CenterlineZ_mm": seg["cz"],
            "TopZ_mm": round(seg["z1"], 2),
            "BottomZ_mm": round(seg["z0"], 2),
            "ClearanceAboveSlab_mm": round(seg["z0"] - Z_STRUCT_SLAB_TOP, 2),
        }, seg["name"])
        space_elems.append(e)
        chw_entities.append(e)

    # --- 11. Busway Supports (IfcBuildingElementProxy / USERDEFINED / "BuswaySupport") ---
    for sup in supports:
        e = ifcopenshell.api.run(
            "root.create_entity", model, ifc_class="IfcBuildingElementProxy",
            name=sup["name"], predefined_type="USERDEFINED",
        )
        set_guid(e, f"Support.{sup['name']}")
        e.ObjectType = "BuswaySupport"
        e.Tag = sup["name"]
        e.Description = f"Under-floor busway support pedestal for {sup['segment']} (<= 1500 mm spacing)"
        ifcopenshell.api.run(
            "geometry.edit_object_placement", model, product=e,
            matrix=placement_matrix_m(sup["cx"], sup["cy"], sup["z0"]),
        )
        ifcopenshell.api.run(
            "geometry.assign_representation", model, product=e,
            representation=make_rect_extrusion(model, body_ctx, sup["w"], sup["d"], sup["z1"] - sup["z0"]),
        )
        add_pset(model, e, "Pset_DCM_Support", {
            "Service": "POWER",
            "SupportedSegment": sup["segment"],
            "MaxAllowedSpacing_mm": 1500.0,
            "AchievedMaxSpan_mm": round(max_bw_support_span, 2),
            "LocationX_mm": round(sup["cx"], 2),
            "LocationY_mm": round(sup["cy"], 2),
        }, sup["name"])
        space_elems.append(e)

    # --- 12. Service Drops / Terminations (IfcBuildingElementProxy / USERDEFINED) ---
    for dr in drops:
        e = ifcopenshell.api.run(
            "root.create_entity", model, ifc_class="IfcBuildingElementProxy",
            name=dr["name"], predefined_type="USERDEFINED",
        )
        set_guid(e, f"Drop.{dr['name']}")
        e.ObjectType = dr["object_type"]
        e.Tag = dr["name"]
        e.Description = f"{dr['service']} drop/termination serving {dr['target']}"
        ifcopenshell.api.run(
            "geometry.edit_object_placement", model, product=e,
            matrix=placement_matrix_m(dr["cx"], dr["cy"], dr["z0"]),
        )
        ifcopenshell.api.run(
            "geometry.assign_representation", model, product=e,
            representation=make_rect_extrusion(model, body_ctx, dr["w"], dr["d"], dr["z1"] - dr["z0"]),
        )
        add_pset(model, e, "Pset_DCM_Drop", {
            "Service": dr["service"],
            "DropType": dr["object_type"],
            "ServedElement": dr["target"],
            "LocationX_mm": round(dr["cx"], 2),
            "LocationY_mm": round(dr["cy"], 2),
            "LocationZ_mm": round(0.5 * (dr["z0"] + dr["z1"]), 2),
        }, dr["name"])
        space_elems.append(e)

    # --- Spatial Containment & System Assignments (deterministic order, avoiding set hash drift) ---
    for elem in storey_elems:
        ifcopenshell.api.run("spatial.assign_container", model, products=[elem], relating_structure=storey)
    for elem in space_elems:
        ifcopenshell.api.run("spatial.assign_container", model, products=[elem], relating_structure=space)

    for elem in tray_entities:
        ifcopenshell.api.run("system.assign_system", model, products=[elem], system=sys_tray)
    for elem in busway_entities:
        ifcopenshell.api.run("system.assign_system", model, products=[elem], system=sys_busway)
    for elem in chw_entities:
        ifcopenshell.api.run("system.assign_system", model, products=[elem], system=sys_chw)
    for elem in fp_entities:
        ifcopenshell.api.run("system.assign_system", model, products=[elem], system=sys_fp)

    # Sort RelatedElements / RelatedObjects tuples deterministically on every relationship
    for rel in model.by_type("IfcRelContainedInSpatialStructure"):
        rel.RelatedElements = tuple(sorted(rel.RelatedElements, key=lambda x: x.id()))
    for rel in model.by_type("IfcRelAssignsToGroup"):
        rel.RelatedObjects = tuple(sorted(rel.RelatedObjects, key=lambda x: x.id()))

    # --- Make all relationship GlobalIds deterministic ---
    for idx, rel in enumerate(model.by_type("IfcRelationship")):
        set_guid(rel, f"IfcRelationship.{rel.is_a()}.{idx:05d}")

    # --- Write IFC4 File ---
    out_file = Path(out_path)
    out_file.parent.mkdir(parents=True, exist_ok=True)
    model.write(str(out_file))

    # --- Write optional drawing-note reconciliation log (sibling reconciliation.json) ---
    reconciliation = {
        "project": "Meridian Data Center - Phase 1 - Data Hall 1 (MDC-2026-014)",
        "hall_id": "hall_seed005_d100",
        "ifc_output": str(out_file),
        "route_summary": {
            "telecom_tray_CT1": {
                "segments": len(routes["tray"]),
                "under_floor_length_mm": round(tray_len_uf, 2),
                "overhead_length_mm": 0.0,
                "z_tier_mm": [Z_TRAY - TRAY_H / 2.0, Z_TRAY + TRAY_H / 2.0],
            },
            "power_busway_BW1": {
                "segments": len(routes["busway"]),
                "under_floor_length_mm": round(bw_len_uf, 2),
                "overhead_length_mm": 0.0,
                "z_tier_mm": [Z_BUSWAY - BUSWAY_H / 2.0, Z_BUSWAY + BUSWAY_H / 2.0],
                "supports_placed": len(supports),
                "max_achieved_support_span_mm": round(max_bw_support_span, 2),
            },
            "chilled_water_CHW1": {
                "segments": len(routes["chw"]),
                "under_floor_length_mm": round(chw_len_uf, 2),
                "overhead_length_mm": 0.0,
                "z_tier_mm": [round(Z_CHW - CHW_R, 2), round(Z_CHW + CHW_R, 2)],
            },
            "min_tray_busway_separation_mm": round(min_tb_sep_global, 2),
            "service_drops_placed": len(drops),
        },
        "notes_reconciled": [
            {"sheet": "A-101", "note": "Room outline 27000 x 24000 mm with 8400 x 8400 mm NE notch (Keyed Note 1)", "application": "Modeled exact 6-vertex L-shaped access floor polygon; kept all elements and routes strictly inside."},
            {"sheet": "A-101", "note": "Access floor tile grid 600 mm from SW corner (Plan Note 3)", "application": "All row starts, perimeter CRAHs, and tile addresses resolved on 600 mm grid."},
            {"sheet": "A-101", "note": "Structural grid 7050 + 7200 + 7200 mm (150 mm offset from tile grid)", "application": "Modeled all 8 interior 600x600 mm columns; preserved schedule-omitted bays (2-600) in Rows B/C, split CAC-BC roof panels around A1/B1, and routed all MEP >1000 mm clear in XY."},
            {"sheet": "A-101", "note": "Row centrelines 3000, +2935 (5935), +2465 (8400), +2935 (11335), +12665 (24000)", "application": "Placed Rows A-D at exact centrelines yielding 1800 mm hot aisles (A-B, C-D) and 1330 mm contained cold aisle (B-C)."},
            {"sheet": "A-101", "note": "Cross aisle 1200 mm clear per ANSI/BICSI 002 6.6.4.3, common East edge, containment doors each side (Plan Note 5)", "application": "Re-registered all four rows at common East edge X=12600 mm (matching A-601 LAST TILE & 20400 mm overall); broke CAC-BC with doors at X=[11400,11460] and X=[12540,12600]."},
            {"sheet": "A-101", "note": "Perimeter CRAH gallery 900 mm to face; spacings 8400 / 7800 / 8400 mm", "application": "Placed CRAH-01..04 at tiles B01, P01, AC01, AQ01 (X=600, 9000, 16800, 25200; Y=0..900)."},
            {"sheet": "A-101", "note": "PDUs front flush with row front face (Plan Note 8)", "application": "Placed PDU-01..04 flush with served row fronts (Y=2400, 6470, 7800, 11870) at 1800 mm East of each row's last installed cabinet (tiles AN05, AM10, AL14, AO19)."},
            {"sheet": "A-101", "note": "West service strip clear of cabinets for service trunks (Keyed Note 2)", "application": "Routed all three main service trunks inside X in [0, 1800] from West entry (0, 12470)."},
            {"sheet": "A-301", "note": "Finished floor +/-0, 35 mm panel, -600 mm structural slab, 565 mm plenum (Note 6, Detail 2)", "application": "Modeled access floor slab at Z=[-35, 0] only (excluding pedestals/void per Note 6); kept all under-floor pathways strictly above Z=-600."},
            {"sheet": "A-301", "note": "Under-floor tray minimum 20 mm clear below floor panel underside per ANSI/TIA-942-B 8.6.2 (Note 3, Detail 2)", "application": "Placed CT-1 top at Z=-65 mm (30 mm clear below -35 mm panel underside)."},
            {"sheet": "A-301", "note": "Ceiling soffit +3050 mm; columns run 0 to +3050 mm (Note 4); minimum clear height 2600 mm ANSI/TIA-942", "application": "Modeled columns Z=[0, 3050]; zero MEP placed inside [0, 2600] clear-height band."},
            {"sheet": "A-301", "note": "Ceiling sprinkler deflector 25.4 mm below soffit (+3024.6 mm), 460 mm keep clear below", "application": "Modeled 94 ceiling sprinklers at Z=[3024.6, 3050.0]; routed all services under-floor giving >3089 mm clearance below ceiling deflectors."},
            {"sheet": "A-301", "note": "Containment roof 1530 mm wide, 55.5 mm thick at +2000; in-aisle head 110 mm below (+1890 mm) (Detail 3)", "application": "Modeled 4 roof panels at Z=[2000, 2055.5] and 10 in-aisle heads at Z=[1890, 2000]."},
            {"sheet": "A-601", "note": "94 cabinets (44 C1, 44 C2, 2 N1, 4 N2), 42U, 2000 mm H, 8.0 kW, 1363 kg; 16 CRAHs; 4 PDUs", "application": "Modeled exact bay sequences, sizes, facings, tags, and Pset_DCM_* properties for all 94 racks, 16 CRAHs, and 4 PDUs."},
            {"sheet": "A-602", "note": "Detail 4 Vertical Budget: Standoff (+2564.6) falls below clear height (+2600) -> no overhead pathway zone; 545 mm under-floor pathway zone", "application": "Routed 100% of CT-1, BW-1, and CHW-1 in the 545 mm under-floor pathway zone [-600, -55]."},
            {"sheet": "A-602", "note": "CAC-BC: 4 roof panels (1530 x 55.5 at +2000) and 4 end doors (60 x 2055.5)", "application": "Modeled all 4 roof panels and 4 flush exterior end doors with zero overlap."},
            {"sheet": "A-602", "note": "Pathway sections: CT-1 683x127, BW-1 128x147, CHW-1 DN100 bare OD 114.3, insulate 25 min", "application": "Applied exact cross-sections to every extruded MEP segment."},
            {"sheet": "M-101", "note": "CHW entry at (0, 12470), DN100 bare 114.3 mm, insulate 25 mm min ASHRAE 90.1, ASTM C585 jacketed OD 168.3 mm coordinated for clash (Note 4)", "application": "Modeled CHW-1 at 168.3 mm OD from (0, 12470) with >=30.85 mm extra vertical clearance to slab and >=48.85 mm to busway (clash-free even under additional +25.4 mm padding)."},
            {"sheet": "M-101", "note": "Serve all 4 cabinet rows and all 16 CRAHs (4 perimeter + 12 in-row); 914 mm in-row CRAH service clearance", "application": "3-spine under-floor CHW network covers all 4 rows (86.8%-100%) and passes within 1500 mm 2D / 2000 mm 3D of every CRAH with explicit CHWDrop terminations."},
            {"sheet": "E-101", "note": "Busway + Telecom entry at (0, 12470); 300 mm separation on >=1 axis per ANSI/TIA-942 7.3.1 Table 2 (Note 6)", "application": "Non-crossing nested planar routing achieves >= 344.5 mm horizontal separation between every CT-1 and BW-1 segment."},
            {"sheet": "E-101", "note": "Busway support at 1500 mm max per NFPA 70 Art. 368 (Note 4)", "application": f"Placed {len(supports)} BuswaySupport pedestals; max achieved unsupported span = {max_bw_support_span:.1f} mm (<= 1500 mm)."},
            {"sheet": "E-101", "note": "1800 mm dedicated electrical space above every PDU per NFPA 70 110.26(E) (Note 7); 900 mm front working space per 110.26(A) (Note 8)", "application": "Zero piping above (or within 815 mm XY of) any PDU; front working spaces clear of all equipment and routes."},
            {"sheet": "F-101", "note": "94 ceiling heads (1250/2500 typ grid, relocated at notch & column C2) + 10 in-aisle heads under CAC-BC (>1200 mm obstruction, NFPA 13 10.2.7.4.2)", "application": "Modeled all 104 sprinkler heads at exact plan coordinates and elevations; no sprinklers below access floor (Note 7); >1955 mm clearance below every deflector."},
        ],
    }
    recon_path = out_file.parent / "reconciliation.json"
    recon_path.write_text(json.dumps(reconciliation, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    OUT_PATH = sys.argv[1] if len(sys.argv) > 1 else "output/model.ifc"
    build_model(OUT_PATH)
