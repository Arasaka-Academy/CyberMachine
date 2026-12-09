"""[INPUT]: Taco V1.61 实体、R6 的 Dell 托架基准与 1225 风扇规格。
[OUTPUT]: 一体壳、沉头锁固的顶盖和五仓盘笼、脚座及首仓试配模型。
[POS]: 定义竖放版。横放版复用导轨和锁槽，可调整轴向插入行程。
[PROTOCOL]: Update this header on change, then check AGENTS.md
"""

import argparse
from dataclasses import replace
from importlib.util import module_from_spec, spec_from_file_location
from itertools import product
import json
from math import pi
from pathlib import Path

from OCP.BRepExtrema import BRepExtrema_DistShapeShape
from OCP.BRepPrimAPI import BRepPrimAPI_MakeCone, BRepPrimAPI_MakeCylinder
from OCP.gp import gp_Ax2, gp_Dir, gp_Pnt

import taco

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
spec = spec_from_file_location("r6_geometry", HERE.parent / "r6/design.py")
r6 = module_from_spec(spec)
spec.loader.exec_module(r6)
r5 = r6.r5
box, cut, unite, prism = r6.box, r6.cut, r6.unite, r6.prism
bounds, volume, intersection = r6.bounds, r6.volume, r6.intersection
translated = r6.translated
PREFIX = "CyberMachine-r7-"

SIDE = 152.0
WALL = 4.0
OUTER = SIDE / 2
INNER = OUTER - WALL
HEIGHT = 179.0
LID_Z = HEIGHT - WALL
OFFSET = (0.0, -25.4, 6.0)
RAIL_Y = r6.RAIL_Y + OFFSET[1]
SLOTS = r6.SLOT_X
CAGE_WALL = 5.0
CAGE_SIDE_GAP = 0.6
CAGE_RIGHT = INNER - CAGE_SIDE_GAP
CAGE_LEFT = -CAGE_RIGHT
CAGE_INNER_X = (CAGE_LEFT + CAGE_WALL, CAGE_RIGHT - CAGE_WALL)
GUIDE_SPAN = r6.GUIDE_BACK_SPAN
CAGE_INNER_Y = (RAIL_Y - 38.9, RAIL_Y + 38.9)
CAGE_REAR, CAGE_FRONT = CAGE_INNER_Y[0] - CAGE_WALL, CAGE_INNER_Y[1] + CAGE_WALL
CAGE_BOTTOM = r6.SLEEVE_Z[0] + OFFSET[2]
CAGE_TOP = r6.SLEEVE_Z[1] + OFFSET[2]
CAGE_FRONT_GAP = 0.55
CAGE_LIFT_GAP = 0.30
STOP_Z = r6.STOP_Z + OFFSET[2]
HEAD_BASE = r6.TRAY_HEAD_BASE + OFFSET[2]
DIVIDER = 3.2
DIVIDER_Y = (CAGE_INNER_Y[0] + 0.15, CAGE_INNER_Y[1] - 0.15)
DIVIDERS = tuple((a + b) / 2 for a, b in zip(SLOTS, SLOTS[1:]))
FAN_Z = 104.0
FAN_SIZE = 120.0
FAN_DEPTH = 25.0
FAN_HALF_PITCH = 52.5
FAN_APERTURE = 56.0
LID_SCREW_Z = LID_Z - 5.0
LID_TAB_WIDTH = 8.0
LID_TAB_DEPTH = 7.5
LID_TAB_DROP = 9.0
LID_GAP = 0.55
LID_MOUNTS = ((0, -1, 34.0), (0, -1, 60.0), (0, 1, 34.0), (0, 1, 60.0),
              (1, -1, -63.0), (1, -1, 63.0), (1, 1, -55.0), (1, 1, 55.0))
CAGE_MOUNTS = tuple((0, side, RAIL_Y + dy, z)
                    for side, dy, z in product((-1, 1), (-37.5, 37.5), (58.0, 148.0)))
SCREW_LENGTH = 8.0
PILOT_RADIUS = 1.7
COUNTERSINK_RADIUS = 3.1
SCREW_HEAD_RADIUS = 3.0
INSERT_RADIUS = 2.1
INSERT_LENGTH = 4.0
SHIM_THICKNESS = 0.5
SHIM_RADIUS = 3.5
FEET = tuple(product((-58.0, 58.0), (-61.0, 55.0)))
PCB_Z = taco.PCB_UNDERSIDE + OFFSET[2]
PCB_MOUNTS = tuple((x + OFFSET[0], y + OFFSET[1]) for x, y in taco.BOARD_HOLES)


def drill(origin, axis, radius, depth):
    frame = gp_Ax2(gp_Pnt(*origin), gp_Dir(*axis))
    return BRepPrimAPI_MakeCylinder(frame, radius, depth).Shape()


def side_box(axis, outer_span, tangent_span, z_span):
    x, y = (outer_span, tangent_span) if axis == 0 else (tangent_span, outer_span)
    return box(x[0], y[0], z_span[0], x[1], y[1], z_span[1])


def radial_hole(axis, sign, tangent, z, start, depth, radius, *, inward=True):
    x, y = (sign * start, tangent) if axis == 0 else (tangent, sign * start)
    direction = -sign if inward else sign
    return drill((x, y, z), (direction, 0, 0) if axis == 0 else (0, direction, 0), radius, depth)


def radial_cone(mount, start, outer, inner):
    axis, sign, tangent, z = mount
    x, y = (sign * start, tangent) if axis == 0 else (tangent, sign * start)
    direction = (-sign, 0, 0) if axis == 0 else (0, -sign, 0)
    frame = gp_Ax2(gp_Pnt(x, y, z), gp_Dir(*direction))
    return BRepPrimAPI_MakeCone(frame, outer, inner, outer - inner).Shape()


def countersunk_bores(mount):
    return (
        radial_hole(*mount, OUTER + 0.1, WALL + 0.2, PILOT_RADIUS),
        radial_cone(mount, OUTER + 0.1, COUNTERSINK_RADIUS + 0.1, PILOT_RADIUS),
    )


def square_vents():
    vent = replace(r5.FRONT, wall=(INNER, OUTER), center_z=FAN_Z, keep_outs=())
    rear = replace(vent, name="rear", wall=(-OUTER, -INNER))
    floor = replace(r5.TOP, wall=(0.0, WALL), keep_outs=())
    return [r5.vent_cutters(pattern)[0] for pattern in (vent, rear, floor)]


def cage_supports():
    supports = []
    for sign, edge in ((-1, CAGE_LEFT), (1, CAGE_RIGHT)):
        inner_x = edge - sign * 2.5
        front_stop = CAGE_FRONT + CAGE_FRONT_GAP
        for y in (-51.0, -5.0, front_stop + 4):
            supports.append(prism(((sign * (INNER + 0.2), y - 4, CAGE_BOTTOM - abs(INNER - abs(inner_x))),
                                   (inner_x, y - 4, CAGE_BOTTOM),
                                   (sign * (INNER + 0.2), y - 4, CAGE_BOTTOM)), (0, 8.0, 0)))
        x0, x1 = sorted((inner_x, sign * (INNER + 0.2)))
        supports.append(box(x0, front_stop, CAGE_BOTTOM - 0.4, x1, front_stop + 8, CAGE_BOTTOM + 3.0))
    return supports


def make_shell():
    blank = cut(box(-OUTER, -OUTER, 0, OUTER, OUTER, LID_Z),
                (box(-INNER, -INNER, WALL, INNER, INNER, LID_Z + 0.2),))
    pedestals = [r5.z_cylinder(x, y, WALL - 0.2, 3.35, PCB_Z - WALL + 0.2) for x, y in PCB_MOUNTS]
    base = unite(blank, (*pedestals, *cage_supports()))
    front, rear, floor = square_vents()
    tools = [*front, *rear, *floor, *taco.io_tools(-OUTER, -INNER, OFFSET)]
    tools.extend(r5.z_cylinder(x, y, PCB_Z - 4.2, 1.75, 4.4) for x, y in PCB_MOUNTS)
    tools.extend(bit for x, y in FEET for bit in r5.countersink(x, y, 0, WALL, 1.7, 3.1))
    tools.extend(tool for mount in (*CAGE_MOUNTS, *lid_mounts()) for tool in countersunk_bores(mount))
    tools.extend(radial_hole(1, 1, x, FAN_Z + z, INNER - 0.1, 3.3, 2.05, inward=False)
                 for x, z in product((-FAN_HALF_PITCH, FAN_HALF_PITCH), repeat=2))
    return cut(base, tools)


def lid_tools():
    openings = []
    for x in SLOTS:
        openings.append(box(x - 9.25, RAIL_Y - 40.5, LID_Z - 0.2,
                            x + 9.25, RAIL_Y + 40.5, HEIGHT + 0.2))
        # 两端留出握持空间。入口边沿只在顶面扩大。
        openings.append(prism(((x - 9.25, RAIL_Y - 40.5, HEIGHT - 0.8),
                               (x + 9.25, RAIL_Y - 40.5, HEIGHT - 0.8),
                               (x + 10.25, RAIL_Y - 40.5, HEIGHT + 0.2),
                               (x - 10.25, RAIL_Y - 40.5, HEIGHT + 0.2)), (0, 81.0, 0)))
    return openings


def make_lid():
    blank = box(-OUTER, -OUTER, LID_Z, OUTER, OUTER, HEIGHT)
    tabs, inserts = [], []
    for axis, sign, tangent in LID_MOUNTS:
        face = INNER - LID_GAP
        radial = tuple(sorted((sign * face, sign * (face - LID_TAB_DEPTH))))
        tabs.append(side_box(axis, radial, (tangent - LID_TAB_WIDTH / 2, tangent + LID_TAB_WIDTH / 2),
                             (LID_Z - LID_TAB_DROP, LID_Z + 0.2)))
        inserts.append(radial_hole(axis, sign, tangent, LID_SCREW_Z, face + 0.1,
                                   INSERT_LENGTH + 0.3, INSERT_RADIUS))
    retainers = [box(x - 1.8, y - 4, CAGE_TOP + CAGE_LIFT_GAP, x + 1.8, y + 4, LID_Z + 0.1)
                 for x, y in product((CAGE_LEFT + 2.0, CAGE_RIGHT - 2.0), (-52.0, -6.0))]
    return cut(unite(blank, (*tabs, *retainers)), (*inserts, *lid_tools()))


def cage_windows():
    windows = []
    for x in SLOTS:
        opening = r6.vent_profile(x, 7.0, CAGE_BOTTOM + 6, CAGE_TOP - 29)
        for y in (CAGE_REAR - 0.2, RAIL_Y + 32.0):
            windows.append(prism([(u, y, z) for u, z in opening], (0, 13.0, 0)))
    for x in (CAGE_LEFT - 0.2, CAGE_RIGHT - CAGE_WALL - 0.2,
              *(mid - DIVIDER / 2 - 0.2 for mid in DIVIDERS)):
        for y in (RAIL_Y - 21.0, RAIL_Y + 21.0):
            opening = r6.vent_profile(y, 12.0, CAGE_BOTTOM + 17, CAGE_TOP - 16)
            windows.append(prism([(x, u, z) for u, z in opening], (CAGE_WALL + 0.4, 0, 0)))
    return windows


def make_cage(*, lid_tabs=True, cage_mounts=CAGE_MOUNTS, blank=None, tray_travel=0.0):
    if blank is None:
        blank = cut(box(CAGE_LEFT, CAGE_REAR, CAGE_BOTTOM, CAGE_RIGHT, CAGE_FRONT, CAGE_TOP),
                    (box(CAGE_INNER_X[0], CAGE_INNER_Y[0], CAGE_BOTTOM - 0.2,
                         CAGE_INNER_X[1], CAGE_INNER_Y[1], CAGE_TOP + 0.2),))
    guide_bands = [box(CAGE_INNER_X[0] - 0.1, y0, CAGE_BOTTOM,
                       CAGE_INNER_X[1] + 0.1, y1, CAGE_TOP)
                   for y0, y1 in ((CAGE_INNER_Y[0] - 0.15, RAIL_Y - 36.2),
                                  (RAIL_Y + 36.2, CAGE_INNER_Y[1] + 0.15))]
    partitions = [box(x - DIVIDER / 2, DIVIDER_Y[0], CAGE_BOTTOM,
                      x + DIVIDER / 2, DIVIDER_Y[1], CAGE_TOP) for x in DIVIDERS]
    cage = unite(blank, (*guide_bands, *partitions))
    tools = cage_windows()
    tools.extend(radial_hole(*mount, CAGE_RIGHT + 0.1, CAGE_WALL + 0.2, INSERT_RADIUS)
                 for mount in cage_mounts)
    # 后侧顶盖插耳落入盘笼两角，切口放在最外盘位的抽拉包络外。
    for axis, sign, x in LID_MOUNTS if lid_tabs else ():
        if axis == 1 and sign == -1:
            half = LID_TAB_WIDTH / 2 + 0.4
            front = -INNER + LID_GAP + LID_TAB_DEPTH + 0.4
            tools.append(box(x - half, CAGE_REAR - 0.1, LID_Z - LID_TAB_DROP - 0.55,
                             x + half, front, CAGE_TOP + 0.2))
    stop = STOP_Z - tray_travel
    guides = ((RAIL_Y - GUIDE_SPAN / 2, RAIL_Y - 34.6),
              (RAIL_Y + 34.6, RAIL_Y + GUIDE_SPAN / 2))
    if tray_travel:
        # 导轨延伸至新止挡。插座前方保留开放空间。
        extensions = [box(x - 10.15, y0 - 1.8, stop - 1.8,
                          x + 10.15, y1 + 1.8, CAGE_BOTTOM + 0.5)
                      for x in SLOTS for y0, y1 in guides]
        cage = unite(cage, extensions)
    for x in SLOTS:
        for y0, y1 in guides:
            tools.append(box(x - 8.2, y0, stop, x + 8.2, y1, CAGE_TOP + 0.2))
            tools.append(prism(((x - 8.2, y0, CAGE_TOP - 1.4), (x + 8.2, y0, CAGE_TOP - 1.4),
                                (x + 9.1, y0, CAGE_TOP + 0.2), (x - 9.1, y0, CAGE_TOP + 0.2)),
                               (0, y1 - y0, 0)))
        latch, head = r6.latch_cuts(x)
        dx, dy, dz = OFFSET
        tools.extend((translated(latch, dx, dy, dz - tray_travel),
                      translated(head, dx, dy, dz - tray_travel)))
        tools.append(box(x - 9.0, RAIL_Y - 40.0, HEAD_BASE - 0.15 - tray_travel,
                         x + 9.0, RAIL_Y + 40.0, CAGE_TOP + 0.2))
    return cut(cage, tools)


def make_foot():
    body = r5.z_cylinder(0, 0, 0, r5.FOOT_RADIUS, r5.FOOT_BODY_HEIGHT)
    pocket = r5.z_cylinder(0, 0, -0.2, r5.FOOT_PAD_RADIUS + r5.FOOT_PAD_CLEARANCE,
                           r5.FOOT_PAD_DEPTH + 0.2)
    inset = r5.z_cylinder(0, 0, r5.FOOT_BODY_HEIGHT - r5.FOOT_INSERT_DEPTH,
                          r5.FOOT_INSERT_RADIUS, r5.FOOT_INSERT_DEPTH + 0.2)
    return cut(body, (pocket, inset))


def fan_gauge():
    face = INNER - FAN_DEPTH
    body = box(-FAN_SIZE / 2, face, FAN_Z - FAN_SIZE / 2,
               FAN_SIZE / 2, INNER, FAN_Z + FAN_SIZE / 2)
    holes = [r5.fan_cylinder(0, FAN_Z, face - 0.2, FAN_DEPTH + 0.4, FAN_APERTURE)]
    holes.extend(r5.fan_cylinder(x, FAN_Z + z, face - 0.2, FAN_DEPTH + 0.4, 2.25)
                 for x, z in product((-FAN_HALF_PITCH, FAN_HALF_PITCH), repeat=2))
    return cut(body, holes)


def check_latches(cage, lid, first, *, tray_travel=0.0):
    for i, slot in enumerate(SLOTS):
        center = slot + r6.LATCH_X_OFFSET
        center_y = r6.LATCH_HEAD_CLEARANCE + OFFSET[1]
        end_y = r6.LATCH_BACK + OFFSET[1] - 0.7
        low = r6.LATCH_BOTTOM + OFFSET[2] + 1 - tray_travel
        top = r6.LATCH_TOP + OFFSET[2] - 0.6 - tray_travel
        latch = box(center - 3, center_y - 0.7, low, center + 3, end_y, top)
        retracted = box(center - 3, center_y - 3.1, low, center + 3, center_y - 0.2, HEIGHT + 1)
        assert max(intersection(cage, latch), intersection(cage, retracted), intersection(lid, retracted)) < 1e-5, i
        locked = translated(latch, z=1.0)
        assert intersection(cage, locked) > 1.0, i
        if i == 0:
            assert intersection(first, locked) > 1.0


def check_thickness(shell, lid, cage):
    # 小实体量规放在各面无孔位置。跨出名义平面时不再与连续材料相交。
    tests = [
        (shell, box(-69, -32, 0, -65, -29, WALL)),
        (shell, box(-OUTER, 50, 60, -INNER, 53, 63)),
        (shell, box(INNER, 50, 60, OUTER, 53, 63)),
        (shell, box(64, -OUTER, 60, 67, -INNER, 63)),
        (shell, box(64, INNER, 60, 67, OUTER, 63)),
        (lid, box(25, 30, LID_Z, 28, 33, HEIGHT)),
        (cage, box(CAGE_LEFT, -40, 45, CAGE_INNER_X[0], -37, 47)),
        (cage, box(CAGE_INNER_X[1], -40, 45, CAGE_RIGHT, -37, 47)),
        (cage, box(-4, CAGE_REAR, 44, -1, CAGE_INNER_Y[0], 46)),
        (cage, box(-4, CAGE_INNER_Y[1], 44, -1, CAGE_FRONT, 46)),
    ]
    for shape, gauge in tests:
        assert abs(intersection(shape, gauge) - volume(gauge)) < 1e-5, bounds(gauge)


def lid_mounts():
    return tuple((*position, LID_SCREW_Z) for position in LID_MOUNTS)


def verify_external_fasteners(shell, lid, cage, fan, tray_paths, *, lid_fasteners=True,
                              cage_mounts=CAGE_MOUNTS):
    setback = COUNTERSINK_RADIUS - SCREW_HEAD_RADIUS
    screw_start = OUTER - setback
    report = {}
    screws, inserts = [], []
    joints = [("cage", cage_mounts, cage, CAGE_SIDE_GAP, CAGE_WALL, (lid, fan))]
    if lid_fasteners:
        joints.insert(0, ("lid", lid_mounts(), lid, LID_GAP, INSERT_LENGTH + 0.2, (cage, fan)))
    for name, mounts, receiver, gap, seat_depth, surrounds in joints:
        bore_start = INNER - gap
        engagement = SCREW_LENGTH + setback - WALL - gap
        clamped_engagement = SCREW_LENGTH + setback - WALL - SHIM_THICKNESS
        assert 0 < gap - SHIM_THICKNESS <= 0.11
        assert 3.0 <= engagement <= clamped_engagement < INSERT_LENGTH
        nearest_tray = float("inf")
        for mount in mounts:
            head = radial_cone(mount, screw_start, SCREW_HEAD_RADIUS, 1.5)
            shank = radial_hole(*mount, screw_start, SCREW_LENGTH, 1.5)
            screw = unite(shank, (head,))
            seat = radial_hole(*mount, bore_start, seat_depth, INSERT_RADIUS)
            ring = radial_hole(*mount, bore_start, seat_depth, 3.5)
            assert abs(intersection(ring, receiver) + volume(seat) - volume(ring)) < 1e-4, mount
            assert all(intersection(screw, part) < 1e-5 for part in (shell, receiver, *surrounds)), mount
            shim = radial_hole(*mount, bore_start + SHIM_THICKNESS, SHIM_THICKNESS, SHIM_RADIUS)
            assert all(intersection(shim, part) < 1e-5 for part in (shell, receiver, *surrounds)), mount
            insert = cut(radial_hole(*mount, bore_start, INSERT_LENGTH, INSERT_RADIUS),
                         (radial_hole(*mount, bore_start + 0.1, INSERT_LENGTH + 0.2, 1.5),))
            for path in tray_paths:
                clearance = BRepExtrema_DistShapeShape(seat, path)
                assert clearance.IsDone() and clearance.Value() > 1.0, mount
                nearest_tray = min(nearest_tray, clearance.Value())
            screws.append(screw)
            inserts.append(insert)
        report[name] = {
            "count": len(mounts),
            "centers_axis_side_tangent_z_mm": mounts,
            "thread_engagement_before_clamping_mm": round(engagement, 3),
            "thread_engagement_at_shim_mm": round(clamped_engagement, 3),
            "min_insert_bore_to_tray_path_mm": round(nearest_tray, 3),
        }
    return report, screws, inserts


def verify(shell, lid, cage, first, fan, feet):
    check_thickness(shell, lid, cage)
    for a, b in ((shell, lid), (shell, cage), (lid, cage), (fan, cage), (fan, shell), (fan, lid)):
        assert intersection(a, b) < 1e-5, (bounds(a), bounds(b))
    for part in (shell, lid, cage, first, fan, *feet):
        r6.validate_solid(part, 1)

    # 由侧壁包络和实测内部障碍核对沿 Z 的水平姿态出入。
    cage_path = box(CAGE_LEFT - 0.35, CAGE_REAR - 0.35, CAGE_BOTTOM,
                    CAGE_RIGHT + 0.35, CAGE_FRONT + 0.35, HEIGHT + 1)
    fan_path = box(-60.25, INNER - FAN_DEPTH - 0.25, FAN_Z - 60.25,
                   60.25, INNER, HEIGHT + 1)
    assert max(intersection(cage_path, shell), intersection(cage_path, fan)) < 1e-5
    assert intersection(fan_path, shell) < 1e-5
    # 盘笼落座后，由壳壁、定位块和顶盖挡块限制各向位移。
    rear_gap = CAGE_REAR + INNER
    for dx, dy in ((-0.8, 0), (0.8, 0), (0, 0.8), (0, -rear_gap - 0.25)):
        assert intersection(shell, translated(cage, x=dx, y=dy)) > 1e-3, (dx, dy)
    assert intersection(lid, translated(cage, z=CAGE_LIFT_GAP + 0.25)) > 1e-3
    # 取下螺钉才能提升顶盖。后侧插耳从各自的缺口直出。
    for axis, sign, tangent in LID_MOUNTS:
        radial = tuple(sorted((sign * (INNER - LID_GAP), sign * (INNER - LID_GAP - LID_TAB_DEPTH))))
        half = LID_TAB_WIDTH / 2
        path = side_box(axis, radial, (tangent - half, tangent + half), (LID_Z - LID_TAB_DROP, HEIGHT + 1))
        assert max(intersection(path, cage), intersection(path, shell), intersection(path, fan)) < 1e-5
    for x, z in product((-FAN_HALF_PITCH, FAN_HALF_PITCH), repeat=2):
        screw = r5.fan_cylinder(x, FAN_Z + z, INNER - FAN_DEPTH - 2.5, 30.0, 1.5)
        assert max(intersection(screw, fan), intersection(screw, shell), intersection(screw, cage)) < 1e-5

    tray_paths = []
    for i in range(len(SLOTS)):
        for ref in r6.sweep_profiles(i):
            profile = translated(ref, *OFFSET)
            lo, hi = bounds(profile)
            path = box(*lo, hi[0], hi[1], HEIGHT + 1)
            assert all(intersection(path, part) < 1e-5 for part in (shell, lid, cage, fan)), (i, lo, hi)
            tray_paths.append(path)
    check_latches(cage, lid, first)
    fastener_report, screws, inserts = verify_external_fasteners(shell, lid, cage, fan, tray_paths)
    for i, (x, y) in enumerate(PCB_MOUNTS):
        access = r5.z_cylinder(x, y, PCB_Z + taco.PCB_THICKNESS, 3.0, HEIGHT - PCB_Z)
        assert intersection(access, shell) < 1e-5, i
    for center, foot, pad in zip(FEET, feet[::2], feet[1::2]):
        x, y = center
        shaft = r5.z_cylinder(x, y, -4, 1.5, WALL + 4)
        driver = r5.z_cylinder(x, y, WALL, 3.0, HEIGHT - WALL + 1)
        assert max(intersection(shaft, shell), intersection(shaft, foot),
                   intersection(foot, shell), intersection(foot, pad),
                   intersection(driver, shell)) < 1e-5

    _, solids, usb_c = taco.board_geometry(OFFSET)
    board_report = taco.verify_board_coordinates(solids, OFFSET)
    board_lo, board_hi = board_report["native_envelope_mm"]
    board_path = box(board_lo[0] - 0.35, board_lo[1] - 0.35, WALL,
                     board_hi[0] + 0.35, board_hi[1] + 0.35, HEIGHT + 1)
    # 支承和内置风扇都在主板的竖直装卸包络外。
    assert max(intersection(board_path, part) for part in (*cage_supports(), fan)) < 1e-5
    for index, body in enumerate(solids):
        for name, part in (("shell", shell), ("lid", lid), ("cage", cage), ("fan", fan)):
            assert intersection(part, body) < 1e-5, (index, name, bounds(body))
    usb_overlap = r6.specimen_intersection(usb_c, shell)
    assert r5.surface_area(usb_overlap) < 1e-5
    for name, plug in taco.io_gauges(-OUTER, OFFSET):
        assert intersection(shell, plug) < 1e-5, name

    report = {
        "dimensions_mm": [SIDE, SIDE, HEIGHT],
        "outer_panel_nominal_thickness_mm": WALL,
        "cage_wall_nominal_thickness_mm": CAGE_WALL,
        "partition_thickness_mm": DIVIDER,
        "partition_count": len(DIVIDERS),
        "tray_length_mm": r6.TRAY_LENGTH,
        "tray_top_recess_mm": round(HEIGHT - r6.TRAY_HEAD_TOP - OFFSET[2], 2),
        "tray_guide_width_mm": 16.4,
        "tray_gauge_width_mm": r6.TRAY_RAIL_WIDTH,
        "cage_vertical_insertion_lateral_allowance_mm": 0.35,
        "cage_rear_gap_mm": round(rear_gap, 3),
        "cage_side_gap_mm": CAGE_SIDE_GAP,
        "cage_front_locator_gap_mm": CAGE_FRONT_GAP,
        "cage_retainers_clearance_mm": CAGE_LIFT_GAP,
        "board_vertical_service_allowance_xy_mm": 0.35,
        "pcb": board_report,
        "nominal_io_gauges": [row[0] for row in taco.PORTS],
        "fan": {"size_mm": [FAN_SIZE, FAN_SIZE, FAN_DEPTH], "pitch_mm": 2 * FAN_HALF_PITCH,
                "center_z_mm": FAN_Z, "screw_engagement_mm": 2.5,
                "gap_fan_to_cage_mm": round(INNER - FAN_DEPTH - CAGE_FRONT, 3)},
        "lid_fasteners": len(LID_MOUNTS),
        "external_fasteners": {
            "fastener": "M3 × 8, 90 degree countersunk",
            "countersink_diameter_mm": COUNTERSINK_RADIUS * 2,
            "pilot_diameter_mm": PILOT_RADIUS * 2,
            "screw_head_nominal_setback_mm": round(COUNTERSINK_RADIUS - SCREW_HEAD_RADIUS, 3),
            "insert_diameter_and_length_mm": [INSERT_RADIUS * 2, INSERT_LENGTH],
            "shim_outer_diameter_and_thickness_mm": [SHIM_RADIUS * 2, SHIM_THICKNESS],
            **fastener_report,
        },
        "foot_positions_xy_mm": FEET,
        "foot_driver_access_diameter_mm": 6.0,
        "tray_sweeps_verified": len(SLOTS),
        "latch_gauges_verified": len(SLOTS),
    }
    return report, screws, inserts


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, default=ROOT / "outputs/r7")
    args = parser.parse_args()
    output = args.output.resolve()
    output.mkdir(parents=True, exist_ok=True)
    shell, lid, cage = make_shell(), make_lid(), make_cage()
    fan, foot = fan_gauge(), make_foot()
    pad = r5.z_cylinder(0, 0, 0, r5.FOOT_PAD_RADIUS, r5.FOOT_PAD_THICKNESS)
    feet = [part for x, y in FEET for part in (
        translated(foot, x, y, -r5.FOOT_BODY_HEIGHT),
        translated(pad, x, y, -r5.FOOT_BODY_HEIGHT + r5.FOOT_PAD_DEPTH
                   - r5.FOOT_TAPE_THICKNESS - r5.FOOT_PAD_THICKNESS))]
    # 首仓保留左壁、前后导轨、锁止槽和第一片完整隔层。
    cut_edge = DIVIDERS[0] + DIVIDER / 2 + 0.05
    first = r6.specimen_intersection(cage, box(CAGE_LEFT - 1, CAGE_REAR - 1, CAGE_BOTTOM - 1,
                                             cut_edge, CAGE_FRONT + 1, CAGE_TOP + 1))
    report, screws, inserts = verify(shell, lid, cage, first, fan, feet)
    trays = [translated(shape, *OFFSET) for i in range(len(SLOTS)) for shape in r6.tray_pieces(i)]
    steps = [shell, lid, cage, fan, *feet, *trays, *screws, *inserts]
    r5.export_step(output / (PREFIX + "assembly.step"), steps)
    report["mesh"] = {}
    for name, shape, angle in (("shell", shell, 0), ("lid", lid, pi), ("cage", cage, 0),
                               ("foot", foot, 0), ("bay-fit", first, 0)):
        report["mesh"][name] = r5.export_mesh(output / (PREFIX + name + ".stl"), r5.print_pose(shape, angle))
    for name, shape in (("shell", shell), ("lid", lid), ("cage", cage), ("fan", fan),
                        ("foot", foot), ("drive", trays[1])):
        r5.export_mesh(output / (name + "-assembly.stl"), shape)
    (output / "verification.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n")


if __name__ == "__main__":
    main()
