"""Blender 5.2.3 regression for installation, output modes and the reviewed 160x150 asset."""
import argparse
import hashlib
import importlib
import json
from pathlib import Path
import sys
import time
import traceback
import zipfile
import bpy

ASSETS = {"SM_Wall_200_Window_160x150.fbx", "SM_Window_Frame_160x150.fbx",
          "SM_Window_Glass_160x150.fbx", "Window_Modular_Kit_160x150_R01.blend"}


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
    parser.add_argument("--baseline",type=Path)
    parser.add_argument("--package",type=Path)
    parser.add_argument("--previous-package",type=Path)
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
        assert addon.bl_info["version"]==(1,1,0)
        if args.previous_package:
            with zipfile.ZipFile(args.previous_package) as old:
                for name in old.namelist():
                    relative=Path(name).relative_to("window_modular_kit")
                    if relative.parts[0] in ("core","presets") or str(relative) in ("settings.py","snapshot.py"):
                        assert old.read(name)==(root/"addons/window_modular_kit"/relative).read_bytes(),name
            check("modeling_validation_UV_shading_export_presets_byte_unchanged")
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
            names={p.name for p in directory.iterdir()}
            if mode=="PRODUCTION":
                assert names==ASSETS,names
                assert settings.last_report==""
                check("production_exactly_four_assets_and_PASS")
            else:
                assert ASSETS<=names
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
        repeat=run("PRODUCTION")
        assert repeat!=production
        assert production_hashes=={p.name:digest(p) for p in production.iterdir()}
        check("repeat_uses_new_number_without_overwriting_previous_run")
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
        baseline_hash=digest(args.baseline) if args.baseline else None
        if args.baseline:
            bpy.ops.wm.open_mainfile(filepath=str(args.baseline.resolve()))
            baseline=scene_snapshot()
        else:
            baseline=None
        snapshots=[]
        for directory in (production,debug):
            bpy.ops.wm.open_mainfile(filepath=str(directory/"Window_Modular_Kit_160x150_R01.blend"))
            snapshot=scene_snapshot()
            assert set(bpy.data.collections.keys())>={"SOURCE","EXPORT","HELPERS"}
            for source,export in (("SRC_Wall","SM_Wall_200_Window_160x150"),("SRC_Frame","SM_Window_Frame_160x150"),
                                  ("SRC_Glass","SM_Window_Glass_160x150")):
                assert bpy.data.objects[source].data!=bpy.data.objects[export].data
            if baseline is not None:
                compare(baseline,snapshot)
            snapshots.append(snapshot)
        compare(*snapshots)
        check("production_debug_geometry_UV_normals_transforms_modifiers_identical")
        check("editable_SOURCE_and_independent_EXPORT_reopen_successfully")
        if baseline is not None:
            assert digest(args.baseline)==baseline_hash
            check("approved_baseline_matches_geometry_UV_normals_and_modifiers")
        for p,old_hash in previous.items():
            assert digest(p)==old_hash,p
        check("all_historical_blend_and_FBX_hashes_preserved",len(previous))
        report["status"]="PASS"
        report["version"]="1.1.0"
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
    print("WINDOW_KIT_110_REGRESSION_PASS",flush=True)


if __name__=="__main__":
    main()
