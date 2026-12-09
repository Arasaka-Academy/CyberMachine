"""[INPUT]: 横放 OLED 沉头版总成、Taco V1.61 STEP 和实测托架止挡基准。
[OUTPUT]: SATA 试配盘笼、可固定的首仓试件、总成和干涉记录。
[POS]: 在横放版盘笼基准上调整止挡与锁槽。装入既有框体后用于实物试配。
[PROTOCOL]: Update this header on change, then check AGENTS.md
"""

import argparse
from hashlib import sha256
import json
from math import pi
from pathlib import Path

from OCP.BRepAlgoAPI import BRepAlgoAPI_Common
from OCP.BRepExtrema import BRepExtrema_DistShapeShape

import horizontal as h
from design import bounds, box, cut, intersection, r5, r6, translated, volume


PREFIX = "CyberMachine-r7-sata-trial-"
BASELINE = Path(__file__).resolve().parent / "horizontal-oled-direct/CyberMachine-r7-horizontal-oled-direct-assembly.step"
SOCKET_BODY_ENTRY = 37.599734
SOCKET_SLOT_DEPTH = 4.0
DEFAULT_TRAVEL = 6.5


def distance(first, second):
    result = BRepExtrema_DistShapeShape(first, second)
    assert result.IsDone()
    return float(result.Value())


def common(first, second):
    result = BRepAlgoAPI_Common(first, second)
    assert result.IsDone()
    return result.Shape()


def make_cage(travel):
    outline = h.chamfered_body(h.CAGE_PROFILE, h.CAGE_CHAMFER, h.base.CAGE_BOTTOM, h.base.CAGE_TOP)
    cavity = h.chamfered_body(h.CAGE_INNER_PROFILE, h.CAGE_INNER_CHAMFER,
                              h.base.CAGE_BOTTOM - 0.2, h.base.CAGE_TOP + 0.2)
    return h.base.make_cage(lid_tabs=False, cage_mounts=h.CAGE_MOUNTS,
                            blank=cut(outline, (cavity,)), tray_travel=travel)


def check_fit(parts, cage, first, travel):
    shell, lid, original_cage, bottom_fan, rear_fan = parts[:5]
    _, board_solids, usb = h.base.taco.board_geometry(h.base.OFFSET)
    board_components = [h.oriented(part) for part in board_solids]
    board_usb = h.oriented(usb)
    installed_cage = h.oriented(cage)
    assert max(intersection(installed_cage, fixed)
               for fixed in (shell, lid, bottom_fan, rear_fan, *board_components)) < 1e-5
    assert r5.surface_area(common(installed_cage, board_usb)) < 1e-5
    # 按旧壳的盘笼安装方向拉出。仅延伸段进入旧盘笼深度以外。
    extension = common(installed_cage, box(-80, 25, 0, 80, h.base.CAGE_BOTTOM, 152))
    clearances = {
        "extension_to_board_mm": round(min(distance(extension, p) for p in board_components), 3),
        "extension_to_shell_mm": round(distance(extension, shell), 3),
        "extension_to_bottom_fan_mm": round(distance(extension, bottom_fan), 3),
    }
    # 用延伸段的五对投影检查装入时的整段路径。
    for x in h.base.SLOTS:
        for z0, z1 in ((59, 70), (136, 147)):
            clipped = common(extension, box(x - 10.2, 25, z0, x + 10.2, 40.01, z1))
            a, b = bounds(clipped)
            sweep = box(*a, b[0], h.DEPTH + 1, b[2])
            assert max(intersection(sweep, fixed) for fixed in (shell, bottom_fan)) < 1e-5
    # 用输出中的正式框体、盘笼和紧固件验证既有的八处连接。
    for mount, screw, insert in zip(h.CAGE_MOUNTS, parts[31:39], parts[39:47], strict=True):
        assert max(intersection(installed_cage, insert), intersection(installed_cage, screw)) < 1e-5, mount
    assert abs(volume(common(installed_cage, original_cage))) > 0
    h.base.check_latches(cage, cage, first, tray_travel=travel)

    bays = []
    candidate_trays = []
    for i in range(len(h.base.SLOTS)):
        tray = h.oriented(translated(r6.tray_pieces(i)[0], *h.base.OFFSET))
        seated = translated(tray, y=-travel)
        assert intersection(seated, installed_cage) < 1e-5, i
        assert intersection(translated(seated, y=-0.1), installed_cage) > 1, i
        assert intersection(seated, lid) < 1e-5, i
        for rail in r6.sweep_profiles(i)[:2] + r6.sweep_profiles(i)[3:]:
            a, b = bounds(h.oriented(translated(rail, *h.base.OFFSET)))
            sweep = box(a[0], a[1] - travel, a[2], b[0], h.DEPTH + 1, b[2])
            fixed = (installed_cage, shell, bottom_fan, *board_components)
            touching = (p for p in fixed if bounds(p)[1, 1] >= a[1] - travel)
            assert max(intersection(sweep, p) for p in touching) < 1e-5, i
        stop = bounds(tray)[0, 1] - travel
        bays.append({
            "bay": i + 1,
            "guide_stop_y_mm": round(float(stop), 6),
            "assumed_tip_depth_from_socket_entry_mm": round(float(SOCKET_BODY_ENTRY - stop), 6),
            "front_cover_clearance_to_tray_gauge_mm": round(distance(lid, seated), 3),
        })
        candidate_trays.append(seated)
    return clearances, bays, candidate_trays


def main():
    parser = argparse.ArgumentParser(description="生成 R7 横放 SATA 盲插试配盘笼")
    parser.add_argument("--travel", type=float, default=DEFAULT_TRAVEL, help="相对原止挡增加的插入行程，单位 mm")
    parser.add_argument("--output", type=Path, default=h.base.ROOT / "outputs/r7-sata-trial")
    args = parser.parse_args()
    if not 4.21 <= args.travel <= 7.5:
        parser.error("试配行程须在 4.21–7.50 mm 内，以保留插槽底部余量")
    reader = r6.read_step(BASELINE)
    parts = [reader.Shape(i) for i in range(1, reader.NbShapes() + 1)]
    assert len(parts) == 54
    cage = make_cage(args.travel)
    first = common(cage, box(h.base.CAGE_LEFT - 1, h.base.CAGE_REAR - 1,
                              h.base.STOP_Z - args.travel - 3,
                              h.base.DIVIDERS[0] + h.base.DIVIDER / 2 + 0.05,
                              h.base.CAGE_FRONT + 1, h.base.CAGE_TOP + 1))
    for part in (cage, first):
        r6.validate_solid(part, 1)
    print("检查五仓导轨、可固定首仓试件和原厂主板净空", flush=True)
    clearances, bays, trays = check_fit(parts, cage, first, args.travel)
    args.output.mkdir(parents=True, exist_ok=True)
    r5.export_step(args.output / f"{PREFIX}cage.step", [h.oriented(cage)])
    # 输出托架外形量规。硬盘插片仍以实物测量。
    parts[2] = h.oriented(cage)
    parts[21:31] = trays
    r5.export_step(args.output / f"{PREFIX}assembly.step", parts)
    mesh = {}
    for name, part in (("cage", cage), ("first-bay", first)):
        path = args.output / f"{PREFIX}{name}.stl"
        mesh[name] = r5.export_mesh(path, r5.print_pose(part, pi))
    report = {
        "baseline_step_sha256": sha256(BASELINE.read_bytes()).hexdigest(),
        "travel_mm": args.travel,
        "socket_entry_y_mm": SOCKET_BODY_ENTRY,
        "native_slot_depth_mm": SOCKET_SLOT_DEPTH,
        **clearances,
        "bays": bays,
        "mesh": mesh,
    }
    (args.output / "geometry-verification.json").write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps({"clearance": clearances, "bays": bays}, indent=2), flush=True)


if __name__ == "__main__":
    main()
