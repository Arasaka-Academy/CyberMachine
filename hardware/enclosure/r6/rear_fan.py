"""[INPUT]: R6 总成 STEP、R6 几何工具及 R5 风扇规格。
[OUTPUT]: 后壁开孔主体、独立风扇底座、两侧敞开的蜂窝凸盖及装配 STEP。
[POS]: 校验风扇固定、风扇罩退出路径、线槽及后 I/O 净空。
[PROTOCOL]: Update this header on change, then check AGENTS.md
"""
import argparse
import json
from math import hypot, pi, sqrt
from pathlib import Path

from OCP.BRepPrimAPI import BRepPrimAPI_MakeCone, BRepPrimAPI_MakeCylinder
from OCP.gp import gp_Ax2, gp_Dir, gp_Pnt

from design import (PREFIX, ROOT, bounds, box, cut, export_mesh, export_step,
                    intersection, print_pose, prism, r5, read_step,
                    validate_solid, volume)

FAN_WIDTH, _, FAN_DEPTH = r5.FAN_SIZE
FAN_Z = 93.5
REAR = r5.REAR.wall[0]
WALL_INNER = r5.REAR.wall[1]
HALF_WIDTH = 60.6
PLATE_HALF_WIDTH = 60.5
PLATE_HALF_HEIGHT = 61.2
PLATE_DEPTH = 7.0
FAN_SEAT = REAR - PLATE_DEPTH
FAN_FACE = FAN_SEAT - FAN_DEPTH
FACE_GAP = 4.0
COVER_INNER = FAN_FACE - FACE_GAP
GRILLE_THICKNESS = 3.0
COVER_OUTER = COVER_INNER - GRILLE_THICKNESS
COVER_INNER_HALF_HEIGHT = 61.5
COVER_OUTER_HALF_HEIGHT = 64.0
COVER_LIP = REAR - 0.4
WIRE_Z = 126.0
FAN_INSERT_DEPTH = 4.3
BASE_INSERT_DEPTH = 3.3
LID_INSERT_DEPTH = 4.0
FAN_SCREW_LENGTH = 30.0
FAN_WASHER_THICKNESS = 1.5
FAN_SCREW_HEAD_HEIGHT = 1.7
LID_SCREW_LENGTH = 6.0
FAN_HOLES = tuple((x, FAN_Z + z) for x in (-r5.FAN_PITCH / 2, r5.FAN_PITCH / 2)
                  for z in (-r5.FAN_PITCH / 2, r5.FAN_PITCH / 2))
BASE_HOLES = tuple((x, z) for x in (-53, 53) for z in (54, 128))
COVER_HOLES = tuple((side, x) for side in (-1, 1) for x in (-32, 32))
COVER_SCREW_Y = REAR - PLATE_DEPTH / 2


def frame(half, rear, front):
    return box(-half, rear, FAN_Z - half, half, front, FAN_Z + half)


def cover_bore(x, half_height, side, radius, depth):
    axis = gp_Ax2(gp_Pnt(x, COVER_SCREW_Y, FAN_Z + side * half_height), gp_Dir(0, 0, -side))
    return BRepPrimAPI_MakeCylinder(axis, radius, depth).Shape()


def mount_shell(case):
    cutters = []
    for x, z in BASE_HOLES:
        # 钉帽从机箱内侧沉入后壁，给套筒留出空间。
        pilot = r5.fan_cylinder(x, z, REAR - 0.2, 4.0, 1.7)
        cone = BRepPrimAPI_MakeCone(
            gp_Ax2(gp_Pnt(x, WALL_INNER + 0.2, z), gp_Dir(0, -1, 0)),
            3.3, 1.7, 1.6,
        ).Shape()
        cutters.extend((pilot, cone))
    return cut(case, cutters)


def make_mount():
    blank = box(-PLATE_HALF_WIDTH, FAN_SEAT, FAN_Z - PLATE_HALF_HEIGHT,
                PLATE_HALF_WIDTH, REAR, FAN_Z + PLATE_HALF_HEIGHT)
    # 通孔接通后壁蜂窝与风扇。
    flow = r5.fan_cylinder(0, FAN_Z, FAN_SEAT - 0.2, PLATE_DEPTH + 0.4, 53)
    fan_seats = [r5.fan_cylinder(x, z, FAN_SEAT - 0.2, FAN_INSERT_DEPTH + 0.2, 2)
                 for x, z in FAN_HOLES]
    wall_seats = [r5.fan_cylinder(x, z, REAR - BASE_INSERT_DEPTH, BASE_INSERT_DEPTH + 0.2, 2)
                  for x, z in BASE_HOLES]
    cover_seats = [cover_bore(x, PLATE_HALF_HEIGHT + 0.2, side, 2.0, LID_INSERT_DEPTH + 0.2)
                   for side, x in COVER_HOLES]
    return cut(blank, (flow, *fan_seats, *wall_seats, *cover_seats))


def grille_holes():
    side = 4.1
    pitch = sqrt(3) * side + 1.8
    vertices = [(side, 0), (side / 2, sqrt(3) * side / 2),
                (-side / 2, sqrt(3) * side / 2), (-side, 0),
                (-side / 2, -sqrt(3) * side / 2), (side / 2, -sqrt(3) * side / 2)]
    tools = []
    for column in range(-7, 8):
        for row in range(-7, 8):
            x = sqrt(3) * pitch / 2 * column
            z = pitch * (row + column / 2)
            if max(hypot(x + dx, z + dz) for dx, dz in vertices) <= 53:
                points = [(x + dx, COVER_OUTER - 0.2, FAN_Z + z + dz) for dx, dz in vertices]
                tools.append(prism(points, (0, GRILLE_THICKNESS + 0.4, 0)))
    return tools, len(tools) * 1.5 * sqrt(3) * side**2


def make_shroud():
    blank = box(-HALF_WIDTH, COVER_OUTER, FAN_Z - COVER_OUTER_HALF_HEIGHT,
                HALF_WIDTH, COVER_LIP, FAN_Z + COVER_OUTER_HALF_HEIGHT)
    # 挖空贯穿左右两侧，只保留格栅与上下折边。
    cavity = box(-HALF_WIDTH - 0.2, COVER_INNER, FAN_Z - COVER_INNER_HALF_HEIGHT,
                 HALF_WIDTH + 0.2, COVER_LIP + 0.2, FAN_Z + COVER_INNER_HALF_HEIGHT)
    holes, area = grille_holes()
    screws = [cover_bore(x, COVER_OUTER_HALF_HEIGHT + 0.2, side, 1.7, 3.0)
              for side, x in COVER_HOLES]
    shroud = cut(blank, (cavity, *holes, *screws))
    return shroud, len(holes), area


def fan_gauge():
    blank = frame(FAN_WIDTH / 2, FAN_FACE, FAN_SEAT)
    flow = r5.fan_cylinder(0, FAN_Z, FAN_FACE - 0.1, FAN_DEPTH + 0.2, 54)
    holes = [r5.fan_cylinder(x, z, FAN_FACE - 0.1, FAN_DEPTH + 0.2, 2.15)
             for x, z in FAN_HOLES]
    return cut(blank, (flow, *holes))


def verify(case, shell, mount, fan, shroud, assembly):
    for shape in (shell, mount, fan, shroud):
        validate_solid(shape, 1)
    for moving, fixed in ((shell, mount), (shell, fan), (shell, shroud),
                          (mount, fan), (mount, shroud), (fan, shroud)):
        assert intersection(moving, fixed) < 1e-4
    for part in assembly:
        assert intersection(shell, part) < 1e-4
    assert volume(case) - volume(shell) > 4 * pi * 1.7**2 * 3.5
    io = box(-HALF_WIDTH - 5, COVER_OUTER - 24, 0, HALF_WIDTH + 5, REAR - 0.01, 28.5)
    assert all(intersection(part, io) < 1e-4 for part in (mount, fan, shroud))

    # 底座、风扇和风扇螺丝头的截面均在拆罩扫掠截面内。
    removal_gauge = box(-PLATE_HALF_WIDTH, COVER_INNER, FAN_Z - PLATE_HALF_HEIGHT,
                        PLATE_HALF_WIDTH, COVER_LIP, FAN_Z + PLATE_HALF_HEIGHT)
    assert intersection(shroud, removal_gauge) < 1e-4
    for xmin, xmax in ((-HALF_WIDTH - 4, -57), (57, HALF_WIDTH + 4)):
        outlet = box(xmin, COVER_INNER + 0.25, WIRE_Z - 2,
                     xmax, FAN_FACE - 0.25, WIRE_Z + 2)
        assert all(intersection(part, outlet) < 1e-4 for part in (shroud, mount, fan))
    for x, z in BASE_HOLES:
        shaft = r5.fan_cylinder(x, z, WALL_INNER - 6, 6, 1.5)
        head = BRepPrimAPI_MakeCone(
            gp_Ax2(gp_Pnt(x, WALL_INNER, z), gp_Dir(0, -1, 0)),
            3.0, 1.5, 1.5,
        ).Shape()
        assert intersection(shell, shaft) < 1e-4
        assert intersection(shell, head) < 1e-4
        assert intersection(mount, shaft) < 1e-4
        assert all(intersection(part, head) < 1e-4 for part in assembly)
    for x, z in FAN_HOLES:
        screw_seat = FAN_FACE - FAN_WASHER_THICKNESS
        shaft = r5.fan_cylinder(x, z, screw_seat, FAN_SCREW_LENGTH, 1.5)
        stack_height = FAN_WASHER_THICKNESS + FAN_SCREW_HEAD_HEIGHT
        head = r5.fan_cylinder(x, z, FAN_FACE - stack_height, stack_height, 3.1)
        assert all(intersection(part, shaft) < 1e-4 for part in (mount, fan))
        assert intersection(shroud, head) < 1e-4
    for side, x in COVER_HOLES:
        screw = cover_bore(x, COVER_OUTER_HALF_HEIGHT, side, 1.5, LID_SCREW_LENGTH)
        insert = cover_bore(x, PLATE_HALF_HEIGHT, side, 2.0, LID_INSERT_DEPTH)
        backing = cover_bore(x, PLATE_HALF_HEIGHT + 0.01, side, 3.0, LID_INSERT_DEPTH + 1.0)
        assert all(intersection(part, screw) < 1e-4 for part in (shroud, mount, fan, shell))
        assert intersection(mount, insert) < 1e-4
        assert intersection(mount, backing) > 75
    return {
        "fan_mm": r5.FAN_SIZE,
        "fan_hole_pitch_mm": r5.FAN_PITCH,
        "fan_axis_z_mm": FAN_Z,
        "fan_mount_projection_mm": REAR - FAN_SEAT,
        "rear_projection_mm": round(REAR - COVER_OUTER, 2),
        "fan_frame_to_grille_mm": FACE_GAP,
        "fan_screw_washer_mm": FAN_WASHER_THICKNESS,
        "fan_screw_max_head_height_mm": FAN_SCREW_HEAD_HEIGHT,
        "fan_screw_engagement_mm": FAN_SCREW_LENGTH - FAN_DEPTH - FAN_WASHER_THICKNESS,
        "fan_screw_head_to_grille_mm": round(FACE_GAP - FAN_WASHER_THICKNESS - FAN_SCREW_HEAD_HEIGHT, 2),
        "cover_clearance_to_mount_top_and_bottom_mm": round(COVER_INNER_HALF_HEIGHT - PLATE_HALF_HEIGHT, 2),
        "cover_screw_length_mm": LID_SCREW_LENGTH,
        "clear_wire_passage_at_either_side_mm": [4.0, FACE_GAP - 0.5],
        "rear_io_gauge_top_mm": 28.5,
        "rear_io_gauge_clearance_mm": round(FAN_Z - COVER_OUTER_HALF_HEIGHT - 28.5, 2),
        "enclosure_with_shroud_mm": (round(2 * HALF_WIDTH, 2),
                                      round(bounds(assembly[0])[1, 1] - COVER_OUTER, 2),
                                      round(FAN_Z + COVER_OUTER_HALF_HEIGHT, 2)),
        "shroud_removal_envelope_overlap_mm3": 0,
        "assembly_overlap_mm3": 0,
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, default=ROOT / "outputs/r6/rear-fan")
    output = parser.parse_args().output
    output.mkdir(parents=True, exist_ok=True)
    reader = read_step(Path(__file__).with_name(PREFIX + "tray-enclosure.step"))
    assert reader.NbShapes() == 21
    case = reader.Shape(1)
    assembly = [reader.Shape(i) for i in range(2, 22)]
    shell = mount_shell(case)
    mount, fan = make_mount(), fan_gauge()
    shroud, hole_count, free_area = make_shroud()
    report = verify(case, shell, mount, fan, shroud, assembly)
    report.update(grille_holes=hole_count, grille_open_area_mm2=round(free_area, 2))
    export_step(output / (PREFIX + "rear-fan-assembly.step"), [shell, *assembly, shroud, fan, mount])
    export_step(output / (PREFIX + "rear-fan-shroud.step"), [shroud])
    parts = {
        "rear-fan-shell": print_pose(shell, pi),
        "rear-fan-mount": print_pose(mount, pi / 2),
        "rear-fan-shroud": print_pose(shroud, pi / 2),
    }
    report["print_meshes"] = {
        name: export_mesh(output / (PREFIX + name + ".stl"), shape)
        for name, shape in parts.items()
    }
    (output / "rear-fan-verification.json").write_text(json.dumps(report, indent=2) + "\n")


if __name__ == "__main__":
    main()
