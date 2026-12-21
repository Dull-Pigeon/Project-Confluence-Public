# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Dull-Pigeon

"""Interactive smoke setup: click Generate & Export in the installed Add-on panel."""
import argparse
import json
from pathlib import Path
import sys
import bpy
import window_modular_kit as addon


def main():
    assert bpy.app.version==(5,2,3) and bpy.app.version_cycle=="release",bpy.app.version_string
    parser = argparse.ArgumentParser()
    parser.add_argument("--output",required=True,type=Path)
    parser.add_argument("--report",required=True,type=Path)
    args = parser.parse_args(sys.argv[sys.argv.index("--")+1:])
    assert addon.bl_info["version"]==(2,3,0)
    assert addon.WMK_PT_panel.bl_label=="Wall Kit 2.3.0"
    addon.jobs.check_runtime()
    assert "window_modular_kit" in bpy.context.preferences.addons
    assert not args.report.exists()
    args.output.mkdir(exist_ok=False)
    settings = bpy.context.scene.window_modular_kit
    settings.preset = "160x150"
    settings.output_directory = str(args.output.resolve())
    assert settings.output_mode=="PRODUCTION"
    bpy.context.preferences.view.show_splash = False
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type=="VIEW_3D":
                area.spaces.active.show_region_ui = True
    objects = set(bpy.data.objects.keys())
    def observe():
        if settings.last_status not in {"PASS","FAIL","INVALID"}:
            return .1
        run = Path(settings.last_directory)
        report = {"status":settings.last_status,"version":list(addon.bl_info["version"]),
                  "mode":settings.output_mode,"message":settings.last_message,
                  "module":addon.__file__,"directory":str(run),
                  "files":sorted(p.name for p in run.iterdir()) if run.is_dir() else [],
                  "current_scene_preserved":objects==set(bpy.data.objects.keys())}
        with args.report.open("x",encoding="utf-8") as stream:
            json.dump(report,stream,indent=2)
        return None
    bpy.app.timers.register(observe,first_interval=.1)


if __name__=="__main__":
    main()
