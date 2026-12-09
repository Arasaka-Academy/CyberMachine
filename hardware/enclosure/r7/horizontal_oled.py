"""[INPUT]: R7 杯头螺丝版总成和 1.5 寸 OLED 商品图尺寸。
[OUTPUT]: 6 mm 倒角压片版前盖与装配资料，另提供可校核屏幕后移的装配验证和切片入口。
[POS]: 从杯头螺丝版继承框体接口。显示模组以量规表示。
[PROTOCOL]: Update this header on change, then check AGENTS.md
"""

import argparse
from itertools import product
import json
from math import pi
from pathlib import Path
from tempfile import mkdtemp

from OCP.BRepExtrema import BRepExtrema_DistShapeShape
from OCP.IFSelect import IFSelect_RetDone
from OCP.STEPControl import STEPControl_Reader

import horizontal as h
from horizontal import bounds, box, cut, intersection, r5, r6, translated, unite, volume, z_bore

PREFIX = "CyberMachine-r7-horizontal-oled-"
BASELINE = Path(__file__).resolve().parent / "horizontal-screws"
SCREEN_HEIGHT = 39.0
SCREEN_Y = h.OUTER - SCREEN_HEIGHT
WINDOW = 28.2
VIEW_AREA = 28.86
ACTIVE_AREA = 26.86
GLASS_FACE = h.DEPTH - 0.8
GLASS_FACE_CLEARANCE = 0.25
GLASS_CLEARANCE = (41.0, 35.0)
PCB_SIZE = (46.0, 34.0)
PCB_CLEARANCE = 0.5
PCB_FRONT = GLASS_FACE - 2.3
PCB_THICKNESS = 1.6
CONNECTOR_DEPTH = 20.0
BAR_THICKNESS = 2.4
POST_END = PCB_FRONT - 3.9
POST_RADIUS = 4.0
POST_X = 21.8
POST_Y = 21.6
CLAMP_REACH = 9.0
SUPPORT_SIZE = (1.6, 3.0)
INSERT_RADIUS = h.base.INSERT_RADIUS
INSERT_LENGTH = h.base.INSERT_LENGTH
SCREW_LENGTH = 6.0
FOAM_SPACE = 0.5


def rect(x, y, width, height, low, high):
    return box(x - width / 2, y - height / 2, low, x + width / 2, y + height / 2, high)


def baseline_shapes():
    path = BASELINE / f"{h.SCREW_PREFIX}assembly.step"
    reader = STEPControl_Reader()
    assert reader.ReadFile(str(path)) == IFSelect_RetDone
    assert reader.TransferRoots() == 47
    parts = [reader.Shape(i) for i in range(1, 48)]
    assert abs(bounds(parts[1])[1][1] - h.DEPTH) < 1e-6
    return parts


def mount_layout(pcb_x, pcb_y):
    return [(pcb_x + sx * POST_X, pcb_y + sy * POST_Y, -sy)
            for sx, sy in product((-1, 1), repeat=2)]


def make_panel(pcb_x, pcb_y, mounts):
    # 共用前盖提供倒角、沉孔和四边限位槽。
    blank = h.make_lid((), screw_lid=True)
    posts = [z_bore(x, y, POST_END, POST_RADIUS, h.FACE + 0.25 - POST_END) for x, y, _ in mounts]
    window = rect(0, SCREEN_Y, WINDOW, WINDOW, GLASS_FACE - 0.2, h.DEPTH + 0.2)
    seat = rect(0, SCREEN_Y, *GLASS_CLEARANCE, h.FACE - 0.2, GLASS_FACE + GLASS_FACE_CLEARANCE)
    pcb_pocket = rect(pcb_x, pcb_y, *(side + 2 * PCB_CLEARANCE for side in PCB_SIZE),
                      h.FACE - 0.2, PCB_FRONT + 0.4)
    # PCB 边缘承压，屏幕玻璃与窗框留缝。
    supports = [rect(x, y + direction * CLAMP_REACH, *SUPPORT_SIZE, PCB_FRONT, PCB_FRONT + 0.5)
                for x, y, direction in mounts]
    # 加厚前盖后，为伸入背面的压片端部与插头留装配空间。
    clamp_reliefs = [
        rect(x, y + direction * CLAMP_REACH, 4.6, 3.6, h.FACE - 0.2,
             PCB_FRONT - PCB_THICKNESS - FOAM_SPACE + 0.3)
        for x, y, direction in mounts
    ]
    plug_relief = box(pcb_x - 24.8, pcb_y - 7.3, h.FACE - 0.2,
                      pcb_x - 16.7, pcb_y + 7.3, PCB_FRONT - PCB_THICKNESS + 0.3)
    sockets = [z_bore(x, y, POST_END - 0.1, INSERT_RADIUS, INSERT_LENGTH + 0.7) for x, y, _ in mounts]
    return cut(unite(blank, posts), (window, seat, cut(pcb_pocket, supports),
                                     *clamp_reliefs, plug_relief, *sockets))


def make_clamp(x, y, direction):
    # 四个角独立压紧。两夹之间给排针和插头让位。
    back = POST_END - BAR_THICKNESS
    contact = PCB_FRONT - PCB_THICKNESS - FOAM_SPACE
    rail = rect(x, y + direction * (CLAMP_REACH - 2) / 2, 7.0, CLAMP_REACH + 5.0, back, POST_END)
    toe = rect(x, y + direction * CLAMP_REACH, 4, 3, POST_END - 0.1, contact)
    screw = z_bore(x, y, back - 0.1, 1.7, BAR_THICKNESS + 0.2)
    return cut(unite(rail, (toe,)), (screw,))


def make_gauges(pcb_x, pcb_y, mounts):
    pcb = rect(pcb_x, pcb_y, *PCB_SIZE, PCB_FRONT - PCB_THICKNESS, PCB_FRONT)
    # 玻璃外形为装配量规。发光区采用商品图尺寸。
    glass = rect(0, SCREEN_Y, 37.0, 33.4, PCB_FRONT, GLASS_FACE)
    active = rect(0, SCREEN_Y, ACTIVE_AREA, ACTIVE_AREA, GLASS_FACE - 0.05, GLASS_FACE)
    glass = cut(glass, (active,))
    backs = POST_END - BAR_THICKNESS
    inserts, screws = [], []
    for x, y, _ in mounts:
        start = POST_END + 0.1
        inserts.append(cut(z_bore(x, y, start, INSERT_RADIUS, INSERT_LENGTH),
                           (z_bore(x, y, start - 0.1, 1.5, INSERT_LENGTH + 0.2),)))
        screws.append(unite(z_bore(x, y, backs, 1.5, SCREW_LENGTH),
                            (z_bore(x, y, backs - 3, 2.75, 3),)))
    return [pcb, glass, active, *inserts, *screws]


def verify_assembly(parts, lid, module_parts, glass, pcb_x, pcb_y, *,
                    screen_setback=0.0, minimum_clearance=2.0):
    shell, _, cage, fan = parts[:4]
    trays = parts[21:31:2]
    oled = [h.oriented(shape) for shape in module_parts]
    panel = h.oriented(lid)
    for part in (panel, *oled):
        r6.validate_solid(part, 1)
        for fixed in (shell, cage, fan, *trays, *parts[13:17]):
            assert intersection(part, fixed) < 1e-5, (bounds(part), bounds(fixed))
    for index, a in enumerate((panel, *oled)):
        for b in (panel, *oled)[index + 1:]:
            assert intersection(a, b) < 1e-5, (bounds(a), bounds(b))
    glass_face = GLASS_FACE - screen_setback
    pcb_front = PCB_FRONT - screen_setback
    window = rect(0, SCREEN_Y, WINDOW, WINDOW, glass_face, h.DEPTH)
    assert intersection(window, lid) < 1e-5
    assert h.SLOT_SIDE_CLEARANCE < (WINDOW - ACTIVE_AREA) / 2
    assert WINDOW < VIEW_AREA
    assert BRepExtrema_DistShapeShape(glass, lid).Value() >= GLASS_FACE_CLEARANCE - 1e-6

    envelope = h.oriented(rect(pcb_x, pcb_y, *PCB_SIZE, glass_face - CONNECTOR_DEPTH, glass_face))
    plug = h.oriented(box(pcb_x - 24.5, pcb_y - 7, glass_face - CONNECTOR_DEPTH,
                          pcb_x - 17, pcb_y + 7, pcb_front - PCB_THICKNESS))
    cable = h.oriented(box(pcb_x - 60, pcb_y - 6, pcb_front - 14.9,
                          pcb_x - 22, pcb_y + 6, pcb_front - 6.7))
    keepouts = {"cage": cage, "bottom_fan": fan}
    minimum = {}
    for name, shape in {**keepouts, "closed_trays": trays}.items():
        shapes = shape if isinstance(shape, list) else [shape]
        minimum[name] = round(min(BRepExtrema_DistShapeShape(envelope, part).Value() for part in shapes), 3)
        assert minimum[name] >= minimum_clearance, (name, minimum[name])
    for wire in (plug, cable):
        assert all(intersection(wire, part) < 1e-5 for part in (shell, cage, fan, *trays, panel, *oled))
    # 屏幕随盖板拔出，拉开盖板后断开线束。
    for travel in (0.25, 0.6, 1.4, 3.0, 12, 25, 45):
        for part in (panel, *oled):
            removed = translated(part, y=travel)
            assert max(intersection(removed, shape) for shape in (shell, cage, fan, *trays)) < 1e-5

    return {
        "module": "1.5 inch SH1107 I2C, 128 x 128, white",
        "vendor_module_mm": [46, 34, 11],
        "screen_center_from_shell_bottom_mm": SCREEN_HEIGHT,
        "window_mm": [WINDOW, WINDOW],
        "vendor_view_area_mm": [VIEW_AREA, VIEW_AREA],
        "vendor_active_area_mm": [ACTIVE_AREA, ACTIVE_AREA],
        "glass_recess_mm": round(h.DEPTH - glass_face, 2),
        "glass_to_panel_min_gap_mm": GLASS_FACE_CLEARANCE,
        "pcb_offset_from_window_mm": [pcb_x, SCREEN_Y - pcb_y],
        "assumed_glass_front_to_pcb_front_mm": round(GLASS_FACE - PCB_FRONT, 2),
        "assumed_pcb_thickness_mm": PCB_THICKNESS,
        "module_and_connector_envelope_mm": [*PCB_SIZE, CONNECTOR_DEPTH],
        "header_plug_gauge_mm": [7.5, 14.0, 16.1],
        "nominal_envelope_clearances_mm": minimum,
        "removed_front_open_area_mm2": 3461.4,
    }


def verify(parts, lid, clamps, gauges, mounts, pcb_x, pcb_y):
    for px, py, direction in mounts:
        support = rect(px, py + direction * CLAMP_REACH, *SUPPORT_SIZE, PCB_FRONT, PCB_FRONT + 0.35)
        assert abs(intersection(support, lid) - volume(support)) < 1e-5
    return {
        **verify_assembly(parts, lid, (*clamps, *gauges), gauges[1], pcb_x, pcb_y),
        "glass_max_pocket_mm": GLASS_CLEARANCE,
        "rear_foam_nominal_compressed_mm": FOAM_SPACE,
    }


def package(output, prefix=PREFIX, *, direct=False):
    import package as printing

    slicer = printing.PRESETS.locate_slicer().resolve()
    profile_root = slicer.parents[1] / "Resources/profiles/BBL"
    run = Path(mkdtemp(prefix="slice-", dir=output))
    presets = run / "presets"
    sources = printing.PRESETS.preset_bundle(profile_root, presets)
    process_path = presets / "process.json"
    process = json.loads(process_path.read_text())
    process_name = "CyberMachine R7 OLED Direct" if direct else "CyberMachine R7 OLED"
    process.update(name=f"{process_name} PETG 0.20 4 walls", enable_prime_tower="0")
    printing.write_json(process_path, process)
    filament_path = presets / "filament.json"
    filament = json.loads(filament_path.read_text())
    filament.update(name="Generic PETG @BBL P1P", filament_colour=["#33424A"])
    printing.write_json(filament_path, filament)

    lid = printing.object_for_plate(output / (prefix + "lid.stl"), support=False)
    if direct:
        plate = printing.plate("OLED front cover", lid)
    else:
        clamp = output / (prefix + "pcb-clamp.stl")
        plate = printing.plate("OLED cover and four PCB clamps", lid,
                               *(printing.object_for_plate(clamp, (226, y), brim=3, support=False, solid=True)
                                 for y in (83, 113, 143, 173)))
    project = printing.package("fit-p1s-petg", [plate], slicer, slicer, run, output, process["name"], prefix)
    return {"preset_sources": sources, "project": project}


def main():
    parser = argparse.ArgumentParser(description="生成 R7 横放 OLED 前盖试配模型")
    parser.add_argument("--output", type=Path, default=h.base.ROOT / "outputs/r7-horizontal-oled")
    parser.add_argument("--pcb-offset-x", type=float, default=0.0, help="PCB 中心相对显示区的横向偏移")
    parser.add_argument("--pcb-offset-height", type=float, default=0.0, help="PCB 中心相对显示区的高度偏移")
    parser.add_argument("--slice", action="store_true", help="使用 Bambu Studio 生成并重切 P1S 工程")
    args = parser.parse_args()
    output = args.output.resolve()
    output.mkdir(parents=True, exist_ok=True)
    x, y = args.pcb_offset_x, SCREEN_Y - args.pcb_offset_height

    parts = baseline_shapes()
    mounts = mount_layout(x, y)
    lid = make_panel(x, y, mounts)
    clamps = [make_clamp(*mount) for mount in mounts]
    gauges = make_gauges(x, y, mounts)
    report = verify(parts, lid, clamps, gauges, mounts, x, y)
    report["mesh"] = {
        "lid": r5.export_mesh(output / (PREFIX + "lid.stl"), r5.print_pose(lid, pi)),
        "pcb_clamp": r5.export_mesh(output / (PREFIX + "pcb-clamp.stl"), r5.print_pose(clamps[0], 0)),
    }
    parts[1] = h.oriented(lid)
    r5.export_step(output / (PREFIX + "assembly.step"), parts + [h.oriented(part) for part in (*clamps, *gauges)])
    if args.slice:
        report["slice"] = package(output)
    (output / "verification.json").write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n")


if __name__ == "__main__":
    main()
