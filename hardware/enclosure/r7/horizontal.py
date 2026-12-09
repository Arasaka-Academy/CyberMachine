"""[INPUT]: R7 的 SATA、盘笼导轨、原厂主板、磁铁与紧固件基准。
[OUTPUT]: 横放壳及平后板换装壳体、倒角前盖、盘笼、圆锥台脚座、TPU 垫及装配验证。
[POS]: 在 R7 装配坐标建模。导出时将 I/O 转到上方、盘位转到前方。
[PROTOCOL]: Update this header on change, then check AGENTS.md
"""

import argparse
from dataclasses import replace
from itertools import combinations, product
import json
from math import cos, pi, sin, sqrt
from pathlib import Path

from OCP.BRep import BRep_Builder
from OCP.BRepBuilderAPI import BRepBuilderAPI_MakePolygon, BRepBuilderAPI_Transform
from OCP.BRepExtrema import BRepExtrema_DistShapeShape
from OCP.BRepOffsetAPI import BRepOffsetAPI_ThruSections
from OCP.BRepPrimAPI import BRepPrimAPI_MakeCone
from OCP.TopoDS import TopoDS_Compound
from OCP.gp import gp_Ax1, gp_Ax2, gp_Dir, gp_Pnt, gp_Trsf, gp_Vec

import design as base
from design import bounds, box, cut, drill, intersection, prism, r5, r6, translated, unite, volume

PREFIX = "CyberMachine-r7-horizontal-"
SCREW_PREFIX = "CyberMachine-r7-horizontal-screws-"
OUTER, INNER, WALL = base.OUTER, base.INNER, base.WALL
FACE = 183.0
END_THICKNESS = 6.0
REAR = WALL - END_THICKNESS
PCB_STANDOFF_HEIGHT = 18.0
PCB_SEAT = base.PCB_Z - PCB_STANDOFF_HEIGHT
PCB_SEAT_RADIUS = 4.5
PCB_BORE_RADIUS = 1.45
PCB_HEAD_RADIUS = 2.65
DEPTH = FACE + END_THICKNESS
END_CHAMFER = 1.2
VENT_CHAMFER = 0.4
OUTER_CHAMFER = 4.0
INSET = 0.20
CAGE_CHAMFER = 9.0
CAGE_MOUNTS = tuple((0, side, base.RAIL_Y + dy, z)
                    for side, dy, z in product((-1, 1), (-31.0, 31.0), (51.0, 162.0)))
CAGE_PROFILE = (-base.CAGE_RIGHT, base.CAGE_RIGHT, base.CAGE_REAR, base.CAGE_FRONT)
CAGE_INNER_PROFILE = (*base.CAGE_INNER_X, *base.CAGE_INNER_Y)
CAGE_INNER_CHAMFER = CAGE_CHAMFER - base.CAGE_WALL * (2 - sqrt(2))
SHELL_PROFILE = (-OUTER, OUTER, -OUTER, OUTER)
INNER_PROFILE = (-INNER, INNER, -INNER, INNER)
INNER_CHAMFER = OUTER_CHAMFER - WALL * (2 - sqrt(2))
RIM_CHAMFER = 10.0
RIM_DEPTH = 3.8
FAN_STROKE = (-base.FAN_HALF_PITCH, base.FAN_HALF_PITCH)
FAN_BACK_MOUNTS = tuple(product(FAN_STROKE, repeat=2))
BOTTOM_FAN_CENTER = (REAR + FACE) / 2
FAN_BOTTOM_MOUNTS = tuple((x, BOTTOM_FAN_CENTER + z) for x, z in FAN_BACK_MOUNTS)
FAN_BOTTOM_BORE_RADIUS = 2.25
FAN_BOTTOM_COUNTERSINK_RADIUS = 4.2
FAN_BOTTOM_HEAD_RADIUS = 4.0
FEET = tuple(product((-56.5, 56.5), (24.0, 170.0)))
FOOT_LIFT = 14.4
FOOT_MOUNT_RADIUS = 9.5
FOOT_BASE_RADIUS = 6.5
FOOT_PAD_RADIUS = 5.5
MAGNET_D = 5.0
MAGNET_T = 3.0
MAGNET_WELL = 3.15
MAGNET_WELL_RADIUS = (MAGNET_D + 0.2) / 2
FRONT_MOUNT_PITCH = 140.0
FRONT_MOUNTS = tuple(product((-FRONT_MOUNT_PITCH / 2, FRONT_MOUNT_PITCH / 2), repeat=2))
SCREW_RIM_DEPTH = 7.6
SCREW_LENGTH = 10.0
SCREW_RADIUS = 1.5
SCREW_HEAD_RADIUS = 2.75
SCREW_HEAD_HEIGHT = 3.0
SCREW_SOCKET_AF = 2.5
SCREW_SOCKET_DEPTH = 1.5
SCREW_CLEARANCE_RADIUS = 1.95
HEAD_RECESS_RADIUS = 3.3
HEAD_RECESS_DEPTH = 1.2
INSERT_RECESS = 0.2
INSERT_SEAT_DEPTH = 4.5
INSERT_ENTRY_RADIUS = 2.35
TIP_RELIEF_RADIUS = 1.7
TIP_RELIEF_DEPTH = 6.0
BOTTOM_VENT = replace(r5.FRONT, name="bottom-fan", wall=(INNER, OUTER),
                      center_z=BOTTOM_FAN_CENTER, keep_outs=())
LID_VENT = replace(BOTTOM_VENT, name="front-cover", normal_axis=2, wall=(FACE, DEPTH),
                   center_z=0, rings=2, aperture_override=16.75)
CAGE_SUPPORT_GAP = 0.20
CABLE_SLOT = (13.0, 8.0)
FRAME_RIB_OFFSET = 73.5
FRAME_RIB_LENGTH = 46.0
FRAME_RIB_WIDTH = 1.8
FRAME_RIB_HEIGHT = 1.4
FRAME_RIB_CHAMFER = 0.4
SLOT_SIDE_CLEARANCE = 0.30
SLOT_TIP_CLEARANCE = 0.40
LID_SLOT_DEPTH = FRAME_RIB_HEIGHT + SLOT_TIP_CLEARANCE
Z_AXIS = (0, 0, 1)
NEG_Z = (0, 0, -1)
Y_AXIS = (0, 1, 0)


def z_bore(x, y, z, radius, depth, axis=Z_AXIS):
    return drill((x, y, z), axis, radius, depth)


def beveled_vent_cutters(pattern, *, rear=False, centers=None):
    assert pattern.normal_axis == 2
    low, high = pattern.wall
    sections = ((low - 0.2, VENT_CHAMFER), (low, VENT_CHAMFER),
                (low + VENT_CHAMFER, 0), (high + 0.2, 0)) if rear else (
        (low - 0.2, 0), (high - VENT_CHAMFER, 0),
        (high, VENT_CHAMFER), (high + 0.2, VENT_CHAMFER))
    centers = list(r5.vent_centers(pattern) if centers is None else centers)
    _, area, rows = r5.vent_cutters(pattern, centers=centers)
    corners = r5.outline(pattern.aperture)
    cutters = []
    for u, v, _ in centers:
        loft = BRepOffsetAPI_ThruSections(True, True)
        for z, offset in sections:
            arcs = []
            for i, arc in enumerate(corners):
                # 圆角中心不动，外口等距扩张，保持直边和圆角的 45° 倒角。
                angle = i * pi / 3
                center_radius = pattern.aperture / 2 - r5.CORNER_RADIUS / sin(pi / 3)
                cx, cy = center_radius * cos(angle), center_radius * sin(angle)
                arcs.append([gp_Pnt(u + x + offset * (x - cx) / r5.CORNER_RADIUS,
                                    v + y + offset * (y - cy) / r5.CORNER_RADIUS, z)
                             for x, y in arc])
            wire = r5.BRepBuilderAPI_MakeWire()
            for i, (a, middle, b) in enumerate(arcs):
                wire.Add(r5.BRepBuilderAPI_MakeEdge(arcs[i - 1][2], a).Edge())
                wire.Add(r5.BRepBuilderAPI_MakeEdge(r5.GC_MakeArcOfCircle(a, middle, b).Value()).Edge())
            loft.AddWire(wire.Wire())
        loft.Build()
        assert loft.IsDone()
        cutters.append(loft.Shape())
    return cutters, area, rows


def back_grille(rear=REAR):
    pattern = replace(r5.FRONT, name="rear-fan", normal_axis=2, wall=(rear, rear + END_THICKNESS), center_z=0,
                      keep_outs=())
    return beveled_vent_cutters(pattern, rear=True)[0]


def verify_vent_web(holes):
    for hole in holes:
        r6.validate_solid(hole, 1)
    min_web = min(BRepExtrema_DistShapeShape(a, b).Value() for a, b in combinations(holes, 2))
    assert abs(min_web - (r5.WEB - 2 * VENT_CHAMFER)) < 1e-6, min_web
    return round(min_web, 3)


def verify_back_grille(shell, rear=REAR):
    holes = back_grille(rear)
    fan = rear_fan_gauge(rear)
    for hole in holes:
        assert intersection(hole, shell) < 1e-5
        assert intersection(hole, fan) < 1e-5
    min_web = verify_vent_web(holes)
    lands = [z_bore(x, y, rear - 0.3, 4.5, END_THICKNESS + 0.6) for x, y in base.PCB_MOUNTS]
    lands.extend(z_bore(x, y, rear - 0.3, 6.0, END_THICKNESS + 0.6) for x, y in FAN_BACK_MOUNTS)
    lands.append(box(-CABLE_SLOT[0] / 2, 67.0 - CABLE_SLOT[1] / 2, rear - 0.2,
                     CABLE_SLOT[0] / 2, 67.0 + CABLE_SLOT[1] / 2, rear + END_THICKNESS + 0.2))
    min_land = min(BRepExtrema_DistShapeShape(hole, land).Value() for hole in holes for land in lands)
    assert len(holes) == 37 and min_land >= 2.0
    return {
        "rear_honeycomb_holes": len(holes),
        "rear_honeycomb_corner_to_corner_mm": r5.PANEL_APERTURE,
        "rear_honeycomb_exterior_chamfer_mm": VENT_CHAMFER,
        "rear_honeycomb_throat_web_mm": r5.WEB,
        "rear_honeycomb_outer_min_web_mm": round(min_web, 3),
        "rear_honeycomb_keepout_min_gap_mm": round(min_land, 3),
    }


def octagonal_contour(profile, chamfer):
    left, right, back, front = profile
    return ((left + chamfer, back), (right - chamfer, back),
               (right, back + chamfer), (right, front - chamfer),
               (right - chamfer, front), (left + chamfer, front),
               (left, front - chamfer), (left, back + chamfer))


def chamfered_body(profile, chamfer, low, high):
    contour = octagonal_contour(profile, chamfer)
    return prism([(x, y, low) for x, y in contour], (0, 0, high - low))


def end_beveled_body(edge, corner, low, high, *, rear=False):
    # 等距内缩八边形，沿端面全周形成 45° 倒角。
    sections = ((low, END_CHAMFER), (low + END_CHAMFER, 0), (high, 0)) if rear else (
        (low, 0), (high - END_CHAMFER, 0), (high, END_CHAMFER))
    loft = BRepOffsetAPI_ThruSections(True, True)
    for z, inset in sections:
        radius = edge - inset
        contour = octagonal_contour((-radius, radius, -radius, radius),
                                    corner - inset * (2 - sqrt(2)))
        wire = BRepBuilderAPI_MakePolygon()
        for x, y in contour:
            wire.Add(gp_Pnt(x, y, z))
        wire.Close()
        loft.AddWire(wire.Wire())
    loft.Build()
    assert loft.IsDone()
    return loft.Shape()


def bearing_rails():
    y = base.CAGE_FRONT + CAGE_SUPPORT_GAP
    root = INNER + 0.15
    tip = base.CAGE_RIGHT - CAGE_CHAMFER - 3.5
    for sign in (-1, 1):
        for z in (63.0, 130.0):
            # 托台跨过盘笼倒角，斜根按 45° 向壳壁过渡。
            points = ((sign * root, y, z),
                      (sign * tip, y, z + root - tip),
                      (sign * tip, y, z + 18.0),
                      (sign * root, y, z + 18.0))
            yield prism(points, (0, 4.0, 0))


def rim_corners(depth):
    # 四角固定孔落在连续的八边形框口内。内斜面逐层过渡到壳壁。
    opening = 2 * INNER - RIM_CHAMFER
    root = 2 * INNER - INNER_CHAMFER + 0.2
    outer = 2 * OUTER - OUTER_CHAMFER + 0.2
    taper = FACE - depth - (root - opening) / sqrt(2)
    profile = ((opening, FACE), (opening, FACE - depth), (root, taper),
               (outer, taper), (outer, FACE))
    half_span = RIM_CHAMFER + 2 * WALL
    for sx, sy in product((-1, 1), repeat=2):
        points = [(sx * (diagonal - half_span) / 2, sy * (diagonal + half_span) / 2, z)
                  for diagonal, z in profile]
        yield prism(points, (sx * half_span, -sy * half_span, 0))


def edge_features(profile, length):
    start = -length / 2
    for axis, sign in product((0, 1), (-1, 1)):
        points = [(sign * u, start, z) if axis == 0 else (start, sign * u, z)
                  for u, z in profile]
        direction = (0, length, 0) if axis == 0 else (length, 0, 0)
        yield prism(points, direction)


def frame_ribs():
    inner = FRAME_RIB_OFFSET - FRAME_RIB_WIDTH / 2
    outer = FRAME_RIB_OFFSET + FRAME_RIB_WIDTH / 2
    tip = FACE + FRAME_RIB_HEIGHT
    profile = ((inner, FACE - 0.2), (outer, FACE - 0.2),
               (outer, tip - FRAME_RIB_CHAMFER), (outer - FRAME_RIB_CHAMFER, tip),
               (inner + FRAME_RIB_CHAMFER, tip), (inner, tip - FRAME_RIB_CHAMFER))
    return edge_features(profile, FRAME_RIB_LENGTH)


def lid_slots(low, high):
    width = FRAME_RIB_WIDTH + 2 * SLOT_SIDE_CLEARANCE
    inner = FRAME_RIB_OFFSET - width / 2
    outer = FRAME_RIB_OFFSET + width / 2
    profile = ((inner, low), (outer, low), (outer, high), (inner, high))
    return edge_features(profile, FRAME_RIB_LENGTH + 2 * SLOT_SIDE_CLEARANCE)


def frame_mount_cutters(screw_lid):
    for x, y in FRONT_MOUNTS:
        if screw_lid:
            yield z_bore(x, y, FACE + 0.1, base.INSERT_RADIUS, INSERT_SEAT_DEPTH + 0.1, NEG_Z)
            yield z_bore(x, y, FACE + 0.1, TIP_RELIEF_RADIUS, TIP_RELIEF_DEPTH + 0.1, NEG_Z)
            lead = gp_Ax2(gp_Pnt(x, y, FACE), gp_Dir(*NEG_Z))
            yield BRepPrimAPI_MakeCone(lead, INSERT_ENTRY_RADIUS, base.INSERT_RADIUS,
                                      INSERT_ENTRY_RADIUS - base.INSERT_RADIUS).Shape()
        else:
            yield z_bore(x, y, FACE + 0.1, MAGNET_WELL_RADIUS, MAGNET_WELL + 0.1, NEG_Z)


def pcb_mount_pads():
    # 铜柱贴合面按 SATA 插座的装配基准定位。
    return [z_bore(x, y, WALL - 0.2, PCB_SEAT_RADIUS, PCB_SEAT - WALL + 0.2)
            for x, y in base.PCB_MOUNTS]


def make_shell(screw_lid=False, *, flat_rear=None):
    rim_depth = SCREW_RIM_DEPTH if screw_lid else RIM_DEPTH
    rear = REAR if flat_rear is None else flat_rear
    rear_inner = rear + END_THICKNESS
    pcb_seat = PCB_SEAT if flat_rear is None else rear_inner
    board_shift = pcb_seat - PCB_SEAT
    io_offset = (*base.OFFSET[:2], base.OFFSET[2] + board_shift)
    fan_center = (rear + FACE) / 2
    fan_mounts = [(x, fan_center + z) for x, z in FAN_BACK_MOUNTS]
    bottom_vent = replace(BOTTOM_VENT, center_z=fan_center)
    pads = pcb_mount_pads() if flat_rear is None else ()
    outer = end_beveled_body(OUTER, OUTER_CHAMFER, rear, FACE, rear=True)
    cavity = chamfered_body(INNER_PROFILE, INNER_CHAMFER, rear_inner, FACE + 0.2)
    blank = cut(outer, (cavity,))
    shell = r6.specimen_intersection(
        unite(blank, (*base.cage_supports(), *bearing_rails(), *rim_corners(rim_depth), *pads)), outer)
    tools = [*back_grille(rear), *r5.vent_cutters(bottom_vent)[0],
             *base.taco.io_tools(-OUTER, -INNER, io_offset)]
    # 外表面沉头。在原坐标下让锥口朝 -Z。
    tools.extend(rotate_x(tool, pi) for x, y in base.PCB_MOUNTS
                 for tool in r5.countersink(x, -y, -pcb_seat, -rear, PCB_BORE_RADIUS, PCB_HEAD_RADIUS))
    tools.extend(tool for x, y in FAN_BACK_MOUNTS
                 for tool in r5.countersink(x, y, rear, rear_inner, 2.25, 4.2))
    tools.append(box(-CABLE_SLOT[0] / 2, 67.0 - CABLE_SLOT[1] / 2, rear - 0.2,
                     CABLE_SLOT[0] / 2, 67.0 + CABLE_SLOT[1] / 2, rear_inner + 0.2))
    tools.extend(tool for mount in CAGE_MOUNTS for tool in base.countersunk_bores(mount))
    tools.extend(drill((x, INNER - 0.1, z), Y_AXIS, FAN_BOTTOM_BORE_RADIUS, WALL + 0.2)
                 for x, z in fan_mounts)
    tools.extend(base.radial_cone((1, 1, x, z), OUTER + 0.1, FAN_BOTTOM_COUNTERSINK_RADIUS + 0.1,
                                  FAN_BOTTOM_BORE_RADIUS) for x, z in fan_mounts)
    tools.extend(base.radial_hole(1, 1, x, z, OUTER + 0.1, WALL + 0.2, 1.7)
                 for x, z in FEET)
    tools.extend(base.radial_cone((1, -1, x, z), -INNER + 0.1, 3.2, 1.7) for x, z in FEET)
    tools.extend(frame_mount_cutters(screw_lid))
    return cut(unite(shell, frame_ribs()), tools)


def make_lid(vents, screw_lid=False, *, countersunk=False):
    edge = OUTER - INSET
    lid = end_beveled_body(edge, OUTER_CHAMFER - INSET * (2 - sqrt(2)), FACE, DEPTH)
    tools = [*vents, *lid_slots(FACE - 0.2, FACE + LID_SLOT_DEPTH)]
    for x, y in FRONT_MOUNTS:
        if countersunk:
            tools.extend(r5.countersink(x, y, FACE, DEPTH, SCREW_CLEARANCE_RADIUS, base.COUNTERSINK_RADIUS))
        elif screw_lid:
            tools.append(z_bore(x, y, FACE - 0.1, SCREW_CLEARANCE_RADIUS, END_THICKNESS + 0.2))
            tools.append(z_bore(x, y, DEPTH - HEAD_RECESS_DEPTH, HEAD_RECESS_RADIUS,
                                HEAD_RECESS_DEPTH + 0.1))
        else:
            tools.append(z_bore(x, y, FACE - 0.1, MAGNET_WELL_RADIUS, MAGNET_WELL + 0.1))
    return cut(lid, tools)


def make_foot():
    axis = gp_Ax2(gp_Pnt(0, 0, 0), gp_Dir(*Z_AXIS))
    body = BRepPrimAPI_MakeCone(axis, FOOT_BASE_RADIUS, FOOT_MOUNT_RADIUS, FOOT_LIFT).Shape()
    pad_well = r5.z_cylinder(0, 0, -0.2, FOOT_PAD_RADIUS + r5.FOOT_PAD_CLEARANCE,
                            r5.FOOT_PAD_DEPTH + 0.2)
    insert = r5.z_cylinder(0, 0, FOOT_LIFT - r5.FOOT_INSERT_DEPTH, r5.FOOT_INSERT_RADIUS,
                          r5.FOOT_INSERT_DEPTH + 0.2)
    return cut(body, (pad_well, insert))


def make_foot_pad():
    return r5.z_cylinder(0, 0, 0, FOOT_PAD_RADIUS, r5.FOOT_PAD_THICKNESS)


def rear_fan_gauge(rear=REAR):
    blank = box(-60, -60, -25, 60, 60, 0)
    tools = [z_bore(0, 0, -25.2, base.FAN_APERTURE, 25.4)]
    tools.extend(z_bore(x, y, -25.2, 2.25, 25.4) for x, y in FAN_BACK_MOUNTS)
    return translated(cut(blank, tools), z=rear)


def rotate_x(part, angle, shift=(0, 0, 0)):
    transform = gp_Trsf()
    transform.SetRotation(gp_Ax1(gp_Pnt(0, 0, 0), gp_Dir(1, 0, 0)), angle)
    transform.SetTranslationPart(gp_Vec(*shift))
    return BRepBuilderAPI_Transform(part, transform, True).Shape()


def oriented(part):
    return rotate_x(part, -pi / 2, (0, 0, OUTER))


def verify_bottom_fan_mounts(shell, fan, cage, foot, rear=REAR):
    center = (rear + FACE) / 2
    mounts = [(x, center + z) for x, z in FAN_BACK_MOUNTS]
    low, high = bounds(fan)
    assert abs((low[0] + high[0]) / 2) < 1e-6
    assert abs((low[2] + high[2]) / 2 - center) < 1e-6
    fan_top = INNER - base.FAN_DEPTH
    head_setback = FAN_BOTTOM_COUNTERSINK_RADIUS - FAN_BOTTOM_HEAD_RADIUS
    seat_depth = FAN_BOTTOM_COUNTERSINK_RADIUS - FAN_BOTTOM_BORE_RADIUS
    feet = [rotate_x(foot, pi / 2, (x, OUTER + FOOT_LIFT, z)) for x, z in FEET]
    for x, z in mounts:
        # 沉头从外面入座。螺母由风扇内侧锁紧。
        mount = (1, 1, x, z)
        bore = drill((x, fan_top - 0.1, z), Y_AXIS, FAN_BOTTOM_BORE_RADIUS, OUTER - fan_top + 0.2)
        assert max(intersection(bore, shell), intersection(bore, fan)) < 1e-5, (x, z)
        seat = base.radial_cone(mount, OUTER, FAN_BOTTOM_COUNTERSINK_RADIUS, FAN_BOTTOM_BORE_RADIUS)
        lip = drill((x, OUTER - 0.05, z), Y_AXIS, FAN_BOTTOM_COUNTERSINK_RADIUS + 0.3, 0.05)
        lip = cut(lip, (seat,))
        assert intersection(seat, shell) < 1e-5, (x, z)
        assert abs(intersection(lip, shell) - volume(lip)) < 1e-5, (x, z)
        head = base.radial_cone(mount, OUTER - head_setback, FAN_BOTTOM_HEAD_RADIUS, 2.0)
        key = drill((x, OUTER - head_setback, z), Y_AXIS, 2, 24)
        assert intersection(head, shell) < 1e-5, (x, z)
        assert all(intersection(key, support) < 1e-5 for support in feet), (x, z)
        surface = drill((x, fan_top, z), Y_AXIS, 4.5, 0.05)
        land = cut(surface, (bore,))
        assert abs(intersection(fan, land) - volume(land)) < 1e-5, (x, z)
        socket = drill((x, fan_top - 22.0, z), Y_AXIS, 5.0, 22.0)
        assert max(intersection(socket, part) for part in (shell, cage, fan)) < 1e-5, (x, z)

    return {
        "bottom_fan_mount_type": "outside countersunk through-bolt and inside nut",
        "bottom_fan_center_x_depth_mm": [0.0, center],
        "bottom_fan_shell_edge_margins_mm": [round(low[2] - rear, 3), round(FACE - high[2], 3)],
        "bottom_fan_hole_centers_x_depth_mm": mounts,
        "bottom_fan_bore_diameter_mm": FAN_BOTTOM_BORE_RADIUS * 2,
        "bottom_fan_wall_thickness_mm": WALL,
        "bottom_fan_countersink_diameter_mm": FAN_BOTTOM_COUNTERSINK_RADIUS * 2,
        "bottom_fan_countersink_included_angle_deg": 90,
        "bottom_fan_countersink_depth_mm": round(seat_depth, 2),
        "bottom_fan_remaining_bore_length_mm": round(WALL - seat_depth, 2),
        "bottom_fan_head_gauge_diameter_mm": FAN_BOTTOM_HEAD_RADIUS * 2,
        "bottom_fan_head_nominal_setback_mm": round(head_setback, 2),
        "bottom_fan_socket_gauge_diameter_mm": 10.0,
    }


def verify(shell, lid, cage, first, bottom_fan, rear_fan, foot, vent_geometry, screw_lid=False):
    rim_depth = SCREW_RIM_DEPTH if screw_lid else RIM_DEPTH
    for part in (shell, lid, cage, first, bottom_fan, rear_fan, foot):
        r6.validate_solid(part, 1)
    for a, b in ((shell, lid), (shell, cage), (lid, cage), (shell, bottom_fan),
                 (shell, rear_fan), (cage, bottom_fan), (cage, rear_fan)):
        assert intersection(a, b) < 1e-5, (bounds(a), bounds(b))

    cage_sweep = chamfered_body(CAGE_PROFILE, CAGE_CHAMFER, base.CAGE_BOTTOM, DEPTH + 1)
    height_play = 0.12
    for limit in (cage_sweep, translated(cage_sweep, y=height_play)):
        assert max(intersection(limit, shell), intersection(limit, bottom_fan)) < 1e-5
    corner_clearance = min(BRepExtrema_DistShapeShape(limit, corner).Value()
                           for corner in rim_corners(rim_depth)
                           for limit in (cage_sweep, translated(cage_sweep, y=height_play)))
    assert corner_clearance >= 0.5, corner_clearance
    assert intersection(shell, translated(cage, y=CAGE_SUPPORT_GAP + 0.15)) > 1
    fan_sweep = box(-60.25, INNER - 25.25, BOTTOM_FAN_CENTER - 60.25, 60.25, INNER, DEPTH + 1)
    assert intersection(fan_sweep, shell) < 1e-5

    tray_paths = []
    for i in range(len(base.SLOTS)):
        for ref in r6.sweep_profiles(i):
            lo, hi = bounds(translated(ref, *base.OFFSET))
            path = box(*lo, hi[0], hi[1], DEPTH + 1)
            assert all(intersection(path, part) < 1e-5 for part in (shell, cage, bottom_fan)), (i, lo)
            tray_paths.append(path)
        for shape in r6.tray_pieces(i):
            assert intersection(lid, translated(shape, *base.OFFSET)) < 1e-5, i
    # 首仓试片与五处锁槽采用同一套量规。
    base.check_latches(cage, cage, first)
    fasteners, screws, inserts = base.verify_external_fasteners(
        shell, lid, cage, bottom_fan, tray_paths, lid_fasteners=False, cage_mounts=CAGE_MOUNTS
    )
    _, solids, usb = base.taco.board_geometry(base.OFFSET)
    for index, body in enumerate(solids):
        assert max(intersection(body, part) for part in (shell, cage, bottom_fan, rear_fan)) < 1e-5, index
    assert r5.surface_area(r6.specimen_intersection(usb, shell)) < 1e-5
    pcb = base.taco.verify_board_coordinates(solids, base.OFFSET)
    low, high = pcb["native_envelope_mm"]
    pcb_sweep = box(low[0] - 0.35, low[1] - 0.35, low[2], high[0] + 0.35, high[1] + 0.35, DEPTH + 1)
    assert max(intersection(pcb_sweep, part) for part in (shell, bottom_fan)) < 1e-5
    for name, plug in base.taco.io_gauges(-OUTER, base.OFFSET):
        assert intersection(plug, shell) < 1e-5, name
    for x, y in base.PCB_MOUNTS:
        # 核对铜柱贴合环及伸出安装台的实物包络。
        bore = z_bore(x, y, REAR - 0.1, PCB_BORE_RADIUS, PCB_SEAT - REAR + 0.2)
        contact = cut(z_bore(x, y, PCB_SEAT - 0.1, PCB_SEAT_RADIUS, 0.1), (bore,))
        assert intersection(bore, shell) < 1e-5
        assert abs(intersection(contact, shell) - volume(contact)) < 1e-5
        envelope = z_bore(x, y, PCB_SEAT, 2.75, PCB_STANDOFF_HEIGHT)
        assert intersection(envelope, shell) < 1e-5
        assert all(intersection(envelope, body) < 1e-5 for body in solids), (x, y)

    for x, y in FAN_BACK_MOUNTS:
        shaft = z_bore(x, y, REAR - 25.5, 2, END_THICKNESS + 26)
        assert max(intersection(shaft, shell), intersection(shaft, rear_fan),
                   *(intersection(shaft, body) for body in solids)) < 1e-5, (x, y)
    fan_mounts = verify_bottom_fan_mounts(shell, bottom_fan, cage, foot)
    for x, z in FEET:
        driver = drill((x, INNER - 20, z), Y_AXIS, 3.0, 20)
        assert max(intersection(driver, shell), intersection(driver, bottom_fan),
                   intersection(driver, cage)) < 1e-5, (x, z)
        # 圆锥台宽端与壳底完整接触。
        land = drill((x, OUTER - 0.05, z), Y_AXIS, FOOT_MOUNT_RADIUS, 0.05)
        bore = drill((x, OUTER - 0.1, z), Y_AXIS, 1.7, 0.2)
        contact = cut(land, (bore,))
        assert abs(intersection(shell, contact) - volume(contact)) < 1e-5, (x, z)
    # 用同一截面的内外轮廓量规核对框口连续性与贯通净空。
    opening = chamfered_body(INNER_PROFILE, RIM_CHAMFER, FACE - rim_depth, FACE)
    rim = cut(chamfered_body(SHELL_PROFILE, OUTER_CHAMFER, FACE - rim_depth, FACE),
              (opening, *frame_mount_cutters(screw_lid)))
    assert intersection(opening, shell) < 1e-5
    assert abs(intersection(rim, shell) - volume(rim)) < 1e-5
    for rib in frame_ribs():
        assert abs(intersection(shell, rib) - volume(rib)) < 1e-5
        assert intersection(lid, rib) < 1e-5
    slot_floor = FACE + LID_SLOT_DEPTH
    for slot in lid_slots(FACE, slot_floor):
        assert intersection(lid, slot) < 1e-5
    for skin in lid_slots(slot_floor, DEPTH - END_CHAMFER):
        assert abs(intersection(lid, skin) - volume(skin)) < 1e-5
    for lift in (0.2, 0.6, 1.0, 1.4, 4.0, 12.0):
        assert intersection(shell, translated(lid, z=lift)) < 1e-5
    for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        free = SLOT_SIDE_CLEARANCE - 0.05
        stop = SLOT_SIDE_CLEARANCE + 0.05
        assert intersection(shell, translated(lid, x=dx * free, y=dy * free)) < 1e-5
        assert intersection(shell, translated(lid, x=dx * stop, y=dy * stop)) > 0.1
    vents, open_area, rows = vent_geometry
    for hole in vents:
        assert max(intersection(hole, shell), intersection(hole, lid)) < 1e-5

    report = {
        "shell_width_depth_height_mm": [base.SIDE, DEPTH - REAR, base.SIDE],
        "installed_width_depth_height_mm": [base.SIDE, DEPTH - REAR + 25, base.SIDE + FOOT_LIFT +
                                             r5.FOOT_PAD_THICKNESS + r5.FOOT_TAPE_THICKNESS -
                                             r5.FOOT_PAD_DEPTH],
        "wall_thickness_mm": WALL,
        "front_and_rear_panel_thickness_mm": END_THICKNESS,
        "end_perimeter_chamfer_mm": END_CHAMFER,
        **verify_back_grille(shell),
        "shell_corner_chamfer_mm": OUTER_CHAMFER,
        "cover_edge_inset_mm": INSET,
        "front_rim_inner_chamfer_mm": RIM_CHAMFER,
        "front_rim_corner_to_cage_path_mm": round(corner_clearance, 3),
        "cage_corner_chamfer_mm": CAGE_CHAMFER,
        "corner_chamfer_angle_deg": 45,
        "foot_centers_xz_mm": FEET,
        "foot_shape": "conical frustum",
        "foot_mount_diameter_mm": 2 * FOOT_MOUNT_RADIUS,
        "foot_base_diameter_mm": 2 * FOOT_BASE_RADIUS,
        "foot_height_mm": FOOT_LIFT,
        "foot_pad_diameter_mm": 2 * FOOT_PAD_RADIUS,
        "foot_pad_thickness_mm": r5.FOOT_PAD_THICKNESS,
        "cage_wall_and_partition_mm": [base.CAGE_WALL, base.DIVIDER],
        "tray_length_mm": r6.TRAY_LENGTH,
        "tray_count": len(base.SLOTS),
        "cage_floor_bearing_gap_mm": CAGE_SUPPORT_GAP,
        "cage_mounts": fasteners["cage"],
        "pcb": pcb,
        "standoff_seat_to_pcb_mm": PCB_STANDOFF_HEIGHT,
        "standoff_pad_height_mm": PCB_SEAT - WALL,
        "standoff_pad_diameter_mm": 2 * PCB_SEAT_RADIUS,
        "standoff_back_panel_to_pad_mm": PCB_SEAT - REAR,
        "standoff_clearance_bore_mm": 2 * PCB_BORE_RADIUS,
        "stand_off_gauge_max_body_diameter_mm": 5.5,
        "front_rib_edges": 4,
        "front_rib_location": "shell",
        "front_rib_length_mm": FRAME_RIB_LENGTH,
        "front_rib_width_mm": FRAME_RIB_WIDTH,
        "front_rib_effective_insertion_mm": FRAME_RIB_HEIGHT,
        "front_rib_lead_chamfer_mm": FRAME_RIB_CHAMFER,
        "front_rib_per_side_clearance_mm": SLOT_SIDE_CLEARANCE,
        "front_rib_tip_clearance_mm": SLOT_TIP_CLEARANCE,
        "cover_slot_depth_mm": round(LID_SLOT_DEPTH, 2),
        "cover_slot_floor_thickness_mm": round(END_THICKNESS - LID_SLOT_DEPTH - END_CHAMFER, 2),
        "front_honeycomb_holes": len(vents),
        "front_honeycomb_rows": rows,
        "front_honeycomb_corner_to_corner_mm": LID_VENT.aperture,
        "front_honeycomb_corner_radius_mm": r5.CORNER_RADIUS,
        "front_honeycomb_min_web_mm": r5.WEB,
        "front_honeycomb_exterior_chamfer_mm": VENT_CHAMFER,
        "front_honeycomb_outer_min_web_mm": verify_vent_web(vents),
        "front_nominal_open_area_mm2": round(open_area, 1),
        "fan_size_mm": [120, 120, 25],
        "fan_mount_pitch_mm": 105,
        **fan_mounts,
        "cable_opening_mm": CABLE_SLOT,
        "io_gauges": [name for name, *_ in base.taco.PORTS],
    }
    return report, screws, inserts


def front_magnets(shell, lid):
    magnets = []
    for x, y in FRONT_MOUNTS:
        start = FACE - MAGNET_WELL
        land = cut(z_bore(x, y, start, MAGNET_WELL_RADIUS + 1.6, MAGNET_WELL),
                   (z_bore(x, y, start - 0.1, MAGNET_WELL_RADIUS, MAGNET_WELL + 0.2),))
        assert abs(intersection(land, shell) - volume(land)) < 1e-5
        assert abs(intersection(translated(land, z=MAGNET_WELL), lid) - volume(land)) < 1e-5
        # 胶层量规取 0.10 mm，磁铁表面低于各自座面 0.05 mm。
        magnets.extend(z_bore(x, y, z, MAGNET_D / 2, MAGNET_T)
                       for z in (start + 0.1, FACE + 0.05))
    for magnet in magnets:
        assert max(intersection(magnet, shell), intersection(magnet, lid)) < 1e-5
    return {"magnet_pairs": len(FRONT_MOUNTS),
            "magnet_diameter_and_thickness_mm": [MAGNET_D, MAGNET_T],
            "magnet_well_diameter_depth_mm": [MAGNET_D + 0.2, MAGNET_WELL],
            "magnet_centers_mm": FRONT_MOUNTS, "magnet_pitch_mm": FRONT_MOUNT_PITCH,
            "magnet_well_min_checked_surround_mm": 1.6}, (("magnets", magnets),)


def front_screws(shell, lid):
    seat = DEPTH - HEAD_RECESS_DEPTH
    tip = seat - SCREW_LENGTH
    head_top = seat + SCREW_HEAD_HEIGHT
    insert_front = FACE - INSERT_RECESS
    insert_back = insert_front - base.INSERT_LENGTH
    min_wall = 1.6
    assert tip < insert_back and INSERT_SEAT_DEPTH > INSERT_RECESS + base.INSERT_LENGTH
    assert TIP_RELIEF_DEPTH - (FACE - tip) >= 0.7
    assert SCREW_CLEARANCE_RADIUS - SCREW_RADIUS > sqrt(2) * SLOT_SIDE_CLEARANCE
    screws, inserts = [], []
    cutter_set = tuple(frame_mount_cutters(True))
    for x, y in FRONT_MOUNTS:
        shaft = z_bore(x, y, tip, SCREW_RADIUS, SCREW_LENGTH)
        head = z_bore(x, y, seat, SCREW_HEAD_RADIUS, SCREW_HEAD_HEIGHT)
        hex_radius = SCREW_SOCKET_AF / sqrt(3)
        points = [(x + hex_radius * cos(i * pi / 3), y + hex_radius * sin(i * pi / 3),
                   head_top - SCREW_SOCKET_DEPTH) for i in range(6)]
        socket = prism(points, (0, 0, SCREW_SOCKET_DEPTH + 0.1))
        screw = cut(unite(shaft, (head,)), (socket,))
        insert = cut(z_bore(x, y, insert_back, base.INSERT_RADIUS, base.INSERT_LENGTH),
                     (z_bore(x, y, insert_back - 0.1, SCREW_RADIUS, base.INSERT_LENGTH + 0.2),))
        for part in (screw, insert):
            r6.validate_solid(part, 1)
            assert max(intersection(part, shell), intersection(part, lid)) < 1e-5
        assert intersection(screw, insert) < 1e-5
        # 用孔与座的加厚量规校核孔侧实料、孔底与螺丝头下方承压环。
        floor = FACE - TIP_RELIEF_DEPTH - min_wall
        support = cut(z_bore(x, y, floor, INSERT_ENTRY_RADIUS + min_wall, FACE - floor), cutter_set)
        assert abs(intersection(support, shell) - volume(support)) < 1e-5, (x, y)
        bearing = cut(z_bore(x, y, FACE, SCREW_HEAD_RADIUS, seat - FACE),
                      (z_bore(x, y, FACE - 0.1, SCREW_CLEARANCE_RADIUS, END_THICKNESS + 0.2),))
        assert abs(intersection(bearing, lid) - volume(bearing)) < 1e-5, (x, y)
        iron = z_bore(x, y, FACE, 3.8, 12)
        driver = z_bore(x, y, head_top, 2.5, 12)
        assert max(intersection(iron, shell), intersection(driver, lid),
                   intersection(socket, screw)) < 1e-5, (x, y)
        aligned = SLOT_SIDE_CLEARANCE - 0.01
        for dx, dy in product((-aligned, aligned), repeat=2):
            assert intersection(screw, translated(lid, x=dx, y=dy)) < 1e-5, (x, y, dx, dy)
        screws.append(screw)
        inserts.append(insert)
    return {
        "front_screw_count": len(FRONT_MOUNTS),
        "front_screw_centers_mm": FRONT_MOUNTS,
        "front_screw_pitch_mm": FRONT_MOUNT_PITCH,
        "front_screw_spec": "M3 × 10 ISO 4762, 2.5 mm hex key",
        "front_cover_clearance_bore_mm": SCREW_CLEARANCE_RADIUS * 2,
        "front_cover_head_recess_diameter_depth_mm": [HEAD_RECESS_RADIUS * 2, HEAD_RECESS_DEPTH],
        "front_cover_bearing_thickness_mm": round(seat - FACE, 2),
        "front_screw_head_projection_mm": round(head_top - DEPTH, 2),
        "front_insert_diameter_and_length_mm": [base.INSERT_RADIUS * 2, base.INSERT_LENGTH],
        "front_insert_recess_mm": INSERT_RECESS,
        "front_insert_seat_depth_mm": INSERT_SEAT_DEPTH,
        "front_insert_min_checked_wall_mm": min_wall,
        "front_tip_relief_diameter_depth_mm": [TIP_RELIEF_RADIUS * 2, TIP_RELIEF_DEPTH],
        "front_nominal_thread_overlap_mm": base.INSERT_LENGTH,
        "front_screw_tip_to_blind_floor_mm": round(tip - (FACE - TIP_RELIEF_DEPTH), 2),
        "depth_with_front_screw_heads_mm": round(head_top - REAR, 2),
        "installed_depth_with_front_screw_heads_mm": round(head_top - REAR + 25, 2),
    }, (("front-screws", screws), ("front-inserts", inserts))


def main():
    parser = argparse.ArgumentParser(description="生成 R7 横放机箱")
    parser.add_argument("--output", type=Path)
    parser.add_argument("--screws", action="store_true", help="使用四角热熔铜套和 M3 杯头螺丝")
    args = parser.parse_args()
    prefix = SCREW_PREFIX if args.screws else PREFIX
    default_output = base.ROOT / ("outputs/r7-horizontal-screws" if args.screws else "outputs/r7-horizontal")
    output = (args.output or default_output).resolve()
    output.mkdir(parents=True, exist_ok=True)

    print("构建外壳、前面板与盘笼", flush=True)
    vent_geometry = beveled_vent_cutters(LID_VENT)
    shell, lid, foot = make_shell(args.screws), make_lid(vent_geometry[0], args.screws), make_foot()
    cage_outline = chamfered_body(CAGE_PROFILE, CAGE_CHAMFER, base.CAGE_BOTTOM, base.CAGE_TOP)
    cage_cavity = chamfered_body(CAGE_INNER_PROFILE, CAGE_INNER_CHAMFER,
                                base.CAGE_BOTTOM - 0.2, base.CAGE_TOP + 0.2)
    cage = base.make_cage(lid_tabs=False, cage_mounts=CAGE_MOUNTS,
                          blank=cut(cage_outline, (cage_cavity,)))
    first = r6.specimen_intersection(
        cage, box(base.CAGE_LEFT - 1, base.CAGE_REAR - 1, base.CAGE_BOTTOM - 1,
                  base.DIVIDERS[0] + base.DIVIDER / 2 + 0.05, base.CAGE_FRONT + 1, base.CAGE_TOP + 1)
    )
    bottom_fan = translated(base.fan_gauge(), z=BOTTOM_FAN_CENTER - base.FAN_Z)
    rear_fan = rear_fan_gauge()
    print("核对装配与抽拉路径", flush=True)
    report, screws, inserts = verify(shell, lid, cage, first, bottom_fan, rear_fan, foot, vent_geometry, args.screws)
    fastening = front_screws if args.screws else front_magnets
    front_report, front_hardware = fastening(shell, lid)
    report.update(front_report)
    pad = make_foot_pad()
    pad_offset = r5.FOOT_PAD_THICKNESS + r5.FOOT_TAPE_THICKNESS - r5.FOOT_PAD_DEPTH
    feet = [part for x, z in FEET for part in (
        rotate_x(foot, pi / 2, (x, OUTER + FOOT_LIFT, z)),
        rotate_x(pad, pi / 2, (x, OUTER + FOOT_LIFT + pad_offset, z))
    )]
    trays = [[translated(shape, *base.OFFSET) for shape in r6.tray_pieces(i)]
             for i in range(len(base.SLOTS))]
    samples = [shell, lid, cage, bottom_fan, rear_fan, *feet, *(p for _, parts in front_hardware for p in parts),
               *(p for pair in trays for p in pair), *screws, *inserts]
    print("导出 STEP 与打印网格", flush=True)
    report["mesh"] = {name: r5.export_mesh(output / (prefix + name + ".stl"), r5.print_pose(part, angle))
                      for name, part, angle in (("shell", shell, 0), ("lid", lid, pi),
                                                ("cage", cage, 0), ("foot", foot, pi),
                                                ("bay-fit", first, 0))}
    report["mesh"]["foot-pad"] = r5.export_mesh(output / (prefix + "foot-pad.stl"), pad)
    r5.export_step(output / (prefix + "assembly.step"), [oriented(part) for part in samples])
    for name, parts in (("shell", [shell]), ("lid", [lid]), ("cage", [cage]), ("bottom-fan", [bottom_fan]),
                        ("rear-fan", [rear_fan]), ("feet", feet), *front_hardware,
                        *((f"tray-{i}", pair) for i, pair in enumerate(trays, 1))):
        builder = BRep_Builder()
        compound = TopoDS_Compound()
        builder.MakeCompound(compound)
        for part in parts:
            builder.Add(compound, oriented(part))
        r5.BRepTools.Clean_s(compound)
        r5.BRepMesh_IncrementalMesh(compound, 0.025, False, 0.22, True)
        writer = r5.StlAPI_Writer()
        writer.ASCIIMode = False
        assert writer.Write(compound, str(output / (name + "-assembly.stl")))
    (output / "verification.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n")


if __name__ == "__main__":
    main()
