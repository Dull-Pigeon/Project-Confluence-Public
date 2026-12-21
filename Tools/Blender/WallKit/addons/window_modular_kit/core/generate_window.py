# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Dull-Pigeon

"""Create exactly one sample and three FBXs, always in a fresh numbered directory."""
import argparse
from dataclasses import asdict
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import sys
import traceback
import bpy

SCRIPT_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPT_DIR))
from window_kit import (Parameters, FBX_SETTINGS, PIVOT_CONVENTION, REVISION, build, check_runtime,
                        select_only, asset_tag, asset_names, blend_filename, require_authorized_production)


def write_json(path, value):
    with path.open("x",encoding="utf-8") as stream:
        json.dump(value,stream,indent=2,ensure_ascii=False)


def reserve_run(root,p):
    root.mkdir(parents=True,exist_ok=True)
    for number in range(1,100000):
        if any(root.glob(f"{number:04d}_*")):
            continue
        target = root / f"{number:04d}_window_{asset_tag(p)}_r{REVISION}"
        try:
            target.mkdir(exist_ok=False)
            return target
        except FileExistsError:
            continue
    raise RuntimeError("No free output number")


def main():
    args = sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else []
    parser = argparse.ArgumentParser()
    parser.add_argument("--workspace",type=Path,default=SCRIPT_DIR.parent)
    parser.add_argument("--preset",type=Path,default=SCRIPT_DIR.parent/"presets/window_160x230.json")
    parser.add_argument("--shading-evidence",type=Path)
    opts = parser.parse_args(args)
    p = Parameters(**json.loads(opts.preset.read_text(encoding="utf-8")))
    require_authorized_production(p)
    NAMES = asset_names(p)
    BLEND_FILENAME = blend_filename(p)
    run = reserve_run(opts.workspace.resolve()/"output"/"corner_pivot",p)
    print("RUN_DIRECTORY="+str(run),flush=True)
    try:
        check_runtime()
        evidence = None
        if p.frame_use_weighted_normals:
            if opts.shading_evidence is None:
                raise ValueError("Weighted Normal requires --shading-evidence from the A/B test")
            evidence = json.loads(opts.shading_evidence.read_text(encoding="utf-8"))
            if evidence.get("status")!="PASS" or not evidence.get("weighted_normal_justified"):
                raise ValueError("Weighted Normal has no passing shading evidence")
            if evidence["blender_version"]!=bpy.app.version_string or evidence["build_hash"]!=bpy.app.build_hash.decode():
                raise ValueError("Shading evidence is from another Blender build")
            expected_params = asdict(p)
            evidence_params = dict(evidence["parameters"])
            expected_params.pop("frame_use_weighted_normals")
            evidence_params.pop("frame_use_weighted_normals")
            if expected_params!=evidence_params:
                raise ValueError("Shading evidence uses different geometry/UV parameters")
            write_json(run/"shading_comparison.json",evidence)
        sources, exports, cutter = build(p)
        write_json(run/"parameters.json",asdict(p))
        # Snapshot the exact runnable sources inside this run and embed them in the blend.
        snapshot = run/"scripts"
        snapshot.mkdir()
        for path in sorted(SCRIPT_DIR.glob("*.py")):
            content = path.read_text(encoding="utf-8")
            with (snapshot/path.name).open("x",encoding="utf-8") as stream:
                stream.write(content)
            text = bpy.data.texts.new(path.name)
            text.write(content)
        text = bpy.data.texts.new("parameters.json")
        text.write(json.dumps(asdict(p),indent=2))
        if evidence:
            bpy.data.texts.new("shading_comparison.json").write(json.dumps(evidence,indent=2))
        for obj in exports:
            path = run/(obj.name+".fbx")
            if path.exists():
                raise FileExistsError(path)
            select_only(obj)
            result = bpy.ops.export_scene.fbx(filepath=str(path),check_existing=True,**FBX_SETTINGS)
            if result != {"FINISHED"} or not path.is_file():
                raise RuntimeError(f"FBX export did not finish: {obj.name}: {result}")
        for obj in exports:
            obj.hide_set(True)
            obj.hide_render = True
        select_only(sources[1])
        cutter.hide_set(True)
        blend_path = run/BLEND_FILENAME
        if blend_path.exists():
            raise FileExistsError(blend_path)
        bpy.context.preferences.filepaths.save_version = 0
        bpy.ops.wm.save_as_mainfile(filepath=str(blend_path),check_existing=True)
        artifacts = [blend_path]+[run/(name+".fbx") for name in NAMES]
        if evidence:
            artifacts.append(run/"shading_comparison.json")
        settings = {key:sorted(value) if isinstance(value,set) else value for key,value in FBX_SETTINGS.items()}
        write_json(run/"manifest.json",{
            "status":"GENERATED_NOT_VALIDATED", "revision":REVISION,"blend_file":BLEND_FILENAME,
            "pivot":PIVOT_CONVENTION,
            "asset_tag":asset_tag(p),"asset_names":list(NAMES),
            "preexisting_name_matches":[str(path) for path in (opts.workspace.resolve()/"output").rglob("*.fbx")
                                       if path.parent!=run and path.stem in NAMES],
            "created_utc":datetime.now(timezone.utc).isoformat(),
            "blender_version":bpy.app.version_string,"build_hash":bpy.app.build_hash.decode(),
            "binary":bpy.app.binary_path,"parameters":asdict(p),"fbx_settings":settings,
            "weighted_normal_justification":evidence,
            "sha256":{path.name:hashlib.sha256(path.read_bytes()).hexdigest() for path in artifacts},
            "coordinate_convention":"meters, +X along module width, +Y inward, +Z up, origin at wall bottom exterior start corner",
            "geometry_notes":["Opening is rough opening; frame outer size equals opening",
                              "Frame visible width is the nominal rail cross-section before 5mm bevel",
                              "Wall depth Y=0 to 0.2m, frame centered at Y=0.1m with range 0.06 to 0.14m",
                              "Wall Boolean only: no Bevel, no Weighted Normal; square modular edges",
                              "Frame: Bevel + optional evidenced Weighted Normal + Smooth by Angle; see A/B comparison",
                              "Glass overlaps each frame rail by 10mm, intentionally buried inside frame",
                              "Glass is solid 8mm, centered in frame depth; no bevel on glass",
                              "Wall UV0: Cube Projection size 2m, clip off, scale to bounds off; tiling/overlap intentional",
                              "Frame and glass UV0: Smart Project, unique per mesh"],
            "manual_review_required":["Blender GUI", "UE5 import in a separate review project"],
        })
        print("GENERATION_COMPLETE_VALIDATION_PENDING",flush=True)
    except Exception:
        write_json(run/"generation_failure.json",{"status":"FAIL","traceback":traceback.format_exc()})
        raise


if __name__ == "__main__":
    main()
