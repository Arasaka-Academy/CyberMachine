"""[INPUT]: R5 STEP、Taco V1.61 STEP、Dell 参考架与 135 mm 托架总长。
[OUTPUT]: 壳体、带矩形入口的套筒、总成 STEP 和首盘试件。
[POS]: 以 SATA 插座定位抽拉轴，以盘体定位风道，校验锁止与装拆路径。
[PROTOCOL]: Update this header on change, then check AGENTS.md
"""

import argparse
from dataclasses import replace
import json
from importlib.util import module_from_spec, spec_from_file_location
from math import hypot, pi
from pathlib import Path
import sys

import numpy as np
from OCP.BRepAlgoAPI import BRepAlgoAPI_Common
from OCP.BRepAdaptor import BRepAdaptor_Surface
from OCP.BRepBuilderAPI import (BRepBuilderAPI_MakeFace, BRepBuilderAPI_MakePolygon,
                               BRepBuilderAPI_Transform)
from OCP.BRepExtrema import BRepExtrema_DistShapeShape
from OCP.BRepPrimAPI import (BRepPrimAPI_MakeBox, BRepPrimAPI_MakeCone,
                            BRepPrimAPI_MakeCylinder, BRepPrimAPI_MakePrism)
from OCP.IFSelect import IFSelect_RetDone
from OCP.GeomAbs import GeomAbs_Plane
from OCP.STEPControl import STEPControl_Reader
from OCP.TopAbs import TopAbs_FACE, TopAbs_SOLID
from OCP.TopExp import TopExp_Explorer
from OCP.TopoDS import TopoDS
from OCP.gp import gp_Ax1, gp_Ax2, gp_Dir, gp_Pnt, gp_Trsf, gp_Vec

ROOT = next(parent for parent in Path(__file__).resolve().parents
            if (parent / "references" / "radxa-taco").is_dir())
R5 = ROOT / "hardware/enclosure/r5"
r5_spec = spec_from_file_location("r5_geometry", R5 / "src/design.py")
r5 = module_from_spec(r5_spec)
sys.modules[r5_spec.name] = r5
r5_spec.loader.exec_module(r5)
from r5_geometry import (TACO_STEP, bounds, countersink, cut, export_mesh, export_step,
                    print_pose, translated, unite, validate_solid, volume)

SATA_X = (-48.9, -27.4, -5.9, 15.6, 37.1)
SLOT_X = tuple(x + 1.3 for x in SATA_X)
RAIL_Y = -1.575
GUIDE_BACK_SPAN = 77.4
GUIDE_TIP_SPAN = 72.4
SLOT_WIDTH = 16.0
TRAY_RAIL_WIDTH = 15.4
MOUTH_WIDTH = 17.4
MOUTH_DEPTH = 80.4
MOUTH_TOP = 171.0
ORIGINAL_TOP = 130.0
UPPER_EXTENSION = MOUTH_TOP - ORIGINAL_TOP
UPPER_SPLIT_Z = 121.75
ENTRY_BEVEL = 1.0
PANEL_VENT_Z = 84.0
SIDE_VENT_Z = 15.0
FAN_CENTER_Z = PANEL_VENT_Z
SATA_Z = 33.2996841168
DRIVE_TOP = SATA_Z + 100.45
TRAY_LENGTH = 135.0
TRAY_HEAD_HEIGHT = 10.0
TRAY_HEAD_TOP = SATA_Z + TRAY_LENGTH
TRAY_HEAD_BASE = TRAY_HEAD_TOP - TRAY_HEAD_HEIGHT
STOP_Z = 35.8
CAGE_LEFT, CAGE_RIGHT = -56.75, 56.75
CAGE_REAR, CAGE_FRONT = -42.4, 42.4
SLEEVE_INNER_X = {-1: -53.45, 1: 52.5}
MOUNT_POINTS = tuple((side, y, z) for side in (-1, 1)
                     for y in (-28.0, 28.0) for z in (52.0, 140.0))
SHELL_SIDE_X = 60.6
SIDE_WALL_THICKNESS = 3.5
SIDE_PILOT_RADIUS = 1.7
SIDE_HEAD_RADIUS = 3.1
SIDE_SCREW_LENGTH = 6.0
INSERT_SEAT_X = 56.75
SIDE_INSERT_DIAMETER = 4.2
SIDE_INSERT_LENGTH = 2.5
SIDE_SHIM_THICKNESS = 0.30
SLEEVE_LATERAL_CHECK = 0.35
SLEEVE_Z = (34.0, MOUTH_TOP - 4.0)
SIDE_ENTRY_FLOOR = SLEEVE_Z[1] - 16.0
SIDE_ENTRY_Y = (-37.5, 35.0)
WINDOW_BOTTOM, WINDOW_TOP = 44.0, 128.0
WINDOW_HALF_WIDTH = 6.8
SIDE_WINDOW_Z = (65.0, 124.0)
SIDE_WINDOW_WIDTH = 24.0
FRONT_MOUNT_X = (-54.0, 54.0)
FRONT_MOUNT_Z = 164.0
FRONT_MOUNT_DEPTH = 3.1
LOWER_FRONT_BOSS_WINDOW = (35.0, 42.6, 18.0, 35.0)
# Dell 参考架从入口向内 8–13 mm 开槽，槽宽 7 mm，深 4 mm。
LATCH_WIDTH = 7.0
LATCH_X_OFFSET = -0.15
LATCH_TOP = MOUTH_TOP - 8.0
LATCH_BOTTOM = MOUTH_TOP - 13.0
LATCH_GUIDE_FACE = RAIL_Y + GUIDE_BACK_SPAN / 2
LATCH_BACK = LATCH_GUIDE_FACE + 4.0
LATCH_HEAD_CLEARANCE = RAIL_Y + 39.5 + 0.3
LATCH_ENTRY_END = LATCH_GUIDE_FACE + 4.9
FOOT_XY = tuple((x, y) for x in (-42.5, 42.5) for y in (-31.5, 28.0))
PREFIX = "CyberMachine-r6-"


def read_step(path):
    reader = STEPControl_Reader()
    assert reader.ReadFile(str(path)) == IFSelect_RetDone, path
    assert reader.TransferRoots()
    return reader


def box(x0, y0, z0, x1, y1, z1):
    return BRepPrimAPI_MakeBox(gp_Pnt(x0, y0, z0), gp_Pnt(x1, y1, z1)).Shape()


def intersection(a, b):
    a0, a1 = bounds(a)
    b0, b1 = bounds(b)
    if np.any(np.minimum(a1, b1) - np.maximum(a0, b0) <= 1e-7):
        return 0.0
    operation = BRepAlgoAPI_Common(a, b)
    assert operation.IsDone()
    return abs(volume(operation.Shape()))


def inverted(shape):
    transform = gp_Trsf()
    transform.SetRotation(gp_Ax1(gp_Pnt(), gp_Dir(0, 1, 0)), pi)
    transform.SetTranslationPart(gp_Vec(0, 0, 21))
    return BRepBuilderAPI_Transform(shape, transform, True).Shape()


def side_axis(x, y, z, side):
    return gp_Ax2(gp_Pnt(x, y, z), gp_Dir(-side, 0, 0))


def side_cylinder(x, y, z, side, radius, depth):
    return BRepPrimAPI_MakeCylinder(side_axis(x, y, z, side), radius, depth).Shape()


def raise_top(part):
    # 在平直截面接长壳壁，并随上缘移动原前盖紧固座。
    z = UPPER_SPLIT_Z
    lower = specimen_intersection(part, box(-62, -48, -1, 62, 48, z))
    upper = specimen_intersection(part, box(-62, -48, z, 62, 48, ORIGINAL_TOP + 1))
    section = []
    faces = TopExp_Explorer(lower, TopAbs_FACE)
    while faces.More():
        face = TopoDS.Face(faces.Current())
        faces.Next()
        if BRepAdaptor_Surface(face).GetType() != GeomAbs_Plane:
            continue
        if np.allclose(bounds(face)[:, 2], z, rtol=0, atol=1e-6):
            section.append(BRepPrimAPI_MakePrism(face, gp_Vec(0, 0, UPPER_EXTENSION)).Shape())
    assert section
    result = unite(lower, (*section, translated(upper, z=UPPER_EXTENSION)))
    validate_solid(result, 1)
    return result


def panel_vents():
    # R5 的两组端面蜂窝在 X 上轴对称。倒置后取实际 Z 中心。
    return (
        (replace(r5.FRONT, wall=(42.6, 46.1), center_z=72.0, keep_outs=()), PANEL_VENT_Z),
        (replace(r5.REAR, center_z=73.8), PANEL_VENT_Z),
        (replace(r5.LEFT, center_z=12.35), SIDE_VENT_Z),
        (replace(r5.RIGHT, center_z=12.35), SIDE_VENT_Z),
    )


def wall_limit(vent):
    if vent.normal_axis == 0:
        return box(vent.wall[0], -48, 0, vent.wall[1], 48, MOUTH_TOP + 1)
    return box(-62, vent.wall[0], 0, 62, vent.wall[1], MOUTH_TOP + 1)


def blank_vents(shape, vents):
    fillers = [specimen_intersection(tool, wall_limit(vent))
               for vent, _ in vents for tool in r5.vent_cutters(vent)[0]]
    filled = unite(shape, fillers)
    assert abs(volume(filled) - volume(shape) - sum(map(volume, fillers))) < 1e-3
    return filled


def open_vents(shape, vents):
    tools = []
    expected = 0
    reports = {}
    for vent, height in vents:
        cutters, area, _ = r5.vent_cutters(replace(vent, center_z=height))
        tools.extend(cutters)
        expected += area * (vent.wall[1] - vent.wall[0])
        reports[vent.name] = {"center_z_mm": height, "holes": len(cutters),
                              "area_mm2": round(area, 2)}
    result = cut(shape, tools)
    assert abs(volume(shape) - volume(result) - expected) < 1e-3
    return result, reports


def fan_ports(z, filling=False):
    for x in (-r5.FAN_PITCH / 2, r5.FAN_PITCH / 2):
        for offset in (-r5.FAN_PITCH / 2, r5.FAN_PITCH / 2):
            yield r5.fan_cylinder(x, z + offset, 42.6 if filling else 42.4,
                                  3.5 if filling else 3.9, r5.FAN_PILOT_RADIUS)
            yield r5.fan_cylinder(x, z + offset, 46.1 - r5.FAN_INSERT_DEPTH,
                                  r5.FAN_INSERT_DEPTH + (0 if filling else 0.2),
                                  r5.FAN_INSERT_RADIUS)


def move_upper_front_mounts(case, cover):
    # 前板上部改锁在盘笼内。移除壳内两处凸座，填平旧孔再开新孔。
    inside_tabs, shell_fill, cover_fill = [], [], []
    for side in (-1, 1):
        inner, outer = sorted((side * 53.2, side * 57.1))
        wall_lo, wall_hi = sorted((side * 57.1, side * 60.6))
        inside_tabs.append(box(inner, 35.5, 163.7, outer, 42.7, 169.1))
        old_bore = r5.fan_cylinder(side * 57.0, 167.4, 35.6, 7.0, 2.0)
        shell_fill.append(specimen_intersection(old_bore, box(wall_lo, 35.6, 165.3,
                                                              wall_hi, 42.6, 169.5)))
        cover_fill.append(r5.fan_cylinder(side * 57.0, 167.4, 42.6, 3.5, 1.55))
    new_holes = [r5.fan_cylinder(x, FRONT_MOUNT_Z, 42.4, 3.9, 1.7) for x in FRONT_MOUNT_X]
    return unite(cut(case, inside_tabs), shell_fill), cut(unite(cover, cover_fill), new_holes)


def shell_parts():
    reader = read_step(R5 / "cad" / "CyberMachine-r5-enclosure.step")
    assert reader.NbShapes() == 10
    case, cover = (inverted(reader.Shape(i)) for i in (1, 2))
    front, *case_vents = panel_vents()
    case = blank_vents(case, case_vents)
    cover = blank_vents(cover, (front,))
    cover = unite(cover, tuple(fan_ports(21 - r5.FAN_CENTER_Z, filling=True)))
    # 填回原脚孔，再从原底板切出五个独立抽盘口。
    fillers = [BRepPrimAPI_MakeCylinder(
        gp_Ax2(gp_Pnt(x, y, 127.99), gp_Dir(0, 0, 1)), 3.2, 2.01).Shape()
        for x in (-47.5, 47.5) for y in (-34.5, 31.0)]
    case = raise_top(unite(case, fillers))
    cover = raise_top(cover)
    case, cover = move_upper_front_mounts(case, cover)
    case, vent_report = open_vents(case, case_vents)
    cover, front_report = open_vents(cover, (front,))
    cover = cut(cover, tuple(fan_ports(FAN_CENTER_Z)))
    mouths = []
    y0 = RAIL_Y - MOUTH_DEPTH / 2
    for x in SLOT_X:
        left, right = x - MOUTH_WIDTH / 2, x + MOUTH_WIDTH / 2
        mouths.append(box(left, y0, MOUTH_TOP - 3,
                          right, y0 + MOUTH_DEPTH, MOUTH_TOP + 0.3))
        bevel_z = MOUTH_TOP - ENTRY_BEVEL
        mouths.append(prism(((left, y0, bevel_z), (right, y0, bevel_z),
                             (right + 1.2, y0, MOUTH_TOP + 0.2),
                             (left - 1.2, y0, MOUTH_TOP + 0.2)), (0, MOUTH_DEPTH, 0)))
        center = x + LATCH_X_OFFSET
        entry_half = LATCH_WIDTH / 2 + 0.4
        mouths.append(box(center - entry_half, y0 + MOUTH_DEPTH - 0.2, MOUTH_TOP - 3.1,
                          center + entry_half, LATCH_ENTRY_END, MOUTH_TOP + 0.3))
    screws = []
    for side, y, z in MOUNT_POINTS:
        start = side * (SHELL_SIDE_X + 0.2)
        screws.append(side_cylinder(start, y, z, side, SIDE_PILOT_RADIUS,
                                    SIDE_WALL_THICKNESS + 0.5))
        screws.append(BRepPrimAPI_MakeCone(
            side_axis(start, y, z, side), SIDE_HEAD_RADIUS + 0.2, SIDE_PILOT_RADIUS,
            SIDE_HEAD_RADIUS + 0.2 - SIDE_PILOT_RADIUS).Shape())
    # 对原厂 STEP 查出的两处后 I/O 口内缘做局部让位。
    io_relief = (
        box(-29.4, -44.4, 14.7, -23.7, -43.9, 20.3),
        box(-0.15, -45.0, 14.66, 14.65, -44.5, 19.06),
    )
    case = cut(case, (*mouths, *screws, *io_relief))
    cover = cut(cover, [tool for x, y in FOOT_XY for tool in
                        countersink(x, y, 0, 3, 1.7, 3.1)])
    feet = []
    for i, (x, y) in enumerate(FOOT_XY):
        for kind, offset in (("foot", 3), ("pad", 4)):
            part = reader.Shape(2 * i + offset)
            lo, hi = bounds(part)
            cx, cy = (lo + hi)[:2] / 2
            feet.append((kind, translated(part, x - cx, y - cy, 109)))
    return case, cover, feet, front_report | vent_report


def prism(points, direction):
    wire = BRepBuilderAPI_MakePolygon()
    for point in points:
        wire.Add(gp_Pnt(*point))
    wire.Close()
    profile = BRepBuilderAPI_MakeFace(wire.Wire()).Shape()
    return BRepPrimAPI_MakePrism(profile, gp_Vec(*direction)).Shape()


def guide_cut(x, rear, z0=STOP_Z):
    low, high = (RAIL_Y - GUIDE_BACK_SPAN / 2, -36.2) if rear else (
        33.05, RAIL_Y + GUIDE_BACK_SPAN / 2)
    return box(x - SLOT_WIDTH / 2, low, z0, x + SLOT_WIDTH / 2, high, SLEEVE_Z[1] + 0.2)


def vent_profile(center, half, bottom, top):
    # 上下尖角均为 45°，窗口在打印方向没有平顶跨距。
    left, right = center - half, center + half
    return ((center, bottom), (right, bottom + half), (right, top - half),
            (center, top), (left, top - half), (left, bottom + half))


def latch_cuts(x):
    center = x + LATCH_X_OFFSET
    half = LATCH_WIDTH / 2
    shoulder = box(center - half, LATCH_GUIDE_FACE - 0.2, LATCH_BOTTOM,
                   center + half, LATCH_BACK, LATCH_TOP)
    head_clearance = box(x - 9, LATCH_GUIDE_FACE - 0.2, TRAY_HEAD_BASE - 0.1,
                         x + 9, LATCH_HEAD_CLEARANCE, SLEEVE_Z[1] + 0.2)
    return shoulder, head_clearance


def sleeve_parts():
    z0, z1 = SLEEVE_Z
    rear = box(CAGE_LEFT, CAGE_REAR, z0, CAGE_RIGHT, RAIL_Y - GUIDE_TIP_SPAN / 2, z1)
    front = box(CAGE_LEFT, RAIL_Y + GUIDE_TIP_SPAN / 2, z0, CAGE_RIGHT, CAGE_FRONT, z1)
    left = box(CAGE_LEFT, CAGE_REAR, z0, SLEEVE_INNER_X[-1], CAGE_FRONT, z1)
    right = box(SLEEVE_INNER_X[1], CAGE_REAR, z0, CAGE_RIGHT, CAGE_FRONT, z1)
    frame = unite(rear, (front, left, right))
    channels = [guide_cut(x, rear) for x in SLOT_X for rear in (True, False)]
    for x in SLOT_X:
        for y0, y1 in ((RAIL_Y - GUIDE_BACK_SPAN / 2, -36.2),
                       (33.05, RAIL_Y + GUIDE_BACK_SPAN / 2)):
            channels.append(prism([
                (x - 8, y0, z1 - 1.2), (x + 8, y0, z1 - 1.2),
                (x + 9.26, y0, z1 + 0.06), (x - 9.26, y0, z1 + 0.06),
            ], (0, y1 - y0, 0)))
        # 扩开导轨顶端的内壁，使托架头沿全行程通过。
        channels.append(box(x - 8.55, RAIL_Y - 39.65, TRAY_HEAD_BASE - 0.1,
                            x + 8.55, RAIL_Y + 39.65, z1 + 0.2))
    # 四条端柱与两道承力横梁保留连续材料，中段窗口让气流穿过。
    windows = []
    for x0, x1 in ((CAGE_LEFT - 1, -53.44), (52.49, CAGE_RIGHT + 1)):
        for y in (-15.0, 15.0):
            section = vent_profile(y, SIDE_WINDOW_WIDTH / 2, *SIDE_WINDOW_Z)
            windows.append(prism([(x0, u, z) for u, z in section], (x1 - x0, 0, 0)))
    for x in SLOT_X:
        section = vent_profile(x, WINDOW_HALF_WIDTH, WINDOW_BOTTOM, WINDOW_TOP)
        for y0, y1 in ((CAGE_REAR - 1, -35.5), (33.5, CAGE_FRONT + 1)):
            windows.append(prism([(u, y0, z) for u, z in section], (0, y1 - y0, 0)))
    seats = [side_cylinder(side * (INSERT_SEAT_X + 0.2), y, z, side,
                           SIDE_INSERT_DIAMETER / 2, INSERT_SEAT_X - abs(SLEEVE_INNER_X[side]) + 0.4)
             for side, y, z in MOUNT_POINTS]
    seats.extend(r5.fan_cylinder(x, FRONT_MOUNT_Z, CAGE_FRONT - FRONT_MOUNT_DEPTH,
                                 FRONT_MOUNT_DEPTH + 0.2, 2.0) for x in FRONT_MOUNT_X)
    # 降低盘笼两条长边的中段，给托架侧缘和翻把留出空间。
    entry_rear, entry_front = SIDE_ENTRY_Y
    side_entries = [
        box(x0, entry_rear, SIDE_ENTRY_FLOOR, x1, entry_front, z1 + 0.2)
        for x0, x1 in ((CAGE_LEFT - 1, SLEEVE_INNER_X[-1]),
                       (SLEEVE_INNER_X[1], CAGE_RIGHT + 1))
    ]
    # 后角让开壳内圆角，贴合面再用薄垫片定位。
    rear_corner_reliefs = [
        prism(((side * (CAGE_RIGHT - 1.6), CAGE_REAR, z0 - 1),
                (side * (CAGE_RIGHT + 0.5), CAGE_REAR, z0 - 1),
               (side * (CAGE_RIGHT + 0.5), CAGE_REAR + 2.25, z0 - 1)),
              (0, 0, z1 - z0 + 2))
        for side in (-1, 1)
    ]
    lock_cuts = [tool for x in SLOT_X for tool in latch_cuts(x)]
    sleeve = cut(frame, (*channels, *windows, *seats, *side_entries,
                         *rear_corner_reliefs, *lock_cuts))
    # 首盘试件保留最窄侧净空、止挡及四个左侧铜套座。
    specimen = box(CAGE_LEFT, CAGE_REAR, z0, SLOT_X[0] + 10.25,
                   CAGE_FRONT + 0.1, z1 + 0.1)
    coupon = specimen_intersection(sleeve, specimen)
    return sleeve, coupon


def first_bay_opening(case):
    # 复制首盘实际开口与倒角。
    limit = box(-61, -47, TRAY_HEAD_BASE - 0.3, SLOT_X[0] + 10.25, 43, MOUTH_TOP + 1)
    opening = specimen_intersection(case, limit)
    validate_solid(opening, 1)
    return opening


def specimen_intersection(shape, limit):
    operation = BRepAlgoAPI_Common(shape, limit)
    assert operation.IsDone()
    return operation.Shape()


def tray_pieces(index, lift=0):
    sata = SATA_X[index]
    x = SLOT_X[index]
    z0 = STOP_Z + lift
    z1 = TRAY_HEAD_BASE + lift
    rails = [box(x - TRAY_RAIL_WIDTH / 2, y0, z0, x + TRAY_RAIL_WIDTH / 2, y1, z1)
             for y0, y1 in ((RAIL_Y - 38.4, -36.5), (33.35, RAIL_Y + 38.4))]
    head = box(x - 8.4, RAIL_Y - 39.5, z1, x + 8.4, RAIL_Y + 39.5,
               TRAY_HEAD_TOP + lift)
    finger = box(x - 5.7, -24, TRAY_HEAD_TOP + lift - 4.2, x + 5.7, 23,
                 TRAY_HEAD_TOP + lift + 0.2)
    tray = cut(unite(head, rails), (finger,))
    drive = box(sata - 4.3, -36.5, SATA_Z + lift, sata + 2.7, 33.35, DRIVE_TOP + lift)
    return tray, drive


def sweep_profiles(index):
    # 抽拉轴只沿 Z。连扫导轨、盘体与托架头的相同投影。
    sata = SATA_X[index]
    x = SLOT_X[index]
    z_exit = MOUTH_TOP + 1.0
    rails = [box(x - TRAY_RAIL_WIDTH / 2, y0, STOP_Z, x + TRAY_RAIL_WIDTH / 2, y1, z_exit)
             for y0, y1 in ((RAIL_Y - 38.4, -36.5), (33.35, RAIL_Y + 38.4))]
    drive = box(sata - 4.3, -36.5, SATA_Z, sata + 2.7, 33.35, z_exit)
    head = box(x - 8.4, RAIL_Y - 39.5, TRAY_HEAD_BASE, x + 8.4, RAIL_Y + 39.5, z_exit)
    return (*rails, drive, head)


def read_board():
    reader = read_step(TACO_STEP)
    solid = TopExp_Explorer(reader.OneShape(), TopAbs_SOLID)
    board = []
    while solid.More():
        board.append(translated(solid.Current(), x=-6, y=42, z=21))
        solid.Next()
    assert len(board) == 730
    return board


def verify_side_mounts(case, sleeve):
    screw_clearance = float("inf")
    mounting_gap = SHELL_SIDE_X - SIDE_WALL_THICKNESS - INSERT_SEAT_X
    head_setback = SIDE_HEAD_RADIUS - 3.0
    penetration = SIDE_SCREW_LENGTH + head_setback - SIDE_WALL_THICKNESS - SIDE_SHIM_THICKNESS
    assert 0 < mounting_gap - SIDE_SHIM_THICKNESS < 0.1
    assert 0 < penetration < SIDE_INSERT_LENGTH
    tray_profiles = [profile for index in range(len(SATA_X)) for profile in sweep_profiles(index)]
    for side, y, z in MOUNT_POINTS:
        shell_x = side * SHELL_SIDE_X
        seat_x = side * INSERT_SEAT_X
        shank = side_cylinder(shell_x, y, z, side, 1.5, SIDE_SCREW_LENGTH)
        head = BRepPrimAPI_MakeCone(
            side_axis(shell_x, y, z, side), 3.0, 1.5, 1.5).Shape()
        # Ø10 mm 量规核对沉头外周，Ø8 mm 量规核对铜套孔贯穿及环壁。
        shell_ring = side_cylinder(shell_x, y, z, side, 5.0, SIDE_WALL_THICKNESS)
        cone_depth = SIDE_HEAD_RADIUS - SIDE_PILOT_RADIUS
        hole_volume = pi * (SIDE_PILOT_RADIUS**2 * (SIDE_WALL_THICKNESS - cone_depth)
                            + cone_depth / 3 * (SIDE_HEAD_RADIUS**2
                                                + SIDE_HEAD_RADIUS * SIDE_PILOT_RADIUS
                                                + SIDE_PILOT_RADIUS**2))
        assert abs(intersection(shell_ring, case) - volume(shell_ring) + hole_volume) < 1e-4
        wall_thickness = abs(seat_x - SLEEVE_INNER_X[side])
        assert SIDE_INSERT_LENGTH < wall_thickness
        bore = side_cylinder(seat_x, y, z, side, SIDE_INSERT_DIAMETER / 2, wall_thickness)
        seat_ring = side_cylinder(seat_x, y, z, side, 4.0, wall_thickness)
        shim = side_cylinder(side * (SHELL_SIDE_X - SIDE_WALL_THICKNESS),
                             y, z, side, 4.0, SIDE_SHIM_THICKNESS)
        assert max(intersection(shim, case), intersection(shim, sleeve)) < 1e-5
        assert abs(intersection(seat_ring, sleeve) - volume(seat_ring) + volume(bore)) < 1e-4
        assert max(intersection(shank, case), intersection(head, case),
                   intersection(shank, sleeve), intersection(bore, sleeve)) < 1e-5
        # Ø6 螺丝头在 Ø6.2 沉头孔里坐下 0.1 mm。
        seated_shank = translated(shank, x=-side * head_setback)
        for profile in tray_profiles:
            distance = BRepExtrema_DistShapeShape(seated_shank, profile)
            assert distance.IsDone()
            screw_clearance = min(screw_clearance, distance.Value())
    assert screw_clearance >= 1.29
    for offset in (-SLEEVE_LATERAL_CHECK, SLEEVE_LATERAL_CHECK):
        assert intersection(case, translated(sleeve, x=offset)) < 1e-4, offset
    return round(screw_clearance, 3), round(penetration, 3)


def verify_foot_mounts(cover, feet):
    # 含批头的铜柱螺丝退出量规覆盖完整轴向行程。
    tool_radius = 3.1
    standoffs = [(-x, y) for x, y in r5.TACO_TOP_HOLES]
    clearance = min(hypot(x - mx, y - my) for x, y in FOOT_XY for mx, my in standoffs)
    clearance -= r5.FOOT_RADIUS + tool_radius
    assert clearance >= 0.5
    for mx, my in standoffs:
        removal = r5.z_cylinder(mx, my, -18.0, tool_radius, 18.0)
        assert all(intersection(removal, shape) < 1e-5 for _, shape in feet)
    bearing = []
    for x, y in FOOT_XY:
        land = r5.z_cylinder(x, y, 0, r5.FOOT_RADIUS, 0.05)
        bearing.append(intersection(land, cover) / 0.05)
        # 检查新沉头外围 0.5 mm 环形区域和整板厚度。
        ring = r5.z_cylinder(x, y, 0, 3.6, 3.0)
        pilot, cone = countersink(x, y, 0, 3, 1.7, 3.1)
        hole = unite(pilot, (cone,))
        assert abs(intersection(ring, cover) + intersection(ring, hole) - volume(ring)) < 1e-4
    assert min(bearing) >= 0.96 * pi * r5.FOOT_RADIUS**2
    return {
        "foot_centers_xy_mm": FOOT_XY,
        "standoff_screw_tool_diameter_mm": 2 * tool_radius,
        "standoff_screw_tool_clearance_to_feet_mm": round(clearance, 3),
        "foot_bearing_areas_mm2": [round(area, 2) for area in bearing],
    }


def verify_upper_front_mounts(case, cover, sleeve):
    sleeve_face, cover_face = CAGE_FRONT, 46.1
    insert_radius, seat_radius = 2.0, 2.7
    bore_start = sleeve_face - FRONT_MOUNT_DEPTH
    engagement = 6.0 - (cover_face - sleeve_face)
    assert 2.0 <= engagement < FRONT_MOUNT_DEPTH
    for x in FRONT_MOUNT_X:
        bore = r5.fan_cylinder(x, FRONT_MOUNT_Z, bore_start, FRONT_MOUNT_DEPTH, insert_radius)
        seat = r5.fan_cylinder(x, FRONT_MOUNT_Z, bore_start - 0.7,
                              FRONT_MOUNT_DEPTH + 0.7, seat_radius)
        screw = r5.fan_cylinder(x, FRONT_MOUNT_Z, cover_face - 6.0, 6.0, 1.5)
        assert intersection(bore, sleeve) < 1e-5
        assert abs(intersection(seat, sleeve) + volume(bore) - volume(seat)) < 1e-4
        assert all(intersection(screw, part) < 1e-5 for part in (case, cover, sleeve))
        assert all(intersection(screw, profile) < 1e-5
                   for index in range(len(SLOT_X)) for profile in sweep_profiles(index))
    return {"upper_front_mount_xz_mm": [(x, FRONT_MOUNT_Z) for x in FRONT_MOUNT_X],
            "upper_front_insert_diameter_depth_mm": [2 * insert_radius, FRONT_MOUNT_DEPTH],
            "upper_front_screw_engagement_mm": round(engagement, 2)}


def verify_lower_front_bosses(case, sleeve):
    y0, y1, z0, z1 = LOWER_FRONT_BOSS_WINDOW
    vertical_gap, swept_gap = [], []
    for side in (-1, 1):
        x0, x1 = sorted((side * 50.0, side * (SHELL_SIDE_X - SIDE_WALL_THICKNESS)))
        boss = specimen_intersection(case, box(x0, y0, z0, x1, y1, z1))
        validate_solid(boss, 1)
        lo, hi = bounds(boss)
        # 前抽时，固定凸台在盘笼坐标内沿 -Y 经过整条侧边。
        # 将凸台外包盒向两侧各放宽 0.35 mm，覆盖装配时的横向偏移。
        sweep = box(lo[0] - SLEEVE_LATERAL_CHECK, CAGE_REAR - 1, lo[2],
                    hi[0] + SLEEVE_LATERAL_CHECK, hi[1], hi[2])
        gap = BRepExtrema_DistShapeShape(sweep, sleeve)
        assert gap.IsDone() and gap.Value() > 1e-6, side
        swept_gap.append(gap.Value())
        vertical_gap.append(SLEEVE_Z[0] - hi[2])
    return {
        "min_vertical_gap_mm": round(min(vertical_gap), 3),
        "min_swept_boss_bbox_clearance_mm": round(min(swept_gap), 3),
    }


def verify_latches(case, cover, sleeve, coupon):
    tongue_bottom = LATCH_BOTTOM + 1.0
    tongue_top = LATCH_TOP - 0.6
    tongue_tip = LATCH_BACK - 0.7
    released_tip = LATCH_HEAD_CLEARANCE - 0.2
    travel = tongue_tip - released_tip
    shoulder_area = 6.0 * (tongue_tip - LATCH_HEAD_CLEARANCE)
    for index, x in enumerate(SLOT_X):
        center = x + LATCH_X_OFFSET
        tongue = box(center - 3, released_tip - 0.5, tongue_bottom,
                     center + 3, tongue_tip, tongue_top)
        release_sweep = box(center - 3, released_tip - travel - 0.5, tongue_bottom,
                            center + 3, tongue_tip, tongue_top)
        released_path = box(center - 3, released_tip - travel - 0.5, tongue_bottom,
                            center + 3, released_tip, MOUTH_TOP + 1)
        locked_stop = translated(tongue, z=1.0)
        for part in (case, cover, sleeve):
            assert intersection(tongue, part) < 1e-4, (index, "落座")
            assert intersection(release_sweep, part) < 1e-4, (index, "锁舌收回")
            assert intersection(released_path, part) < 1e-4, (index, "解锁")
        assert abs(intersection(locked_stop, sleeve) - shoulder_area * 0.4) < 1e-4
        if index == 0:
            assert abs(intersection(locked_stop, coupon) - shoulder_area * 0.4) < 1e-4
        # 验证口部开口和实体槽底确实存在。
        entry = box(center - 3, LATCH_HEAD_CLEARANCE, MOUTH_TOP - 3,
                    center + 3, LATCH_ENTRY_END - 0.1, MOUTH_TOP)
        backing = box(center - 3, LATCH_BACK, LATCH_BOTTOM,
                      center + 3, CAGE_FRONT, LATCH_TOP)
        for part in (case, cover):
            assert intersection(entry, part) < 1e-4, (index, "入口")
        assert abs(intersection(backing, sleeve) - volume(backing)) < 1e-4
    return {
        "catch_count": len(SLOT_X),
        "side": "front (+Y)",
        "nominal_reference_slot_mm": [LATCH_WIDTH, 4.0, LATCH_TOP - LATCH_BOTTOM],
        "slot_z_mm": [LATCH_BOTTOM, LATCH_TOP],
        "slot_x_offset_mm": LATCH_X_OFFSET,
        "slot_depth_beyond_nominal_head_clearance_mm": round(LATCH_BACK - LATCH_HEAD_CLEARANCE, 3),
        "slot_backing_mm": round(CAGE_FRONT - LATCH_BACK, 3),
        "lock_beam_top_mm": SLEEVE_Z[1],
        "gauge_free_lift_before_stop_mm": round(LATCH_TOP - tongue_top, 3),
        "gauge_release_travel_mm": round(travel, 3),
        "gauge_shoulder_overlap_mm2": round(shoulder_area, 3),
    }


def verify(case, cover, sleeve, coupon, feet, drives):
    for shape in (case, cover, sleeve, coupon, *(shape for _, shape in feet)):
        validate_solid(shape, 1)
    assert np.allclose(bounds(case), ((-60.6, -46.1, 0), (60.6, 42.6, MOUTH_TOP)), atol=1e-6)
    assert abs(bounds(cover)[1, 2] - MOUTH_TOP) < 1e-6
    assert intersection(case, cover) < 1e-4
    sleeve_passage = (box(CAGE_LEFT, -41.8, SLEEVE_Z[0], CAGE_RIGHT, 46.2, SLEEVE_Z[1]),
                      box(-55.85, CAGE_REAR, SLEEVE_Z[0], 55.85, -41.8, SLEEVE_Z[1]))
    sleeve_overlap = sum(intersection(case, part) for part in sleeve_passage)
    assert sleeve_overlap < 1e-4, ("sleeve front insertion", sleeve_overlap)
    screw_clearance, penetration = verify_side_mounts(case, sleeve)
    front_mount_report = verify_upper_front_mounts(case, cover, sleeve)
    lower_boss_report = verify_lower_front_bosses(case, sleeve)
    foot_report = verify_foot_mounts(cover, feet)
    latch_report = verify_latches(case, cover, sleeve, coupon)
    for shape in (case, cover):
        assert intersection(shape, sleeve) < 1e-4
    entry_rear, entry_front = SIDE_ENTRY_Y
    for x0, x1 in ((CAGE_LEFT, SLEEVE_INNER_X[-1]), (SLEEVE_INNER_X[1], CAGE_RIGHT)):
        entry = box(x0, entry_rear, SIDE_ENTRY_FLOOR, x1, entry_front, SLEEVE_Z[1])
        assert intersection(entry, sleeve) < 1e-4
    first_bay_entry = box(CAGE_LEFT, entry_rear, SIDE_ENTRY_FLOOR,
                          SLEEVE_INNER_X[-1], entry_front, SLEEVE_Z[1])
    assert intersection(first_bay_entry, coupon) < 1e-4
    for _, shape in feet:
        assert intersection(cover, shape) < 1e-4
        assert intersection(case, shape) < 1e-4
    print("外壳、套筒前抽路径、八处 M3 沉头及脚座装配面通过", flush=True)
    tray_recesses = []
    for index, (tray, drive) in enumerate(drives):
        validate_solid(tray, 1)
        recess = MOUTH_TOP - max(bounds(tray)[1, 2], bounds(drive)[1, 2])
        assert recess >= 2.0, (index, recess)
        tray_recesses.append(round(recess, 3))
        # 名义握位两端给 10 mm 宽的量规留出进入路径。
        x = SLOT_X[index]
        for y in (-18, 16):
            finger = box(x - 5, y - 5, TRAY_HEAD_TOP - 3.8, x + 5, y + 5, MOUTH_TOP + 1)
            for shape in (case, cover, tray):
                assert intersection(finger, shape) < 1e-4, (index, y)
        for profile in sweep_profiles(index):
            for name, fixed in (("shell", case), ("cover", cover), ("sleeve", sleeve)):
                overlap = intersection(profile, fixed)
                assert overlap < 1e-4, (index, name, overlap, bounds(profile))
        print("抽拉连续包络", index + 1, "通过", flush=True)
    board = read_board()
    board_fixed = [(i, name, overlap) for i, body in enumerate(board)
                   for name, part in (("shell", case), ("cover", cover), ("sleeve", sleeve))
                   if (overlap := intersection(part, body)) > 1e-5]
    assert not board_fixed, board_fixed
    board_drives = [(i, j, overlap) for i, body in enumerate(board)
                     for j, pair in enumerate(drives) for part in pair
                     if (overlap := intersection(part, body)) > 1e-5]
    assert not board_drives, board_drives
    return {
        **foot_report,
        **front_mount_report,
        "lower_front_boss_clearance": lower_boss_report,
        "tray_latches": latch_report,
        "drive_sweeps_verified": 5,
        "taco_solids_checked": len(board),
        "shell_dimensions_mm": [121.2, 92.2, MOUTH_TOP],
        "tray_mouth_per_bay_mm": [MOUTH_WIDTH, MOUTH_DEPTH],
        "tray_mouth_entry_width_mm": MOUTH_WIDTH + 2 * ENTRY_BEVEL,
        "tray_guide_width_mm": SLOT_WIDTH,
        "tray_length_from_sata_mm": TRAY_LENGTH,
        "tray_head_top_z_mm": round(TRAY_HEAD_TOP, 3),
        "tray_head_gauge_height_mm": TRAY_HEAD_HEIGHT,
        "sleeve_rim_top_z_mm": SLEEVE_Z[1],
        "sleeve_side_entry_drop_mm": SLEEVE_Z[1] - SIDE_ENTRY_FLOOR,
        "sleeve_side_entry_floor_z_mm": SIDE_ENTRY_FLOOR,
        "sleeve_side_entry_shape": "rectangle",
        "sleeve_side_entry_y_mm": SIDE_ENTRY_Y,
        "sleeve_side_entry_width_mm": round(entry_front - entry_rear, 2),
        "sleeve_window_width_mm": 2 * WINDOW_HALF_WIDTH,
        "sleeve_window_z_mm": [WINDOW_BOTTOM, WINDOW_TOP],
        "sleeve_side_window_z_mm": SIDE_WINDOW_Z,
        "sleeve_side_window_width_mm": SIDE_WINDOW_WIDTH,
        "sata_pitch_mm": 21.5,
        "tray_stop_z_mm": STOP_Z,
        "tray_recess_by_bay_mm": tray_recesses,
        "nominal_grip_probe_width_mm": 10,
        "fan_center_z_mm": FAN_CENTER_Z,
        "fan_hole_pitch_mm": r5.FAN_PITCH,
        "side_insert_bore_diameter_mm": SIDE_INSERT_DIAMETER,
        "side_insert_bore_through": True,
        "side_insert_length_mm": SIDE_INSERT_LENGTH,
        "side_insert_wall_thickness_mm": {
            "left": round(INSERT_SEAT_X - abs(SLEEVE_INNER_X[-1]), 2),
            "right": round(INSERT_SEAT_X - SLEEVE_INNER_X[1], 2),
        },
        "side_mount_count": len(MOUNT_POINTS),
        "side_mount_yz_per_side_mm": [(y, z) for side, y, z in MOUNT_POINTS if side == 1],
        "side_screw_nominal": "8 × M3 × 6, 90 degrees",
        "side_screw_min_clearance_to_tray_sweep_mm": screw_clearance,
        "side_shim_thickness_mm": SIDE_SHIM_THICKNESS,
        "side_screw_max_penetration_with_shim_mm": penetration,
        "sleeve_unclamped_lateral_check_mm": SLEEVE_LATERAL_CHECK,
        "sleeve_front_insertion_envelope_overlap_mm3": round(sleeve_overlap, 6),
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, default=ROOT / "outputs/r6")
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    case, cover, feet, vents = shell_parts()
    sleeve, coupon = sleeve_parts()
    drives = [tray_pieces(index) for index in range(len(SATA_X))]
    report = verify(case, cover, sleeve, coupon, feet, drives)
    report["vents"] = vents
    assembly = [case, cover, sleeve, *(shape for _, shape in feet),
                *(shape for pair in drives for shape in pair)]
    export_step(args.output / (PREFIX + "tray-enclosure.step"), assembly)
    export_step(args.output / (PREFIX + "sleeve.step"), [sleeve])
    export_step(args.output / (PREFIX + "single-bay.step"), [coupon])
    for name, shape, angle in (("shell", case, pi), ("front-base", cover, -pi / 2),
                               ("sleeve", sleeve, 0), ("single-bay", coupon, 0),
                               ("first-bay-opening", first_bay_opening(case), pi)):
        export_mesh(args.output / (PREFIX + name + ".stl"), print_pose(shape, angle))
    for name, shape in (("shell", case), ("front-base", cover), ("sleeve", sleeve),
                        ("foot", feet[0][1]), ("pad", feet[1][1]),
                        ("tray", drives[2][0]), ("drive", drives[2][1])):
        export_mesh(args.output / (name + "-assembly.stl"), shape)
    (args.output / "verification.json").write_text(json.dumps(report, indent=2) + "\n")


if __name__ == "__main__":
    main()
