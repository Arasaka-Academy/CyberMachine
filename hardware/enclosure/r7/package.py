"""[INPUT]: R7 打印姿态 STL、Bambu Studio 与本机 BBL 预设。
[OUTPUT]: P1S/PETG 整机、试配、螺丝前盖和脚座工程及 TPU 防滑垫工程。
[POS]: R7 打印交付入口。复用 R3 预设解析与切片器定位。
[PROTOCOL]: Update this header on change, then check AGENTS.md
"""

import argparse
from hashlib import sha256
from importlib.util import module_from_spec, spec_from_file_location
import json
from pathlib import Path
import shutil
import struct
import subprocess
from tempfile import mkdtemp
import xml.etree.ElementTree as ET
import zipfile


ROOT = Path(__file__).resolve().parents[3]
PREFIX = "CyberMachine-r7-"
HORIZONTAL_PREFIX = "CyberMachine-r7-horizontal-"
SCREW_PREFIX = "CyberMachine-r7-horizontal-screws-"
PRESET_SPEC = spec_from_file_location(
    "r3_slice_candidates", ROOT / "hardware/enclosure/r3/src/slice_candidates.py"
)
PRESETS = module_from_spec(PRESET_SPEC)
PRESET_SPEC.loader.exec_module(PRESETS)


def write_json(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def artifact(path):
    return {"filename": path.name, "size_bytes": path.stat().st_size,
            "sha256": sha256(path.read_bytes()).hexdigest()}


def mesh_vertices(path):
    data = path.read_bytes()
    count, = struct.unpack_from("<I", data, 80)
    assert count > 0 and len(data) == 84 + count * 50, path
    return [struct.unpack_from("<3f", data, offset + delta)
            for offset in range(84, len(data), 50) for delta in (12, 24, 36)]


def object_for_plate(path, center=(128, 128), *, brim=6, support=True, solid=False):
    bounds = [(min(axis), max(axis)) for axis in zip(*mesh_vertices(path))]
    offsets = [coordinate - (low + high) / 2
               for coordinate, (low, high) in zip(center, bounds[:2], strict=True)]
    sizes = [high - low for low, high in bounds]
    for coordinate, size in zip(center, sizes[:2], strict=True):
        assert size / 2 + brim <= coordinate <= 256 - size / 2 - brim, (path, size)
    assert 0 < sizes[2] <= 250, (path, sizes[2])
    settings = {"enable_support": str(int(support)), "brim_width": str(brim),
                "brim_type": "outer_only" if brim else "no_brim"}
    if solid:
        settings["sparse_infill_density"] = "100%"
    return {"path": str(path), "count": 1, "filaments": [1],
            "pos_x": [offsets[0]], "pos_y": [offsets[1]], "pos_z": [-bounds[2][0]],
            "print_params": settings}


def plate(name, *objects):
    return {"plate_name": name, "need_arrange": False, "objects": objects}


def four_feet(candidate, prefix, part_name, plate_name):
    part = candidate / f"{prefix}{part_name}.stl"
    return plate(plate_name, *(object_for_plate(part, (x, y), brim=0, support=False, solid=True)
                               for x in (108, 148) for y in (108, 148)))


def print_plans(candidate, first_bay_only, prefix):
    def part(name, *args, **settings):
        return object_for_plate(candidate / f"{prefix}{name}.stl", *args, **settings)

    if prefix == SCREW_PREFIX:
        yield "p1s-petg", [
            plate("01 One-piece shell", part("shell")),
            plate("02 Screw-fastened front cover", part("lid", support=False)),
        ]
        return
    horizontal = prefix == HORIZONTAL_PREFIX
    lid_name = "02 Magnetic front cover" if horizontal else "02 Top lid"
    if not first_bay_only:
        yield "p1s-petg", [
            plate("01 One-piece shell", part("shell")),
            plate(lid_name, part("lid", support=not horizontal)),
            plate("03 Five-bay cage", part("cage")),
            four_feet(candidate, prefix, "foot", "04 Four PETG feet"),
        ]
        if horizontal:
            yield "lid-fit-p1s-petg", [plate("01 Magnetic front cover fit", part("lid", support=False))]
    yield "first-bay-fit-p1s-petg", [plate("01 First-bay fit", part("bay-fit"))]


def run_slicer(executable, stage, *options):
    stage.mkdir(parents=True)
    command = [str(executable), "--debug", "3", "--datadir", str(stage / "slicer-data"),
               "--arrange", "0", "--orient", "0", "--mstpp", "600",
               "--outputdir", str(stage), *map(str, options)]
    with (stage / "run.log").open("w") as log:
        result = subprocess.run(command, cwd=stage, stdout=log, stderr=subprocess.STDOUT,
                                timeout=3000)
    assert result.returncode == 0, f"Bambu Studio 失败，见 {stage / 'run.log'}"
    report = json.loads((stage / "result.json").read_text())
    assert report["return_code"] == 0, report
    return report


def metadata(element, key):
    return element.find(f"metadata[@key='{key}']").attrib["value"]


def audit_mesh(bundle, model, obj, source):
    part = obj.find("part")
    source_offset = [float(metadata(part, f"source_offset_{axis}")) for axis in "xyz"]
    component = model.find(
        f"./{{*}}resources/{{*}}object[@id='{obj.attrib['id']}']/{{*}}components/{{*}}component"
    )
    mesh_path = next(value for key, value in component.attrib.items() if key.endswith("}path"))
    mesh = ET.fromstring(bundle.read(mesh_path.lstrip("/"))).find("./{*}resources/{*}object/{*}mesh")
    vertices = [tuple(float(vertex.attrib[axis]) + offset
                      for axis, offset in zip("xyz", source_offset, strict=True))
                for vertex in mesh.findall("./{*}vertices/{*}vertex")]
    triangles = mesh.findall("./{*}triangles/{*}triangle")
    saved = (vertices[int(face.attrib[key])] for face in triangles for key in ("v1", "v2", "v3"))
    error = max(abs(a - b) for original, exported in zip(mesh_vertices(source), saved, strict=True)
                for a, b in zip(original, exported, strict=True))
    assert error < 1e-5, (source, error)
    statistic = part.find("mesh_stat").attrib
    assert int(statistic["face_count"]) == len(triangles), source
    assert all(int(statistic[key]) == 0 for key in ("edges_fixed", "degenerate_facets",
               "facets_removed", "facets_reversed", "backwards_edges")), (source, statistic)
    return error


def audit_project(path, plates, process_name, *, material="PETG"):
    required = {"print_settings_id": process_name,
                "printer_settings_id": "Bambu Lab P1S 0.4 nozzle",
                "filament_type": [material], "nozzle_diameter": ["0.4"],
                "layer_height": "0.2", "wall_loops": "4", "sparse_infill_density": "25%",
                "curr_bed_type": "Textured PEI Plate", "support_type": "tree(auto)"}
    max_mesh_error = 0
    with zipfile.ZipFile(path) as bundle:
        assert bundle.testzip() is None and not any(name.endswith(".gcode") for name in bundle.namelist())
        settings = json.loads(bundle.read("Metadata/project_settings.config"))
        for key, expected in required.items():
            assert settings[key] == expected, (key, settings[key], expected)
        project = ET.fromstring(bundle.read("Metadata/model_settings.config"))
        model = ET.fromstring(bundle.read("3D/3dmodel.model"))
        objects = {obj.attrib["id"]: obj for obj in project.findall("object")}
        for saved, planned in zip(project.findall("plate"), plates, strict=True):
            assert metadata(saved, "plater_name") == planned["plate_name"]
            for instance, expected in zip(saved.findall("model_instance"), planned["objects"], strict=True):
                obj = objects[metadata(instance, "object_id")]
                source = Path(expected["path"])
                assert metadata(obj.find("part"), "source_file") == source.name
                for key, value in expected["print_params"].items():
                    assert metadata(obj, key) == value, (source, key, value)
                max_mesh_error = max(max_mesh_error, audit_mesh(bundle, model, obj, source))
    return {**required, "filament_settings_id": settings["filament_settings_id"],
            "version": settings["version"], "max_mesh_error_mm": max_mesh_error}


def verify_sliced_plates(result, plates, stage, *, material="PETG"):
    assert abs(result["layer_height"] - 0.2) < 1e-5
    assert result["wall_loops"] == 4 and result["sparse_infill_density"] == 25
    report = []
    for planned, sliced in zip(plates, result["sliced_plates"], strict=True):
        assert not sliced["warning_message"], (planned["plate_name"], sliced["warning_message"])
        assert sliced["filament_change_times"] == 0, planned["plate_name"]
        for actual, expected in zip(sliced["objects"], planned["objects"], strict=True):
            mesh = Path(expected["path"])
            bbox = actual["bbox"]
            assert actual["name"].startswith(mesh.stem) and abs(bbox["z"]) < 1e-4, actual
            bounds = [(min(axis), max(axis)) for axis in zip(*mesh_vertices(mesh))]
            for (low, high), axis in zip(bounds, ("width", "depth", "height"), strict=True):
                assert abs(bbox[axis] - (high - low)) < 1e-3, (actual, axis)
        features = sliced["feature_type_times"]
        assert sliced["total_predication"] > 0 and features.get("Outer wall", 0) > 0, sliced
        gcode = PRESETS.gcode_features(stage / f"plate_{sliced['id']}.gcode", material=material)
        deposition = gcode["depositedPathEstimatedG"]
        assert deposition["Outer wall"] > 0 and gcode["depositedPathBoundsMm"][0][2] == 0.2
        if all(obj["print_params"]["enable_support"] == "0" for obj in planned["objects"]):
            assert gcode["supportPathEstimatedG"] == 0
        report.append({
            "name": planned["plate_name"],
            "part_count": len(sliced["objects"]),
            "input_stl": [artifact(Path(obj["path"])) for obj in planned["objects"]],
            "estimated_seconds": round(sliced["total_predication"]),
            f"estimated_{material.lower()}_g": round(sum(slot["total_used_g"] for slot in sliced["filaments"]), 2),
            "support_seconds": round(features.get("Support", 0) + features.get("Support interface", 0)),
            "bridge_seconds": round(features.get("Bridge", 0) + features.get("Internal bridge", 0)),
            "deposited_path_bounds_mm": gcode["depositedPathBoundsMm"],
            "support_path_bounds_mm": gcode["supportPathBoundsMm"],
            "estimated_support_deposited_g": round(gcode["supportPathEstimatedG"], 3),
            "estimated_bridge_deposited_g": round(sum(deposition.get(key, 0)
                                                      for key in ("Bridge", "Internal bridge")), 3),
            "bbox_mm": [obj["bbox"] for obj in sliced["objects"]],
            "warning": sliced["warning_message"],
        })
    return report


def package(name, plates, slicer, exporter, run, output, process_name, prefix, *, material="PETG"):
    settings = run / "presets"
    filename = f"{prefix}{name}.3mf"
    plan_path = run / f"{name}-plan.json"
    write_json(plan_path, {"plates": plates})
    run_slicer(exporter, run / name / "export", "--load-assemble-list", plan_path,
               "--load-settings", f"{settings / 'process.json'};{settings / 'machine.json'}",
               "--load-filaments", settings / "filament.json", "--export-3mf", filename)
    project = run / name / "export" / filename
    settings = audit_project(project, plates, process_name, material=material)
    stage = run / name / "reopen"
    report = verify_sliced_plates(run_slicer(slicer, stage, "--slice", "0", project), plates, stage,
                                  material=material)
    shutil.copyfile(project, output / filename)
    print(f"独立重开并切片 {filename}，共 {len(report)} 盘", flush=True)
    return {"file": artifact(output / filename), "project_settings": settings, "plates": report}


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("candidate", type=Path, help="R7 打印姿态 STL 目录")
    parser.add_argument("--output", type=Path, help="切片工程和验证记录目录")
    parser.add_argument("--slicer", type=Path, help="Bambu Studio 可执行文件")
    parser.add_argument("--exporter", type=Path, help="同版的 Bambu Studio 3MF 导出副本")
    parser.add_argument("--profile-root", type=Path, help="Bambu Studio profiles/BBL 目录")
    parser.add_argument("--first-bay-only", action="store_true", help="只生成首盘试配项目")
    parser.add_argument("--feet-only", action="store_true", help="只生成横放版脚座和 TPU 垫")
    layout = parser.add_mutually_exclusive_group()
    layout.add_argument("--horizontal", action="store_true", help="使用 R7 横放磁吸版 STL")
    layout.add_argument("--horizontal-screws", action="store_true", help="使用 R7 横放杯头螺丝版 STL")
    args = parser.parse_args()
    if args.feet_only and (not args.horizontal or args.first_bay_only):
        parser.error("--feet-only 需配合 --horizontal 使用")
    if args.horizontal_screws and args.first_bay_only:
        parser.error("杯头螺丝版沿用横放版首仓试件，请使用 --horizontal --first-bay-only")
    if args.horizontal_screws:
        prefix, profile, variant = SCREW_PREFIX, "CyberMachine R7 Horizontal Screws", "r7-horizontal/screws"
    elif args.horizontal:
        prefix, profile, variant = HORIZONTAL_PREFIX, "CyberMachine R7 Horizontal", "r7-horizontal"
    else:
        prefix, profile, variant = PREFIX, "CyberMachine R7", "r7"
    slicer = (args.slicer or PRESETS.locate_slicer()).resolve()
    exporter = (args.exporter or slicer).resolve()
    profiles = args.profile_root or slicer.parents[1] / "Resources/profiles/BBL"
    default_output = ROOT / "work" / variant / "slice"
    output = (args.output or default_output).resolve()
    output.mkdir(parents=True, exist_ok=True)
    run = Path(mkdtemp(prefix="run-", dir=output))
    settings = run / "presets"
    preset_sources = PRESETS.preset_bundle(profiles, settings)
    process_path = settings / "process.json"
    process = json.loads(process_path.read_text())
    process.update(name=f"{profile} PETG 0.20 4 walls", enable_prime_tower="0")
    write_json(process_path, process)
    filament_path = settings / "filament.json"
    filament = json.loads(filament_path.read_text())
    filament.update(name="Generic PETG @BBL P1P")
    if args.horizontal or args.horizontal_screws:
        filament["filament_colour"] = ["#33424A"]
    write_json(filament_path, filament)
    candidate = args.candidate.resolve()
    plans = () if args.feet_only else print_plans(candidate, args.first_bay_only, prefix)
    projects = {name: package(name, plates, slicer, exporter, run, output, process["name"], prefix)
                for name, plates in plans}
    if args.horizontal and not args.first_bay_only:
        projects["feet-p1s-petg"] = package(
            "feet-p1s-petg", [four_feet(candidate, prefix, "foot", "Four conical PETG feet")],
            slicer, exporter, run, output, process["name"], prefix)
        tpu_run = Path(mkdtemp(prefix="tpu-", dir=output))
        tpu_settings = tpu_run / "presets"
        tpu_sources = PRESETS.preset_bundle(profiles, tpu_settings, filament_name="Generic TPU @BBL P1P")
        preset_sources.update(tpu_sources)
        tpu_process = dict(process, name=f"{profile} TPU 0.20 4 walls")
        write_json(tpu_settings / "process.json", tpu_process)
        tpu_filament = json.loads((tpu_settings / "filament.json").read_text())
        tpu_filament.update(name="Generic TPU @BBL P1P", filament_colour=["#11171B"])
        write_json(tpu_settings / "filament.json", tpu_filament)
        projects["feet-p1s-tpu"] = package(
            "feet-p1s-tpu", [four_feet(candidate, prefix, "foot-pad", "Four TPU pads")],
            slicer, exporter, tpu_run, output, tpu_process["name"], prefix, material="TPU")
    write_json(output / "local-verification.json", {"preset_sources": preset_sources, "projects": projects})


if __name__ == "__main__":
    main()
