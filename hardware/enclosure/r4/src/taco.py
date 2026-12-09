"""[INPUT]: Radxa Taco V1.61 原厂 STEP 与对应 I/O 口面测量。
[OUTPUT]: R4 原厂主板姿态、四孔坐标和背部 I/O 插口截面。
[POS]: 承接原厂几何与 R4 机箱的坐标转换。机箱安装件不进入此模块。
[PROTOCOL]: Update this header on change, then check AGENTS.md
"""

from pathlib import Path

import build123d as bd
from cad import model


BOARD_STEP = Path(__file__).resolve().parents[4] / "references/radxa-taco/radxa_taco_3d_stp_v1.61.stp"
BOARD_Z = 52.0
BOARD_ORIGIN_Y = -15.0
BOARD_HOLES = ((-51.9, 44.8), (-59.1, -11.95), (33, 44.8), (47.45, -11.9))
SATA_X = (-43.0, -21.5, 0.0, 21.5, 43.0)
SATA_TOP = BOARD_Z + 12.2996841168

# 截面来自原厂端面，转入 R4 后保留竖向 USB-C。尺寸增加插口周边留量。
PORTS = (
    ("ethernet-1g", -53.235, 45.30, 18.2, 15.3, 0.8),
    ("ethernet-2.5g", -32.235, 45.30, 18.2, 15.3, 0.8),
    ("usb-a", -13.125, 43.61, 15.2, 16.7, 0.8),
    ("hdmi", 6.122, 48.52, 17.0, 7.65, 1.2),
    ("button", 20.650, 48.50, 4.4, 4.4, None),
    ("usb-c", 29.936, 47.40, 5.0, 11.0, 2.5),
    ("dc", 40.515, 46.65, 9.5, 9.5, None),
)


def port_profile(width, height, radius):
    if radius is None:
        return bd.Circle(width / 2)
    if radius == width / 2:
        return bd.SlotOverall(height, width, rotation=90)
    return bd.RectangleRounded(width, height, radius)


@model
def taco_v161():
    # 按原厂 STEP 的实体顺序标注 PCB、SATA 与 I/O，便于检查。
    source = bd.import_step(BOARD_STEP)
    solids = list(source.solids())
    assert len(solids) == 730
    placement = bd.Pos(0.1, BOARD_ORIGIN_Y, BOARD_Z) * bd.Rot(0, 0, 180)
    pieces = []
    for index, original in enumerate(solids):
        solid = placement * original
        solid.label = f"native-{index}"
        solid.color = "#285e4d" if index == 0 else "#a7b1b8" if index >= 698 else "#343b43"
        pieces.append(solid)

    # 原厂竖向 USB-C 为开放壳。按原始坐标包围盒保留该壳面。
    expected = (-31.67591344, -85.65, -9.07, -27.99591334, -71.65, 1.9)
    shells = []
    for shell in source.shells():
        bounds = shell.bounding_box()
        if all(abs(actual - value) < 1e-4 for actual, value in zip((*bounds.min, *bounds.max), expected)):
            native_shell = placement * shell
            native_shell.label = "native-usbc-shell"
            native_shell.color = "#a7b1b8"
            shells.append(native_shell)
    assert len(shells) == 1, "未识别原厂 USB-C 开放壳"
    return bd.Compound(children=[*pieces, *shells], label="Taco-V1.61")
