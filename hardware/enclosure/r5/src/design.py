"""[INPUT]: danherbert 的机箱工程、硬盘支架 STL 和原厂 Taco V1.61 STEP。
[OUTPUT]: 发包用 STEP、打印 STL、几何验证数据与可指定孔径和中心的蜂窝生成器。
[POS]: 生成带蜂窝通风的 L 形盖与机箱，验证铜柱、圆脚座和 TPU 垫的配合。
[PROTOCOL]: Update this header on change, then check AGENTS.md
"""

import argparse
from dataclasses import dataclass
from hashlib import sha256
import json
from math import acos, pi, sin, sqrt, tan
from pathlib import Path
import shutil
from tempfile import TemporaryDirectory
from zipfile import ZipFile

import numpy as np
import trimesh
from OCP.Bnd import Bnd_Box
from OCP.BRepAdaptor import BRepAdaptor_Surface
from OCP.BRep import BRep_Builder
from OCP.BRepAlgoAPI import BRepAlgoAPI_Common, BRepAlgoAPI_Cut, BRepAlgoAPI_Fuse
from OCP.BRepBndLib import BRepBndLib
from OCP.BRepBuilderAPI import (
    BRepBuilderAPI_MakeEdge,
    BRepBuilderAPI_MakeFace,
    BRepBuilderAPI_MakeWire,
    BRepBuilderAPI_Transform,
)
from OCP.BRepCheck import BRepCheck_Analyzer
from OCP.BRepGProp import BRepGProp
from OCP.BRepMesh import BRepMesh_IncrementalMesh
from OCP.BRepPrimAPI import (
    BRepPrimAPI_MakeBox,
    BRepPrimAPI_MakeCone,
    BRepPrimAPI_MakeCylinder,
    BRepPrimAPI_MakePrism,
)
from OCP.BRepTools import BRepTools
from OCP.collections import List_TopoDS_Shape
from OCP.GC import GC_MakeArcOfCircle
from OCP.GeomAbs import GeomAbs_Cylinder, GeomAbs_Plane
from OCP.GProp import GProp_GProps
from OCP.IFSelect import IFSelect_RetDone
from OCP.gp import gp_Ax1, gp_Ax2, gp_Dir, gp_Pnt, gp_Trsf, gp_Vec
from OCP.STEPControl import STEPControl_AsIs, STEPControl_Reader, STEPControl_Writer
from OCP.StlAPI import StlAPI_Writer
from OCP.TopAbs import TopAbs_FACE, TopAbs_SOLID
from OCP.TopExp import TopExp_Explorer
from OCP.TopoDS import TopoDS, TopoDS_Shape


REPO = Path(__file__).resolve().parents[4]
PREFIX = "CyberMachine-r5-"
SOURCE_HASH = "ecfe1c1bad5026e243580f064a9c4d5af25a9e5e550b7fff0457df08b24013a2"
BRACKET_HASH = "0cda75547f7e1fd837d98971b6c468b01a307fd99594c6a61990c2c2c12b8c89"
PANEL_APERTURE = 12.0
SIDE_APERTURE = 9.6
PANEL_GRID_RINGS = 3
WEB = 2.4
CORNER_RADIUS = 0.4
IO_ROW_Z = 8.65
FAN_SIZE = (120.0, 120.0, 25.0)
FAN_CENTER_Z = -43.5
FAN_PITCH = 105.0
FAN_SPACER = 3.0
FAN_PILOT_RADIUS = 1.7
FAN_INSERT_RADIUS = 2.0
FAN_INSERT_DEPTH = 3.1
PANEL_THICKNESS = 3.5
ASSEMBLY_OFFSET_Y = -2.1
TACO_STEP = REPO / "references/radxa-taco/radxa_taco_3d_stp_v1.61.stp"
# PCB 外围四个 Ø2.7 孔，坐标为 FreeCAD 装配坐标。
TACO_TOP_HOLES = ((-53.2, 38.95), (-46.0, -17.8), (38.9, -17.8), (53.35, 38.9))
TOP_Z = 21.0
STANDOFF_Z = 18.0
TOP_EDGE_CLEARANCE = 0.35
TOP_PILOT_RADIUS = 1.4
TOP_HEAD_RADIUS = 2.6
TOP_HEAD_DEPTH = TOP_HEAD_RADIUS - TOP_PILOT_RADIUS
FLOOR_OUTER_Z = -109.0
FLOOR_INNER_Z = -107.0
FOOT_PILOT_RADIUS = 1.7
FOOT_HEAD_RADIUS = 3.1
FOOT_RADIUS = 10.5
FOOT_BODY_HEIGHT = 6.4
FOOT_INSERT_RADIUS = 2.1
FOOT_INSERT_DEPTH = 4.5
FOOT_PAD_RADIUS = 9.1
FOOT_PAD_CLEARANCE = 0.2
FOOT_PAD_DEPTH = 0.6
FOOT_PAD_THICKNESS = 2.0
FOOT_TAPE_THICKNESS = 0.2
FOOT_CENTERS = tuple((x, y) for x in (-47.5, 47.5) for y in (-34.5, 31.0))
FAN_CENTERS = tuple((x, FAN_CENTER_Z + z)
                    for x in (-FAN_PITCH / 2, FAN_PITCH / 2)
                    for z in (-FAN_PITCH / 2, FAN_PITCH / 2))

# 测自 LinearPattern 的内侧平面。每个区域给原孔保留 2.4 mm 实料。
PANEL_KEEP_OUTS = (
    (-17.32, 9.28, -5.25, 0.8),      # 五个硬盘 LED
    (24.3, 31.1, -5.25, 0.8),       # 系统 LED
    (-60.6, -53.05, -9.56, -1.66),  # 左上 M3
    (53.05, 60.6, -9.56, -1.66),    # 右上 M3
)


@dataclass(frozen=True)
class Vent:
    name: str
    normal_axis: int
    wall: tuple[float, float]
    midpoint: float
    width: float
    old_band_centers: tuple[float, ...]
    center_z: float
    rings: int = 0
    keep_outs: tuple[tuple[float, float, float, float], ...] = ()
    aperture_override: float | None = None

    @property
    def aperture(self):
        if self.aperture_override is not None:
            return self.aperture_override
        return PANEL_APERTURE if self.rings else SIDE_APERTURE

    def point(self, u, z, normal):
        if self.normal_axis == 0:
            return normal, u, z
        if self.normal_axis == 1:
            return u, normal, z
        return u, z, normal

    def old_band_region(self, z, margin):
        low = self.point(self.midpoint - self.width / 2 - margin,
                         z - 7.5 - margin, self.wall[0] - margin)
        high = self.point(self.midpoint + self.width / 2 + margin,
                          z + 7.5 + margin, self.wall[1] + margin)
        return BRepPrimAPI_MakeBox(gp_Pnt(*low), gp_Pnt(*high)).Shape()


FRONT = Vent("front", 1, (44.7, 45.7), -0.65, 107.464,
             tuple(9.1 - 98 / 3 * row for row in range(4)),
             -51.0, PANEL_GRID_RINGS, PANEL_KEEP_OUTS)
REAR = Vent("rear", 1, (-46.1, -42.6), -0.85, 108.18,
            (-12.6, -50.3, -88), -52.8, PANEL_GRID_RINGS)
LEFT = Vent("left", 0, (-60.6, -57.1), -1.65, 78.18, (9,), IO_ROW_Z)
RIGHT = Vent("right", 0, (57.1, 60.6), -1.65, 78.18, (9,), IO_ROW_Z)
TOP = Vent("top", 2, (STANDOFF_Z, TOP_Z), 0, 113.5, (), 0, 2)


def volume(shape):
    props = GProp_GProps()
    BRepGProp.VolumeProperties_s(shape, props)
    return props.Mass()


def surface_area(shape):
    props = GProp_GProps()
    BRepGProp.SurfaceProperties_s(shape, props)
    return props.Mass()


def bounds(shape):
    box = Bnd_Box()
    BRepBndLib.AddOptimal_s(shape, box, False, False)
    return np.array([[box.GetXMin(), box.GetYMin(), box.GetZMin()],
                     [box.GetXMax(), box.GetYMax(), box.GetZMax()]])


def solid_count(shape):
    explorer = TopExp_Explorer(shape, TopAbs_SOLID)
    count = 0
    while explorer.More():
        count += 1
        explorer.Next()
    return count


def validate_solid(shape, count):
    assert BRepCheck_Analyzer(shape).IsValid()
    assert solid_count(shape) == count


def cut(base, tools):
    args = List_TopoDS_Shape()
    args.Append(base)
    cutters = List_TopoDS_Shape()
    for tool in tools:
        cutters.Append(tool)
    operation = BRepAlgoAPI_Cut()
    operation.SetArguments(args)
    operation.SetTools(cutters)
    operation.SetRunParallel(True)
    operation.Build()
    assert operation.IsDone()
    return operation.Shape()


def unite(base, shapes):
    arguments = List_TopoDS_Shape()
    arguments.Append(base)
    tools = List_TopoDS_Shape()
    for shape in shapes:
        tools.Append(shape)
    operation = BRepAlgoAPI_Fuse()
    operation.SetArguments(arguments)
    operation.SetTools(tools)
    operation.Build()
    assert operation.IsDone()
    return operation.Shape()


def translated(shape, x=0.0, y=0.0, z=0.0):
    transform = gp_Trsf()
    transform.SetTranslation(gp_Vec(x, y, z))
    return BRepBuilderAPI_Transform(shape, transform, True).Shape()


def cached_shapes(source, keys):
    assert sha256(source.read_bytes()).hexdigest() == SOURCE_HASH, source
    with ZipFile(source) as archive, TemporaryDirectory() as tmp:
        shapes = {}
        for key in keys:
            path = archive.extract(f"{key}.Shape.brp", tmp)
            shape = TopoDS_Shape()
            assert BRepTools.Read_s(shape, path, BRep_Builder())
            shapes[key] = shape
        return shapes


def outline(aperture):
    """计算六边孔的直边切点和圆角中点。"""
    w = aperture / 2
    h = sqrt(3) * w / 2
    vertices = np.array(((w, 0), (w / 2, h), (-w / 2, h),
                         (-w, 0), (-w / 2, -h), (w / 2, -h)))
    corners = []
    for index, vertex in enumerate(vertices):
        prev = vertices[index - 1] - vertex
        following = vertices[(index + 1) % len(vertices)] - vertex
        prev /= np.linalg.norm(prev)
        following /= np.linalg.norm(following)
        half_angle = acos(prev @ following) / 2
        bisector = (prev + following) / np.linalg.norm(prev + following)
        tangent = CORNER_RADIUS / tan(half_angle)
        midpoint = vertex + bisector * (CORNER_RADIUS / sin(half_angle) - CORNER_RADIUS)
        corners.append((vertex + tangent * prev, midpoint, vertex + tangent * following))
    return corners


def vent_centers(vent):
    if not vent.rings:
        for offset in (-2.5, -1.5, -0.5, 0.5, 1.5, 2.5):
            yield vent.midpoint + offset * (vent.aperture + WEB), vent.center_z, 0
        return

    side = vent.aperture / 2
    half_height = sqrt(3) * side / 2
    pitch = 2 * half_height + WEB
    radius = vent.rings
    # 轴坐标的六边形边界。三圈围绕中心孔，共 37 孔。
    for column in range(-radius, radius + 1):
        for axial_row in range(max(-radius, -radius - column),
                               min(radius, radius - column) + 1):
            row = 2 * axial_row + column
            u = column * sqrt(3) * pitch / 2
            z = vent.center_z - row * pitch / 2
            assert not any(u - side < x1 and u + side > x0 and
                           z - half_height < z1 and z + half_height > z0
                           for x0, x1, z0, z1 in vent.keep_outs), (u, z)
            yield u, z, row + 2 * radius


def vent_cutters(vent, outward_extension=0.0, *, centers=None):
    cutters = []
    areas = []
    row_sizes = {}
    corners = outline(vent.aperture)
    start = vent.wall[0] - 0.2
    length = vent.wall[1] - vent.wall[0] + outward_extension + 0.4
    vector = gp_Vec(*(length if axis == vent.normal_axis else 0 for axis in range(3)))
    if centers is None:
        centers = vent_centers(vent)
    for u, z, row in centers:
        points = [[gp_Pnt(*vent.point(u + du, z + dz, start))
                   for du, dz in arc] for arc in corners]
        wire = BRepBuilderAPI_MakeWire()
        for i, (a, middle, b) in enumerate(points):
            wire.Add(BRepBuilderAPI_MakeEdge(points[i - 1][2], a).Edge())
            wire.Add(BRepBuilderAPI_MakeEdge(GC_MakeArcOfCircle(a, middle, b).Value()).Edge())
        face = BRepBuilderAPI_MakeFace(wire.Wire()).Face()
        areas.append(surface_area(face))
        cutters.append(BRepPrimAPI_MakePrism(face, vector).Shape())
        row_sizes[row] = row_sizes.get(row, 0) + 1
    assert sorted(row_sizes) == list(range(len(row_sizes))) and row_sizes, vent.name
    return cutters, sum(areas), [row_sizes[row] for row in sorted(row_sizes)]


def check_old_vent(base, stock, vents):
    removed = cut(base, [stock])
    outside = cut(removed, [v.old_band_region(z, 0.01) for v in vents for z in v.old_band_centers])
    assert abs(volume(outside)) < 0.0001
    return removed


def throat_area(void, vent):
    """测量旧通风带在壁厚中部的开孔面积。"""
    areas = []
    mid = sum(vent.wall) / 2
    for z in vent.old_band_centers:
        low = vent.point(vent.midpoint - vent.width / 2 - 0.01, z - 7.51, mid - 0.01)
        high = vent.point(vent.midpoint + vent.width / 2 + 0.01, z + 7.51, mid + 0.01)
        slab = BRepPrimAPI_MakeBox(gp_Pnt(*low), gp_Pnt(*high)).Shape()
        common = BRepAlgoAPI_Common(void, slab)
        assert common.IsDone()
        areas.append(volume(common.Shape()) / 0.02)
    return sum(areas)


def rebuild(base, stock, vents, blank=None, outward_extension=0.0):
    old_vents = check_old_vent(base, stock, vents)
    tools = []
    expected_volume = 0
    report = {}
    for vent in vents:
        prisms, area, row_sizes = vent_cutters(vent, outward_extension)
        tools.extend(prisms)
        expected_volume += area * (vent.wall[1] - vent.wall[0] + outward_extension)
        extents = np.asarray([bounds(prism) for prism in prisms])
        span = extents[:, 1].max(axis=0) - extents[:, 0].min(axis=0)
        side = vent.aperture / 2
        report[vent.name] = {
            "holes": len(prisms),
            "holes_per_row_top_to_bottom": row_sizes,
            "grid_center_z_mm": vent.center_z,
            "concentric_rings": vent.rings,
            "hole_width_before_corner_rounding_mm": vent.aperture,
            "hexagon_side_before_corner_rounding_mm": side,
            "flat_roof_span_mm": round(side - 2 * CORNER_RADIUS / sqrt(3), 6),
            "pattern_width_height_mm": span[[1 - vent.normal_axis, 2]].round(3).tolist(),
            "old_midwall_open_area_mm2": round(throat_area(old_vents, vent), 3),
            "new_open_area_mm2": round(area, 3),
        }
    blank = base if blank is None else blank
    result = cut(blank, tools)
    validate_solid(result, 1)
    assert np.allclose(bounds(result), bounds(blank), rtol=0, atol=1e-6)
    error = volume(blank) - volume(result) - expected_volume
    assert abs(error) < 0.001, error
    return result, report


def fan_cylinder(x, z, y, depth, radius):
    axis = gp_Ax2(gp_Pnt(x, y, z), gp_Dir(0, 1, 0))
    return BRepPrimAPI_MakeCylinder(axis, radius, depth).Shape()


def fan_panel_blank(base, outward_extension):
    inner, original_outer = FRONT.wall
    outer = inner + PANEL_THICKNESS
    faces = TopExp_Explorer(base, TopAbs_FACE)
    exterior_faces = []
    while faces.More():
        face = TopoDS.Face(faces.Current())
        faces.Next()
        if BRepAdaptor_Surface(face).GetType() != GeomAbs_Plane:
            continue
        low, high = bounds(face)
        if abs(low[1] - original_outer) < 1e-6 and abs(high[1] - original_outer) < 1e-6:
            exterior_faces.append(face)
    exterior = max(exterior_faces, key=surface_area)
    extension = BRepPrimAPI_MakePrism(exterior, gp_Vec(0, outward_extension, 0)).Shape()
    holes = []
    for x, z in FAN_CENTERS:
        holes.append(fan_cylinder(x, z, inner - 0.2,
                                   PANEL_THICKNESS + 0.4, FAN_PILOT_RADIUS))
        holes.append(fan_cylinder(x, z, outer - FAN_INSERT_DEPTH,
                                   FAN_INSERT_DEPTH + 0.2, FAN_INSERT_RADIUS))
    blank = cut(unite(base, (extension,)), holes)
    validate_solid(blank, 1)
    expected = np.array([[-60.6, inner, -109], [60.6, outer, 21]])
    assert np.allclose(bounds(blank), expected, rtol=0, atol=1e-6)
    return blank


def verify_taco_pattern():
    reader = STEPControl_Reader()
    assert reader.ReadFile(str(TACO_STEP)) == IFSelect_RetDone
    assert reader.TransferRoots() == 1
    solids = TopExp_Explorer(reader.OneShape(), TopAbs_SOLID)
    transform = gp_Trsf()
    # 原 FreeCAD 工程中 TACO-V161_ASM 的放置。
    transform.SetRotation(gp_Ax1(gp_Pnt(), gp_Dir(0, 1, 0)), pi)
    transform.SetTranslationPart(gp_Vec(6, 42, 0))
    pcb = BRepBuilderAPI_Transform(solids.Current(), transform, True).Shape()
    faces = TopExp_Explorer(pcb, TopAbs_FACE)
    pcb_holes = set()
    while faces.More():
        face = TopoDS.Face(faces.Current())
        surface = BRepAdaptor_Surface(face)
        faces.Next()
        if surface.GetType() != GeomAbs_Cylinder:
            continue
        cylinder = surface.Cylinder()
        low, high = bounds(face)
        if (abs(cylinder.Radius() - 1.35) < 1e-6 and
                abs(cylinder.Axis().Direction().Z()) > 0.999 and
                abs(low[2] + 1.6) < 1e-6 and abs(high[2]) < 1e-6):
            p = cylinder.Location()
            pcb_holes.add((round(p.X(), 4), round(p.Y(), 4)))
    assert set(TACO_TOP_HOLES) <= pcb_holes, sorted(pcb_holes)
    return sha256(TACO_STEP.read_bytes()).hexdigest()


def lid_plate():
    # 壳口后侧两角为 R1.66。内缩后保留同一圆心。
    x, back = 57.1 - TOP_EDGE_CLEARANCE, -42.6 + TOP_EDGE_CLEARANCE
    radius = 1.66 - TOP_EDGE_CLEARANCE
    tangent_x, tangent_y = x - radius, back + radius
    front = 42.8
    points = ((-x, front), (-x, tangent_y), (-tangent_x, back),
              (tangent_x, back), (x, tangent_y), (x, front))
    mid = {
        1: (-tangent_x - radius / sqrt(2), tangent_y - radius / sqrt(2)),
        3: (tangent_x + radius / sqrt(2), tangent_y - radius / sqrt(2)),
    }
    wire = BRepBuilderAPI_MakeWire()
    for i, p in enumerate(points):
        start = gp_Pnt(*p, STANDOFF_Z)
        end = gp_Pnt(*points[(i + 1) % len(points)], STANDOFF_Z)
        if i in mid:
            arc = GC_MakeArcOfCircle(start, gp_Pnt(*mid[i], STANDOFF_Z), end).Value()
            wire.Add(BRepBuilderAPI_MakeEdge(arc).Edge())
        else:
            wire.Add(BRepBuilderAPI_MakeEdge(start, end).Edge())
    face = BRepBuilderAPI_MakeFace(wire.Wire()).Face()
    return BRepPrimAPI_MakePrism(face, gp_Vec(0, 0, TOP_Z - STANDOFF_Z)).Shape()


def z_cylinder(x, y, z, radius, height):
    return BRepPrimAPI_MakeCylinder(gp_Ax2(gp_Pnt(x, y, z), gp_Dir(0, 0, 1)),
                                   radius, height).Shape()


def countersink(x, y, bottom, surface, pilot_radius, head_radius):
    depth = head_radius - pilot_radius
    pilot = z_cylinder(x, y, bottom - 0.2, pilot_radius, surface - bottom + 0.4)
    cone = BRepPrimAPI_MakeCone(
        gp_Ax2(gp_Pnt(x, y, surface - depth), gp_Dir(0, 0, 1)),
        pilot_radius, head_radius + 0.2, depth + 0.2).Shape()
    return pilot, cone


def folded_cover(panel):
    plate = lid_plate()
    blank = unite(translated(panel, y=ASSEMBLY_OFFSET_Y), (plate,))
    holes = [tool for x, y in TACO_TOP_HOLES for tool in
             countersink(x, y, STANDOFF_Z, TOP_Z, TOP_PILOT_RADIUS, TOP_HEAD_RADIUS)]
    mounted = cut(blank, holes)
    vents, area, row_sizes = vent_cutters(TOP)
    cover = cut(mounted, vents)
    assert abs(volume(mounted) - volume(cover) - area * (TOP_Z - STANDOFF_Z)) < 0.001
    validate_solid(cover, 1)
    openings = np.asarray([bounds(vent) for vent in vents])
    span = openings[:, 1].max(axis=0) - openings[:, 0].min(axis=0)
    report = {"holes": len(vents), "holes_per_row_top_to_bottom": row_sizes,
              "hole_width_before_corner_rounding_mm": TOP.aperture,
              "flat_roof_span_mm": round(TOP.aperture / 2 - 2 * CORNER_RADIUS / sqrt(3), 6),
              "pattern_width_height_mm": span[:2].round(3).tolist(),
              "new_open_area_mm2": round(area, 3)}
    return cover, report


def foot_parts(case):
    holes = [tool for x, y in FOOT_CENTERS for tool in
             countersink(x, y, FLOOR_OUTER_Z, FLOOR_INNER_Z, FOOT_PILOT_RADIUS, FOOT_HEAD_RADIUS)]
    mounted = cut(case, holes)
    validate_solid(mounted, 1)
    depth = FOOT_HEAD_RADIUS - FOOT_PILOT_RADIUS
    expected = len(FOOT_CENTERS) * pi * (
        FOOT_PILOT_RADIUS**2 * (FLOOR_INNER_Z - FLOOR_OUTER_Z - depth) +
        depth / 3 * (FOOT_PILOT_RADIUS**2 + FOOT_PILOT_RADIUS * FOOT_HEAD_RADIUS
                     + FOOT_HEAD_RADIUS**2))
    assert abs(volume(case) - volume(mounted) - expected) < 0.001

    body = z_cylinder(0, 0, 0, FOOT_RADIUS, FOOT_BODY_HEIGHT)
    pocket = z_cylinder(0, 0, -0.2, FOOT_PAD_RADIUS + FOOT_PAD_CLEARANCE, FOOT_PAD_DEPTH + 0.2)
    insert = z_cylinder(0, 0, FOOT_BODY_HEIGHT - FOOT_INSERT_DEPTH, FOOT_INSERT_RADIUS,
                        FOOT_INSERT_DEPTH + 0.2)
    foot = cut(body, (pocket, insert))
    pad = z_cylinder(0, 0, 0, FOOT_PAD_RADIUS, FOOT_PAD_THICKNESS)
    validate_solid(foot, 1)
    validate_solid(pad, 1)
    foot_z = FLOOR_OUTER_Z - FOOT_BODY_HEIGHT
    pad_z = foot_z + FOOT_PAD_DEPTH - FOOT_TAPE_THICKNESS - FOOT_PAD_THICKNESS
    assembled = []
    for x, y in FOOT_CENTERS:
        placed_foot = translated(foot, x, y, foot_z)
        placed_pad = translated(pad, x, y, pad_z)
        for a, b in ((mounted, placed_foot), (placed_foot, placed_pad)):
            contact = BRepAlgoAPI_Common(a, b)
            assert contact.IsDone() and abs(volume(contact.Shape())) < 1e-6
        assembled.extend((placed_foot, placed_pad))
    report = {"centers_xy_mm": FOOT_CENTERS, "diameter_mm": 2 * FOOT_RADIUS,
              "body_height_mm": FOOT_BODY_HEIGHT, "pad_diameter_mm": 2 * FOOT_PAD_RADIUS,
              "pad_thickness_mm": FOOT_PAD_THICKNESS, "pad_pocket_depth_mm": FOOT_PAD_DEPTH,
              "tape_nominal_thickness_mm": FOOT_TAPE_THICKNESS,
              "floor_countersink_mm": [2 * FOOT_HEAD_RADIUS, depth],
              "floor_pilot_diameter_mm": 2 * FOOT_PILOT_RADIUS,
              "insert_seat_mm": [2 * FOOT_INSERT_RADIUS, FOOT_INSERT_DEPTH],
              "screw_nominal": "M3 × 6", "height_below_floor_mm": round(FLOOR_OUTER_Z - pad_z, 3)}
    return mounted, foot, pad, assembled, report


def verify_cover_release(case, cover):
    # 顶板升出壳口后，仅前面板沿壳体前缘继续上移。
    steps = (0.0, 0.5, 1.0, 2.0, 3.1)
    below_top = BRepPrimAPI_MakeBox(gp_Pnt(-61, -47, -110),
                                   gp_Pnt(61, 47, STANDOFF_Z - 0.01)).Shape()
    front_section = BRepAlgoAPI_Common(cover, below_top)
    assert front_section.IsDone()
    front_min_y = bounds(front_section.Shape())[0, 1]
    assert front_min_y >= bounds(case)[1, 1] - 1e-6, front_min_y
    for lift in steps:
        contact = BRepAlgoAPI_Common(case, translated(cover, z=lift))
        assert contact.IsDone() and abs(volume(contact.Shape())) < 1e-6, lift
    return {"vertical_samples_mm": steps}


def print_pose(shape, angle):
    transform = gp_Trsf()
    transform.SetRotation(gp_Ax1(gp_Pnt(0, 0, 0), gp_Dir(1, 0, 0)), angle)
    rotated = BRepBuilderAPI_Transform(shape, transform, True).Shape()
    transform.SetTranslation(gp_Vec(0, 0, -bounds(rotated)[0, 2]))
    return BRepBuilderAPI_Transform(rotated, transform, True).Shape()


def check_mesh(path, shape=None):
    mesh = trimesh.load_mesh(path)
    assert mesh.is_volume and len(mesh.split(only_watertight=False)) == 1, path
    if shape is not None:
        assert np.allclose(mesh.bounds, bounds(shape), rtol=0, atol=0.02), path
        assert abs(mesh.volume / volume(shape) - 1) < 0.002, path
    return {"bounds_mm": mesh.bounds.round(5).tolist(), "triangles": len(mesh.faces)}


def export_mesh(path, shape):
    BRepTools.Clean_s(shape)
    BRepMesh_IncrementalMesh(shape, 0.01, False, 0.15, True)
    writer = StlAPI_Writer()
    writer.ASCIIMode = False
    assert writer.Write(shape, str(path))
    return check_mesh(path, shape)


def export_step(path, shapes):
    writer = STEPControl_Writer()
    for shape in shapes:
        assert writer.Transfer(shape, STEPControl_AsIs) == IFSelect_RetDone
    assert writer.Write(str(path)) == IFSelect_RetDone
    reader = STEPControl_Reader()
    assert reader.ReadFile(str(path)) == IFSelect_RetDone
    assert reader.TransferRoots() == len(shapes)
    validate_solid(reader.OneShape(), len(shapes))
    for index, shape in enumerate(shapes, 1):
        readback = reader.Shape(index)
        assert np.allclose(bounds(readback), bounds(shape), rtol=0, atol=1e-6)
        assert abs(volume(readback) - volume(shape)) < 0.001


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("source", type=Path, help="原下载目录中的 files/ 目录")
    parser.add_argument("--output", type=Path, default=REPO / "outputs/r5")
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    shapes = cached_shapes(args.source / "radxa-taco-case.FCStd",
                           ("Body", "Body001", "Pocket004", "LinearPattern"))
    print("正在重建主体", flush=True)
    case, case_report = rebuild(shapes["Pocket004"], shapes["Body"], (REAR, LEFT, RIGHT))
    print("正在重建前面板", flush=True)
    outward_extension = PANEL_THICKNESS - (FRONT.wall[1] - FRONT.wall[0])
    blank = fan_panel_blank(shapes["LinearPattern"], outward_extension)
    panel, panel_report = rebuild(shapes["LinearPattern"], shapes["Body001"], (FRONT,),
                                  blank=blank, outward_extension=outward_extension)
    cover, top_vent_report = folded_cover(panel)
    case, foot, pad, assembled_feet, feet_report = foot_parts(case)
    pcb_digest = verify_taco_pattern()
    release = verify_cover_release(case, cover)
    report = {
        "source_fcstd_sha256": SOURCE_HASH,
        "vents": case_report | panel_report | {"top": top_vent_report},
        "feet": feet_report,
        "corner_radius_mm": CORNER_RADIUS,
        "minimum_web_mm": WEB,
        "front_panel": {"thickness_mm": PANEL_THICKNESS,
                        "assembled_inner_y_mm": round(FRONT.wall[0] + ASSEMBLY_OFFSET_Y, 3),
                        "assembled_outer_y_mm": round(FRONT.wall[0] + ASSEMBLY_OFFSET_Y + PANEL_THICKNESS, 3)},
        "top_cover": {"pcb_step_sha256": pcb_digest, "centers_xy_mm": TACO_TOP_HOLES,
                      "pcb_hole_diameter_mm": 2.7, "seat_z_mm": STANDOFF_Z,
                      "top_z_mm": TOP_Z, "shell_edge_clearance_mm": TOP_EDGE_CLEARANCE,
                      "pilot_diameter_mm": 2 * TOP_PILOT_RADIUS,
                      "countersink_diameter_mm": 2 * TOP_HEAD_RADIUS,
                      "countersink_depth_mm": TOP_HEAD_DEPTH, "countersink_angle_deg": 90,
                      "fastener_nominal": "M2.5 × 6", "release": release},
        "front_fan": {"size_mm": FAN_SIZE, "center_xz_mm": [0, FAN_CENTER_Z],
                      "mount_centers_xz_mm": FAN_CENTERS, "pitch_mm": FAN_PITCH,
                      "insert_seat_diameter_depth_mm": [2 * FAN_INSERT_RADIUS, FAN_INSERT_DEPTH],
                      "pilot_diameter_mm": 2 * FAN_PILOT_RADIUS,
                      "insert_nominal_length_mm": 3.0, "spacer_mm": FAN_SPACER,
                      "screw_nominal_length_mm": 32.0},
        "bounds_mm": {"case": bounds(case).round(6).tolist(),
                      "front_panel": bounds(cover).round(6).tolist()},
        "solids": 2 + len(assembled_feet),
    }
    export_step(args.output / f"{PREFIX}enclosure.step", (case, cover, *assembled_feet))
    report["print_meshes"] = {
        "case": export_mesh(args.output / f"{PREFIX}case.stl", print_pose(case, 0)),
        "front_panel": export_mesh(args.output / f"{PREFIX}front-panel.stl",
                                   print_pose(cover, -np.pi / 2)),
        "foot": export_mesh(args.output / f"{PREFIX}foot.stl", print_pose(foot, pi)),
        "foot_pad": export_mesh(args.output / f"{PREFIX}foot-pad.stl", pad),
    }
    bracket_source = args.source / "taco-drive-bracket.stl"
    assert sha256(bracket_source.read_bytes()).hexdigest() == BRACKET_HASH
    bracket = args.output / f"{PREFIX}drive-bracket.stl"
    shutil.copyfile(bracket_source, bracket)
    report["print_meshes"]["drive_bracket"] = check_mesh(bracket)
    (args.output / "verification.json").write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps(report, indent=2), flush=True)


if __name__ == "__main__":
    main()
