"""[INPUT]: 圆角边界、蜂窝孔径、孔间筋和边距。
[OUTPUT]: 完整落在边界内的六边孔中心点。
[POS]: 前后磁吸罩和蜂窝底托共用的二维排布。
[PROTOCOL]: Update this header on change, then check AGENTS.md
"""

from math import ceil, cos, hypot, radians, sin, sqrt


def honeycomb_centers(width, height, corner_radius, aperture, web, border, row_offset=0):
    pitch = aperture + web
    row_pitch = pitch * sqrt(3) / 2
    radius = aperture / sqrt(3)
    inset_radius = corner_radius - border
    corner_x = width / 2 - corner_radius
    corner_y = height / 2 - corner_radius
    vertices = tuple(
        (radius * cos(radians(30 + 60 * point)), radius * sin(radians(30 + 60 * point)))
        for point in range(6)
    )
    rows = ceil(height / (2 * row_pitch))
    columns = ceil(width / (2 * pitch))
    centers = []
    for row in range(-rows, rows + 1):
        y = (row + row_offset) * row_pitch
        for column in range(-columns, columns + 1):
            x = (column + (row % 2) / 2) * pitch
            # 只保留完全落在圆角边界内的六边形。
            if all(hypot(max(0, abs(x + dx) - corner_x), max(0, abs(y + dy) - corner_y)) <= inset_radius
                   for dx, dy in vertices):
                centers.append((x, y))
    return centers
