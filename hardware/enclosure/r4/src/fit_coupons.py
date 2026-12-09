"""[INPUT]: R4 一体外壳和后 I/O 基准。
[OUTPUT]: 保留 HDMI、USB-C 和 DC 凹口的直立试配件。
[POS]: 从正式外壳截取试配件，复用正式打印方向。
[PROTOCOL]: Update this header on change, then check AGENTS.md
"""

import build123d as bd
from cad import model

from concept import MAINBOARD_FLOOR_Z, REAR_IO_INNER_Y, SHELL, SHELL_DEPTH, box, part, walls


@model
def r4_rear_io_fit_check():
    left, right = -4, 53
    bottom, top = MAINBOARD_FLOOR_Z, 58
    # 截取三组接口及其外侧凹口。保留外壳的原始层向。
    outside = SHELL_DEPTH / 2 + 1
    crop = box(
        ((left + right) / 2, (REAR_IO_INNER_Y + outside) / 2, (bottom + top) / 2),
        (right - left, outside - REAR_IO_INNER_Y, top - bottom),
    )
    coupon, = (walls(False) & crop).solids()
    bounds = coupon.bounding_box()
    center = bounds.center()
    printable = bd.Pos(-center.X, -center.Y, -bounds.min.Z) * coupon
    return part(printable, "rear-io-fit-check", SHELL)


if __name__ == "__main__":
    r4_rear_io_fit_check()
