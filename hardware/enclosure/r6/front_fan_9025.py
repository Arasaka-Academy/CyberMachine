"""[INPUT]: R6 总成 STEP 与 92 × 92 × 25 mm 风扇规格。
[OUTPUT]: 9025 前底板的 STEP、STL、替换后总成 STEP 和几何验证报告。
[POS]: 复用 R6 固定界面，重做正面蜂窝与风扇安装孔。
[PROTOCOL]: Update this header on change, then check AGENTS.md
"""

import argparse
from dataclasses import replace
from itertools import product
import json
from math import hypot, pi
from pathlib import Path

import numpy as np

import design as r6

FAN_SIZE = (92.0, 92.0, 25.0)
FAN_PITCH = 82.5
FAN_APERTURE_RADIUS = 42.0
FAN_HOLE_RADIUS = 2.15
FAN_SPACER = 2.5
FAN_SCREW_LENGTH = 30.0
PANEL_INNER, PANEL_OUTER = 42.6, 46.1
VENT_APERTURE = 14.0
VENT_RINGS = 2
PREFIX = "CyberMachine-r6-9025-"


class FrontVent(r6.r5.Vent):
    @property
    def aperture(self):
        return VENT_APERTURE


def build_panel(original):
    front = replace(r6.panel_vents()[0][0], center_z=r6.FAN_CENTER_Z)
    filled = r6.blank_vents(original, ((front, front.center_z),))
    filled = r6.unite(filled, tuple(r6.fan_ports(r6.FAN_CENTER_Z, filling=True)))

    vent = FrontVent(front.name, front.normal_axis, front.wall, front.midpoint,
                     front.width, (), front.center_z, VENT_RINGS)
    cutters, area, rows = r6.r5.vent_cutters(vent)
    outlines = r6.r5.outline(vent.aperture)
    grille_radius = max(hypot(x + dx, z - front.center_z + dz)
                       for x, z, _ in r6.r5.vent_centers(vent)
                       for corner in outlines for dx, dz in corner)
    assert grille_radius < FAN_APERTURE_RADIUS
    bored, _ = r6.open_vents(filled, ((vent, vent.center_z),))

    centers = tuple((x, front.center_z + dz) for x, dz in
                    product((-FAN_PITCH / 2, FAN_PITCH / 2), repeat=2))
    pilot_radius = r6.r5.FAN_PILOT_RADIUS
    insert_radius = r6.r5.FAN_INSERT_RADIUS
    insert_depth = r6.r5.FAN_INSERT_DEPTH
    holes = []
    for x, z in centers:
        holes.extend((r6.r5.fan_cylinder(x, z, PANEL_INNER - 0.2, 3.9, pilot_radius),
                      r6.r5.fan_cylinder(x, z, PANEL_OUTER - insert_depth,
                                         insert_depth + 0.2, insert_radius)))
    panel = r6.cut(bored, holes)
    r6.validate_solid(panel, 1)
    assert np.allclose(r6.bounds(panel), r6.bounds(original), rtol=0, atol=1e-6)

    thickness = PANEL_OUTER - PANEL_INNER
    hole_volume = pi * (pilot_radius ** 2 * (thickness - insert_depth)
                        + insert_radius ** 2 * insert_depth)
    gauge_radius = 5.0
    for x, z in centers:
        land = r6.r5.fan_cylinder(x, z, PANEL_INNER, thickness, gauge_radius)
        assert abs(r6.volume(land) - r6.intersection(panel, land) - hole_volume) < 1e-5
    assert abs(r6.volume(bored) - r6.volume(panel) - 4 * hole_volume) < 1e-5

    # 装配量规检查风扇外框、四个垫柱和螺丝的前板净空。
    fan_face = PANEL_OUTER + FAN_SPACER
    fan_half = FAN_SIZE[0] / 2
    gauge = r6.box(-fan_half, fan_face, front.center_z - fan_half,
                   fan_half, fan_face + FAN_SIZE[2], front.center_z + fan_half)
    assert r6.intersection(gauge, panel) < 1e-5
    reach = FAN_SCREW_LENGTH - FAN_SIZE[2] - FAN_SPACER
    assert reach < insert_depth
    for x, z in centers:
        spacer_land = r6.r5.fan_cylinder(x, z, PANEL_OUTER, FAN_SPACER, 3.5)
        shank = r6.r5.fan_cylinder(x, z, PANEL_OUTER - reach, FAN_SCREW_LENGTH, 1.5)
        assert r6.intersection(spacer_land, panel) < 1e-5
        assert r6.intersection(shank, panel) < 1e-5

    report = {
        "fan_size_mm": FAN_SIZE,
        "fan_center_xz_mm": [0, front.center_z],
        "fan_hole_pitch_mm": FAN_PITCH,
        "fan_mount_centers_xz_mm": centers,
        "nominal_fan_pass_hole_mm": 2 * FAN_HOLE_RADIUS,
        "panel_thickness_mm": round(thickness, 2),
        "panel_insert_bore_mm": [2 * insert_radius, insert_depth],
        "screw_length_mm": FAN_SCREW_LENGTH,
        "spacer_mm": FAN_SPACER,
        "screw_engagement_mm": reach,
        "screw_tip_to_panel_inner_face_mm": round(thickness - reach, 2),
        "grille_holes": len(cutters),
        "grille_rows": rows,
        "grille_open_area_mm2": round(area, 2),
        "grille_max_radius_mm": round(grille_radius, 2),
        "grille_reference_aperture_diameter_mm": 2 * FAN_APERTURE_RADIUS,
        "grille_web_mm": r6.r5.WEB,
    }
    return panel, report


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--source", type=Path,
                        default=Path(__file__).with_name(r6.PREFIX + "tray-enclosure.step"))
    parser.add_argument("--output", type=Path, default=r6.ROOT / "outputs/r6/9025")
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    reader = r6.read_step(args.source)
    assert reader.NbShapes() == 21
    parts = [reader.Shape(index) for index in range(1, reader.NbShapes() + 1)]
    panel, report = build_panel(parts[1])
    for fixed in (*parts[:1], *parts[2:]):
        assert r6.intersection(panel, fixed) < 1e-5
    r6.verify_foot_mounts(panel, [
        ("foot", part) for part in parts[3:11]
    ])
    r6.verify_upper_front_mounts(parts[0], panel, parts[2])
    parts[1] = panel
    r6.export_step(args.output / (PREFIX + "front-base.step"), [panel])
    r6.export_step(args.output / (PREFIX + "tray-enclosure.step"), parts)
    report["mesh"] = r6.export_mesh(args.output / (PREFIX + "front-base.stl"),
                                    r6.print_pose(panel, -pi / 2))
    r6.export_mesh(args.output / "front-base-assembly.stl", panel)
    (args.output / "fan-9025-verification.json").write_text(json.dumps(report, indent=2) + "\n")


if __name__ == "__main__":
    main()
