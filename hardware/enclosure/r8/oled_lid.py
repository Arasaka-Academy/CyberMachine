"""[INPUT]: R8 盖板接口、前后壁蜂窝截面及 R7 OLED 试配尺寸。
[OUTPUT]: OLED 蜂窝盖板的打印模型、合盖总成和屏幕量规视图。
[POS]: 安装 1.5 英寸 SH1107 模组。沿用 R8 壳体的四角沉头接口。
[PROTOCOL]: Update this header on change, then check AGENTS.md
"""

from itertools import product
from math import sqrt

import build123d as bd
from cad import model

import design as r8


DRIVE_EDGE = 33.35
FAN_EDGE = r8.FAN_SEAT - 25
SCREEN_Y = (DRIVE_EDGE + FAN_EDGE) / 2
GLASS_FACE = r8.TOP_Z - 1.75
PCB_FRONT = GLASS_FACE - 2.3
PCB_BACK = PCB_FRONT - 1.6
WINDOW = 28.2
PCB_POCKET = (47.0, 35.0)
GLASS_POCKET = (37.8, 35.0)
SCREW_CENTERS = tuple(product((-20.7, 20.7), (SCREEN_Y - 14.7, SCREEN_Y + 14.7)))
VENT_APERTURE = 12.0
VENT_CENTER_Y = (DRIVE_EDGE - 36.5) / 2


def rectangle(x, y, width, length, low, high):
    return r8.box(x - width / 2, y - length / 2, low,
                  x + width / 2, y + length / 2, high)


def lid_vents():
    # 11 列交错，蜂窝开口朝向盖板外侧。
    pitch = VENT_APERTURE * sqrt(3) / 2 + r8.HEX_WEB
    cutter, = r8.honeycomb(VENT_APERTURE, 0, r8.PLATE, (0, 0, 0))
    cutter = cutter.rotate(bd.Axis.X, 180)
    cutters = []
    for column in range(-5, 6):
        rows = 5 - column % 2
        x = column * sqrt(3) * pitch / 2
        for row in range(rows):
            y = VENT_CENTER_Y + (row - (rows - 1) / 2) * pitch
            cutters.append(cutter.translate((x, y, r8.TOP_Z)))
    return cutters


def lid_orientation(lid):
    # 外面贴板，翻转后 PCB 槽及盲孔朝上。变换两次回到装配坐标。
    return lid.rotate(bd.Axis.X, 180).translate((0, r8.REAR + r8.FRONT, r8.TOP_Z))


@model
def r8_oled_lid():
    blank = r8.r8_lid().shape.translate((0, 0, r8.JOINT_Z))
    mouth = rectangle(0, SCREEN_Y, WINDOW, WINDOW, GLASS_FACE - 0.2, r8.TOP_Z + 0.2)
    seat_floor = GLASS_FACE + 0.25
    pocket_back = r8.JOINT_Z - 0.2
    glass = rectangle(0, SCREEN_Y, *GLASS_POCKET, pocket_back, seat_floor)
    pcb = rectangle(0, SCREEN_Y, *PCB_POCKET, pocket_back, PCB_FRONT + 0.4)
    seats = [r8.hole(x, y, PCB_FRONT, 2.55, 0.5) for x, y in SCREW_CENTERS]
    pilots = [r8.hole(x, y, PCB_FRONT - 0.1, 0.825, 2.8) for x, y in SCREW_CENTERS]
    flex = r8.box(16, SCREEN_Y - 8, pocket_back, 24, SCREEN_Y + 8, seat_floor)
    lid = blank.cut(mouth, glass, pcb.cut(*seats), flex, *pilots, *lid_vents())
    assert lid.is_valid and len(lid.solids()) == 1
    result = lid_orientation(lid)
    result.label, result.color = "R8 OLED honeycomb lid", "#61748c"
    return result


def installed_lid():
    lid = lid_orientation(r8_oled_lid().shape)
    lid.label, lid.color = "R8 OLED honeycomb lid", "#61748c"
    return lid


def screen_gauges():
    pcb = rectangle(0, SCREEN_Y, 46, 34, PCB_BACK, PCB_FRONT)
    holes = [r8.hole(x, y, PCB_BACK - 0.1, 1.15, 1.8) for x, y in SCREW_CENTERS]
    pcb = pcb.cut(*holes)
    glass = rectangle(0, SCREEN_Y, 37, 33.4, PCB_FRONT, GLASS_FACE)
    active = rectangle(0, SCREEN_Y, 26.86, 26.86, GLASS_FACE - 0.05, GLASS_FACE)
    glass = glass.cut(active)
    pcb.label, pcb.color = "OLED PCB gauge", "#38645d"
    glass.label, glass.color = "OLED glass gauge", "#17212e"
    active.label, active.color = "OLED active area", "#528caa"
    return pcb, glass, active


@model
def r8_oled_enclosure():
    assembly = bd.Compound(children=[r8.r8_shell().shape, installed_lid(), *r8.installed_feet()])
    assembly.label = "CyberMachine R8 with OLED honeycomb lid"
    return assembly


@model
def r8_oled_fit():
    assembly = bd.Compound(children=[
        r8.r8_shell().shape, installed_lid(), *screen_gauges(),
        r8.fan_gauge(), *r8.drive_gauges(),
    ])
    assembly.label = "R8 OLED installation"
    return assembly


if __name__ == "__main__":
    r8_oled_enclosure()
    r8_oled_fit()
