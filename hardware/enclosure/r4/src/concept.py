"""[INPUT]: Taco V1.61 原厂几何、Dell 托架和风扇包络，以及 honeycomb.py 的孔阵排布。
[OUTPUT]: 圆角单开口顶框、双轴对称的一体盘笼、外壳与总成。
[POS]: 以 Taco 的 SATA 插座定位盘位。盘笼与前扇上提，底托下抽。
[PROTOCOL]: Update this header on change, then check AGENTS.md
"""

from math import cos, hypot, radians, sin, sqrt, tan

import build123d as bd
from cad import model

from honeycomb import honeycomb_centers
from taco import BOARD_HOLES, BOARD_Z, PORTS, SATA_TOP, SATA_X, port_profile, taco_v161


HDD_FAN = model.param("hdd_fan_mm", 120, min=92, max=120, step=28, unit="mm")
TRAY_LIFT = model.param("tray_lift_mm", 64, min=0, max=118, step=1, unit="mm")
FAN_INTAKE_WIDTH = model.param("stock_fan_intake_width_mm", 64, min=50, max=64, step=1, unit="mm")
FAN_INTAKE_DEPTH = model.param("stock_fan_intake_depth_mm", 56, min=50, max=64, step=1, unit="mm")
INTAKE_HEX_APERTURE = 8.0
INTAKE_HEX_WEB = 2.0
INTAKE_HEX_BORDER = 1.8
INTAKE_POCKET_RADIUS = 4
INTAKE_GRILLE_THICKNESS = 2
TRAY_X = tuple(x + 0.8 for x in SATA_X)
TRAY_Y = 28.575
BAY_FLOOR = round(SATA_TOP, 1)
TRAY_GUIDE_WIDTH = 15.8
TRAY_GUIDE_HALF_DEPTH = 37.4
GUIDE_GAP = 16.7
DRIVE_WIDTH = 69.85
DRIVE_LENGTH = 100.45
DRIVE_THICKNESS = 7
DRIVE_MOUNT_OFFSETS = (14, 90.6)
TOP_DECK_Z = 178
TOP_DECK_THICKNESS = 6
TOP_OPENING_WIDTH = TRAY_X[-1] - TRAY_X[0] + 17.5
TOP_OPENING_DEPTH = 85
CAGE_DIVIDER_WIDTH = 3.2
CAGE_DIVIDER_TOP_Z = TOP_DECK_Z - 0.5
SHELL_WIDTH = 166
SHELL_DEPTH = 166
SHELL_RADIUS = 11
SHELL_THICKNESS = 4
TOP_LOCATOR_WIDTH = 1.4
TOP_LOCATOR_GAP = 0.3
TOP_MOUNTS = tuple((x, y) for x in (-77.5, 77.5) for y in (-31, 67))
FAN_DEPTH = 25
UPPER_FAN_Z = 115
FRONT_FAN_Y = -72.3
FRONT_FAN_MOUNTS = tuple((x, FRONT_FAN_Y + 3.2) for x in (-65, 65))
FRONT_FAN_SEAT_Z = 171.0
CPU_CENTER = (-3, 24.1)
STANDOFF_HEIGHT = 18
STANDOFF_ACROSS_FLATS = 5
MAINBOARD_FLOOR_Z = BOARD_Z - STANDOFF_HEIGHT
FLOOR_THICKNESS = 4.8
FOOT_DIAMETER = 21
FOOT_BODY_HEIGHT = 5.5
FOOT_POCKET_DEPTH = 0.5
FOOT_INSERT_DIAMETER = 4.2
FOOT_INSERT_DEPTH = 4.1
TPU_PAD_THICKNESS = 2
TPU_PAD_DIAMETER = 18.2
TPU_PAD_CLEARANCE = 0.2
FOOT_SCREW_LENGTH = 8
FOOT_HEIGHT = FOOT_BODY_HEIGHT + TPU_PAD_THICKNESS - FOOT_POCKET_DEPTH
GROUND_Z = MAINBOARD_FLOOR_Z - FLOOR_THICKNESS - FOOT_HEIGHT
FOOT_LOCATIONS = tuple((x, y) for x in (-66, 66) for y in (-67, 67))
TRAY_MOUNT_PITCH = (150.6, 94)
TRAY_TAB_HEIGHT = 6
TRAY_INSERT_DIAMETER = 4.2
TRAY_INSERT_LENGTH = 4
TRAY_INSERT_DEPTH = 4.2
TRAY_SCREW_LENGTH = 10
TRAY_MOUNTS = tuple(
    (x, y) for x in (-TRAY_MOUNT_PITCH[0] / 2, TRAY_MOUNT_PITCH[0] / 2)
    for y in (-TRAY_MOUNT_PITCH[1] / 2, TRAY_MOUNT_PITCH[1] / 2)
)
FAN_HOLE_PITCH = {92: 82.5, 120: 105}
FAN_HOLE = 4.4
FAN_ADAPTER_THICKNESS = 1.2
FAN_SCREW_LENGTH = 30
FAN_SCREW_HEAD_HEIGHT = 1.25
FAN_WASHER_THICKNESS = 0.5
FAN_NUT_HEIGHT = 2.4
REAR_IO_INNER_Y = 72.4
REAR_IO_FACE_Y = 73.9
REAR_IO_WIDTH = 138
CAGE_X = TRAY_X[len(TRAY_X) // 2]
CAGE_DEPTH = 85.5
CAGE_WALL = 3.2
CAGE_MOUNTS = tuple((CAGE_X + x, TRAY_Y + y) for x in (-67.7, 67.7) for y in (-34.5, 34.5))
WINDOW_RIB_WIDTH = 3.2
FRONT_COVER_THICKNESS = 4
FRONT_COVER_FACE_Y = -SHELL_DEPTH / 2
FRONT_COVER_Y = FRONT_COVER_FACE_Y + FRONT_COVER_THICKNESS / 2
FRONT_COVER_INNER_Y = FRONT_COVER_FACE_Y + FRONT_COVER_THICKNESS
FRONT_COVER_WIDTH = 114
FRONT_COVER_HEIGHT = FRONT_COVER_WIDTH
FRONT_COVER_Z = UPPER_FAN_Z
FRONT_COVER_RADIUS = 8
COVER_BEVEL = 1
COVER_BEVEL_CLEARANCE = 0.25
GRILLE_LIP_DEPTH = 3.4
GRILLE_THROAT = (108, 109)
GRILLE_THROAT_RADIUS = 26
MAGNETS = tuple(
    (x, FRONT_COVER_Z + sign * 48)
    for x in (-52.3, 52.3) for sign in (-1, 1)
)
MAGNET_DIAMETER = 5
MAGNET_THICKNESS = 2
MAGNET_POCKET_DIAMETER = 5.2
MAGNET_RECESS = 0.1

SHELL = "#c6c0b3"
TOP = "#e0d9ca"
DARK = "#2a2e30"
FRAME = "#585d60"
METAL = "#8c9da5"
BRASS = "#bb8d54"
ORANGE = "#de6d3f"


def box(center, size):
    return bd.Pos(*center) * bd.Box(*size)


def rounded(center, width, depth, height, radius):
    x, y, z = center
    profile = bd.Pos(x, y, z - height / 2) * bd.RectangleRounded(width, depth, radius)
    return bd.extrude(profile, amount=height)

def front_round(x, y, z, width, height, depth, radius):
    section = rounded((0, 0, 0), width, height, depth, radius)
    return bd.Pos(x, y, z) * bd.Rot(90, 0, 0) * section


def peaked_window(x, y, bottom, top, width, depth):
    half = width / 2
    profile = bd.Plane.XZ * bd.Polygon(
        (x - half, bottom), (x + half, bottom), (x + half, top - half),
        (x, top), (x - half, top - half), align=None,
    )
    return bd.extrude(bd.Pos(0, y - depth / 2, 0) * profile, amount=depth, dir=(0, 1, 0))


def part(shape, label, color):
    assert shape.is_valid, label
    shape.label = label
    shape.color = color
    return shape


def through_holes(shape, width, depth, diameter, z=0, offset=(0, 0)):
    for x in (-width / 2, width / 2):
        for y in (-depth / 2, depth / 2):
            shape -= bd.Pos(x + offset[0], y + offset[1], z) * bd.Cylinder(diameter / 2, 60)
    return shape


def walls(cutaway):
    wall_top = TOP_DECK_Z - 0.3
    outer = rounded((0, 0, (MAINBOARD_FLOOR_Z + wall_top) / 2),
                    SHELL_WIDTH, SHELL_DEPTH, wall_top - MAINBOARD_FLOOR_Z, SHELL_RADIUS)
    inner = rounded((0, 0, 100), SHELL_WIDTH - 2 * SHELL_THICKNESS,
                    SHELL_DEPTH - 2 * SHELL_THICKNESS, 170, SHELL_RADIUS - SHELL_THICKNESS)
    wall = outer - inner
    lip = front_round(0, FRONT_COVER_INNER_Y + (GRILLE_LIP_DEPTH - 0.6) / 2,
                      FRONT_COVER_Z, 126, 126, GRILLE_LIP_DEPTH + 0.6, 9)
    wall = wall.fuse(lip, rear_grille_placement() * lip)
    throat = front_round(0, FRONT_COVER_INNER_Y, FRONT_COVER_Z,
                         *GRILLE_THROAT, 12, GRILLE_THROAT_RADIUS)
    recess = grille_bevel(FRONT_COVER_FACE_Y - 1, 0, COVER_BEVEL_CLEARANCE)
    finger = front_round(FRONT_COVER_WIDTH / 2, FRONT_COVER_FACE_Y, FRONT_COVER_Z,
                         5, 23, 8, 2.4)
    for cut in (throat, recess, finger, *frame_magnet_pockets()):
        wall = wall.cut(cut, rear_grille_placement() * cut)
    # 在外壳内侧保留接口基面，凹口向外放宽以容纳包胶。
    wall += box((0, (REAR_IO_INNER_Y + SHELL_DEPTH / 2) / 2, 46),
                (142, SHELL_DEPTH / 2 - REAR_IO_INNER_Y, 24))
    wall -= rear_io_recess()
    for _, x, z, width, height, radius in PORTS:
        profile = bd.Pos(x, REAR_IO_INNER_Y - 1, z) * (bd.Plane.XZ * port_profile(width, height, radius))
        wall -= bd.extrude(profile, amount=SHELL_DEPTH / 2 - REAR_IO_INNER_Y + 2, dir=(0, 1, 0))
    for x, y in TRAY_MOUNTS:
        side = 1 if x > 0 else -1
        tab = rounded((x + side * 1.7, y, MAINBOARD_FLOOR_Z + TRAY_TAB_HEIGHT / 2),
                      9.6, 8, TRAY_TAB_HEIGHT, 1.6)
        tab -= bd.Pos(x, y, MAINBOARD_FLOOR_Z + TRAY_TAB_HEIGHT / 2) * bd.Cylinder(1.7, TRAY_TAB_HEIGHT + 2)
        pocket = bd.Pos(x, y, MAINBOARD_FLOOR_Z + (TRAY_INSERT_DEPTH - 1) / 2)
        tab -= pocket * bd.Cylinder(TRAY_INSERT_DIAMETER / 2, TRAY_INSERT_DEPTH + 1)
        wall += tab
    for x, y in FRONT_FAN_MOUNTS:
        side = 1 if x > 0 else -1
        tab = box((side * 71.25, y + 0.275, FRONT_FAN_SEAT_Z - 2.5), (17.5, 6.45, 5))
        tab -= bd.Pos(x, y, FRONT_FAN_SEAT_Z - 2.5) * bd.Cylinder(1.3, 6)
        wall += tab
    # 线束由上方压入止线夹，避开风扇上提通道。
    clip = box((78.8, -38, 62), (5, 9, 9))
    clip -= box((77.1, -38, 64.2), (3.2, 5, 6))
    wall += clip
    for x, y in TOP_MOUNTS:
        boss = rounded((x, y, TOP_DECK_Z - 2.7), 7.2, 6.5, 5.4, 1.3)
        boss -= bd.Pos(x, y, TOP_DECK_Z - 2.7) * bd.Cylinder(1.3, 6)
        wall += boss
    if cutaway:
        wall -= box((50, 0, 102), (100, SHELL_DEPTH + 4, 178))
        # 以整张前面板作为剖切边界。保留后方固定风扇座的侧耳。
        wall -= box((0, FRONT_COVER_FACE_Y - 4.9, 99), (SHELL_WIDTH + 2, 20, 182))
    wall = wall.fuse(*cage_mounts(cutaway))
    if not cutaway:
        assert len(wall.solids()) == 1, "底托、前扇、顶框的固定座及 I/O 区均须连入外壳"
    return part(wall, "shell", SHELL)


def rear_io_recess():
    # 上沿向外抬高，减少机箱直立打印时凹口顶面的悬垂。
    inner = bd.Pos(0, REAR_IO_FACE_Y, 44.8) * (
        bd.Plane.XZ * bd.RectangleRounded(REAR_IO_WIDTH - 6, 18.4, 3.5)
    )
    outer = bd.Pos(0, SHELL_DEPTH / 2 + 0.3, 45.5) * (
        bd.Plane.XZ * bd.RectangleRounded(REAR_IO_WIDTH, 20, 4.5)
    )
    return bd.loft([inner, outer], ruled=True)

def along_y(x, y, z, diameter, length):
    return bd.Pos(x, y, z) * bd.Rot(90, 0, 0) * bd.Cylinder(diameter / 2, length)


def rear_grille_placement():
    return bd.Rot(0, 0, 180)


def grille_bevel(outside_y, extension, clearance=0):
    # 网罩与外框共用 45° 斜面。斜面向机箱内收窄。
    shoulder = FRONT_COVER_INNER_Y - COVER_BEVEL
    sections = [(outside_y, 0), (shoulder, 0), (FRONT_COVER_INNER_Y, COVER_BEVEL)]
    if extension:
        sections.append((FRONT_COVER_INNER_Y + extension, COVER_BEVEL))
    profiles = []
    for y, inset in sections:
        offset = clearance - inset
        profiles.append(bd.Pos(0, y, FRONT_COVER_Z) * (bd.Plane.XZ * bd.RectangleRounded(
            FRONT_COVER_WIDTH + 2 * offset, FRONT_COVER_HEIGHT + 2 * offset,
            FRONT_COVER_RADIUS + offset)))
    return bd.loft(profiles, ruled=True)

def y_bore(x, z, diameter, start, end):
    return along_y(x, (start + end) / 2, z, diameter, end - start)


def frame_magnet_pockets():
    end = FRONT_COVER_INNER_Y + MAGNET_RECESS + MAGNET_THICKNESS
    return [y_bore(x, z, MAGNET_POCKET_DIAMETER, FRONT_COVER_INNER_Y - 0.2, end)
            for x, z in MAGNETS]


def frame_magnets():
    y = FRONT_COVER_INNER_Y + MAGNET_RECESS + MAGNET_THICKNESS / 2
    return [part(along_y(x, y, z, MAGNET_DIAMETER, MAGNET_THICKNESS),
                 f"frame-magnet-{index}", METAL) for index, (x, z) in enumerate(MAGNETS, 1)]


def chevron_slots():
    # 左右斜槽在中央收拢。缩短外侧槽，为磁铁孔保留连续材料。
    angle = 17
    slope = tan(radians(angle))
    slot_limit = FRONT_COVER_HEIGHT / 2 - FRONT_COVER_RADIUS / 2
    magnet_zone = abs(MAGNETS[0][1] - FRONT_COVER_Z) - 6
    slots = []
    for row in range(-9, 10):
        rise = row * 6 - 6
        inner = max(4, 4 + (-slot_limit - rise) / slope)
        outer = min(53.3, 4 + (slot_limit - rise) / slope)
        if max(abs(rise + slope * (inner - 4)), abs(rise + slope * (outer - 4))) > magnet_zone:
            outer = min(outer, 48)
        if outer - inner < 3:
            continue
        mid = (inner + outer) / 2
        length = hypot(outer - inner, slope * (outer - inner))
        z = FRONT_COVER_Z + rise + slope * (mid - 4)
        for side in (-1, 1):
            slot = bd.SlotCenterToCenter(length, 4.3, rotation=side * angle)
            profile = bd.Pos(side * mid, FRONT_COVER_Y - 2, z) * (bd.Plane.XZ * slot)
            slots.append(bd.extrude(profile, amount=FRONT_COVER_THICKNESS + 1, dir=(0, 1, 0)))
    return slots


def honeycomb_cells():
    aperture = 14.0
    radius = aperture / sqrt(3)
    keepout = MAGNET_POCKET_DIAMETER / 2 + 1.5 + radius
    cell = bd.RegularPolygon(radius, 6, rotation=30)
    # 将整孔限制在边框喉口内。内嵌磁铁与蜂窝之间保留实体。
    centers = honeycomb_centers(*GRILLE_THROAT, GRILLE_THROAT_RADIUS,
                                aperture, 2.5, 2.5, row_offset=0.5)
    cutters = []
    for x, z in centers:
        if any(hypot(x - mx, FRONT_COVER_Z + z - mz) < keepout for mx, mz in MAGNETS):
            continue
        profile = bd.Pos(x, FRONT_COVER_Y - 2, FRONT_COVER_Z + z) * (bd.Plane.XZ * cell)
        cutters.append(bd.extrude(profile, amount=FRONT_COVER_THICKNESS + 1, dir=(0, 1, 0)))
    return cutters


def front_cover(honeycomb=False):
    cover = grille_bevel(FRONT_COVER_FACE_Y, 0)
    cover = cover.cut(*(honeycomb_cells() if honeycomb else chevron_slots()))
    magnets = []
    for index, (x, z) in enumerate(MAGNETS, 1):
        face = FRONT_COVER_INNER_Y - MAGNET_RECESS
        cover -= y_bore(x, z, MAGNET_POCKET_DIAMETER, face - MAGNET_THICKNESS, FRONT_COVER_INNER_Y + 0.2)
        magnet = along_y(x, face - MAGNET_THICKNESS / 2, z, MAGNET_DIAMETER, MAGNET_THICKNESS)
        magnets.append(part(magnet, f"cover-magnet-{index}", METAL))
    assert len(cover.solids()) == 1, "磁吸网罩须为单件"
    return [part(cover, "magnetic-front-grille", DARK), *magnets]


def rear_cover():
    placement = rear_grille_placement()
    cover, *magnets = front_cover(honeycomb=True)
    return [
        part(placement * cover, "magnetic-rear-grille", DARK),
        *(part(placement * magnet, f"rear-{magnet.label}", METAL) for magnet in magnets),
    ]


def foot_body():
    body = bd.Pos(0, 0, FOOT_BODY_HEIGHT / 2) * bd.Cylinder(FOOT_DIAMETER / 2, FOOT_BODY_HEIGHT)
    pocket = bd.Cylinder(TPU_PAD_DIAMETER / 2 + TPU_PAD_CLEARANCE, 2 * FOOT_POCKET_DEPTH)
    insert = bd.Pos(0, 0, FOOT_BODY_HEIGHT - (FOOT_INSERT_DEPTH - 1) / 2) * bd.Cylinder(
        FOOT_INSERT_DIAMETER / 2, FOOT_INSERT_DEPTH + 1,
    )
    return part(body - pocket - insert, "rigid-foot", FRAME)


def tpu_pad():
    return part(
        bd.Pos(0, 0, TPU_PAD_THICKNESS / 2) * bd.Cylinder(TPU_PAD_DIAMETER / 2, TPU_PAD_THICKNESS),
        "tpu-pad", DARK,
    )


def tray_feet():
    parts = []
    for index, (x, y) in enumerate(FOOT_LOCATIONS, 1):
        foot_z = MAINBOARD_FLOOR_Z - FLOOR_THICKNESS - FOOT_BODY_HEIGHT
        foot = bd.Pos(x, y, foot_z) * foot_body()
        pad = bd.Pos(x, y, GROUND_Z) * tpu_pad()
        head_height = 1.6
        head = bd.Pos(x, y, MAINBOARD_FLOOR_Z - head_height / 2) * bd.Cone(1.45, 2.95, head_height)
        stem_length = FOOT_SCREW_LENGTH - head_height
        stem = bd.Pos(x, y, MAINBOARD_FLOOR_Z - head_height - stem_length / 2) * bd.Cylinder(1.45, stem_length)
        parts.extend((
            part(foot, f"rigid-foot-{index}", FRAME),
            part(pad, f"tpu-pad-{index}", DARK),
            part(head + stem, f"foot-m3-screw-{index}", METAL),
        ))
    return parts


def mainboard_tray():
    plate_z = MAINBOARD_FLOOR_Z - FLOOR_THICKNESS / 2
    plate = rounded((0, 0, plate_z), SHELL_WIDTH - 1, SHELL_DEPTH - 1, FLOOR_THICKNESS, SHELL_RADIUS - 0.5)
    # 从内侧给风扇留出净空。蜂窝筋与底板外侧共面。
    grille_z = MAINBOARD_FLOOR_Z - FLOOR_THICKNESS + INTAKE_GRILLE_THICKNESS
    pocket_depth = MAINBOARD_FLOOR_Z - grille_z + 1
    pocket_width = FAN_INTAKE_WIDTH - 4
    pocket_length = FAN_INTAKE_DEPTH - 4
    plate -= rounded((*CPU_CENTER, grille_z + pocket_depth / 2), pocket_width,
                     pocket_length, pocket_depth, INTAKE_POCKET_RADIUS)
    centers = honeycomb_centers(pocket_width, pocket_length, INTAKE_POCKET_RADIUS,
                                INTAKE_HEX_APERTURE, INTAKE_HEX_WEB, INTAKE_HEX_BORDER)
    cell = bd.RegularPolygon(INTAKE_HEX_APERTURE / sqrt(3), 6, rotation=30)
    bottom_z = MAINBOARD_FLOOR_Z - FLOOR_THICKNESS
    plate = plate.cut(*[
        bd.extrude(bd.Pos(CPU_CENTER[0] + x, CPU_CENTER[1] + y, bottom_z - 1) * cell,
                   amount=INTAKE_GRILLE_THICKNESS + 2)
        for x, y in centers
    ])
    for x, y in BOARD_HOLES:
        plate -= bd.Pos(x, y, plate_z) * bd.Cylinder(1.35, 5)
    plate = through_holes(plate, *TRAY_MOUNT_PITCH, 3.4, plate_z)
    for x, y in TRAY_MOUNTS:
        seat = bd.Pos(x, y, MAINBOARD_FLOOR_Z - FLOOR_THICKNESS + .725) * bd.Cone(3.15, 1.7, 1.45)
        plate -= seat
    for x, y in FOOT_LOCATIONS:
        plate -= bd.Pos(x, y, plate_z) * bd.Cylinder(1.65, FLOOR_THICKNESS + 1)
        seat = bd.Pos(x, y, MAINBOARD_FLOOR_Z - 1.45 / 2) * bd.Cone(1.65, 3.1, 1.45)
        plate -= seat
    assert len(plate.solids()) == 1, "底托保持为单件"
    return [part(plate, "mainboard-tray", DARK), *tray_feet()]


def top_deck(cutaway):
    mid = TOP_DECK_Z + TOP_DECK_THICKNESS / 2
    rim = rounded((0, 0, mid), SHELL_WIDTH, SHELL_DEPTH, TOP_DECK_THICKNESS, SHELL_RADIUS)
    locator_x = SHELL_WIDTH / 2 - SHELL_THICKNESS - TOP_LOCATOR_WIDTH / 2 - TOP_LOCATOR_GAP
    for x in (-locator_x, locator_x):
        rim += rounded((x, 8, TOP_DECK_Z - 0.9), TOP_LOCATOR_WIDTH, 14, 2.2, 0.6)
    for x, y in TOP_MOUNTS:
        rim -= bd.Pos(x, y, mid) * bd.Cylinder(1.7, TOP_DECK_THICKNESS + 2)
        rim -= bd.Pos(x, y, TOP_DECK_Z + TOP_DECK_THICKNESS - 0.85) * bd.Cylinder(2.9, 2.5)
    if cutaway:
        rim -= box((50, 0, mid), (100, SHELL_DEPTH + 2, TOP_DECK_THICKNESS + 5))
    opening_x = (TRAY_X[0] + TRAY_X[-1]) / 2
    rim -= rounded((opening_x, TRAY_Y, mid), TOP_OPENING_WIDTH, TOP_OPENING_DEPTH,
                   TOP_DECK_THICKNESS + 2, 3.2)
    return part(rim, "top-deck", TOP)


def carrier(index, x, lift):
    bottom = BAY_FLOOR + lift
    head_z = 173.5 + lift
    head = rounded((x, TRAY_Y, head_z), 17, 80, 17, 2.6)
    pocket_z = head_z + 8.2
    head -= rounded((x, TRAY_Y - 2, pocket_z), 11.3, 62, 2, 2)
    drive = rounded((x, TRAY_Y, bottom + DRIVE_LENGTH / 2), DRIVE_THICKNESS, DRIVE_WIDTH, DRIVE_LENGTH, 1.4)
    mount_x = x - 0.5
    screws = []
    for side in (-1, 1):
        y = TRAY_Y + side * TRAY_GUIDE_HALF_DEPTH
        rail = box((x, y, bottom + 52), (TRAY_GUIDE_WIDTH, 2.8, 104))
        rail -= front_round(x, y, bottom + 52, 9.2, 64, 4, 2)
        for offset in DRIVE_MOUNT_OFFSETS:
            z = bottom + offset
            land_y = TRAY_Y + side * (DRIVE_WIDTH / 2 + 0.85)
            rail += front_round(mount_x, land_y, z, 6, 6, 1.7, 1.1)
            rail -= along_y(mount_x, y - side * 0.4, z, 3.3, 4.8)
            drive -= along_y(mount_x, TRAY_Y + side * (DRIVE_WIDTH / 2 - 1.05), z, 3.0, 2.4)
            screw_face = y + side * 1.4
            taper_rotation = bd.Rot(-90 * side, 0, 0)
            sink = bd.Pos(mount_x, screw_face - side * 0.6, z) * taper_rotation * bd.Cone(1.65, 2.85, 1.2)
            rail -= sink
            cap = bd.Pos(mount_x, screw_face - side * 0.65, z) * taper_rotation * bd.Cone(1.42, 2.72, 1.3)
            stem = along_y(mount_x, screw_face - side * 3.65, z, 2.84, 4.7)
            screws.append(part(cap + stem, f"drive-m3-{index}-{side}-{offset}", METAL))
        head += rail
    pieces = [part(head, f"tray-body-{index}", DARK)]
    pieces.append(part(drive, f"drive-envelope-{index}", METAL))
    handle = rounded((x, TRAY_Y + 5, head_z + 8.0), 9.4, 44, 1.6, 2)
    latch = rounded((x, TRAY_Y - 22, head_z + 8.0), 9.4, 6.5, 1.6, 1.5)
    pieces.append(part(handle, f"handle-{index}", FRAME))
    pieces.append(part(latch, f"latch-{index}", ORANGE))
    return [*pieces, *screws]


def guide_rails():
    frame = []
    for side in (-1, 1):
        y = TRAY_Y + side * TRAY_GUIDE_HALF_DEPTH
        channel = box((CAGE_X, y + side * 3.25, 114.15), (124, 2.3, 100.3))
        for x in (-52.95, -31.45, -9.95, 11.55, 33.05, 54.55):
            channel += box((x, y + side * 0.4, 113.15), (21.5 - GUIDE_GAP, 5.0, 98.3))
        stop_y = y + side * 0.7
        channel += box((CAGE_X, stop_y, 61.15), (124, 5.6, 4.5))
        channel += box((CAGE_X, y + side * 3.05, 64.1), (124, 3.1, 1.4))
        # 0.9 mm 横向总间隙。顶端以放宽的槽口导入现有导向槽。
        for x in TRAY_X:
            entry = bd.loft([
                bd.Pos(x, y, 158) * bd.Rectangle(GUIDE_GAP, 4.1),
                bd.Pos(x, y, 162.8) * bd.Rectangle(GUIDE_GAP + 2, 5.5),
            ])
            channel -= entry
            # 台阶自下横梁成形，沿用插座最高面作为试装基准。
            channel += box((x, y - side * 0.5, BAY_FLOOR - 0.8), (13, 3.4, 1.6))
        frame.append(channel)
    return frame


def drive_cage(cutaway):
    cage = rounded((CAGE_X, TRAY_Y, 113.65), 130, CAGE_DEPTH, 110.7, 3.5)
    cage -= rounded((CAGE_X, TRAY_Y, 113), 130 - 2 * CAGE_WALL,
                    CAGE_DEPTH - 2 * CAGE_WALL, 114, 2.2)
    cage = cage.fuse(*guide_rails())
    for side in (-1, 1):
        y = TRAY_Y + side * CAGE_DEPTH / 2
        for x in TRAY_X:
            cage -= peaked_window(x, y, 73, 163, 21.5 - WINDOW_RIB_WIDTH, 10)
            cage -= box((x, TRAY_Y + side * 39.5, 168.75), (17.5, 2, 8))
        side_window = bd.Rot(0, 0, 90) * peaked_window(TRAY_Y, 0, 64.8, 164, 60, 8)
        cage -= bd.Pos(CAGE_X + side * 65, 0, 0) * side_window
        # 两端短筋共用轮廓。45° 斜根连接盘笼壁。
        profile = bd.Plane.YZ * bd.Polygon(*(
            (TRAY_Y + side * offset, z) for offset, z in [
                (42.5, 161), (37.3, 161), (26.8, 171.5),
                (26.8, CAGE_DIVIDER_TOP_Z), (42.5, CAGE_DIVIDER_TOP_Z),
            ]
        ), align=None)
        divider = bd.extrude(profile, amount=CAGE_DIVIDER_WIDTH, dir=(1, 0, 0))
        cage = cage.fuse(*(bd.Pos((left + right - CAGE_DIVIDER_WIDTH) / 2, 0, 0) * divider
                           for left, right in zip(TRAY_X[:-1], TRAY_X[1:], strict=True)))
    for x, y in CAGE_MOUNTS:
        side = 1 if x > CAGE_X else -1
        tab = box((x - side * 0.7, y, 170.25), (7, 8, 2.5))
        tab -= bd.Pos(x, y, 170.25) * bd.Cylinder(1.7, 4)
        cage += tab
    if cutaway:
        cage -= box((64, 28, 122), (18, 97, 104))
    else:
        assert len(cage.solids()) == 1
    return part(cage, "integrated-drive-cage", "#75867e")


def cage_mounts(cutaway):
    pieces = []
    for index, (x, y) in enumerate(CAGE_MOUNTS, 1):
        if cutaway and x > 0:
            continue
        side = 1 if x > 0 else -1
        inner = abs(x) - 2.4
        outer = SHELL_WIDTH / 2 - SHELL_THICKNESS + 1.3
        profile = bd.Plane.XZ * bd.Polygon(
            (side * inner, 162), (side * outer, 162 - (outer - inner)),
            (side * outer, 169), (side * inner, 169), align=None,
        )
        boss = bd.extrude(bd.Pos(0, y - 4, 0) * profile, amount=8, dir=(0, 1, 0))
        boss -= bd.Pos(x, y, 161.5) * bd.Cylinder(1.35, 20)
        pieces.append(part(boss, f"cage-chassis-boss-{index}", FRAME))
    return pieces


def mount_screws(points, z, label, shaft_radius, shaft_height, head_radius):
    pieces = []
    for index, (x, y) in enumerate(points, 1):
        head = bd.Pos(x, y, z + 0.8) * bd.Cylinder(head_radius, 1.6)
        stem = bd.Pos(x, y, z - shaft_height / 2) * bd.Cylinder(shaft_radius, shaft_height)
        pieces.append(part(head + stem, f"{label}-{index}", METAL))
    return pieces


def tray_mount_hardware(cutaway, tray_removed):
    base_z = MAINBOARD_FLOOR_Z - FLOOR_THICKNESS
    pieces = []
    for index, (x, y) in enumerate(TRAY_MOUNTS, 1):
        head_height = 1.6
        head = bd.Pos(x, y, base_z + head_height / 2) * bd.Cone(2.95, 1.3, head_height)
        stem = bd.Pos(x, y, base_z + (TRAY_SCREW_LENGTH + head_height) / 2) * bd.Cylinder(
            1.3, TRAY_SCREW_LENGTH - head_height)
        if not tray_removed:
            pieces.append(part(head + stem, f"mainboard-tray-m3-{index}", METAL))
        if cutaway and x > 0:
            continue
        center = bd.Pos(x, y, MAINBOARD_FLOOR_Z + TRAY_INSERT_LENGTH / 2)
        insert = center * (bd.Cylinder(TRAY_INSERT_DIAMETER / 2, TRAY_INSERT_LENGTH)
                           - bd.Cylinder(1.45, TRAY_INSERT_LENGTH + 1))
        pieces.append(part(insert, f"mainboard-tray-insert-{index}", BRASS))
    return pieces


def board_standoffs():
    pieces = []
    for index, (x, y) in enumerate(BOARD_HOLES, 1):
        hexagon = bd.RegularPolygon(STANDOFF_ACROSS_FLATS / (3 ** 0.5), 6)
        body = bd.extrude(bd.Pos(x, y, MAINBOARD_FLOOR_Z) * hexagon, amount=STANDOFF_HEIGHT)
        body -= bd.Pos(x, y, MAINBOARD_FLOOR_Z + STANDOFF_HEIGHT / 2) * bd.Cylinder(1.1, STANDOFF_HEIGHT + 1)
        pieces.append(part(body, f"brass-standoff-{index}", BRASS))
    return pieces


def electronics():
    pieces = [taco_v161().shape]
    module = box((*CPU_CENTER, 45.5), (55, 40, 3))
    spreader = box((*CPU_CENTER, 42), (57, 45, 4))
    pieces.append(part(module, "cm5-envelope", "#3c8b72"))
    pieces.append(part(spreader, "cm5-heatsink-base", "#bb8d54"))
    for offset in (-27, -24, 24, 27):
        fin = box((CPU_CENTER[0] + offset, CPU_CENTER[1], 37.9), (1.5, 45, 4.2))
        pieces.append(part(fin, f"cm5-heatsink-fin-{offset}", "#bb8d54"))
    # 出厂散热件使用名义包络。位置和外形待用实物回填。
    fan_z = 36
    frame = rounded((*CPU_CENTER, fan_z), 42, 42, 8, 4)
    frame -= bd.Pos(*CPU_CENTER, fan_z) * bd.Cylinder(18.7, 10)
    rotor = bd.Pos(*CPU_CENTER, fan_z) * fan_rotor(18.7, 4)
    pieces.extend((
        part(frame, "stock-fan-frame-envelope", DARK),
        part(rotor, "stock-fan-rotor-envelope", FRAME),
    ))
    return pieces


def fan_rotor(radius, hub_height):
    rotor = bd.Cylinder(radius * 0.3, hub_height)
    outline = ((0.26, 0), (0.52, -4), (0.94, 5), (0.91, 22), (0.57, 18), (0.30, 14))
    for index in range(7):
        angle = index * 360 / 7
        points = [
            (radius * scale * cos(radians(angle + degrees)), radius * scale * sin(radians(angle + degrees)))
            for scale, degrees in outline
        ]
        blade = bd.extrude(bd.Polygon(*points, align=None), amount=1.8, both=True)
        rotor += blade
    return rotor


def hdd_fan(size, placement):
    radius = size * 0.455
    frame = rounded((0, 0, 0), size, size, FAN_DEPTH, 4.5)
    frame -= bd.Cylinder(radius, FAN_DEPTH + 1)
    pitch = FAN_HOLE_PITCH[size]
    frame = through_holes(frame, pitch, pitch, FAN_HOLE)
    rotor = fan_rotor(radius, 10)
    return [
        part(placement * frame, "hdd-fan-frame", DARK),
        placement * fan_adapter(size),
        part(placement * rotor, "hdd-fan-rotor", DARK),
        *fan_fasteners(size, placement),
    ]


def fan_adapter(size):
    plate_front = -FAN_DEPTH / 2 - FAN_ADAPTER_THICKNESS
    plate_z = plate_front + FAN_ADAPTER_THICKNESS / 2
    adapter = rounded((0, 0, plate_z), 137, 119.6, FAN_ADAPTER_THICKNESS, 5)
    adapter -= bd.Pos(0, 0, plate_z) * bd.Cylinder(size * 0.455, 4)
    pitch = FAN_HOLE_PITCH[size]
    adapter = through_holes(adapter, pitch, pitch, FAN_HOLE, plate_z)
    fan_center = FRONT_FAN_Y + FAN_DEPTH / 2
    ear_y = UPPER_FAN_Z - FRONT_FAN_SEAT_Z - 0.9
    for x, y in FRONT_FAN_MOUNTS:
        hole_z = y - fan_center
        ear_back = hole_z + 3.3
        # 耳座与面板共用打印基面。螺孔保留闭合孔壁。
        ear = front_round(x, ear_y, (plate_front + ear_back) / 2, 7.6,
                          ear_back - plate_front, 1.8, 0.8)
        ear += box((x, ear_y, plate_z), (7.6, 1.8, FAN_ADAPTER_THICKNESS))
        adapter += ear - along_y(x, ear_y, hole_z, 3.4, 3)
    assert len(adapter.solids()) == 1
    return part(adapter, "hdd-fan-mount-plate", FRAME)


def fan_fasteners(size, placement):
    half_pitch = FAN_HOLE_PITCH[size] / 2
    front = -FAN_DEPTH / 2 - FAN_ADAPTER_THICKNESS
    back = FAN_DEPTH / 2
    pieces = []
    points = [(x, y) for x in (-half_pitch, half_pitch) for y in (-half_pitch, half_pitch)]
    for index, (x, y) in enumerate(points, 1):
        head = bd.Pos(x, y, front - FAN_SCREW_HEAD_HEIGHT / 2) * bd.Cylinder(3, FAN_SCREW_HEAD_HEIGHT)
        stem = bd.Pos(x, y, front + FAN_SCREW_LENGTH / 2) * bd.Cylinder(1.45, FAN_SCREW_LENGTH)
        washer = bd.Pos(x, y, back + FAN_WASHER_THICKNESS / 2) * bd.Cylinder(3.5, FAN_WASHER_THICKNESS)
        washer -= bd.Pos(x, y, back) * bd.Cylinder(1.6, 2)
        nut_z = back + FAN_WASHER_THICKNESS
        nut = bd.extrude(bd.Pos(x, y, nut_z) * bd.RegularPolygon(5.5 / sqrt(3), 6), amount=FAN_NUT_HEIGHT)
        nut -= bd.Pos(x, y, nut_z) * bd.Cylinder(1.55, 6)
        pieces.extend((part(placement * (head + stem), f"fan-body-m3-{index}", METAL),
                       part(placement * washer, f"fan-body-washer-{index}", METAL),
                       part(placement * nut, f"fan-body-nut-{index}", METAL)))
    return pieces


def assembly(cutaway, exploded=False, tray_drop=0, honeycomb=True):
    assert HDD_FAN in FAN_HOLE_PITCH
    tray_position = bd.Pos(0, 0, -tray_drop)
    pieces = [walls(cutaway)]
    pieces += [tray_position * piece for piece in [*mainboard_tray(), *board_standoffs(), *electronics()]]
    pieces += tray_mount_hardware(cutaway, tray_removed=bool(tray_drop))
    deck = top_deck(cutaway and not exploded)
    pieces.append(bd.Pos(0, 0, 295) * deck if exploded else deck)
    lid_mounts = tuple((x, y) for x, y in TOP_MOUNTS if not cutaway or exploded or x < 0)
    lid_screws = mount_screws(lid_mounts, TOP_DECK_Z + TOP_DECK_THICKNESS - 2.1, "top-deck-m3", 1.3, 8, 2.6)
    pieces += [bd.Pos(0, 0, 301 if exploded else 0) * screw for screw in lid_screws]
    if not cutaway:
        pieces += rear_cover()
        pieces += [part(rear_grille_placement() * magnet, f"rear-{magnet.label}", METAL) for magnet in frame_magnets()]
    if not cutaway or exploded:
        pieces += [bd.Pos(0, -37 if exploded else 0, 0) * shape for shape in front_cover(honeycomb)]
    if not cutaway:
        pieces += frame_magnets()
    cage_lift = 141 if exploded else 0
    pieces.append(bd.Pos(0, 0, cage_lift) * drive_cage(cutaway and not exploded))
    cage_screws = mount_screws(CAGE_MOUNTS, 171.5, "cage-m3", 1.3, 7, 2.6)
    pieces += [bd.Pos(0, 0, cage_lift + (14 if exploded else 0)) * shape for shape in cage_screws]
    if not exploded and not tray_drop:
        for index, x in enumerate(TRAY_X, 1):
            lift = TRAY_LIFT if cutaway and index == 5 else 0
            pieces += carrier(index, x, lift)
    upper_placement = bd.Pos(0, FRONT_FAN_Y + FAN_DEPTH / 2, UPPER_FAN_Z) * bd.Rot(-90, 0, 0)
    pieces += hdd_fan(HDD_FAN, upper_placement)
    pieces += mount_screws(FRONT_FAN_MOUNTS, FRONT_FAN_SEAT_Z + 1.8, "front-fan-m3", 1.3, 5, 2.6)
    floor_datum = bd.Pos(0, 0, -GROUND_Z)
    return bd.Compound(children=[floor_datum * piece for piece in pieces], label="CyberMachine-R4")


@model
def r4_exterior():
    return assembly(cutaway=False)


@model
def r4_honeycomb_exterior():
    return assembly(cutaway=False, honeycomb=True)


@model
def r4_cutaway():
    return assembly(cutaway=True)


@model
def r4_service():
    return assembly(cutaway=True, exploded=True)


@model
def r4_mainboard_service():
    return assembly(cutaway=True, tray_drop=34)


def front_cover_for_print(honeycomb=False):
    cover = front_cover(honeycomb)[0]
    return bd.Rot(90, 0, 0) * bd.Pos(0, -FRONT_COVER_FACE_Y, -FRONT_COVER_Z) * cover


@model
def r4_magnetic_grille_print():
    return front_cover_for_print()


@model
def r4_honeycomb_grille_print():
    return front_cover_for_print(honeycomb=True)


@model
def r4_mainboard_tray_print():
    return bd.Pos(0, 0, FLOOR_THICKNESS - MAINBOARD_FLOOR_Z) * mainboard_tray()[0]


@model
def r4_shell_print():
    return bd.Pos(0, 0, -MAINBOARD_FLOOR_Z) * walls(False)


@model
def r4_top_deck_print():
    return bd.Pos(0, 0, TOP_DECK_Z + TOP_DECK_THICKNESS) * bd.Rot(180, 0, 0) * top_deck(False)


@model
def r4_fan_adapter_print():
    adapter = fan_adapter(HDD_FAN)
    return bd.Pos(0, 0, -adapter.bounding_box().min.Z) * adapter


@model
def r4_rigid_foot_print():
    return bd.Pos(0, 0, FOOT_BODY_HEIGHT) * bd.Rot(180, 0, 0) * foot_body()


@model
def r4_tpu_pad_print():
    return tpu_pad()

@model
def r4_cage_print():
    cage = drive_cage(False)
    return bd.Pos(0, 0, -cage.bounding_box().min.Z) * cage


@model
def r4_single_bay_check():
    # 从一体盘笼中间盘位截取导向、止挡和托架头让位槽。
    x = TRAY_X[2]
    cage = drive_cage(False)
    limits = cage.bounding_box()
    y = (limits.min.Y + limits.max.Y) / 2
    crop = box((x, y, limits.center().Z), (21.5, limits.size.Y, limits.size.Z))
    halves = (cage & crop).solids()
    bottom = limits.min.Z
    bridges = []
    for side in (-1, 1):
        bridges.append(box((x + side * 10, y, bottom + 2), (1.5, limits.size.Y, 4)))
    frame = halves[0].fuse(*halves[1:], *bridges)
    assert len(frame.solids()) == 1
    return part(bd.Pos(-x, -TRAY_Y, -frame.bounding_box().min.Z) * frame, "single-bay-fit-gauge", FRAME)


if __name__ == "__main__":
    for output in (
        r4_exterior, r4_honeycomb_exterior, r4_cutaway, r4_service, r4_mainboard_service,
        r4_magnetic_grille_print, r4_honeycomb_grille_print, r4_mainboard_tray_print,
        r4_shell_print, r4_top_deck_print, r4_fan_adapter_print,
        r4_rigid_foot_print, r4_tpu_pad_print, r4_cage_print, r4_single_bay_check,
    ):
        output()
