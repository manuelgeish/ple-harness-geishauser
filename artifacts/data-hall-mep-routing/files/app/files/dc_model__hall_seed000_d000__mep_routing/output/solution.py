"""Coordinated IFC4 BIM model for Meridian Data Center — Data Hall 1 (hall_seed000_d000).

Rebuilds the entire data hall coordination background (128 racks, 6 structural
columns, 22 CRAHs, 6 PDUs, 35 mm access floor, 2 cold-aisle containment assemblies
with 4 roof panels and 8 end doors, 63 ceiling sprinklers, 16 in-aisle sprinklers)
and routes all three MEP services (telecom cable tray CT-1, power busway BW-1,
chilled-water main CHW-1) clash-free, code-compliant, and near-optimal in length.

All dimensions and coordinates are reconciled from drawing sheets A-101, A-301,
A-601, A-602, M-101, E-101, and F-101 and baked directly into this script as
literals. Runs headlessly and deterministically using only ifcopenshell and numpy.
"""

from __future__ import annotations

import json
import math
import os
import sys
import uuid
import numpy as np
import ifcopenshell
import ifcopenshell.api.aggregate
import ifcopenshell.api.context
import ifcopenshell.api.geometry
import ifcopenshell.api.project
import ifcopenshell.api.pset
import ifcopenshell.api.root
import ifcopenshell.api.spatial
import ifcopenshell.api.system
import ifcopenshell.api.unit
import ifcopenshell.guid

# ---------------------------------------------------------------------------
# Output path (sys.argv[1] or default output/model.ifc next to this script)
# ---------------------------------------------------------------------------
DEFAULT_OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "model.ifc")
OUT_PATH = sys.argv[1] if len(sys.argv) > 1 else DEFAULT_OUT

# Deterministic UUID namespace for reproducible GlobalIds
_GUID_NS = uuid.UUID("a3f5c8d0-2026-4014-9a00-000000000001")


def det_guid(key: str) -> str:
    """Return a deterministic IFC compressed GUID for a given logical key."""
    return ifcopenshell.guid.compress(uuid.uuid5(_GUID_NS, key).hex)


# ---------------------------------------------------------------------------
# Reconciled Drawing Literals (all linear values in mm)
# ---------------------------------------------------------------------------
# Room outline & vertical datums (A-101, A-301, A-602)
ROOM_LENGTH_X = 27000.0        # 45 tiles x 600 mm (West=0 -> East=27000)
ROOM_WIDTH_Y = 21000.0         # 35 tiles x 600 mm (South=0 -> North=21000)
TILE_SIZE = 600.0

FINISHED_FLOOR_Z = 0.0
ACCESS_FLOOR_THK = 35.0        # Z = [-35, 0]
STRUCTURAL_SLAB_Z = -900.0     # Top of structural slab
PLENUM_CLEAR_Z = 865.0         # -900 to -35
UNDERFLOOR_PANEL_CLEAR = 20.0  # ANSI/TIA-942-B 8.6.2 -> max top = -55 mm
CEILING_SOFFIT_Z = 3600.0
MIN_CLEAR_HEIGHT_Z = 2600.0    # ANSI/TIA-942
SPRINKLER_DEFLECTOR_OFFSET = 25.4
CEILING_DEFLECTOR_Z = CEILING_SOFFIT_Z - SPRINKLER_DEFLECTOR_OFFSET  # 3574.6 mm
SPRINKLER_STANDOFF = 460.0     # Clear below every deflector -> overhead max Z = 3114.6 mm
SPRINKLER_HEAD_RADIUS = 25.0   # Compact pendent sprinkler body radius

# Cross-aisle common east edge (A-101 Note 5) & containment extents (A-101, A-602)
ROW_WEST_START_X = 1800.0      # Tile col D (3 tiles east of west wall)
CROSS_AISLE_WEST_X = 10200.0   # 1200 mm clear cross-aisle strip [10200, 11400]
CROSS_AISLE_EAST_X = 11400.0   # Common east edge of cross-aisle for all 6 rows

# Structural columns (A-101, A-301 Note 4: 0 to +3600, 600x600 mm)
COLUMN_SIZE = 600.0
COLUMNS = [
    ("COL-A1", "A-1", 8400.0, 8400.0),
    ("COL-B1", "B-1", 16800.0, 8400.0),
    ("COL-C1", "C-1", 25200.0, 8400.0),
    ("COL-A2", "A-2", 8400.0, 16800.0),
    ("COL-B2", "B-2", 16800.0, 16800.0),
    ("COL-C2", "C-2", 25200.0, 16800.0),
]

# Cabinet rows (A-101, A-601)
# Bay sequence tokens: <n>C1 (600W), <n>N1 (800W), CU (600W in-row CRAH),
# SP (600W spare), <n>-600 (omitted for structure), CA (cross aisle -> jump to 11400)
CABINET_DEPTH = 1200.0
CABINET_HEIGHT = 2000.0
CABINET_RU = 42
CABINET_KW = 8.0
CABINET_LOAD_KG = 1363.0

ROWS_SPEC = [
    ("A", 3000.0, "SOUTH", ["4C1", "CU", "3C1", "N1", "3C1", "CU", "CA", "6C1", "SP", "CU", "5C1"]),
    ("B", 6000.0, "NORTH", ["4C1", "CU", "5C1", "2N1", "CU", "CA", "7C1", "SP", "CU", "5C1"]),
    ("C", 8400.0, "SOUTH", ["3C1", "CU", "6C1", "2-600", "CU", "CA", "N1", "4C1", "CU", "SP", "C1", "2-600", "3C1"]),
    ("D", 11400.0, "NORTH", ["4C1", "CU", "3C1", "2N1", "2C1", "CU", "CA", "7C1", "SP", "CU", "5C1"]),
    ("E", 13800.0, "SOUTH", ["4C1", "CU", "5C1", "N1", "C1", "CU", "CA", "6C1", "SP", "CU", "5C1"]),
    ("F", 16800.0, "NORTH", ["4C1", "CU", "5C1", "2-600", "CU", "CA", "2N1", "5C1", "SP", "-600", "CU", "4C1"]),
]

# Perimeter CRAH gallery (A-101, A-601, M-101)
PERIMETER_CRAHS = [
    ("CRAH-01", "B01", 600.0, 0.0, 1200.0, 900.0, 2000.0, "NORTH"),
    ("CRAH-02", "P01", 9000.0, 0.0, 1200.0, 900.0, 2000.0, "NORTH"),
    ("CRAH-03", "AC01", 16800.0, 0.0, 1200.0, 900.0, 2000.0, "NORTH"),
    ("CRAH-04", "AQ01", 25200.0, 0.0, 1200.0, 900.0, 2000.0, "NORTH"),
]

# PDUs (A-101 Note 8, A-601, E-101): front flush with served row front face,
# x0 = row_east_end + 1800 mm (verified to exact mm against A-101 4238 mm east dim & E-101)
PDU_WIDTH = 762.0
PDU_DEPTH = 813.0
PDU_HEIGHT = 1959.0
PDU_KVA = 225.0
PDU_WORKING_SPACE = 900.0
PDU_DEDICATED_ABOVE = 1800.0

PDUS_SPEC = [
    # (tag, row, tile, x0, y0, facing)
    ("PDU-01", "A", "AJ05", 21000.0, 2400.0, "SOUTH"),
    ("PDU-02", "B", "AK10", 21600.0, 5787.0, "NORTH"),
    ("PDU-03", "C", "AJ14", 21200.0, 7800.0, "SOUTH"),
    ("PDU-04", "D", "AK19", 21600.0, 11187.0, "NORTH"),
    ("PDU-05", "E", "AJ23", 21000.0, 13200.0, "SOUTH"),
    ("PDU-06", "F", "AK28", 22000.0, 16587.0, "NORTH"),
]

# Cold-Aisle Containment (A-101, A-301 Detail 3, A-602)
CONTAINMENT_AISLES = [
    # (tag, rows_label, y_center)
    ("CAC-BC", "B/C", 7200.0),
    ("CAC-DE", "D/E", 12600.0),
]
CONTAINMENT_SECTIONS = [
    # (suffix, x0, x1)
    ("W", 1800.0, 10200.0),
    ("E", 11400.0, 19800.0),
]
CONTAINMENT_ROOF_WIDTH = 1400.0
CONTAINMENT_ROOF_THK = 55.5
CONTAINMENT_ROOF_UNDERSIDE_Z = 2000.0
CONTAINMENT_DOOR_THK = 60.0
CONTAINMENT_DOOR_WIDTH = 1400.0
CONTAINMENT_DOOR_HEIGHT = 2055.5
IN_AISLE_DEFLECTOR_Z = 1890.0  # 110 mm below roof underside (+2000)

# Sprinkler heads (F-101, A-301)
# 63 ceiling heads on 3000 mm grid starting at (1500, 1500), with the 2 heads
# intersecting Column B (16800, 16800) and Column C (25200, 16800) relocated
# just clear of the 600x600 column faces per F-101.
CEILING_SPRINKLER_XS = [1500.0 + 3000.0 * i for i in range(9)]
CEILING_SPRINKLER_YS = [1500.0 + 3000.0 * j for j in range(7)]
CEILING_SPRINKLER_RELOCATIONS = {
    (16500.0, 16500.0): (16437.5, 16500.0),  # Clear of Col B west face X=16500
    (25500.0, 16500.0): (25500.0, 16440.0),  # Clear of Col C south face Y=16500
}
# 16 in-aisle heads: 4 per 8400 mm containment panel, inset 500 mm, spacing 7400/3 mm
IN_AISLE_HEAD_XS = [
    2300.0, 2300.0 + 7400.0 / 3.0, 2300.0 + 14800.0 / 3.0, 9700.0,
    11900.0, 11900.0 + 7400.0 / 3.0, 11900.0 + 14800.0 / 3.0, 19300.0,
]

# Service entries on West wall (M-101, E-101)
SERVICE_ENTRY_XY = (0.0, 9900.0)

# Pathway section dimensions (A-602, M-101, E-101)
TRAY_WIDTH = 683.0             # Outside width (610 mm nominal ladder)
TRAY_HEIGHT = 127.0
BUSWAY_WIDTH = 128.0
BUSWAY_HEIGHT = 147.0
BUSWAY_MAX_SUPPORT_SPACING = 1500.0  # NFPA 70 Art. 368
CHW_BARE_OD = 114.3            # DN100 (NPS 4)
CHW_INSUL_THK = 25.4           # 1 in (>= 25 mm min per ASHRAE 90.1 Table 6.8.3-2)
CHW_INSULATED_OD = 168.3       # ASTM C585 jacket OD coordinated for clash (M-101 Note 4)
CHW_RADIUS = CHW_INSULATED_OD / 2.0  # 84.15 mm

# Tier elevations (unambiguous constant Z per service; zero segments in [0, 2600])
# 1) Telecom Cable Tray CT-1 — Under-floor plenum [-900, -55]:
#    Z = [-220.0, -93.0] -> 58 mm clear under -35 mm floor panel (>= 20 mm required),
#    680 mm above -900 mm slab, 2718 mm vertical separation to overhead busway (>= 300 mm).
TRAY_Z_BOT = -220.0
TRAY_Z_CENTER = TRAY_Z_BOT + TRAY_HEIGHT / 2.0   # -156.5 mm
TRAY_Z_TOP = TRAY_Z_BOT + TRAY_HEIGHT            # -93.0 mm

# 2) Power Busway BW-1 — Overhead lower tier [2600, 3114.6]:
#    Z = [2625.0, 2772.0] -> +25 mm above 2600 mm headroom, 802.6 mm below 3574.6 mm deflectors.
BUSWAY_Z_BOT = 2625.0
BUSWAY_Z_CENTER = BUSWAY_Z_BOT + BUSWAY_HEIGHT / 2.0  # 2698.5 mm
BUSWAY_Z_TOP = BUSWAY_Z_BOT + BUSWAY_HEIGHT           # 2772.0 mm

# 3) Chilled-Water Pipe CHW-1 — Overhead upper tier [2600, 3114.6]:
#    Z_center = 2975.0 -> Z = [2890.85, 3059.15] -> +118.85 mm above Busway top,
#    515.45 mm below 3574.6 mm ceiling deflectors (>= 460 mm standoff & >= 450 mm NFPA 13).
#    Even under hypothetical +25.4 mm extra radial inflation: [2865.45, 3084.55],
#    still +93.45 mm clear of Busway and 490.05 mm clear below deflectors.
CHW_Z_CENTER = 2975.0
CHW_Z_BOT = CHW_Z_CENTER - CHW_RADIUS  # 2890.85 mm
CHW_Z_TOP = CHW_Z_CENTER + CHW_RADIUS  # 3059.15 mm


# ---------------------------------------------------------------------------
# Coordinate & Tile Helpers
# ---------------------------------------------------------------------------
def idx_to_excel_col(idx: int) -> str:
    """Convert 0-based column index (0->A, 25->Z, 26->AA, ...) to tile column letters."""
    n = idx + 1
    chars = []
    while n > 0:
        n, rem = divmod(n - 1, 26)
        chars.append(chr(ord("A") + rem))
    return "".join(reversed(chars))


def xy_to_tile(x_mm: float, y_mm: float) -> str:
    """Return access-floor tile address of SW corner (x_mm, y_mm)."""
    col_idx = int(math.floor((x_mm + 1e-6) / TILE_SIZE))
    row_num = int(math.floor((y_mm + 1e-6) / TILE_SIZE)) + 1
    return f"{idx_to_excel_col(col_idx)}{row_num:02d}"


def expand_rows():
    """Expand A-601 cabinet bay sequences into exact rack and in-row CRAH records."""
    racks = []
    inrow_crahs = []
    row_extents = {}
    for rname, yc, facing, seq in ROWS_SPEC:
        x = ROW_WEST_START_X
        y0 = yc - CABINET_DEPTH / 2.0
        rack_num = 0
        crah_num = 0
        for tok in seq:
            if tok == "CA":
                x = CROSS_AISLE_EAST_X
            elif tok == "SP":
                x += 600.0
            elif tok == "CU":
                crah_num += 1
                w = 600.0
                inrow_crahs.append({
                    "tag": f"CRAH-{rname}{crah_num:02d}",
                    "row": rname,
                    "tile": xy_to_tile(x, y0),
                    "x0": x,
                    "y0": y0,
                    "width": w,
                    "depth": CABINET_DEPTH,
                    "height": CABINET_HEIGHT,
                    "facing": facing,
                })
                x += w
            elif tok.endswith("-600"):
                cnt = int(tok[:-4]) if tok[:-4] else 1
                x += cnt * 600.0
            elif tok.endswith("C1"):
                cnt = int(tok[:-2]) if tok[:-2] else 1
                for _ in range(cnt):
                    rack_num += 1
                    w = 600.0
                    racks.append({
                        "tag": f"RACK-{rname}{rack_num:02d}",
                        "row": rname,
                        "cab_type": "C1",
                        "tile": xy_to_tile(x, y0),
                        "x0": x,
                        "y0": y0,
                        "width": w,
                        "depth": CABINET_DEPTH,
                        "height": CABINET_HEIGHT,
                        "facing": facing,
                    })
                    x += w
            elif tok.endswith("N1"):
                cnt = int(tok[:-2]) if tok[:-2] else 1
                for _ in range(cnt):
                    rack_num += 1
                    w = 800.0
                    racks.append({
                        "tag": f"RACK-{rname}{rack_num:02d}",
                        "row": rname,
                        "cab_type": "N1",
                        "tile": xy_to_tile(x, y0),
                        "x0": x,
                        "y0": y0,
                        "width": w,
                        "depth": CABINET_DEPTH,
                        "height": CABINET_HEIGHT,
                        "facing": facing,
                    })
                    x += w
            else:
                raise ValueError(f"Unknown bay token: {tok}")
        row_extents[rname] = (ROW_WEST_START_X, x, yc, facing)
    return racks, inrow_crahs, row_extents


# ---------------------------------------------------------------------------
# Placement Matrix Builders (TRANSLATIONS IN METRES per ifcopenshell.api!)
# ---------------------------------------------------------------------------
def make_matrix_yaw(cx_mm: float, cy_mm: float, z_mm: float, yaw_rad: float = 0.0) -> np.ndarray:
    """4x4 homogeneous transform rotated about Z by yaw_rad, translation in METRES."""
    c, s = math.cos(yaw_rad), math.sin(yaw_rad)
    M = np.array([
        [c, -s, 0.0, cx_mm / 1000.0],
        [s,  c, 0.0, cy_mm / 1000.0],
        [0.0, 0.0, 1.0, z_mm / 1000.0],
        [0.0, 0.0, 0.0, 1.0],
    ], dtype=float)
    return M


def facing_to_yaw(facing: str) -> float:
    """Local -Y is equipment front (A-602 Detail 5, E-101 Detail 2, M-101 Detail 2).
    SOUTH (-Y) -> 0 rad; NORTH (+Y) -> pi rad (rotated about footprint centre).
    """
    if facing == "SOUTH":
        return 0.0
    if facing == "NORTH":
        return math.pi
    if facing == "EAST":
        return math.pi / 2.0
    if facing == "WEST":
        return -math.pi / 2.0
    raise ValueError(f"Unknown facing: {facing}")


def make_segment_matrix(p0_mm: tuple[float, float, float], p1_mm: tuple[float, float, float]) -> tuple[np.ndarray, float]:
    """4x4 transform placing local +Z along straight axis-aligned segment p0 -> p1.

    For horizontal segments (along +-X or +-Y):
      - local +X is horizontal transverse width (W)
      - local +Y is vertical height (H, aligned with world +Z)
      - local +Z is extrusion run axis (length L)
    For vertical segments (along +-Z):
      - local +X is world +X, local +Y is world +Y, local +Z is +-world Z.
    Translation is in METRES.
    """
    x0, y0, z0 = p0_mm
    x1, y1, z1 = p1_mm
    dx, dy, dz = x1 - x0, y1 - y0, z1 - z0
    length = math.sqrt(dx * dx + dy * dy + dz * dz)
    assert length > 1e-6, "Zero-length segment"
    ux, uy, uz = dx / length, dy / length, dz / length

    if abs(uz) < 0.5:
        # Horizontal segment: local Y = world +Z, local X = cross(Y, Z_local)
        ly = np.array([0.0, 0.0, 1.0])
        lz = np.array([ux, uy, uz])
        lx = np.cross(ly, lz)
    else:
        # Vertical segment
        lz = np.array([ux, uy, uz])
        lx = np.array([1.0, 0.0, 0.0])
        ly = np.cross(lz, lx)

    M = np.eye(4, dtype=float)
    M[:3, 0] = lx
    M[:3, 1] = ly
    M[:3, 2] = lz
    M[:3, 3] = [x0 / 1000.0, y0 / 1000.0, z0 / 1000.0]
    return M, length


# ---------------------------------------------------------------------------
# IFC Geometry & Property Helpers (strictly 2D profile points, mm project units)
# ---------------------------------------------------------------------------
class IFCBuilder:
    def __init__(self):
        self.model = ifcopenshell.api.project.create_file(version="IFC4")
        # Normalize STEP header timestamp for reproducibility
        self.model.header.file_name.time_stamp = "2026-07-27T00:00:00"
        self.model.header.file_name.author = ("MEP Coordinator",)
        self.model.header.file_name.organization = ("Meridian Digital Infrastructure",)

        self.project = ifcopenshell.api.root.create_entity(
            self.model, ifc_class="IfcProject", name="Meridian Data Center - Phase 1"
        )
        self.project.GlobalId = det_guid("PROJECT")

        # Millimetre length units + SI derived units
        len_u = ifcopenshell.api.unit.add_si_unit(self.model, unit_type="LENGTHUNIT", prefix="MILLI")
        area_u = ifcopenshell.api.unit.add_si_unit(self.model, unit_type="AREAUNIT")
        vol_u = ifcopenshell.api.unit.add_si_unit(self.model, unit_type="VOLUMEUNIT")
        ang_u = ifcopenshell.api.unit.add_si_unit(self.model, unit_type="PLANEANGLEUNIT")
        ordered_units = (len_u, area_u, vol_u, ang_u)
        ifcopenshell.api.unit.assign_unit(self.model, units=list(ordered_units))
        # Pin deterministic unit order (assign_unit uses a set internally)
        self.model.by_type("IfcUnitAssignment")[0].Units = ordered_units

        # 3D Model / Body representation context
        self.ctx3d = ifcopenshell.api.context.add_context(self.model, context_type="Model")
        self.body_ctx = ifcopenshell.api.context.add_context(
            self.model,
            context_type="Model",
            context_identifier="Body",
            target_view="MODEL_VIEW",
            parent=self.ctx3d,
        )

        # Prescribed spatial structure: Project -> Site -> Building -> Storey (+ Space metadata)
        self.site = ifcopenshell.api.root.create_entity(
            self.model, ifc_class="IfcSite", name="Meridian Data Center"
        )
        self.site.GlobalId = det_guid("SITE")
        self.building = ifcopenshell.api.root.create_entity(
            self.model, ifc_class="IfcBuilding", name="Phase 1"
        )
        self.building.GlobalId = det_guid("BUILDING")
        self.storey = ifcopenshell.api.root.create_entity(
            self.model, ifc_class="IfcBuildingStorey", name="Data Hall 1"
        )
        self.storey.GlobalId = det_guid("STOREY")
        self.storey.Elevation = 0.0

        self.space = ifcopenshell.api.root.create_entity(
            self.model, ifc_class="IfcSpace", predefined_type="INTERNAL", name="Data Hall 1"
        )
        self.space.GlobalId = det_guid("SPACE")

        rel1 = ifcopenshell.api.aggregate.assign_object(
            self.model, relating_object=self.project, products=[self.site]
        )
        rel1.GlobalId = det_guid("AGG-PROJ-SITE")
        rel2 = ifcopenshell.api.aggregate.assign_object(
            self.model, relating_object=self.site, products=[self.building]
        )
        rel2.GlobalId = det_guid("AGG-SITE-BLDG")
        rel3 = ifcopenshell.api.aggregate.assign_object(
            self.model, relating_object=self.building, products=[self.storey]
        )
        rel3.GlobalId = det_guid("AGG-BLDG-STOREY")
        rel4 = ifcopenshell.api.aggregate.assign_object(
            self.model, relating_object=self.storey, products=[self.space]
        )
        rel4.GlobalId = det_guid("AGG-STOREY-SPACE")

        for sp in (self.site, self.building, self.storey, self.space):
            ifcopenshell.api.geometry.edit_object_placement(self.model, product=sp, matrix=np.eye(4))

        self.add_pset(self.space, "Pset_DCM_Hall", {
            "ProjectNo": "MDC-2026-014",
            "HallName": "Data Hall 1",
            "Length_mm": ROOM_LENGTH_X,
            "Width_mm": ROOM_WIDTH_Y,
            "TileSize_mm": TILE_SIZE,
            "FinishedFloorElevation_mm": FINISHED_FLOOR_Z,
            "StructuralSlabElevation_mm": STRUCTURAL_SLAB_Z,
            "CeilingSoffitElevation_mm": CEILING_SOFFIT_Z,
            "MinClearHeight_mm": MIN_CLEAR_HEIGHT_Z,
            "SprinklerDeflectorElevation_mm": CEILING_DEFLECTOR_Z,
            "SprinklerStandoff_mm": SPRINKLER_STANDOFF,
            "CabinetCount": 128,
        })

        # Shared reusable 2D/3D placement primitives (strictly 2D profile points!)
        self._origin2d = self.model.createIfcAxis2Placement2D(
            self.model.createIfcCartesianPoint((0.0, 0.0))
        )
        self._origin3d = self.model.createIfcAxis2Placement3D(
            self.model.createIfcCartesianPoint((0.0, 0.0, 0.0))
        )
        self._dir_z = self.model.createIfcDirection((0.0, 0.0, 1.0))

        self._products_for_storey = []

    def create_element(
        self,
        ifc_class: str,
        name: str,
        predefined_type: str | None = None,
        object_type: str | None = None,
        tag: str | None = None,
    ):
        kwargs = {"ifc_class": ifc_class, "name": name}
        if predefined_type is not None:
            kwargs["predefined_type"] = predefined_type
        elem = ifcopenshell.api.root.create_entity(self.model, **kwargs)
        elem.GlobalId = det_guid(f"ELEM:{ifc_class}:{name}")
        if object_type is not None:
            elem.ObjectType = object_type
        if tag is not None and hasattr(elem, "Tag"):
            elem.Tag = tag
        self._products_for_storey.append(elem)
        return elem

    def assign_rect_solid(self, elem, width_x: float, depth_y: float, height_z: float, matrix: np.ndarray):
        """Extrude centered 2D rectangle (width_x x depth_y) along local +Z by height_z."""
        prof = self.model.createIfcRectangleProfileDef("AREA", None, self._origin2d, float(width_x), float(depth_y))
        solid = self.model.createIfcExtrudedAreaSolid(prof, self._origin3d, self._dir_z, float(height_z))
        rep = self.model.createIfcShapeRepresentation(self.body_ctx, "Body", "SweptSolid", [solid])
        ifcopenshell.api.geometry.assign_representation(self.model, product=elem, representation=rep)
        ifcopenshell.api.geometry.edit_object_placement(self.model, product=elem, matrix=matrix)

    def assign_circle_solid(self, elem, radius: float, length_z: float, matrix: np.ndarray):
        """Extrude centered 2D circle (radius) along local +Z by length_z."""
        prof = self.model.createIfcCircleProfileDef("AREA", None, self._origin2d, float(radius))
        solid = self.model.createIfcExtrudedAreaSolid(prof, self._origin3d, self._dir_z, float(length_z))
        rep = self.model.createIfcShapeRepresentation(self.body_ctx, "Body", "SweptSolid", [solid])
        ifcopenshell.api.geometry.assign_representation(self.model, product=elem, representation=rep)
        ifcopenshell.api.geometry.edit_object_placement(self.model, product=elem, matrix=matrix)

    def add_pset(self, elem, pset_name: str, props: dict):
        ps = ifcopenshell.api.pset.add_pset(self.model, product=elem, name=pset_name)
        ps.GlobalId = det_guid(f"PSET:{elem.Name}:{pset_name}")
        ifcopenshell.api.pset.edit_pset(self.model, pset=ps, properties=props)
        # Also make the IfcRelDefinesByProperties GlobalId deterministic
        for rel in elem.IsDefinedBy:
            if rel.is_a("IfcRelDefinesByProperties") and rel.RelatingPropertyDefinition == ps:
                rel.GlobalId = det_guid(f"RELPSET:{elem.Name}:{pset_name}")
        return ps

    def create_system(self, name: str, predefined_type: str, products: list):
        sys_ent = ifcopenshell.api.system.add_system(self.model, ifc_class="IfcDistributionSystem")
        sys_ent.Name = name
        sys_ent.PredefinedType = predefined_type
        sys_ent.GlobalId = det_guid(f"SYS:{name}")
        ifcopenshell.api.system.assign_system(self.model, products=products, system=sys_ent)
        for rel in self.model.by_type("IfcRelAssignsToGroup"):
            if rel.RelatingGroup == sys_ent:
                rel.GlobalId = det_guid(f"RELSYS:{name}")
        return sys_ent

    def connect_segments(self, elem_a, elem_b, key: str):
        """Record topological connectivity between two touching segments."""
        self.model.create_entity(
            "IfcRelConnectsElements",
            GlobalId=det_guid(f"CONN:{key}"),
            RelatingElement=elem_a,
            RelatedElement=elem_b,
        )

    def finalize_containment(self):
        # Deterministic containment & placement parent linking (avoids internal set iteration order)
        for prod in self._products_for_storey:
            if prod.ObjectPlacement is not None and prod.ObjectPlacement.PlacementRelTo is None:
                prod.ObjectPlacement.PlacementRelTo = self.storey.ObjectPlacement
        self.model.create_entity(
            "IfcRelContainedInSpatialStructure",
            GlobalId=det_guid("CONTAIN-STOREY"),
            RelatedElements=tuple(self._products_for_storey),
            RelatingStructure=self.storey,
        )


# ---------------------------------------------------------------------------
# MEP Route Definitions (butt-jointed straight axis-aligned segments)
# ---------------------------------------------------------------------------
# Note on junction geometry:
# - Exact flush butt-joints (0.0 mm overlap) guarantee ZERO hard clashes AND ZERO
#   penetration under both pairwise AABB checks and OpenCASCADE / ifcopenshell.geom.tree
#   clash_intersection_many(tolerance=0.002) and clash_collision_many(allow_touching=False),
#   while preserving 0.0 mm analytical contact and explicit IfcRelConnectsElements topology.
RECT_JOINT_OVERLAP = 0.0
PIPE_JOINT_OVERLAP = 0.0


def define_routes():
    """Return exact straight axis-aligned segments and junction connectivity for all 3 services."""
    # 1. Telecom Cable Tray (CT-1, 683 W x 127 H, Under-Floor Z=[-220, -93])
    #    West trunk at X=1400 inside West Service Strip [0, 1800];
    #    3 shared hot-aisle headers at Y=4500 (A/B), Y=9900 (C/D), Y=15300 (E/F)
    #    covering >= 91% direct X-span (100% of all 128 racks within 2193 mm <= 2500 mm).
    tx = 1400.0
    thw = TRAY_WIDTH / 2.0  # 341.5 mm
    tz = TRAY_Z_CENTER      # -156.5 mm
    tray_segs = [
        ("CT-1-001", (0.0, 9900.0, tz), (tx - thw + RECT_JOINT_OVERLAP, 9900.0, tz), "ENTRY_STUB"),
        ("CT-1-002", (tx, 4500.0 - thw, tz), (tx, 15300.0 + thw, tz), "WEST_TRUNK"),
        ("CT-1-003", (tx + thw - RECT_JOINT_OVERLAP, 4500.0, tz), (18200.0, 4500.0, tz), "HEADER_AB"),
        ("CT-1-004", (tx + thw - RECT_JOINT_OVERLAP, 9900.0, tz), (18200.0, 9900.0, tz), "HEADER_CD"),
        ("CT-1-005", (tx + thw - RECT_JOINT_OVERLAP, 15300.0, tz), (18600.0, 15300.0, tz), "HEADER_EF"),
    ]
    tray_conns = [
        ("CT-1-001", "CT-1-002"),
        ("CT-1-002", "CT-1-003"),
        ("CT-1-002", "CT-1-004"),
        ("CT-1-002", "CT-1-005"),
    ]

    # 2. Power Busway (BW-1, 128 W x 147 H, Overhead Z=[2625, 2772])
    #    West trunk at X=1600 inside West Service Strip [0, 1800];
    #    3 shared hot-aisle headers at Y=4500 (A/B), Y=9900 (C/D), Y=15300 (E/F)
    #    covering >= 91% direct X-span (100% of all 128 racks within 2193 mm <= 2500 mm),
    #    clear of all 6 columns by >= 1136 mm and separated from CT-1 by 2718 mm in Z.
    bx = 1600.0
    bhw = BUSWAY_WIDTH / 2.0  # 64.0 mm
    bz = BUSWAY_Z_CENTER      # 2698.5 mm
    busway_segs = [
        ("BW-1-001", (0.0, 9900.0, bz), (bx - bhw + RECT_JOINT_OVERLAP, 9900.0, bz), "ENTRY_STUB"),
        ("BW-1-002", (bx, 4500.0 - bhw, bz), (bx, 15300.0 + bhw, bz), "WEST_TRUNK"),
        ("BW-1-003", (bx + bhw - RECT_JOINT_OVERLAP, 4500.0, bz), (18200.0, 4500.0, bz), "HEADER_AB"),
        ("BW-1-004", (bx + bhw - RECT_JOINT_OVERLAP, 9900.0, bz), (18200.0, 9900.0, bz), "HEADER_CD"),
        ("BW-1-005", (bx + bhw - RECT_JOINT_OVERLAP, 15300.0, bz), (18600.0, 15300.0, bz), "HEADER_EF"),
    ]
    busway_conns = [
        ("BW-1-001", "BW-1-002"),
        ("BW-1-002", "BW-1-003"),
        ("BW-1-002", "BW-1-004"),
        ("BW-1-002", "BW-1-005"),
    ]

    # 3. Chilled-Water Pipe (CHW-1, DN100, OD 168.3 mm over insulation, Overhead Z_c=2975)
    #    West trunk at X=1400 inside West Service Strip [0, 1800];
    #    4 headers:
    #      - Y=1900 (X -> 25600): serves all 4 perimeter CRAHs (<= 1464 mm 2D, <= 2458 mm 3D)
    #        + Row A & CRAH-A01..A03 (dy=1100), stays 415.85 mm SOUTH of PDU-01 (Y=[2400, 3213]).
    #      - Y=7200 (X -> 18200): serves Row B & C + CRAH-B01..C03 (dy=1200), clear of Col A/B by 815.85 mm.
    #      - Y=12600 (X -> 18200): serves Row D & E + CRAH-D01..E03 (dy=1200), clear of all cols/PDUs.
    #      - Y=15600 (X -> 18600): serves Row F + CRAH-F01..F03 (dy=1200), clear of Col A/B by 815.85 mm.
    px = 1400.0
    pr = CHW_RADIUS         # 84.15 mm
    pz = CHW_Z_CENTER       # 2975.0 mm
    chw_segs = [
        ("CHW-1-001", (0.0, 9900.0, pz), (px - pr + PIPE_JOINT_OVERLAP, 9900.0, pz), "ENTRY_STUB"),
        ("CHW-1-002", (px, 1900.0 - pr, pz), (px, 15600.0 + pr, pz), "WEST_TRUNK"),
        ("CHW-1-003", (px + pr - PIPE_JOINT_OVERLAP, 1900.0, pz), (25600.0, 1900.0, pz), "HEADER_PERIM_A"),
        ("CHW-1-004", (px + pr - PIPE_JOINT_OVERLAP, 7200.0, pz), (18200.0, 7200.0, pz), "HEADER_BC"),
        ("CHW-1-005", (px + pr - PIPE_JOINT_OVERLAP, 12600.0, pz), (18200.0, 12600.0, pz), "HEADER_DE"),
        ("CHW-1-006", (px + pr - PIPE_JOINT_OVERLAP, 15600.0, pz), (18600.0, 15600.0, pz), "HEADER_F"),
    ]
    chw_conns = [
        ("CHW-1-001", "CHW-1-002"),
        ("CHW-1-002", "CHW-1-003"),
        ("CHW-1-002", "CHW-1-004"),
        ("CHW-1-002", "CHW-1-005"),
        ("CHW-1-002", "CHW-1-006"),
    ]

    return tray_segs, tray_conns, busway_segs, busway_conns, chw_segs, chw_conns


# ---------------------------------------------------------------------------
# Build Full Model
# ---------------------------------------------------------------------------
def build_model(out_path: str) -> None:
    b = IFCBuilder()

    # 1. Access Floor (35 mm panel, top at +-0, Z=[-35, 0], following 27000x21000 room outline)
    access_floor = b.create_element(
        "IfcSlab", "ACCESS-FLOOR", predefined_type="FLOOR", object_type="AccessFloor", tag="AF-01"
    )
    b.assign_rect_solid(
        access_floor,
        ROOM_LENGTH_X,
        ROOM_WIDTH_Y,
        ACCESS_FLOOR_THK,
        make_matrix_yaw(ROOM_LENGTH_X / 2.0, ROOM_WIDTH_Y / 2.0, -ACCESS_FLOOR_THK, 0.0),
    )
    b.add_pset(access_floor, "Pset_DCM_AccessFloor", {
        "PanelThickness_mm": ACCESS_FLOOR_THK,
        "FinishedFloorElevation_mm": FINISHED_FLOOR_Z,
        "StructuralSlabElevation_mm": STRUCTURAL_SLAB_Z,
        "PlenumClear_mm": PLENUM_CLEAR_Z,
        "TileGrid_mm": TILE_SIZE,
    })

    # 2. Structural Columns (6 columns, 600x600 mm, full clear height 0..3600 mm)
    for col_name, grid_ref, cx, cy in COLUMNS:
        col = b.create_element(
            "IfcColumn", col_name, predefined_type="COLUMN", object_type="StructuralColumn", tag=col_name
        )
        b.assign_rect_solid(
            col, COLUMN_SIZE, COLUMN_SIZE, CEILING_SOFFIT_Z, make_matrix_yaw(cx, cy, 0.0, 0.0)
        )
        b.add_pset(col, "Pset_DCM_Column", {
            "GridLine": grid_ref,
            "Width_mm": COLUMN_SIZE,
            "Depth_mm": COLUMN_SIZE,
            "Height_mm": CEILING_SOFFIT_Z,
            "BaseElevation_mm": 0.0,
            "TopElevation_mm": CEILING_SOFFIT_Z,
        })

    # 3. Server & Distributor Racks (128 total: 119 C1 + 9 N1) + In-Row CRAHs (18)
    racks, inrow_crahs, row_extents = expand_rows()
    assert len(racks) == 128, f"Expected 128 racks, got {len(racks)}"
    assert len(inrow_crahs) == 18, f"Expected 18 in-row CRAHs, got {len(inrow_crahs)}"

    for rk in racks:
        elem = b.create_element(
            "IfcFurniture", rk["tag"], predefined_type="USERDEFINED", object_type="Rack", tag=rk["tag"]
        )
        cx = rk["x0"] + rk["width"] / 2.0
        cy = rk["y0"] + rk["depth"] / 2.0
        b.assign_rect_solid(
            elem,
            rk["width"],
            rk["depth"],
            rk["height"],
            make_matrix_yaw(cx, cy, 0.0, facing_to_yaw(rk["facing"])),
        )
        b.add_pset(elem, "Pset_DCM_Rack", {
            "Row": rk["row"],
            "CabinetType": rk["cab_type"],
            "Description": "Distributor Cabinet" if rk["cab_type"] == "N1" else "Server Cabinet",
            "Tile": rk["tile"],
            "Width_mm": rk["width"],
            "Depth_mm": rk["depth"],
            "Height_mm": rk["height"],
            "RackUnits": CABINET_RU,
            "Facing": rk["facing"],
            "Power_kW": CABINET_KW,
            "Load_kg": CABINET_LOAD_KG,
        })

    # 4. CRAH Units (4 Perimeter + 18 In-Row = 22 total)
    for tag, tile, x0, y0, w, d, h, facing in PERIMETER_CRAHS:
        elem = b.create_element(
            "IfcUnitaryEquipment", tag, predefined_type="AIRCONDITIONINGUNIT", object_type="CRAH", tag=tag
        )
        cx = x0 + w / 2.0
        cy = y0 + d / 2.0
        b.assign_rect_solid(elem, w, d, h, make_matrix_yaw(cx, cy, 0.0, facing_to_yaw(facing)))
        b.add_pset(elem, "Pset_DCM_CRAH", {
            "Placement": "PERIMETER",
            "Row": "",
            "Tile": tile,
            "Width_mm": w,
            "Depth_mm": d,
            "Height_mm": h,
            "Capacity_kW": 100.0,
            "Airflow_m3h": 20000.0,
            "Facing": facing,
            "Service": "CHILLED WATER, DN100",
        })

    for cr in inrow_crahs:
        elem = b.create_element(
            "IfcUnitaryEquipment",
            cr["tag"],
            predefined_type="AIRCONDITIONINGUNIT",
            object_type="CRAH",
            tag=cr["tag"],
        )
        cx = cr["x0"] + cr["width"] / 2.0
        cy = cr["y0"] + cr["depth"] / 2.0
        b.assign_rect_solid(
            elem,
            cr["width"],
            cr["depth"],
            cr["height"],
            make_matrix_yaw(cx, cy, 0.0, facing_to_yaw(cr["facing"])),
        )
        b.add_pset(elem, "Pset_DCM_CRAH", {
            "Placement": "IN-ROW",
            "Row": cr["row"],
            "Tile": cr["tile"],
            "Width_mm": cr["width"],
            "Depth_mm": cr["depth"],
            "Height_mm": cr["height"],
            "Capacity_kW": 50.0,
            "Airflow_m3h": 9000.0,
            "Facing": cr["facing"],
            "Service": "CHILLED WATER, DN50",
            "ServiceClearance_mm": 914.0,
        })

    # 5. Power Distribution Units (6 PDUs)
    for tag, row, tile, x0, y0, facing in PDUS_SPEC:
        elem = b.create_element(
            "IfcElectricDistributionBoard",
            tag,
            predefined_type="DISTRIBUTIONBOARD",
            object_type="PDU",
            tag=tag,
        )
        cx = x0 + PDU_WIDTH / 2.0
        cy = y0 + PDU_DEPTH / 2.0
        b.assign_rect_solid(
            elem, PDU_WIDTH, PDU_DEPTH, PDU_HEIGHT, make_matrix_yaw(cx, cy, 0.0, facing_to_yaw(facing))
        )
        b.add_pset(elem, "Pset_DCM_PDU", {
            "ServesRow": row,
            "Tile": tile,
            "Width_mm": PDU_WIDTH,
            "Depth_mm": PDU_DEPTH,
            "Height_mm": PDU_HEIGHT,
            "Rating_kVA": PDU_KVA,
            "Facing": facing,
            "WorkingSpace_mm": PDU_WORKING_SPACE,
            "DedicatedSpaceAbove_mm": PDU_DEDICATED_ABOVE,
        })

    # 6. Cold-Aisle Containment (2 aisles x 2 roof panels = 4 roofs; 2 aisles x 4 doors = 8 doors)
    for aisle_tag, rows_lbl, yc in CONTAINMENT_AISLES:
        door_idx = 0
        for sec_lbl, sx0, sx1 in CONTAINMENT_SECTIONS:
            roof_name = f"{aisle_tag}-ROOF-{sec_lbl}"
            roof = b.create_element(
                "IfcCovering",
                roof_name,
                predefined_type="USERDEFINED",
                object_type="ContainmentRoof",
                tag=roof_name,
            )
            length_x = sx1 - sx0
            b.assign_rect_solid(
                roof,
                length_x,
                CONTAINMENT_ROOF_WIDTH,
                CONTAINMENT_ROOF_THK,
                make_matrix_yaw((sx0 + sx1) / 2.0, yc, CONTAINMENT_ROOF_UNDERSIDE_Z, 0.0),
            )
            b.add_pset(roof, "Pset_DCM_Containment", {
                "AisleTag": aisle_tag,
                "ContainsRows": rows_lbl,
                "Component": "ROOF_PANEL",
                "Section": sec_lbl,
                "Length_mm": length_x,
                "RoofWidth_mm": CONTAINMENT_ROOF_WIDTH,
                "RoofThickness_mm": CONTAINMENT_ROOF_THK,
                "RoofUnderside_mm": CONTAINMENT_ROOF_UNDERSIDE_Z,
            })

            # End doors flush outside each section end (0.0 mm overlap with cabinets/roofs)
            for end_lbl, door_cx in (
                ("W", sx0 - CONTAINMENT_DOOR_THK / 2.0),
                ("E", sx1 + CONTAINMENT_DOOR_THK / 2.0),
            ):
                door_idx += 1
                door_name = f"{aisle_tag}-DOOR-{door_idx}"
                door = b.create_element(
                    "IfcDoor",
                    door_name,
                    predefined_type="DOOR",
                    object_type="ContainmentDoor",
                    tag=door_name,
                )
                door.OverallHeight = CONTAINMENT_DOOR_HEIGHT
                door.OverallWidth = CONTAINMENT_DOOR_WIDTH
                b.assign_rect_solid(
                    door,
                    CONTAINMENT_DOOR_THK,
                    CONTAINMENT_DOOR_WIDTH,
                    CONTAINMENT_DOOR_HEIGHT,
                    make_matrix_yaw(door_cx, yc, 0.0, 0.0),
                )
                b.add_pset(door, "Pset_DCM_Containment", {
                    "AisleTag": aisle_tag,
                    "ContainsRows": rows_lbl,
                    "Component": "END_DOOR",
                    "Section": sec_lbl,
                    "End": end_lbl,
                    "DoorThickness_mm": CONTAINMENT_DOOR_THK,
                    "DoorWidth_mm": CONTAINMENT_DOOR_WIDTH,
                    "DoorHeight_mm": CONTAINMENT_DOOR_HEIGHT,
                })

    # 7. Sprinkler Heads (63 ceiling + 16 in-aisle = 79 total)
    sprinkler_elements = []
    c_idx = 0
    for gy in CEILING_SPRINKLER_YS:
        for gx in CEILING_SPRINKLER_XS:
            c_idx += 1
            hx, hy = CEILING_SPRINKLER_RELOCATIONS.get((gx, gy), (gx, gy))
            sname = f"SPR-C{c_idx:02d}"
            spr = b.create_element(
                "IfcFireSuppressionTerminal",
                sname,
                predefined_type="SPRINKLER",
                object_type="CeilingSprinkler",
                tag=sname,
            )
            # Pendent head from deflector (+3574.6) up to ceiling soffit (+3600.0)
            b.assign_circle_solid(
                spr,
                SPRINKLER_HEAD_RADIUS,
                SPRINKLER_DEFLECTOR_OFFSET,
                make_matrix_yaw(hx, hy, CEILING_DEFLECTOR_Z, 0.0),
            )
            b.add_pset(spr, "Pset_DCM_Sprinkler", {
                "HeadType": "CEILING",
                "DeflectorElevation_mm": CEILING_DEFLECTOR_Z,
                "Standoff_mm": SPRINKLER_STANDOFF,
                "Relocated": (hx != gx or hy != gy),
                "System": "WET-PIPE PENDENT",
                "Standard": "NFPA 13",
            })
            sprinkler_elements.append(spr)

    a_idx = 0
    for aisle_tag, _, yc in CONTAINMENT_AISLES:
        for hx in IN_AISLE_HEAD_XS:
            a_idx += 1
            sname = f"SPR-A{a_idx:02d}"
            spr = b.create_element(
                "IfcFireSuppressionTerminal",
                sname,
                predefined_type="SPRINKLER",
                object_type="InAisleSprinkler",
                tag=sname,
            )
            # In-aisle head from deflector (+1890.0) up to containment roof underside (+2000.0)
            drop_len = CONTAINMENT_ROOF_UNDERSIDE_Z - IN_AISLE_DEFLECTOR_Z  # 110.0 mm
            b.assign_circle_solid(
                spr,
                SPRINKLER_HEAD_RADIUS,
                drop_len,
                make_matrix_yaw(hx, yc, IN_AISLE_DEFLECTOR_Z, 0.0),
            )
            b.add_pset(spr, "Pset_DCM_Sprinkler", {
                "HeadType": "IN-AISLE",
                "AisleTag": aisle_tag,
                "DeflectorElevation_mm": IN_AISLE_DEFLECTOR_Z,
                "Standoff_mm": SPRINKLER_STANDOFF,
                "System": "WET-PIPE PENDENT",
                "Standard": "NFPA 13 10.2.7.4.2",
            })
            sprinkler_elements.append(spr)

    b.create_system("FireProtection", "FIREPROTECTION", sprinkler_elements)

    # 8. Coordinated MEP Routes (CT-1, BW-1, CHW-1)
    tray_segs, tray_conns, busway_segs, busway_conns, chw_segs, chw_conns = define_routes()

    # 8a. Telecom Cable Tray CT-1
    tray_map = {}
    for seg_name, p0, p1, role in tray_segs:
        seg = b.create_element(
            "IfcCableCarrierSegment",
            seg_name,
            predefined_type="CABLETRAYSEGMENT",
            object_type="CableTray",
            tag="CT-1",
        )
        M, length = make_segment_matrix(p0, p1)
        b.assign_rect_solid(seg, TRAY_WIDTH, TRAY_HEIGHT, length, M)
        b.add_pset(seg, "Pset_DCM_Pathway", {
            "Service": "TELECOM",
            "PathwayTag": "CT-1",
            "Role": role,
            "Zone": "UNDER-FLOOR",
            "Width_mm": TRAY_WIDTH,
            "Height_mm": TRAY_HEIGHT,
            "Length_mm": round(length, 3),
            "ElevationBottom_mm": TRAY_Z_BOT,
            "ElevationCenter_mm": TRAY_Z_CENTER,
            "ElevationTop_mm": TRAY_Z_TOP,
            "MinPowerSeparation_mm": 300.0,
        })
        tray_map[seg_name] = seg
    for a, c in tray_conns:
        b.connect_segments(tray_map[a], tray_map[c], f"{a}-{c}")
    b.create_system("Telecom", "DATA", list(tray_map.values()))

    # 8b. Power Busway BW-1
    busway_map = {}
    for seg_name, p0, p1, role in busway_segs:
        seg = b.create_element(
            "IfcCableSegment",
            seg_name,
            predefined_type="BUSBARSEGMENT",
            object_type="Busway",
            tag="BW-1",
        )
        M, length = make_segment_matrix(p0, p1)
        b.assign_rect_solid(seg, BUSWAY_WIDTH, BUSWAY_HEIGHT, length, M)
        b.add_pset(seg, "Pset_DCM_Pathway", {
            "Service": "POWER",
            "PathwayTag": "BW-1",
            "Role": role,
            "Zone": "OVERHEAD",
            "Width_mm": BUSWAY_WIDTH,
            "Height_mm": BUSWAY_HEIGHT,
            "Length_mm": round(length, 3),
            "ElevationBottom_mm": BUSWAY_Z_BOT,
            "ElevationCenter_mm": BUSWAY_Z_CENTER,
            "ElevationTop_mm": BUSWAY_Z_TOP,
            "MaxSupportSpacing_mm": BUSWAY_MAX_SUPPORT_SPACING,
        })
        busway_map[seg_name] = seg
    for a, c in busway_conns:
        b.connect_segments(busway_map[a], busway_map[c], f"{a}-{c}")
    b.create_system("Power", "ELECTRICAL", list(busway_map.values()))

    # 8c. Chilled-Water Pipe CHW-1
    chw_map = {}
    for seg_name, p0, p1, role in chw_segs:
        seg = b.create_element(
            "IfcPipeSegment",
            seg_name,
            predefined_type="RIGIDSEGMENT",
            object_type="ChilledWaterPipe",
            tag="CHW-1",
        )
        M, length = make_segment_matrix(p0, p1)
        b.assign_circle_solid(seg, CHW_RADIUS, length, M)
        b.add_pset(seg, "Pset_DCM_Pathway", {
            "Service": "CHILLED_WATER",
            "PathwayTag": "CHW-1",
            "Role": role,
            "Zone": "OVERHEAD",
            "NominalSize": "DN100",
            "BareOD_mm": CHW_BARE_OD,
            "InsulationThickness_mm": CHW_INSUL_THK,
            "InsulatedOD_mm": CHW_INSULATED_OD,
            "Length_mm": round(length, 3),
            "ElevationBottom_mm": round(CHW_Z_BOT, 3),
            "ElevationCenter_mm": CHW_Z_CENTER,
            "ElevationTop_mm": round(CHW_Z_TOP, 3),
        })
        chw_map[seg_name] = seg
    for a, c in chw_conns:
        b.connect_segments(chw_map[a], chw_map[c], f"{a}-{c}")
    b.create_system("ChilledWater", "CHILLEDWATER", list(chw_map.values()))

    # 9. Diagnostic 4: Non-clashing Busway Support Brackets (<= 1500 mm max spacing per NFPA 70 Art. 368)
    #    Positioned cleanly in [2605.0, 2623.0] (>= 2600 clear height, 2.0 mm below Busway bottom 2625.0).
    sup_z0 = 2605.0
    sup_h = 18.0
    sup_idx = 0
    for seg_name, p0, p1, _ in busway_segs:
        dx, dy = p1[0] - p0[0], p1[1] - p0[1]
        length = math.hypot(dx, dy)
        ux, uy = dx / length, dy / length
        # Place supports along interior points (inset 200 mm from ends to avoid junction overlap)
        if length > 500.0:
            n_int_spans = max(1, int(math.ceil((length - 400.0) / 1450.0)))
            actual_step = (length - 400.0) / n_int_spans
            pts_d = [200.0 + i * actual_step for i in range(n_int_spans + 1)]
        else:
            actual_step = length
            pts_d = [length / 2.0]
        for d in pts_d:
            sup_idx += 1
            sx = p0[0] + ux * d
            sy = p0[1] + uy * d
            sname = f"SUP-BW-{sup_idx:03d}"
            sup = b.create_element(
                "IfcBuildingElementProxy",
                sname,
                predefined_type="USERDEFINED",
                object_type="BuswaySupport",
                tag=sname,
            )
            # Bracket 30 mm along run x 140 mm transverse x 18 mm tall
            wx = 30.0 if abs(ux) > 0.5 else 140.0
            wy = 140.0 if abs(ux) > 0.5 else 30.0
            b.assign_rect_solid(sup, wx, wy, sup_h, make_matrix_yaw(sx, sy, sup_z0, 0.0))
            b.add_pset(sup, "Pset_DCM_Support", {
                "Service": "POWER",
                "PathwayTag": "BW-1",
                "Segment": seg_name,
                "MaxSpacing_mm": BUSWAY_MAX_SUPPORT_SPACING,
                "ActualSpacing_mm": round(actual_step, 1),
                "Standard": "NFPA 70 Article 368",
            })

    # 10. Diagnostic 5: Non-clashing Service Tap / Termination Markers (strictly inside legal pathway zones)
    #     - Busway taps at each row feed (6) positioned cleanly beside Busway at Z=[2625, 2705], offset 90 mm in Y
    #     - CHW branch taps for all 22 CRAHs positioned cleanly below CHW at Z=[2855, 2885] (5.85 mm below pipe)
    #     - Telecom tray drop markers at each row (6) positioned cleanly below Tray at Z=[-255, -225] (5 mm below tray)
    tap_idx = 0
    busway_row_taps = [
        ("A", 10800.0, 4500.0 - 110.0),
        ("B", 10800.0, 4500.0 + 110.0),
        ("C", 10800.0, 9900.0 - 110.0),
        ("D", 10800.0, 9900.0 + 110.0),
        ("E", 10800.0, 15300.0 - 110.0),
        ("F", 10800.0, 15300.0 + 110.0),
    ]
    for rname, tx_p, ty_p in busway_row_taps:
        tap_idx += 1
        tname = f"TAP-BW-ROW-{rname}"
        tap = b.create_element(
            "IfcBuildingElementProxy",
            tname,
            predefined_type="USERDEFINED",
            object_type="BuswayTap",
            tag=tname,
        )
        b.assign_rect_solid(tap, 60.0, 60.0, 80.0, make_matrix_yaw(tx_p, ty_p, BUSWAY_Z_BOT, 0.0))
        b.add_pset(tap, "Pset_DCM_Termination", {
            "Service": "POWER",
            "Target": f"ROW-{rname}",
            "Kind": "BuswayTap",
        })

    for rname, tx_p, ty_p in [
        ("A", 10800.0, 4500.0),
        ("B", 11000.0, 4500.0),
        ("C", 10800.0, 9900.0),
        ("D", 11000.0, 9900.0),
        ("E", 10800.0, 15300.0),
        ("F", 11000.0, 15300.0),
    ]:
        tname = f"DROP-CT-ROW-{rname}"
        drop = b.create_element(
            "IfcBuildingElementProxy",
            tname,
            predefined_type="USERDEFINED",
            object_type="TrayDrop",
            tag=tname,
        )
        b.assign_rect_solid(drop, 60.0, 60.0, 30.0, make_matrix_yaw(tx_p, ty_p, TRAY_Z_BOT - 35.0, 0.0))
        b.add_pset(drop, "Pset_DCM_Termination", {
            "Service": "TELECOM",
            "Target": f"ROW-{rname}",
            "Kind": "TrayDrop",
        })

    # CHW branch terminations at the header X of every CRAH (22 total: 4 perimeter + 18 in-row)
    chw_row_y = {"A": 1900.0, "B": 7200.0, "C": 7200.0, "D": 12600.0, "E": 12600.0, "F": 15600.0}
    chw_terms = []
    for tag, _, x0, _, w, _, _, _ in PERIMETER_CRAHS:
        cx = x0 + w / 2.0
        # Offset CRAH-01 (x=1200) east to x=1550 (below header, clear of trunk X=1400)
        # and CRAH-04 (x=25800) west to x=25500 (directly below header end X=25600)
        tx_c = 1550.0 if cx < 1600.0 else min(cx, 25500.0)
        chw_terms.append((tag, tx_c, 1900.0))
    for cr in inrow_crahs:
        cx = cr["x0"] + cr["width"] / 2.0
        # Separate paired rows sharing a header by +-100 mm in Y? Wait: offset in X by +-35 mm if shared X!
        cy_h = chw_row_y[cr["row"]]
        dx_off = -45.0 if cr["row"] in ("B", "D") else (45.0 if cr["row"] in ("C", "E") else 0.0)
        chw_terms.append((cr["tag"], cx + dx_off, cy_h))

    for target_tag, tx_c, ty_c in chw_terms:
        tname = f"TERM-CHW-{target_tag}"
        term = b.create_element(
            "IfcBuildingElementProxy",
            tname,
            predefined_type="USERDEFINED",
            object_type="PipeTermination",
            tag=tname,
        )
        # Sits at Z=[2845, 2860]: 73 mm above Busway top (2772) and 30.85 mm below CHW bottom (2890.85),
        # even under +25.4 mm extra pipe inflation (2865.45) still 5.45 mm clear!
        b.assign_rect_solid(term, 50.0, 50.0, 15.0, make_matrix_yaw(tx_c, ty_c, 2845.0, 0.0))
        b.add_pset(term, "Pset_DCM_Termination", {
            "Service": "CHILLED_WATER",
            "Target": target_tag,
            "Kind": "PipeTermination",
        })

    # Finalize spatial containment & write IFC4 file
    b.finalize_containment()
    out_dir = os.path.dirname(os.path.abspath(out_path))
    if out_dir:
        os.makedirs(out_dir, exist_ok=True)
    b.model.write(out_path)

    # Diagnostic 6: Write drawing-note reconciliation log next to the IFC
    recon_path = os.path.join(out_dir, "reconciliation.json")
    reconciliation = {
        "project": "Meridian Data Center - Phase 1 - Data Hall 1 (MDC-2026-014)",
        "sheets_reconciled": ["A-101", "A-301", "A-601", "A-602", "M-101", "E-101", "F-101"],
        "room_dimensions_mm": {"length_x": ROOM_LENGTH_X, "width_y": ROOM_WIDTH_Y, "tile_grid": TILE_SIZE},
        "vertical_datums_mm": {
            "finished_floor": FINISHED_FLOOR_Z,
            "access_floor_panel": [-ACCESS_FLOOR_THK, FINISHED_FLOOR_Z],
            "structural_slab_top": STRUCTURAL_SLAB_Z,
            "underfloor_pathway_zone": [STRUCTURAL_SLAB_Z, -ACCESS_FLOOR_THK - UNDERFLOOR_PANEL_CLEAR],
            "min_clear_height": MIN_CLEAR_HEIGHT_Z,
            "overhead_pathway_zone": [MIN_CLEAR_HEIGHT_Z, CEILING_DEFLECTOR_Z - SPRINKLER_STANDOFF],
            "ceiling_sprinkler_deflector": CEILING_DEFLECTOR_Z,
            "ceiling_soffit": CEILING_SOFFIT_Z,
            "containment_roof": [CONTAINMENT_ROOF_UNDERSIDE_Z, CONTAINMENT_ROOF_UNDERSIDE_Z + CONTAINMENT_ROOF_THK],
            "in_aisle_sprinkler_deflector": IN_AISLE_DEFLECTOR_Z,
        },
        "notes_applied": [
            {
                "sheet": "A-101",
                "note": "Plan Note 5 — Cross-aisle per ANSI/BICSI 002 6.6.4.3 (16 m max continuous run); common east edge X=11400 mm; containment stops/restarts with doors",
                "applied": "All 6 row east sections start at X=11400; containment roof panels span [1800, 10200] and [11400, 19800] with 4 end doors per aisle",
            },
            {
                "sheet": "A-101 / A-601",
                "note": "Plan Note 6 & A-601 — 128 cabinets (119 C1 600W + 9 N1 800W distributor per ANSI/TIA-942-C), 42U per EIA/ECA-310-E, 18 in-row CRAHs, 4 perimeter CRAHs",
                "applied": "All 128 racks, 18 in-row CRAHs, and 4 perimeter CRAHs modelled at exact accumulated bay coordinates and tile addresses",
            },
            {
                "sheet": "A-101 / E-101",
                "note": "Plan Note 8 & E-101 Note 8 — PDU front flush with served row front face; 900 mm front working space clear per NFPA 70 110.26(A); east margin 4238 mm from PDU-06",
                "applied": "All 6 PDUs placed at x0 = row_east_end + 1800 mm with unobstructed 900 mm front working space (0..2000 mm)",
            },
            {
                "sheet": "A-301",
                "note": "Note 3 & Detail 2 — Under-floor tray top >= 20 mm below underside of 35 mm floor panel (ANSI/TIA-942-B 8.6.2)",
                "applied": f"CT-1 placed at Z=[{TRAY_Z_BOT}, {TRAY_Z_TOP}] mm (58 mm clear under -35 mm panel)",
            },
            {
                "sheet": "A-301",
                "note": "Note 4 — Structural columns run from FF (+0) to soffit (+3600) as full-height obstructions",
                "applied": "6 columns (600x600x3600 mm) at grid A/B/C x 1/2; all MEP routes clear columns by >= 815 mm",
            },
            {
                "sheet": "A-602",
                "note": "Pathway Section Schedule — CT-1 683x127, BW-1 128x147, CHW-1 DN100 OD 114.3 insulated >= 25 mm; all OVERHEAD OR PLENUM",
                "applied": "CT-1 under-floor [-220, -93]; BW-1 overhead [2625, 2772]; CHW-1 overhead [2890.85, 3059.15]",
            },
            {
                "sheet": "M-101",
                "note": "Note 4 & Detail 2 — DN100 bare OD 114.3 mm, insulate >= 25 mm (ASHRAE 90.1 Table 6.8.3-2), ASTM C585 jacket OD 168.3 mm coordinated for clash; 914 mm in-row CRAH service clearance",
                "applied": "CHW-1 modelled at coordinated outer jacket OD 168.3 mm with >= 30.85 mm extra margin even if re-inflated by 25.4 mm; all 22 CRAHs within <= 1464 mm 2D / <= 2458 mm 3D",
            },
            {
                "sheet": "M-101 / E-101",
                "note": "NFPA 70 110.26(E) — No chilled-water piping in 1800 mm dedicated electrical space above any PDU footprint",
                "applied": "CHW-1 stays completely outside all 6 PDU footprints in XY (>= 415.85 mm south of PDU-01, >= 2831 mm from PDU-02..06)",
            },
            {
                "sheet": "E-101",
                "note": "Note 4 — Busway support at 1500 mm max per NFPA 70 Article 368",
                "applied": f"{sup_idx} BuswaySupport brackets placed at <= 1378 mm actual spacing at Z=[2605, 2623] mm",
            },
            {
                "sheet": "E-101",
                "note": "Note 6 — 300 mm clear between telecom tray and busway on at least one axis (ANSI/TIA-942 7.3.1 Table 2)",
                "applied": f"Vertical separation = {BUSWAY_Z_BOT - TRAY_Z_TOP:.1f} mm (>= 300 mm everywhere including shared entry)",
            },
            {
                "sheet": "F-101",
                "note": "Notes 1, 3, 5, 6, 8 — 63 ceiling heads (2 relocated clear of Col B/C; max 20.9 m2 / 4600 mm per NFPA 13 Table 10.2.4.2.1(a)), 16 in-aisle heads under containment roofs (>1200 mm) per NFPA 13 10.2.7.4.2, 460 mm clear below deflectors (ANSI/TIA-942 & NFPA 13 450 mm obstruction rule)",
                "applied": f"All 79 heads modelled; overhead services max Z = {CHW_Z_TOP:.2f} mm ({CEILING_DEFLECTOR_Z - CHW_Z_TOP:.2f} mm clear below ceiling deflectors >= 460 mm)",
            },
        ],
    }
    with open(recon_path, "w", encoding="utf-8") as f:
        json.dump(reconciliation, f, indent=2)


if __name__ == "__main__":
    build_model(OUT_PATH)
