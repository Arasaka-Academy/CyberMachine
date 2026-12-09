"""[INPUT]: 附件外高、原底面厚度、原厂主板孔位、I/O 沉框和 R7 蜂窝尺寸。
[OUTPUT]: R8 一体壳、沉头盖、圆锥台脚座、TPU 圆片及装配量规。
[POS]: 前后壁蜂窝尖顶朝上。壳体用同心圆角维持壁厚。底板定位脚座。
[PROTOCOL]: Update this header on change, then check AGENTS.md

Check: cad model dfm "$ID" --process printing --technology fdm --material petg --build-volume 256x256x256 --layer-height 0.2 --nozzle 0.4
"""

from itertools import product
from math import cos, pi, sin, sqrt
from pathlib import Path

import build123d as bd
from cad import model, step


ROOT = Path(__file__).resolve().parent
SIDE = 148.0
WALL = 4.0
PLATE = 5.0
OUTER_CORNER_RADIUS = 6.0
LID_TOP_EDGE_RADIUS = 1.2
SHELL_BOTTOM_EDGE_RADIUS = 0.5
REAR = -46.1
FRONT = REAR + SIDE
HALF = SIDE / 2
INNER_X = HALF - WALL
SOURCE_HEIGHT = 130.0
SOURCE_BOTTOM_THICKNESS = 2.0
JOINT_Z = PLATE + SOURCE_HEIGHT - SOURCE_BOTTOM_THICKNESS
TOP_Z = JOINT_Z + PLATE
BOARD_Z = PLATE + 18.0
BOARD_HOLES = ((-53.35, 38.9), (-38.9, -17.8), (46.0, -17.8), (53.2, 38.95))
SATA_X = (-48.9, -27.4, -5.9, 15.6, 37.1)
# R7 将槽口 37.599734 mm 按主板基准转回 R8。量规按试插深 2.30 mm。
DISK_END_Z = 37.599734 - 6.0 + 2.0 - 2.30
FAN_Z = (JOINT_Z + PLATE) / 2
FAN_SEAT = FRONT - WALL
FAN_HOLES = tuple(product((-52.5, 52.5), (FAN_Z - 52.5, FAN_Z + 52.5)))
FAN_PILOT_RADIUS = 2.25
FAN_HEAD_RADIUS = 4.2
TAB_LEG = 12.5
LID_HOLES = tuple(product((-INNER_X + 3.8, INNER_X - 3.8),
                          (REAR + WALL + 3.8, FRONT - WALL - 3.8)))
FOOT_MOUNTS = tuple(product((-HALF + 10, HALF - 10), (REAR + 16, FRONT - 16)))
FOOT_HEIGHT = 7.0
FOOT_SMALL_RADIUS = 5.0
FOOT_LARGE_RADIUS = 9.5
FOOT_INSERT_DEPTH = 4.5
TPU_THICKNESS = 2.0
TAPE_THICKNESS = 0.2
PORT_RECTS = (
    (-55.4, -39.25, 0, 13.65),
    (-34.4, -18.25, 0, 13.65),
    (-13.94, -0.44, 0, 16),
    (4.47, 19.57, 0, 6.35),
    (33.99, 37.69, 0, 9.2),
    (41.33, 51.48, 0, 10.5),
)
HEX_WEB = 2.4
HEX_FILLET = 0.4
HEX_CHAMFER = 0.4
EPS = 0.1


def box(x0, y0, z0, x1, y1, z1):
    return bd.Solid.make_box(x1 - x0, y1 - y0, z1 - z0, bd.Plane(origin=(x0, y0, z0)))


def rounded_prism(inset, z0, z1):
    blank = box(-HALF + inset, REAR + inset, z0, HALF - inset, FRONT - inset, z1)
    upright_edges = blank.edges().filter_by(bd.Axis.Z)
    return bd.fillet(upright_edges, radius=OUTER_CORNER_RADIUS - inset)


def hole(x, y, z, radius, depth, direction=(0, 0, 1)):
    return bd.Solid.make_cylinder(radius, depth, bd.Plane(origin=(x, y, z), z_dir=direction))


def prism(points, direction):
    return bd.Solid.extrude(bd.Face(bd.Wire.make_polygon(points)), direction)


def countersink(x, y, outer, pilot, head, direction):
    frame = bd.Plane(origin=(x, y, outer - direction * EPS), z_dir=(0, 0, direction))
    return bd.Solid.make_cone(head + EPS, pilot, head + EPS - pilot, frame)


def hex_outline(aperture, offset=0):
    radius = aperture / 2 + 2 * offset / sqrt(3)
    corner = HEX_FILLET + offset
    vertices = [bd.Vector(radius * cos(i * pi / 3), radius * sin(i * pi / 3))
                for i in range(6)]
    corners = []
    for i, tip in enumerate(vertices):
        before = tip + (vertices[i - 1] - tip).normalized() * (corner / sqrt(3))
        after = tip + (vertices[(i + 1) % 6] - tip).normalized() * (corner / sqrt(3))
        apex = tip.normalized() * (radius - corner * (2 / sqrt(3) - 1))
        corners.append((before, apex, after))
    edges = []
    for i, (before, apex, after) in enumerate(corners):
        edges.append(bd.Edge.make_line(corners[i - 1][2], before))
        edges.append(bd.Edge.make_three_point_arc(before, apex, after))
    return bd.Wire(edges)


def honeycomb(aperture, rings, thickness, origin, *, angle=0):
    pitch = aperture * sqrt(3) / 2 + HEX_WEB
    # 以外壁为局部 Z0，沿孔向内收 0.4 mm 后进入等截面的喉口。
    throat = hex_outline(aperture)
    cutter = bd.Solid.make_loft([
        hex_outline(aperture, HEX_CHAMFER + EPS).translate((0, 0, -EPS)),
        throat.translate((0, 0, HEX_CHAMFER)),
        throat.translate((0, 0, thickness + EPS)),
    ], ruled=True)
    if angle:
        cutter = cutter.rotate(bd.Axis.Z, 90).rotate(bd.Axis.X, angle)
    x, y, z = origin
    tools = []
    for column in range(-rings, rings + 1):
        for row in range(max(-rings, -rings - column), min(rings, rings - column) + 1):
            u = column * sqrt(3) * pitch / 2
            v = (2 * row + column) * pitch / 2
            offset = (x - v, y, z + u) if angle else (x + u, y + v, z)
            tools.append(cutter.translate(offset))
    return tools


def io_cutters():
    # 附件 Z0 是 PCB 铜柱接触面。翻转后该平面为 Z23。
    bezel = step.read(ROOT / "CyberMachine-r8-io-bezel-tool.step")
    bezel = bezel.rotate(bd.Axis.Y, 180).translate((0, 0, BOARD_Z))
    # 按钮沉框内留圆形加强圈，给按钮盒避让保留打印壁厚。
    switch_x, switch_z = -26.55, BOARD_Z - 3.75
    switch_rim = hole(switch_x, -45.30, switch_z, 5.65, 0.65, (0, 1, 0))
    bezel = bezel.cut(switch_rim)
    ports = [box(-x1, -44.75 - 0.01, BOARD_Z - z1, -x0, REAR + WALL + EPS, BOARD_Z - z0)
             for x0, x1, z0, z1 in PORT_RECTS]
    ports.append(hole(switch_x, -45.4, switch_z, 2.0, 3.4, (0, 1, 0)))
    button_relief = box(-30.3, -44.34, BOARD_Z - 7.5, -22.8, REAR + WALL + EPS, BOARD_Z)
    # 后壁加厚后，PCB 后缘与两个接口外壳需要局部让位。
    pcb_relief = box(-57.1, -42.85, 22.75, 57.2, -42.0, 26.65)
    hdmi_relief = box(-0.15, -44.8, 16.66, 14.65, -44.45, 21.06)
    return [bezel, *ports, button_relief, pcb_relief, hdmi_relief]


def corner_tabs():
    tabs = []
    for sx, sy in product((-1, 1), repeat=2):
        x = sx * (INNER_X + 0.2)
        y = REAR + WALL - 0.2 if sy < 0 else FRONT - WALL + 0.2
        bottom_z = JOINT_Z - 6 - TAB_LEG
        shoulder_z = JOINT_Z - 6
        points = ((x, y), (x - sx * TAB_LEG, y), (x, y - sy * TAB_LEG))
        ramp_start = bd.Wire.make_polygon([(x, y, bottom_z),
                                           (x - sx * 0.2, y, bottom_z),
                                           (x, y - sy * 0.2, bottom_z)])
        ramp_end = bd.Wire.make_polygon([(u, v, shoulder_z) for u, v in points])
        ramp = bd.Solid.make_loft([ramp_start, ramp_end], ruled=True)
        flat = prism([(u, v, shoulder_z - EPS) for u, v in points], (0, 0, 6 + EPS))
        tabs.extend((ramp, flat))
    return tabs


def fan_fastener_cutters():
    tools = []
    for x, z in FAN_HOLES:
        tools.append(hole(x, FAN_SEAT - EPS, z, FAN_PILOT_RADIUS, WALL + 2 * EPS,
                          (0, 1, 0)))
        frame = bd.Plane(origin=(x, FRONT + EPS, z), z_dir=(0, -1, 0))
        head = FAN_HEAD_RADIUS + EPS
        tools.append(bd.Solid.make_cone(head, FAN_PILOT_RADIUS, head - FAN_PILOT_RADIUS, frame))
    return tools


@model
def r8_shell():
    shell = rounded_prism(0, 0, JOINT_Z)
    bottom_perimeter = shell.edges().group_by(bd.Axis.Z)[0]
    shell = bd.fillet(bottom_perimeter, radius=SHELL_BOTTOM_EDGE_RADIUS)
    cavity = rounded_prism(WALL, PLATE, JOINT_Z + EPS)
    shell = shell.cut(cavity).fuse(*corner_tabs())
    front = honeycomb(12, 2, WALL, (0, FRONT, FAN_Z), angle=90)
    rear = honeycomb(12, 2, WALL, (0, REAR, FAN_Z), angle=-90)
    floor = honeycomb(11, 2, PLATE, (0, (REAR + FRONT) / 2, 0))
    board = [tool for x, y in BOARD_HOLES for tool in
             (hole(x, y, -EPS, 1.4, PLATE + 2 * EPS), countersink(x, y, 0, 1.4, 2.6, 1))]
    feet = [tool for x, y in FOOT_MOUNTS for tool in
            (hole(x, y, -EPS, 1.7, PLATE + 2 * EPS),
             countersink(x, y, PLATE, 1.7, 3.1, -1))]
    lid = [hole(x, y, JOINT_Z + EPS, 2.1, 5.2 + EPS, (0, 0, -1)) for x, y in LID_HOLES]
    # 给风扇垂直装入留出前角让位，切除范围止于前壁内面。
    fan_path = box(-60.6, FAN_SEAT - 25 - EPS, JOINT_Z - 6 - TAB_LEG,
                   60.6, FAN_SEAT, JOINT_Z + EPS)
    result = shell.cut(*io_cutters(), *front, *rear, *floor, *board, *feet, *lid,
                       *fan_fastener_cutters(), fan_path)
    assert result.is_valid and len(result.solids()) == 1
    assert abs(result.bounding_box().size.Z - JOINT_Z) < 1e-5
    result.label = "R8 one-piece shell"
    result.color = "#435267"
    return result


@model
def r8_lid():
    reveal = 0.2
    blank = rounded_prism(reveal, 0, PLATE)
    top_perimeter = blank.edges().group_by(bd.Axis.Z)[-1]
    blank = bd.fillet(top_perimeter, radius=LID_TOP_EDGE_RADIUS)
    tools = [tool for x, y in LID_HOLES for tool in
             (hole(x, y, -EPS, 1.7, PLATE + 2 * EPS), countersink(x, y, PLATE, 1.7, 3.1, -1))]
    result = blank.cut(*tools)
    assert result.is_valid and len(result.solids()) == 1
    assert abs(result.bounding_box().size.Z - PLATE) < 1e-5
    result.label = "R8 drive access lid"
    result.color = "#61748c"
    return result


@model
def r8_foot():
    blank = bd.Solid.make_cone(FOOT_SMALL_RADIUS, FOOT_LARGE_RADIUS, FOOT_HEIGHT)
    insert = hole(0, 0, FOOT_HEIGHT + EPS, 2.1, FOOT_INSERT_DEPTH + EPS, (0, 0, -1))
    result = blank.cut(insert)
    assert result.is_valid and len(result.solids()) == 1
    result.label = "PETG conical foot"
    result.color = "#334050"
    return result


@model
def r8_foot_pad():
    result = hole(0, 0, 0, FOOT_SMALL_RADIUS, TPU_THICKNESS)
    result.label = "TPU contact pad"
    result.color = "#1e2228"
    return result


def installed_feet():
    foot = r8_foot().shape
    pad = r8_foot_pad().shape
    parts = []
    for number, (x, y) in enumerate(FOOT_MOUNTS, 1):
        base = foot.translate((x, y, -FOOT_HEIGHT))
        rubber = pad.translate((x, y, -FOOT_HEIGHT - TAPE_THICKNESS - TPU_THICKNESS))
        base.label = f"PETG conical foot {number}"
        rubber.label = f"TPU contact pad {number}"
        parts.extend((base, rubber))
    return parts


def fan_gauge():
    blank = box(-60, FAN_SEAT - 25, FAN_Z - 60, 60, FAN_SEAT, FAN_Z + 60)
    bore = hole(0, FAN_SEAT - 25 - EPS, FAN_Z, 56, 25 + 2 * EPS, (0, 1, 0))
    screws = [hole(x, FAN_SEAT - 25 - EPS, z, FAN_PILOT_RADIUS, 25 + 2 * EPS, (0, 1, 0))
              for x, z in FAN_HOLES]
    result = blank.cut(bore, *screws)
    result.label = "120 x 120 x 25 mm fan gauge"
    result.color = "#202a39"
    return result


def drive_gauges():
    drives = []
    for number, x in enumerate(SATA_X, 1):
        drive = box(x - 4.3, -36.5, DISK_END_Z, x + 2.7, 33.35, DISK_END_Z + 100.45)
        drive.label = f"2.5 inch drive gauge {number}"
        drive.color = "#749a98"
        drives.append(drive)
    return drives


@model
def r8_enclosure():
    cap = r8_lid().shape.translate((0, 0, JOINT_Z))
    cap.label = "R8 drive access lid"
    cap.color = "#61748c"
    assembly = bd.Compound(children=[r8_shell().shape, cap, *installed_feet()])
    assert abs(assembly.bounding_box().size.Z - TOP_Z - FOOT_HEIGHT
               - TAPE_THICKNESS - TPU_THICKNESS) < 1e-5
    assembly.label = "CyberMachine R8"
    return assembly


@model
def r8_service():
    cap = r8_lid().shape.translate((0, 0, TOP_Z + 32))
    cap.label = "R8 drive access lid"
    cap.color = "#61748c"
    assembly = bd.Compound(children=[
        r8_shell().shape, fan_gauge(), *drive_gauges(), cap, *installed_feet(),
    ])
    assembly.label = "CyberMachine R8 drive access and fan"
    return assembly


if __name__ == "__main__":
    r8_enclosure()
    r8_service()
