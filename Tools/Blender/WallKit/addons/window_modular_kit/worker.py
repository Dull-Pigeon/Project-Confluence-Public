# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Dull-Pigeon

"""Generate, export and validate one Wall Kit job in a background Blender process."""
from dataclasses import asdict, replace
import hashlib
import json
from pathlib import Path
import sys
import traceback
import bpy

PACKAGE = Path(__file__).resolve().parent
sys.path.insert(0,str(PACKAGE.parent))
sys.path.insert(0,str(PACKAGE/"core"))
from window_modular_kit.settings import job_parameters
from window_modular_kit.snapshot import scene_snapshot
from window_kit import (FBX_SETTINGS, PIVOT_CONVENTION, PLAIN_WALL, REVISION, asset_names, blend_filename,
                        build, check_runtime, select_only)
from generate_window import write_json
from shading_probe import measure
import validate_window


def clear():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def shading_evidence(p,run):
    target = run/"shading_diagnostics"
    target.mkdir(exist_ok=False)
    evidence = {"status":"FAIL","blender_version":bpy.app.version_string,"build_hash":bpy.app.build_hash.decode(),
                "parameters":asdict(p),"fbx_settings":{k:sorted(v) if isinstance(v,set) else v for k,v in FBX_SETTINGS.items()},
                "metric":"Maximum large-plane corner/geometric normal vector deviation",
                "confirmed_stack_retained":True,"variants":{}}
    for weighted in (False,True):
        clear()
        sources,exports,cutter = build(replace(p,frame_use_weighted_normals=weighted))
        obj = exports[1]
        label = "with_weighted_normal" if weighted else "without_weighted_normal"
        before = measure(obj)
        path = target/(label+".fbx")
        if path.exists():
            raise FileExistsError(path)
        select_only(obj)
        bpy.ops.export_scene.fbx(filepath=str(path),check_existing=True,**FBX_SETTINGS)
        clear()
        bpy.ops.import_scene.fbx(filepath=str(path),global_scale=1,use_manual_orientation=False,
                                bake_space_transform=False,use_custom_normals=True,use_image_search=False,use_anim=False)
        meshes = [obj for obj in bpy.data.objects if obj.type=="MESH"]
        if len(meshes)!=1 or meshes[0].name!=asset_names(p)[1]:
            raise RuntimeError("Unexpected shading diagnostic import")
        evidence["variants"][label] = {"pre_export":before,"FBX_reimport":measure(meshes[0]),
                                      "sha256":hashlib.sha256(path.read_bytes()).hexdigest()}
    no = evidence["variants"]["without_weighted_normal"]["FBX_reimport"]["max_large_plane_normal_error"]
    yes = evidence["variants"]["with_weighted_normal"]["FBX_reimport"]["max_large_plane_normal_error"]
    evidence["weighted_normal_justified"] = no>2e-4 and yes<no*.1 and yes<=2e-4
    evidence["status"] = "PASS" if yes<=2e-4 else "FAIL"
    write_json(run/"shading_comparison.json",evidence)
    if evidence["status"]!="PASS":
        raise RuntimeError("Frame normals exceed the tolerance after FBX reimport for this opening size")
    return evidence


def generate(p,run,request):
    plain = p.generation_mode == PLAIN_WALL
    evidence = None if plain else shading_evidence(p,run)
    clear()
    sources,exports,cutter = build(p)
    write_json(run/"parameters.json",asdict(p))
    for obj in exports:
        path = run/(obj.name+".fbx")
        if path.exists():
            raise FileExistsError(path)
        select_only(obj)
        outcome = bpy.ops.export_scene.fbx(filepath=str(path),check_existing=True,**FBX_SETTINGS)
        if outcome!={"FINISHED"} or not path.is_file():
            raise RuntimeError("FBX export did not finish: "+obj.name)
    for obj in exports:
        obj.hide_set(True)
        obj.hide_render = True
    select_only(sources[0] if plain else sources[1])
    if cutter is not None:
        cutter.hide_set(True)
    for path in (PACKAGE/"core").glob("*.py"):
        bpy.data.texts.new(path.name).write(path.read_text(encoding="utf-8"))
    bpy.data.texts.new("parameters.json").write(json.dumps(asdict(p),indent=2))
    if evidence is not None:
        bpy.data.texts.new("shading_comparison.json").write(json.dumps(evidence,indent=2))
    blend = run/blend_filename(p)
    if blend.exists():
        raise FileExistsError(blend)
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(blend),check_existing=True)
    write_json(run/"mesh_snapshot.json",scene_snapshot())
    files = [blend,run/"parameters.json",run/"mesh_snapshot.json"]
    if evidence is not None:
        files.append(run/"shading_comparison.json")
    files += [run/(name+".fbx") for name in asset_names(p)]
    write_json(run/"manifest.json",{
        "status":"GENERATED_NOT_VALIDATED","workflow":"BLENDER_NATIVE_UI","revision":REVISION,
        "pivot":PIVOT_CONVENTION,
        "generation_mode":p.generation_mode,
        "blend_file":blend.name,"parameters":asdict(p),"asset_names":list(asset_names(p)),
        "fbx_settings":{k:sorted(v) if isinstance(v,set) else v for k,v in FBX_SETTINGS.items()},
        "weighted_normal_justification":evidence,"blender_version":bpy.app.version_string,
        "build_hash":bpy.app.build_hash.decode(),"preset":request["preset"],
        "sha256":{path.name:hashlib.sha256(path.read_bytes()).hexdigest() for path in files}})
    return blend


def main():
    request_path = Path(sys.argv[sys.argv.index("--")+1]).resolve()
    request = json.loads(request_path.read_text(encoding="utf-8"))
    run = Path(request["run_directory"]).resolve()
    if request_path.parent!=run:
        raise RuntimeError("Request must be inside the reserved output directory")
    # A worker can never resume/reuse a run that already contains generated files.
    allowed = {"job_request.json","worker_stdout.log","worker_stderr.log"}
    existing = {path.name for path in run.iterdir()}
    if not existing<=allowed:
        raise FileExistsError("Refusing to overwrite or resume existing output: "+str(run))
    try:
        check_runtime()
        if Path(bpy.app.binary_path).resolve() != Path(request["blender_binary"]).resolve():
            raise RuntimeError("Worker Blender executable differs from the pinned executable")
        p = job_parameters(request["generation_mode"],request["parameters"])
        blend = generate(p,run,request)
        sys.argv = [__file__,"--",str(run)]
        validate_window.main()
        report_path = sorted(run.glob("validation_*/validation_report.json"))[-1]
        report = json.loads(report_path.read_text(encoding="utf-8"))
        if report["status"]!="PASS":
            raise RuntimeError("Automatic validation failed")
        write_json(run/"result.json",{"status":"PASS","blend_file":str(blend),
                    "validation_report":str(report_path.with_suffix(".md")),
                    "checks_passed":report["summary"]["passed"],
                    "unverified":report["unverified"]})
    except Exception as exc:
        message = str(exc)
        reports = sorted(run.glob("validation_*/validation_report.json"))
        result = {"status":"FAIL","error":message,"traceback":traceback.format_exc()}
        if reports:
            report = json.loads(reports[-1].read_text(encoding="utf-8"))
            failures = [item["name"]+": "+item.get("error","failed") for item in report.get("checks",[]) if item["status"]!="PASS"]
            if failures:
                result["error"] = message+"; "+"; ".join(failures[:3])
            result["validation_report"] = str(reports[-1].with_suffix(".md"))
        write_json(run/"result.json",result)
        raise


if __name__=="__main__":
    main()
