# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Dull-Pigeon

"""Install explicitly or inspect persistent installation in a fresh Blender process."""
import argparse
import importlib
import json
from pathlib import Path
import sys
import bpy


def main():
    assert bpy.app.version==(5,2,3) and bpy.app.version_cycle=="release",bpy.app.version_string
    parser = argparse.ArgumentParser()
    parser.add_argument("--install",type=Path)
    parser.add_argument("--report",required=True,type=Path)
    args = parser.parse_args(sys.argv[sys.argv.index("--")+1:])
    assert not args.report.exists(),"Refusing to overwrite installation report"
    if args.install:
        if "window_modular_kit" in bpy.context.preferences.addons:
            assert bpy.ops.preferences.addon_disable(module="window_modular_kit")=={"FINISHED"}
        # Blender may retain the previous version's submodules after disabling it.
        for module in tuple(sys.modules):
            if module.startswith("window_modular_kit."):
                del sys.modules[module]
        assert bpy.ops.preferences.addon_install(filepath=str(args.install.resolve()),overwrite=True)=={"FINISHED"}
        bpy.utils.refresh_script_paths()
        assert bpy.ops.preferences.addon_enable(module="window_modular_kit")=={"FINISHED"}
        assert bpy.ops.wm.save_userpref()=={"FINISHED"}
    addon = importlib.import_module("window_modular_kit")
    assert addon.bl_info["version"]==(2,3,0),addon.bl_info["version"]
    assert addon.bl_info["name"]=="Wall Kit"
    assert addon.bl_info["author"]=="Dull-Pigeon (with AI assistance)"
    assert addon.bl_info["location"]=="3D Viewport > Sidebar > Wall Kit"
    addon.jobs.check_runtime()
    assert "window_modular_kit" in bpy.context.preferences.addons
    assert hasattr(bpy.types.Scene,"window_modular_kit")
    assert bpy.context.scene.window_modular_kit.output_mode=="PRODUCTION"
    assert bpy.context.scene.window_modular_kit.output_directory=="//WallKit_CornerPivot/"
    assert hasattr(bpy.types,"WMK_PT_panel")
    assert addon.WMK_PT_panel.bl_label=="Wall Kit 2.3.0"
    assert addon.WMK_PT_panel.bl_category=="Wall Kit"
    report={"status":"PASS","version":list(addon.bl_info["version"]),"module":addon.__file__,
            "name":addon.bl_info["name"],"author":addon.bl_info["author"],"sidebar_tab":addon.WMK_PT_panel.bl_category,
            "enabled":True,"panel_registered":True,"default_mode":"PRODUCTION",
            "operation":"install_and_save_preferences" if args.install else "fresh_process_persistence_check"}
    with args.report.open("x",encoding="utf-8") as stream:
        json.dump(report,stream,indent=2)
    print(json.dumps(report),flush=True)


if __name__=="__main__":
    main()
