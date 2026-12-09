"""[INPUT]: R7 横放 OLED 沉头版总成、原厂主板和实测导轨止挡。
[OUTPUT]: 平后板换装壳体 STEP/STL、验证总成和可选单件 3MF。
[POS]: 保留已打印盘笼的装配位置，以直装铜柱定位主板和 I/O。
[PROTOCOL]: Update this header on change, then check AGENTS.md
"""

import argparse
from hashlib import sha256
import json
from math import pi
from pathlib import Path
from tempfile import mkdtemp

from OCP.BRepExtrema import BRepExtrema_DistShapeShape

import horizontal as h
import horizontal_oled as oled
import horizontal_oled_direct as direct
from horizontal_sata_trial import BASELINE, DEFAULT_TRAVEL, SOCKET_BODY_ENTRY, SOCKET_SLOT_DEPTH


PREFIX = "CyberMachine-r7-horizontal-flat-rear-"
BOARD_SHIFT = DEFAULT_TRAVEL
BOARD_OFFSET = (*h.base.OFFSET[:2], h.base.OFFSET[2] + BOARD_SHIFT)
SEAT = h.base.PCB_Z + BOARD_SHIFT - h.PCB_STANDOFF_HEIGHT
REAR = SEAT - h.END_THICKNESS


def distance(a, b):
    query = BRepExtrema_DistShapeShape(a, b)
    assert query.IsDone()
    return float(query.Value())


def verify_board(shell, parts):
    _, components, usb = h.base.taco.board_geometry(BOARD_OFFSET)
    pcb = h.base.taco.verify_board_coordinates(components, BOARD_OFFSET)
    assert abs(h.bounds(components[0])[0, 2] - SEAT - h.PCB_STANDOFF_HEIGHT) < 1e-6
    board = [h.oriented(component) for component in components]
    ports = h.base.taco.io_gauges(-h.OUTER, BOARD_OFFSET)
    cage, fan, rear_fan = parts[2:5]
    for index, component in enumerate(board):
        assert max(h.intersection(component, fixed)
                   for fixed in (parts[0], cage, fan, rear_fan)) < 1e-5, index
    usb = h.oriented(usb)
    for fixed in (parts[0], cage, fan):
        assert h.r5.surface_area(h.r6.specimen_intersection(usb, fixed)) < 1e-5
    low, high = pcb["native_envelope_mm"]
    sweep = h.box(low[0] - 0.35, low[1] - 0.35, low[2],
                  high[0] + 0.35, high[1] + 0.35, h.DEPTH + 1)
    assert h.intersection(sweep, shell) < 1e-5
    assert h.intersection(h.oriented(sweep), fan) < 1e-5
    io = {}
    for name, gauge in ports:
        gap = distance(gauge, shell)
        assert h.intersection(gauge, shell) < 1e-5 and gap > 0, (name, gap)
        io[name] = round(gap, 3)
    openings = h.base.taco.io_tools(-h.OUTER, -h.INNER, BOARD_OFFSET)
    web = min(h.bounds(tool)[0, 2] - SEAT for tool in openings)
    assert web > 0
    standoffs = []
    for x, y in h.base.PCB_MOUNTS:
        bore = h.z_bore(x, y, REAR - 0.1, h.PCB_BORE_RADIUS, h.END_THICKNESS + 0.2)
        land = h.cut(h.z_bore(x, y, SEAT - 0.1, 2.75, 0.1), (bore,))
        body = h.z_bore(x, y, SEAT, 2.75, h.PCB_STANDOFF_HEIGHT)
        assert h.intersection(bore, shell) < 1e-5
        assert abs(h.intersection(land, shell) - h.volume(land)) < 1e-5
        standoff = h.oriented(body)
        assert max(h.intersection(standoff, fixed)
                   for fixed in (parts[0], cage, fan, *board)) < 1e-5
        standoffs.append(body)
    for x, y in h.FAN_BACK_MOUNTS:
        shaft = h.oriented(h.z_bore(x, y, REAR - 25.5, 2, h.END_THICKNESS + 26))
        assert max(h.intersection(shaft, fixed) for fixed in (parts[0], rear_fan, *board)) < 1e-5
    return board, standoffs, {
        "native_pcb": pcb,
        "board_insertion_shell_gap_mm": round(distance(sweep, shell), 3),
        "io_plug_gauge_min_gap_mm": io,
        "min_io_opening_to_rear_inner_plane_mm": round(float(web), 3),
    }


def verify_trays(parts, board):
    shell, lid, cage, fan = parts[:4]
    travel = []
    bays = []
    for i in range(len(h.base.SLOTS)):
        rail, drive = parts[21 + i * 2:23 + i * 2]
        stop = float(h.bounds(rail)[0, 1])
        # 盘体量规从实物齐平面开始。插片外形和触点仍须实物确认。
        drive = h.translated(drive, y=stop - h.bounds(drive)[0, 1])
        for profile in (*h.r6.sweep_profiles(i)[:2], h.r6.sweep_profiles(i)[3]):
            a, b = h.bounds(h.oriented(h.translated(profile, *h.base.OFFSET)))
            path = h.box(*a, b[0], h.DEPTH + 1, b[2])
            assert max(h.intersection(path, fixed)
                       for fixed in (shell, cage, fan, *board)) < 1e-5, i
            travel.append(h.rotate_x(path, pi / 2, (0, h.OUTER, 0)))
        a, b = h.bounds(drive)
        disk_sweep = h.box(*a, b[0], h.DEPTH + 1, b[2])
        socket_index = 695 - i
        assert max(h.intersection(disk_sweep, fixed) for fixed in (shell, cage, fan)) < 1e-5, i
        assert max(h.intersection(disk_sweep, component) for index, component in enumerate(board)
                   if index != socket_index) < 1e-5, i
        entry = SOCKET_BODY_ENTRY + BOARD_SHIFT
        assert entry - SOCKET_SLOT_DEPTH < stop < entry
        bays.append({"bay": i + 1, "guide_stop_y_mm": stop,
                     "socket_entry_y_mm": entry,
                     "estimated_tip_entry_mm": round(entry - stop, 3),
                     "estimated_tip_to_slot_floor_mm": round(stop - entry + SOCKET_SLOT_DEPTH, 3),
                     "closed_handle_to_cover_mm": round(distance(rail, lid), 3)})
        parts[22 + i * 2] = drive
    return bays, travel


def package_shell(output):
    import package as printing

    slicer = printing.PRESETS.locate_slicer().resolve()
    workspace = h.base.ROOT / "work/r7-horizontal/flat-rear"
    workspace.mkdir(parents=True, exist_ok=True)
    run = Path(mkdtemp(prefix="slice-", dir=workspace))
    presets = run / "presets"
    sources = printing.PRESETS.preset_bundle(slicer.parents[1] / "Resources/profiles/BBL", presets)
    process_path = presets / "process.json"
    process = json.loads(process_path.read_text())
    process.update(name="CyberMachine R7 Flat Rear PETG 0.20 4 walls", enable_prime_tower="0")
    printing.write_json(process_path, process)
    filament_path = presets / "filament.json"
    filament = json.loads(filament_path.read_text())
    filament.update(name="Generic PETG @BBL P1P", filament_colour=["#33424A"])
    printing.write_json(filament_path, filament)
    shell_plate = printing.plate("R7 shell only", printing.object_for_plate(output / f"{PREFIX}shell.stl"))
    result = printing.package("shell-p1s-petg", [shell_plate], slicer, slicer, run, output,
                              process["name"], PREFIX)
    (output / "slice-verification.json").write_text(
        json.dumps({"preset_sources": sources, **result}, indent=2) + "\n")


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[1])
    parser.add_argument("--output", type=Path, default=h.base.ROOT / "outputs/r7-flat-rear")
    parser.add_argument("--slice", action="store_true")
    args = parser.parse_args()
    output = args.output.resolve()
    output.mkdir(parents=True, exist_ok=True)
    reader = h.r6.read_step(BASELINE)
    parts = [reader.Shape(i) for i in range(1, reader.NbShapes() + 1)]
    assert len(parts) == 54
    print("生成平后板和重新定位的 I/O", flush=True)
    shell = h.make_shell(True, flat_rear=REAR)
    h.r6.validate_solid(shell, 1)
    fan_center = (REAR + h.FACE) / 2
    fan = h.translated(h.base.fan_gauge(), z=fan_center - h.base.FAN_Z)
    parts[0] = h.oriented(shell)
    parts[3] = h.oriented(fan)
    parts[4] = h.oriented(h.rear_fan_gauge(REAR))
    for index in range(1, 54):
        assert h.intersection(parts[0], parts[index]) < 1e-5, index
    assert h.intersection(parts[2], parts[3]) < 1e-5
    cage = h.rotate_x(parts[2], pi / 2, (0, h.OUTER, 0))
    cage_path = h.chamfered_body(h.CAGE_PROFILE, h.CAGE_CHAMFER, h.base.CAGE_BOTTOM, h.DEPTH + 1)
    for path in (cage_path, h.translated(cage_path, y=0.12)):
        assert max(h.intersection(path, fixed) for fixed in (shell, fan)) < 1e-5
    print("校核原厂主板、托架和已有紧固件", flush=True)
    board, standoffs, board_fit = verify_board(shell, parts)
    bays, paths = verify_trays(parts, board)
    lid = h.rotate_x(parts[1], pi / 2, (0, h.OUTER, 0))
    fasteners, _, _ = h.base.verify_external_fasteners(
        shell, lid, cage, fan, paths, lid_fasteners=False, cage_mounts=h.CAGE_MOUNTS)
    front = direct.verify_case_screws(parts, lid)
    screen = oled.verify_assembly(parts, lid, [
        h.rotate_x(part, pi / 2, (0, h.OUTER, 0)) for part in parts[47:]
    ], h.rotate_x(parts[48], pi / 2, (0, h.OUTER, 0)), 0, oled.SCREEN_Y,
        screen_setback=direct.SCREEN_SETBACK, minimum_clearance=1.2)
    print("导出换装外壳并回读", flush=True)
    report = {
        "baseline_step_sha256": sha256(BASELINE.read_bytes()).hexdigest(),
        "board_step_sha256": sha256(h.base.taco.TACO_STEP.read_bytes()).hexdigest(),
        "shell_dimensions_mm": [h.base.SIDE, h.DEPTH - REAR, h.base.SIDE],
        "rear_outer_y_mm": REAR, "rear_inner_y_mm": SEAT, "rear_wall_mm": h.END_THICKNESS,
        "standoff_mm": h.PCB_STANDOFF_HEIGHT, "standoff_pad_mm": 0,
        "board_shift_towards_cage_mm": BOARD_SHIFT,
        "board_mount_pass_through_mm": 2 * h.PCB_BORE_RADIUS,
        "board_mount_countersink_mm": 2 * h.PCB_HEAD_RADIUS,
        **board_fit, **fasteners, **front, "bays": bays,
        **h.verify_back_grille(shell, REAR),
        **h.verify_bottom_fan_mounts(shell, fan, cage, h.make_foot(), REAR),
        "oled_nominal_clearances_mm": screen["nominal_envelope_clearances_mm"],
    }
    report["mesh"] = h.r5.export_mesh(output / f"{PREFIX}shell.stl", h.r5.print_pose(shell, 0))
    h.r5.export_step(output / f"{PREFIX}shell.step", [parts[0]])
    assembly = parts + [board[0], *board[695:690:-1], *(h.oriented(p) for p in standoffs)]
    h.r5.export_step(output / f"{PREFIX}assembly.step", assembly)
    (output / "geometry-verification.json").write_text(json.dumps(report, indent=2) + "\n")
    if args.slice:
        package_shell(output)


if __name__ == "__main__":
    main()
