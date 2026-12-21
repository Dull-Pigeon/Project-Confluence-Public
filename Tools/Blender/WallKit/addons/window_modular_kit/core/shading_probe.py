# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Dull-Pigeon

"""A/B test the same standard R01 frame with and without Weighted Normal.

Diagnostic FBXs are isolated here; no .blend or alternative official asset is saved.
Measure large-plane corner normal deviation before and after FBX round trip.
"""
from dataclasses import replace, asdict
import argparse
import hashlib
import json
import math
from pathlib import Path
import sys
import bpy

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"scripts"))
from window_kit import Parameters, asset_names, asset_tag, FBX_SETTINGS, check_runtime, build, select_only


def measure(obj):
    mesh = obj.data
    max_error = 0.0
    max_degrees = 0.0
    flat_corners = 0
    for face in mesh.polygons:
        if face.area<=.01:
            continue
        for index in face.loop_indices:
            normal = mesh.corner_normals[index].vector
            error = (normal-face.normal).length
            max_error = max(max_error,error)
            max_degrees = max(max_degrees,math.degrees(math.acos(max(-1.0,min(1.0,normal.dot(face.normal))))))
            flat_corners += 1
    return {"max_large_plane_normal_error":max_error,"max_angle_degrees":max_degrees,"large_plane_corners":flat_corners}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("output",type=Path)
    parser.add_argument("--preset",type=Path,default=ROOT/"presets/window_160x230.json")
    opts = parser.parse_args(sys.argv[sys.argv.index("--")+1:])
    target = opts.output.resolve()
    target.mkdir(exist_ok=False)
    check_runtime()
    baseline = Parameters(**json.loads(opts.preset.read_text(encoding="utf-8")))
    NAMES = asset_names(baseline)
    report = {"status":"FAIL","blender_version":bpy.app.version_string,"build_hash":bpy.app.build_hash.decode(),
              "parameters":asdict(baseline),"fbx_settings":{k:sorted(v) if isinstance(v,set) else v for k,v in FBX_SETTINGS.items()},
              "scope":f"Same {asset_tag(baseline)} R01 frame only; diagnostic FBXs, not extra specifications",
              "metric":"Max Euclidean difference of corner normal and geometric normal on faces area > 0.01m2",
              "normal_tolerance":2e-4,"variants":{}}
    for use_weighted in (False,True):
        label = "with_weighted_normal" if use_weighted else "without_weighted_normal"
        p = replace(baseline,frame_use_weighted_normals=use_weighted)
        sources,exports,cutter = build(p)
        frame = exports[1]
        before = measure(frame)
        file = target/(label+".fbx")
        select_only(frame)
        bpy.ops.export_scene.fbx(filepath=str(file),check_existing=True,**FBX_SETTINGS)
        for obj in list(bpy.data.objects):
            bpy.data.objects.remove(obj,do_unlink=True)
        bpy.ops.import_scene.fbx(filepath=str(file),global_scale=1,use_manual_orientation=False,
                                bake_space_transform=False,use_custom_normals=True,use_image_search=False,use_anim=False)
        objects = list(bpy.data.objects)
        if len(objects)!=1 or objects[0].name!=NAMES[1]:
            raise RuntimeError("Shading comparison imported unexpected objects")
        after = measure(objects[0])
        report["variants"][label] = {"pre_export":before,"FBX_reimport":after,"diagnostic_fbx":file.name,
                                      "sha256":hashlib.sha256(file.read_bytes()).hexdigest()}
        print(label+": "+json.dumps(report["variants"][label]),flush=True)
    no = report["variants"]["without_weighted_normal"]["FBX_reimport"]["max_large_plane_normal_error"]
    yes = report["variants"]["with_weighted_normal"]["FBX_reimport"]["max_large_plane_normal_error"]
    report["weighted_normal_justified"] = no>2e-4 and yes<=2e-4 and yes<no*.1
    report["status"] = "PASS" if report["weighted_normal_justified"] else "FAIL"
    with (target/"shading_comparison.json").open("x",encoding="utf-8") as stream:
        json.dump(report,stream,indent=2)
    if report["status"]!="PASS":
        raise RuntimeError("Weighted Normal did not demonstrate a sufficient improvement")
    print("SHADING_COMPARISON_PASS",flush=True)


if __name__=="__main__":
    main()
