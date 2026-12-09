"""[INPUT]: R7 OLED 装配基准和按商品图估算的 PCB 孔距。
[OUTPUT]: 6 mm 沉头 OLED 前盖、蜂窝外口倒角、总成 STEP、试配 3MF 和装配量规检查。
[POS]: 沿用横放螺丝框体。屏幕背装，通风区对准五仓盘笼。
[PROTOCOL]: Update this header on change, then check AGENTS.md
"""

import argparse
from dataclasses import replace
from itertools import product
import json
from math import cos, pi, sin, sqrt
from pathlib import Path

from OCP.BRepPrimAPI import BRepPrimAPI_MakeCone
from OCP.gp import gp_Ax2, gp_Dir, gp_Pnt

import horizontal_oled as oled
from horizontal_oled import h, box, cut, intersection, r5, rect, volume, z_bore

PREFIX = "CyberMachine-r7-horizontal-oled-direct-"
PHOTO_PITCH = (41.4, 29.4)
PCB_BORE_RADIUS = 1.15
SUPPORT_RADIUS = 2.55
PILOT_RADIUS = 0.825
PILOT_DEPTH = 2.7
SCREW_RADIUS = 1.0
SCREW_LENGTH = 4.0
HEAD_RADIUS = 1.9
HEAD_HEIGHT = 1.6
GLASS_SIZE = (37.0, 33.4)
GLASS_POCKET = (37.8, 35.0)
SCREEN_SETBACK = 0.95
GLASS_FACE = oled.GLASS_FACE - SCREEN_SETBACK
PCB_FRONT = oled.PCB_FRONT - SCREEN_SETBACK
PCB_BACK = PCB_FRONT - oled.PCB_THICKNESS
VENT_COLUMNS = 11
VENT = replace(h.BOTTOM_VENT, name="oled-cage-vent", normal_axis=2, wall=(h.FACE, h.DEPTH),
               center_z=(h.base.CAGE_REAR + h.base.CAGE_FRONT) / 2)


def cage_vent():
    pitch = sqrt(3) * VENT.aperture / 2 + r5.WEB
    centers = []
    for column in range(-(VENT_COLUMNS // 2), VENT_COLUMNS // 2 + 1):
        count = 6 - column % 2
        x = column * sqrt(3) * pitch / 2
        for row in range(count):
            y = VENT.center_z + (row - (count - 1) / 2) * pitch
            centers.append((x, y, column + VENT_COLUMNS // 2))
    return h.beveled_vent_cutters(VENT, centers=centers)


def make_panel(pcb_x, pcb_y, holes, vents):
    seat_top = GLASS_FACE + oled.GLASS_FACE_CLEARANCE
    window = rect(0, oled.SCREEN_Y, oled.WINDOW, oled.WINDOW, GLASS_FACE - 0.2, h.DEPTH + 0.2)
    pocket_back = min(h.FACE, PCB_FRONT) - 0.2
    glass = rect(0, oled.SCREEN_Y, *GLASS_POCKET, pocket_back, seat_top)
    # 排线端中间让位，四角保留 PCB 安装座。
    flex = box(pcb_x + 16, pcb_y - 8, pocket_back, pcb_x + 24, pcb_y + 8, seat_top)
    pocket = rect(pcb_x, pcb_y, *(side + 2 * oled.PCB_CLEARANCE for side in oled.PCB_SIZE),
                  pocket_back, PCB_FRONT + 0.4)
    seats = [z_bore(x, y, PCB_FRONT, SUPPORT_RADIUS, 0.5) for x, y in holes]
    pilots = [z_bore(x, y, PCB_FRONT - 0.1, PILOT_RADIUS, PILOT_DEPTH + 0.1) for x, y in holes]
    blank = h.make_lid(vents, countersunk=True)
    plug_relief = box(pcb_x - 24.8, pcb_y - 7.3, pocket_back,
                      pcb_x - 16.7, pcb_y + 7.3, PCB_BACK + 0.3)
    return cut(h.unite(blank, seats), (window, glass, flex, plug_relief, cut(pocket, seats), *pilots))


def screen_gauges(pcb_x, pcb_y, holes):
    board = rect(pcb_x, pcb_y, *oled.PCB_SIZE, PCB_BACK, PCB_FRONT)
    bores = [z_bore(x, y, PCB_BACK - 0.1, PCB_BORE_RADIUS, oled.PCB_THICKNESS + 0.2) for x, y in holes]
    glass = rect(0, oled.SCREEN_Y, *GLASS_SIZE, PCB_FRONT, GLASS_FACE)
    active = rect(0, oled.SCREEN_Y, oled.ACTIVE_AREA, oled.ACTIVE_AREA,
                  GLASS_FACE - 0.05, GLASS_FACE)
    return cut(board, bores), cut(glass, (active,)), active


def mount_gauges(panel, board, holes):
    assert PILOT_DEPTH > SCREW_LENGTH - oled.PCB_THICKNESS > 0
    screws = []
    for x, y in holes:
        # 校核螺钉头下的 PCB 接触环与螺丝座承压面。
        top_land = cut(z_bore(x, y, PCB_BACK, HEAD_RADIUS, 0.1),
                       (z_bore(x, y, PCB_BACK - 0.1, PCB_BORE_RADIUS, 0.3),))
        seat_land = cut(z_bore(x, y, PCB_FRONT, 1.6, 0.2),
                        (z_bore(x, y, PCB_FRONT - 0.1, PILOT_RADIUS, 0.4),))
        assert abs(intersection(board, top_land) - volume(top_land)) < 1e-6, (x, y)
        assert abs(intersection(panel, seat_land) - volume(seat_land)) < 1e-6, (x, y)
        pilot_floor = PCB_FRONT + PILOT_DEPTH
        assert abs(intersection(panel, z_bore(x, y, pilot_floor, PILOT_RADIUS, h.DEPTH - pilot_floor))
                   - pi * PILOT_RADIUS ** 2 * (h.DEPTH - pilot_floor)) < 1e-6, (x, y)
        head = z_bore(x, y, PCB_BACK - HEAD_HEIGHT, HEAD_RADIUS, HEAD_HEIGHT)
        shaft = z_bore(x, y, PCB_BACK, SCREW_RADIUS, oled.PCB_THICKNESS)
        screw = h.unite(head, (shaft,))
        # 自攻啮合段进入塑料，干涉校核只使用螺丝的外露部分。
        thread_core = z_bore(x, y, PCB_FRONT, PILOT_RADIUS, SCREW_LENGTH - oled.PCB_THICKNESS)
        screws.append(h.unite(screw, (thread_core,)))
    return screws


def verify_case_screws(parts, lid):
    seat_radius = h.base.COUNTERSINK_RADIUS
    head_radius = h.base.SCREW_HEAD_RADIUS
    top = h.DEPTH - (seat_radius - head_radius)
    tip = top - h.SCREW_LENGTH
    insert_front = h.FACE - h.INSERT_RECESS
    insert_back = insert_front - h.base.INSERT_LENGTH
    engagement = insert_front - max(tip, insert_back)
    assert engagement >= 3.5
    assert tip > h.FACE - h.TIP_RELIEF_DEPTH
    shell, panel = parts[0], h.oriented(lid)
    seat_depth = seat_radius - h.SCREW_CLEARANCE_RADIUS
    head_height = head_radius - h.SCREW_RADIUS
    screws = []
    for (x, y), insert in zip(h.FRONT_MOUNTS, parts[17:21], strict=True):
        axis = gp_Ax2(gp_Pnt(x, y, top), gp_Dir(*h.NEG_Z))
        head = BRepPrimAPI_MakeCone(axis, head_radius, h.SCREW_RADIUS, head_height).Shape()
        shaft = z_bore(x, y, tip, h.SCREW_RADIUS, top - head_height - tip)
        hex_radius = 2.0 / sqrt(3)
        points = [(x + hex_radius * cos(i * pi / 3), y + hex_radius * sin(i * pi / 3), top - 1.0)
                  for i in range(6)]
        screw = cut(h.unite(head, (shaft,)), (h.prism(points, (0, 0, 1.1)),))
        screw = h.oriented(screw)
        h.r6.validate_solid(screw, 1)
        assert max(intersection(screw, part) for part in (shell, panel, insert)) < 1e-5
        bearing = cut(z_bore(x, y, h.FACE, seat_radius, h.END_THICKNESS - seat_depth),
                      (z_bore(x, y, h.FACE - 0.1, h.SCREW_CLEARANCE_RADIUS, h.END_THICKNESS + 0.2),))
        assert abs(intersection(bearing, lid) - volume(bearing)) < 1e-5
        screws.append(screw)
    parts[13:17] = screws
    return {
        "case_screw": "M3 × 10, 90° countersunk, nominal Ø6.0 mm head",
        "case_screw_count": len(screws),
        "case_screw_pitch_mm": h.FRONT_MOUNT_PITCH,
        "case_screw_through_diameter_mm": h.SCREW_CLEARANCE_RADIUS * 2,
        "case_screw_countersink_diameter_mm": seat_radius * 2,
        "case_screw_head_setback_mm": round(h.DEPTH - top, 2),
        "case_screw_thread_overlap_mm": round(engagement, 2),
    }


def verify_vent_and_window(parts, lid, vents, open_area, columns):
    cage_low, cage_high = h.bounds(parts[2])
    vent_bounds = [h.bounds(h.oriented(vent)) for vent in vents]
    low_x = min(low[0] for low, _ in vent_bounds)
    high_x = max(high[0] for _, high in vent_bounds)
    low_z = min(low[2] for low, _ in vent_bounds)
    high_z = max(high[2] for _, high in vent_bounds)
    assert cage_low[0] < low_x < high_x < cage_high[0]
    assert cage_low[2] < low_z < high_z < cage_high[2]
    assert all(intersection(vent, lid) < 1e-5 for vent in vents)
    pocket_top = GLASS_FACE + oled.GLASS_FACE_CLEARANCE
    lip = cut(rect(0, oled.SCREEN_Y, *GLASS_POCKET, pocket_top, h.DEPTH),
              (rect(0, oled.SCREEN_Y, oled.WINDOW, oled.WINDOW, pocket_top - 0.1, h.DEPTH + 0.1),))
    # 外侧窗边保留整圈承力面。
    assert abs(intersection(lip, lid) - volume(lip)) < 1e-5
    return {
        "window_lip_thickness_mm": round(h.DEPTH - pocket_top, 2),
        "front_honeycomb_holes": len(vents),
        "front_honeycomb_column_counts": columns,
        "front_honeycomb_corner_to_corner_mm": VENT.aperture,
        "front_honeycomb_web_mm": r5.WEB,
        "front_honeycomb_exterior_chamfer_mm": h.VENT_CHAMFER,
        "front_honeycomb_outer_min_web_mm": h.verify_vent_web(vents),
        "front_honeycomb_bounds_width_height_mm": [round(high_x - low_x, 2), round(high_z - low_z, 2)],
        "front_honeycomb_open_area_mm2": round(open_area, 1),
    }


def main():
    parser = argparse.ArgumentParser(description="生成 R7 OLED 四颗 M2 螺丝试配前盖")
    parser.add_argument("--output", type=Path, default=h.base.ROOT / "outputs/r7-horizontal-oled-direct")
    parser.add_argument("--hole-pitch", type=float, nargs=2, metavar=("WIDTH", "HEIGHT"))
    parser.add_argument("--pcb-offset-x", type=float, default=0.0)
    parser.add_argument("--pcb-offset-height", type=float, default=0.0)
    parser.add_argument("--slice", action="store_true")
    args = parser.parse_args()
    output = args.output.resolve()
    output.mkdir(parents=True, exist_ok=True)
    x, y = args.pcb_offset_x, oled.SCREEN_Y - args.pcb_offset_height
    pitch_x, pitch_y = args.hole_pitch or PHOTO_PITCH
    holes = [(x + sx * pitch_x / 2, y + sy * pitch_y / 2) for sx, sy in product((-1, 1), repeat=2)]
    parts = oled.baseline_shapes()
    vent_geometry = cage_vent()
    lid = make_panel(x, y, holes, vent_geometry[0])
    board, glass, active = screen_gauges(x, y, holes)
    screws = mount_gauges(lid, board, holes)
    module_parts = [board, glass, active, *screws]
    fasteners = verify_case_screws(parts, lid)
    report = oled.verify_assembly(parts, lid, module_parts, glass, x, y,
                                  screen_setback=SCREEN_SETBACK, minimum_clearance=1.2)
    report.pop("removed_front_open_area_mm2")
    report.update(fasteners)
    report.update(verify_vent_and_window(parts, lid, *vent_geometry))
    report.update(
        pcb_hole_pitch_mm=[pitch_x, pitch_y],
        pcb_hole_pitch_source="CLI override" if args.hole_pitch else "Perspective estimate from the four-pin module photo",
        pcb_hole_gauge_diameter_mm=PCB_BORE_RADIUS * 2,
        screw="M2 × 4",
        screw_count=len(holes),
        screw_engagement_mm=round(SCREW_LENGTH - oled.PCB_THICKNESS, 2),
        blind_pilot_mm=[PILOT_RADIUS * 2, PILOT_DEPTH],
        pilot_floor_skin_mm=round(h.DEPTH - PCB_FRONT - PILOT_DEPTH, 2),
        glass_max_pocket_mm=GLASS_POCKET,
    )
    report["mesh"] = r5.export_mesh(output / (PREFIX + "lid.stl"), r5.print_pose(lid, pi))
    parts[1] = h.oriented(lid)
    r5.export_step(output / (PREFIX + "assembly.step"), parts + [h.oriented(part) for part in module_parts])
    if args.slice:
        report["slice"] = oled.package(output, PREFIX, direct=True)
    (output / "verification.json").write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n")


if __name__ == "__main__":
    main()
