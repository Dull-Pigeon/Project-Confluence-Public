"""Regression for R02 corner pivots, assembly and output modes."""
import argparse
import hashlib
import importlib
import json
from pathlib import Path
import sys
import time
import traceback
import bpy
from mathutils import Matrix
from mathutils.kdtree import KDTree


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def compare(a,b,path=""):
    if isinstance(a,(float,int)) and not isinstance(a,bool):
        tolerance = 2e-4 if "/normals/" in path else 1e-6 if "/uv/" in path else 1e-5
        assert abs(a-b)<=tolerance,(path,a,b)
    elif isinstance(a,dict):
        assert set(a)==set(b),path
        for key in a:
            compare(a[key],b[key],path+"/"+key)
    elif isinstance(a,list):
        assert len(a)==len(b),path
        for i,(x,y) in enumerate(zip(a,b)):
            compare(x,y,path+"/"+str(i))
    else:
        assert a==b,(path,a,b)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output",required=True,type=Path)
    parser.add_argument("--baselines",type=Path,help="Root containing the three R01 size or historical run directories")
    parser.add_argument("--package",type=Path)
    args = parser.parse_args(sys.argv[sys.argv.index("--")+1:])
    output = args.output.resolve()
    output.mkdir(exist_ok=False)
    root = Path(__file__).resolve().parents[1]
    previous = {p:digest(p) for p in (root/"output").rglob("*")
                if p.is_file() and p.suffix.lower() in (".blend",".fbx") and not p.is_relative_to(output)}
    report = {"status":"FAIL","blender_version":bpy.app.version_string,"checks":[],"runs":[]}
    addon = None
    def check(name,details=None):
        report["checks"].append({"name":name,"status":"PASS","details":details})
        print("PASS "+name,flush=True)
    try:
        if args.package:
            scripts = Path(bpy.utils.user_resource("SCRIPTS")).resolve()
            assert scripts==output.parent/"user_scripts","Use isolated BLENDER_USER_SCRIPTS beside the test output directory"
            assert bpy.ops.preferences.addon_install(filepath=str(args.package.resolve()),overwrite=False)=={"FINISHED"}
            bpy.utils.refresh_script_paths()
            assert bpy.ops.preferences.addon_enable(module="window_modular_kit")=={"FINISHED"}
            addon = importlib.import_module("window_modular_kit")
            assert Path(addon.__file__).resolve().is_relative_to(scripts)
            check("install_and_enable_self_contained_ZIP")
        else:
            sys.path.insert(0,str(root/"addons"))
            addon = importlib.import_module("window_modular_kit")
            addon.register()
        from window_modular_kit.snapshot import scene_snapshot
        from window_modular_kit.core.window_kit import asset_names, blend_filename, corner_offset
        from window_modular_kit.settings import PRESETS, parameters_from_cm
        assert addon.bl_info["version"]==(2,1,1)
        app_version = addon.bl_info["version"]
        settings = bpy.context.scene.window_modular_kit
        assert settings.output_mode=="PRODUCTION"
        settings.preset="160x150"
        settings.output_directory=str(output/"runs")
        scene=bpy.context.scene
        objects=set(bpy.data.objects.keys())
        scene_before={obj.name:[tuple(v.co) for v in obj.data.vertices] for obj in scene.objects if obj.type=="MESH"}
        def wait():
            deadline=time.monotonic()+180
            while addon.jobs.busy() and time.monotonic()<deadline:
                addon.jobs.poll()
                time.sleep(.05)
            if addon.jobs.busy():
                addon.jobs._active["process"].terminate()
                addon.jobs._active["process"].wait(timeout=15)
                addon.jobs.poll()
                raise RuntimeError("Background job exceeded test deadline")
        def run(mode,unexpected=False):
            settings.output_mode=mode
            assert bpy.ops.modular_kit.generate_export()=={"FINISHED"}
            directory=Path(settings.last_directory)
            if unexpected:
                # Let the worker finish its guarded validation before testing
                # controller finalization; an earlier addition correctly fails
                # the worker's no-resume guard instead.
                deadline=time.monotonic()+180
                process=addon.jobs._active["process"]
                while process.poll() is None and time.monotonic()<deadline:
                    time.sleep(.05)
                assert process.poll()==0,"Worker did not finish validation"
                (directory/"USER_FILE.txt").write_text("Do not remove this file",encoding="utf-8")
            wait()
            if unexpected:
                assert settings.last_status=="FAIL",settings.last_message
                assert (directory/"USER_FILE.txt").read_text()=="Do not remove this file"
                assert (directory/"manifest.json").is_file()
                assert Path(settings.last_report).is_file()
                check("unexpected_file_blocks_cleanup_without_deletion")
                return directory
            assert settings.last_status=="PASS",settings.last_message
            assert "52 checks" in settings.last_message,settings.last_message
            assert Path(settings.last_blend).is_file()
            p = parameters_from_cm(settings.opening_width_cm,settings.opening_height_cm,settings.sill_height_cm)
            assets = {name+".fbx" for name in asset_names(p)} | {blend_filename(p)}
            names={p.name for p in directory.iterdir()}
            if mode=="PRODUCTION":
                assert names==assets,names
                assert settings.last_report==""
                check("production_exactly_four_assets_and_PASS")
            else:
                assert assets<=names
                for name in ("manifest.json","parameters.json","result.json","worker_stdout.log","worker_stderr.log",
                             "shading_diagnostics","validation_0001","mesh_snapshot.json","job_request.json"):
                    assert (directory/name).exists(),name
                validation=json.loads((directory/"validation_0001/validation_report.json").read_text())
                assert validation["status"]=="PASS" and validation["summary"]["failed"]==0
                assert validation["summary"]["passed"]==52
                assert Path(settings.last_report).is_file()
                check("debug_full_reports_and_52_checks_including_FBX_reimports")
            report["runs"].append({"mode":mode,"directory":str(directory),"files":sorted(names),
                                   "panel_status":settings.last_status,"message":settings.last_message})
            return directory
        production=run("PRODUCTION")
        production_hashes={p.name:digest(p) for p in production.iterdir()}
        debug=run("DEBUG")
        other_runs = {}
        for preset in ("160x230","120x140"):
            settings.preset = preset
            other_runs[preset] = run("PRODUCTION")
        assert len(set(other_runs.values()) | {production,debug})==4
        assert production_hashes=={p.name:digest(p) for p in production.iterdir()}
        check("all_presets_and_repeated_spec_use_new_numbers_without_overwrite")
        # A real worker failure: corrupt a fixed standard in this new test request before launch.
        actual_popen=addon.jobs.subprocess.Popen
        def corrupt_request(command,**kwargs):
            request=Path(command[-1])
            data=json.loads(request.read_text())
            data["parameters"]["frame_depth"]=.09
            request.write_text(json.dumps(data),encoding="utf-8")
            return actual_popen(command,**kwargs)
        addon.jobs.subprocess.Popen=corrupt_request
        try:
            assert bpy.ops.modular_kit.generate_export()=={"FINISHED"}
        finally:
            addon.jobs.subprocess.Popen=actual_popen
        wait()
        assert settings.last_status=="FAIL" and "Fixed standards" in settings.last_message
        failed=Path(settings.last_directory)
        assert Path(settings.last_report).is_file()
        assert (failed/"result.json").is_file() and (failed/"worker_stderr.log").is_file()
        assert not settings.last_blend
        check("worker_failure_retains_diagnostics_and_displays_error")
        run("PRODUCTION",unexpected=True)
        folders=set((output/"runs").iterdir())
        settings.opening_width_cm=250
        try:
            addon.jobs.start(settings)
        except ValueError:
            pass
        else:
            raise AssertionError("Invalid dimensions were not rejected")
        assert folders==set((output/"runs").iterdir())
        check("invalid_parameters_rejected_before_reserving_output")
        assert bpy.context.scene==scene and set(bpy.data.objects.keys())==objects
        assert scene_before=={obj.name:[tuple(v.co) for v in obj.data.vertices] for obj in scene.objects if obj.type=="MESH"}
        check("current_scene_preserved")
        if args.package:
            bpy.ops.preferences.addon_disable(module="window_modular_kit")
        else:
            addon.unregister()
        addon=None
        from window_modular_kit.core.window_kit import Parameters

        def material_slots():
            return {obj.name:([slot.material.name if slot.material else None for slot in obj.material_slots],
                              [poly.material_index for poly in obj.data.polygons])
                    for name in ("SOURCE","EXPORT") for obj in bpy.data.collections[name].objects}

        runs = {"160x150":(production,debug), **{tag:(directory,) for tag,directory in other_runs.items()}}
        for tag,directories in runs.items():
            p = Parameters(**PRESETS[tag])
            offset = corner_offset(p)
            baseline = None
            smart_uv_changes = {}
            if args.baselines:
                matches = [path for path in args.baselines.glob(f"*_window_{tag}_r01/Window_Modular_Kit_{tag}_R01.blend")]
                matches.extend(args.baselines.glob(f"{tag}/Window_Modular_Kit_{tag}_R01.blend"))
                assert len(matches)==1,matches
                reference = matches[0].resolve()
                reference_hash = digest(reference)
                bpy.ops.wm.open_mainfile(filepath=str(reference))
                baseline, slots = scene_snapshot(), material_slots()
                wall_name = asset_names(p)[0]
                old_wall_name = f"SM_Wall_{round(p.wall_width * 100)}_Window_{tag}"
                if old_wall_name in baseline["EXPORT"]:
                    baseline["EXPORT"][wall_name] = baseline["EXPORT"].pop(old_wall_name)
                    slots[wall_name] = slots.pop(old_wall_name)
                for group in baseline.values():
                    for obj in group.values() if isinstance(group,dict) else group:
                        for vertex in obj["vertices"]:
                            for axis in range(3):
                                vertex[axis] += offset[axis]
            snapshots = []
            for directory in directories:
                bpy.ops.wm.open_mainfile(filepath=str(directory/blend_filename(p)))
                snapshot = scene_snapshot()
                snapshots.append(snapshot)
                exports = [bpy.data.objects[name] for name in asset_names(p)]
                for source,export in zip(("SRC_Wall","SRC_Frame","SRC_Glass"),exports):
                    assert bpy.data.objects[source].data!=export.data
                    assert export.matrix_world==Matrix.Identity(4)
                if baseline is not None:
                    if bpy.app.version >= (5,3,0):
                        # Smart Project can repack islands across Blender releases.
                        # The worker still checks UV bounds, overlap and degeneracy.
                        # Wall and glass UVs still match, as do all non-UV data.
                        frame_name = asset_names(p)[1]
                        old_frame = baseline["EXPORT"][frame_name]
                        old_uv = old_frame["uv"]
                        new_uv = snapshot["EXPORT"][frame_name]["uv"]
                        assert old_uv.keys()==new_uv.keys()
                        deviations = []
                        for layer in old_uv:
                            assert len(old_uv[layer])==len(new_uv[layer])
                            deviations.extend(abs(a-b) for old,new in zip(old_uv[layer],new_uv[layer])
                                              for a,b in zip(old,new))
                        smart_uv_changes[frame_name] = max(deviations,default=0)
                        expected = {**baseline,"EXPORT":{**baseline["EXPORT"],
                                    frame_name:{**old_frame,"uv":new_uv}}}
                    else:
                        expected = baseline
                    compare(expected,snapshot)
                    assert slots==material_slots()
                # Compare each member of three assembled modules against the same placement.
                # Rotated placements also expose accidentally shifted object origins.
                for number in range(3):
                    translation = Matrix.Translation((number*p.wall_width,0,0))
                    wall_x = [(translation @ vertex.co).x for vertex in exports[0].data.vertices]
                    compare([number*p.wall_width,(number+1)*p.wall_width],[min(wall_x),max(wall_x)])
                placement = Matrix.Translation((4,3,1)) @ Matrix.Rotation(.73,4,"Z")
                depsgraph = bpy.context.evaluated_depsgraph_get()
                for source,export in zip(("SRC_Wall","SRC_Frame","SRC_Glass"),exports):
                    evaluated = bpy.data.objects[source].evaluated_get(depsgraph)
                    assert len(evaluated.data.vertices)==len(export.data.vertices)
                    positions = KDTree(len(export.data.vertices))
                    for vertex in export.data.vertices:
                        positions.insert(placement @ export.matrix_world @ vertex.co,vertex.index)
                    positions.balance()
                    for vertex in evaluated.data.vertices:
                        assert positions.find(placement @ evaluated.matrix_world @ vertex.co)[2]<=1e-5
            if len(snapshots)==2:
                compare(*snapshots)
            if baseline is not None:
                assert digest(reference)==reference_hash
            check(tag+"/corner_pivots_assembly_and_SOURCE_EXPORT_match",{
                "compared_to_R01":baseline is not None,"smart_uv_max_delta_from_R01":smart_uv_changes})
        for p,old_hash in previous.items():
            assert digest(p)==old_hash,p
        check("all_historical_blend_and_FBX_hashes_preserved",len(previous))
        report["status"]="PASS"
        report["version"]=".".join(map(str,app_version))
        report["unverified"]=["UE5 import, materials, collision and lighting", "GUI observation is recorded separately"]
    except Exception:
        report["error"]=traceback.format_exc()
        raise
    finally:
        if addon is not None:
            if args.package:
                bpy.ops.preferences.addon_disable(module="window_modular_kit")
            else:
                addon.unregister()
        with (output/"regression_report.json").open("x",encoding="utf-8") as stream:
            json.dump(report,stream,indent=2)
    print("WINDOW_KIT_R02_REGRESSION_PASS",flush=True)


if __name__=="__main__":
    main()
