# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Dull-Pigeon

"""Small background-process bridge: never runs the destructive builder in the GUI scene."""
from dataclasses import asdict
import hashlib
import json
from pathlib import Path
import re
import subprocess
import time
import traceback
import bpy
from .core.window_kit import PLAIN_WALL, REVISION, asset_tag, asset_names, blend_filename, check_runtime
from .settings import ROOT, parameters_from_settings

_active = None


class WorkerStartError(RuntimeError):
    pass


def write_json(path,value):
    with path.open("x",encoding="utf-8") as stream:
        json.dump(value,stream,indent=2,ensure_ascii=False)


def reserve_output(root,p):
    root.mkdir(parents=True,exist_ok=True)
    for number in range(1,1000000):
        if any(root.glob(f"{number:04d}_*")):
            continue
        label = "plain_wall" if p.generation_mode == PLAIN_WALL else "window"
        path = root/f"{number:04d}_{label}_{asset_tag(p)}_r{REVISION}"
        try:
            path.mkdir(exist_ok=False)
            return path
        except FileExistsError:
            continue
    raise RuntimeError("No free output directory number")


def busy():
    return _active is not None


def finish_production(job):
    """Prune only recognized diagnostics in this newly reserved, validated run.

    Inspect the entire tree and asset hashes before removing anything. Unexpected
    files, symlinks or changed assets keep the run intact and fail finalization.
    Historical runs are never searched or modified.
    """
    run = job["run"]
    assets = {blend_filename(job["parameters"])} | {name+".fbx" for name in asset_names(job["parameters"])}
    manifest = json.loads((run/"manifest.json").read_text(encoding="utf-8"))
    for name in assets:
        path = run/name
        if path.is_symlink() or not path.is_file() or hashlib.sha256(path.read_bytes()).hexdigest()!=manifest["sha256"][name]:
            raise RuntimeError("Final asset hash check failed: "+name)
    auxiliary = {"job_request.json","worker_stdout.log","worker_stderr.log","result.json",
                 "parameters.json","manifest.json","mesh_snapshot.json","shading_comparison.json"}
    files,folders = [],[]
    for path in run.rglob("*"):
        relative = path.relative_to(run).as_posix()
        if path.is_symlink() or not path.resolve().is_relative_to(run.resolve()):
            raise RuntimeError("Refusing to clean a linked path: "+relative)
        if path.is_dir():
            if relative!="shading_diagnostics" and not re.fullmatch(r"validation_\d{4,}",relative):
                raise RuntimeError("Unexpected output directory; diagnostics retained: "+relative)
            folders.append(path)
        elif path.is_file():
            if relative in assets:
                continue
            diagnostic = relative in auxiliary or relative in {
                "shading_diagnostics/with_weighted_normal.fbx","shading_diagnostics/without_weighted_normal.fbx"}
            diagnostic |= bool(re.fullmatch(r"validation_\d{4,}/validation_report\.(json|md)",relative))
            if not diagnostic:
                raise RuntimeError("Unexpected output file; diagnostics retained: "+relative)
            files.append(path)
        else:
            raise RuntimeError("Unsupported output entry: "+relative)
    for path in files:
        path.unlink()
    for path in folders:
        path.rmdir()
    if {path.name for path in run.iterdir()}!=assets:
        raise RuntimeError(f"Production output must contain exactly {len(assets)} assets")


def start(settings):
    global _active
    if busy():
        raise RuntimeError("A Wall Kit job is already running")
    check_runtime()
    p = parameters_from_settings(settings)
    # Use the executable that launched the current Blender session.
    binary = str(Path(bpy.app.binary_path).resolve(strict=True))
    raw = settings.output_directory.strip()
    if not raw:
        raise ValueError("Choose an Output Directory")
    if raw.startswith("//") and not bpy.data.filepath:
        raise ValueError("Choose an absolute Output Directory for an unsaved scene")
    root = Path(bpy.path.abspath(raw)).expanduser().resolve()
    if root.exists() and not root.is_dir():
        raise ValueError("Output Directory is a file")
    run = reserve_output(root,p)
    request = {"workflow":"BLENDER_NATIVE_UI","parameters":asdict(p),"generation_mode":p.generation_mode,
               "preset":settings.preset if p.generation_mode != PLAIN_WALL else None,
               "run_directory":str(run),"blender_binary":binary,"output_mode":settings.output_mode}
    write_json(run/"job_request.json",request)
    stdout = (run/"worker_stdout.log").open("x",encoding="utf-8")
    stderr = (run/"worker_stderr.log").open("x",encoding="utf-8")
    try:
        command = [binary,"--background","--factory-startup","--python-exit-code","1",
                   "--python",str(ROOT/"worker.py"),"--",str(run/"job_request.json")]
        process = subprocess.Popen(command,stdout=stdout,stderr=stderr,
                                   creationflags=getattr(subprocess,"CREATE_NO_WINDOW",0))
    except Exception as exc:
        stdout.close()
        stderr.close()
        settings.last_status = "FAIL"
        settings.last_directory = str(run)
        settings.last_blend = ""
        settings.last_report = str(run/"result.json")
        write_json(run/"result.json",{"status":"FAIL","error":"Unable to start background Blender: "+str(exc)})
        raise WorkerStartError("Unable to start background Blender: "+str(exc)) from exc
    settings.last_status = "RUNNING"
    settings.last_message = "Generating and validating in background Blender..."
    settings.last_directory = str(run)
    settings.last_blend = ""
    settings.last_report = ""
    _active = dict(process=process,stdout=stdout,stderr=stderr,settings=settings,run=run,start=time.monotonic(),
                   parameters=p,mode=settings.output_mode)
    return run


def poll():
    global _active
    if _active is None:
        return None
    job = _active
    code = job["process"].poll()
    if code is None:
        return .25
    job["stdout"].close()
    job["stderr"].close()
    try:
        result_file = job["run"]/"result.json"
        result = json.loads(result_file.read_text(encoding="utf-8")) if result_file.is_file() else {}
        passed = code==0 and result.get("status")=="PASS"
        if passed and job["mode"]=="PRODUCTION":
            finish_production(job)
        settings = job["settings"]
        settings.last_status = "PASS" if passed else "FAIL"
        settings.last_message = (f"PASS: {result['checks_passed']} checks; {len(asset_names(job['parameters']))} FBX + editable blend. GUI/UE5 review pending."
                                 if passed else result.get("error",f"Blender failed (exit {code}); see worker logs"))
        settings.last_blend = result.get("blend_file","") if passed else ""
        settings.last_report = ("" if passed and job["mode"]=="PRODUCTION" else
                                result.get("validation_report",str(result_file if result_file.is_file() else job["run"]/"worker_stderr.log")))
    except ReferenceError:
        pass  # The user changed/closed the GUI scene; isolated output remains available.
    except Exception as exc:
        path = job["run"]/"finalization_failure.json"
        try:
            write_json(path,{"status":"FAIL","error":str(exc),"traceback":traceback.format_exc()})
        except OSError:
            pass
        try:
            settings = job["settings"]
            settings.last_status = "FAIL"
            settings.last_message = "Output finalization failed: "+str(exc)
            settings.last_blend = ""
            settings.last_report = str(path)
        except ReferenceError:
            pass
    finally:
        _active = None
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type=="VIEW_3D":
                area.tag_redraw()
    return None
