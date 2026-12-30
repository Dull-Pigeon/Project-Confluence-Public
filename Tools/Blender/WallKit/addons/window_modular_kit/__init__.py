# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Dull-Pigeon
#
# This program is free software: you can redistribute it and/or modify
# it under the terms of the GNU General Public License as published by
# the Free Software Foundation, either version 3 of the License, or
# (at your option) any later version.
#
# This program is distributed in the hope that it will be useful,
# but WITHOUT ANY WARRANTY, without even the implied warranty of
# MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE. See the
# GNU General Public License for more details.
#
# You should have received a copy of the GNU General Public License
# along with this program. If not, see <https://www.gnu.org/licenses/>.

bl_info = {
    "name":"Wall Kit", "author":"Dull-Pigeon (with AI assistance)", "version":(2,3,1),
    "blender":(5,2,3), "location":"3D Viewport > Sidebar > Wall Kit",
    "description":"Generate, export and validate plain walls and window assemblies from centimeter inputs",
    "category":"Object",
}

from pathlib import Path
import subprocess
import bpy
from bpy.props import EnumProperty, FloatProperty, StringProperty, PointerProperty
from . import jobs
from .core.window_kit import PLAIN_WALL, WINDOW_WALL, check_runtime
from .settings import PRESETS, STANDARDS


def apply_preset(self,context):
    if self.preset in PRESETS:
        p = PRESETS[self.preset]
        self.opening_width_cm = p["opening_width"]*100
        self.opening_height_cm = p["opening_height"]*100
        self.sill_height_cm = p["sill_height"]*100


class WMK_Settings(bpy.types.PropertyGroup):
    generation_mode: EnumProperty(name="Generation Mode",items=[
        (WINDOW_WALL,"Window Wall","Generate a window wall, frame and glass"),
        (PLAIN_WALL,"Plain Wall","Generate a solid wall module")],default=WINDOW_WALL)
    wall_width_cm: FloatProperty(name="Width (cm)",default=200,precision=2,step=100,soft_min=0)
    wall_height_cm: FloatProperty(name="Height (cm)",default=320,precision=2,step=100,soft_min=0)
    wall_thickness_cm: FloatProperty(name="Thickness (cm)",default=20,precision=2,step=100,soft_min=0)
    # Blender stores enum numbers in saved scenes. Keep every identifier and number stable.
    preset: EnumProperty(name="Preset",items=[
        ("120x140","120 × 140 | Sill 90","Standard window",0),
        ("160x150","160 × 150 | Sill 80","Standard window",1),
        ("160x230","160 × 230 | Sill 0","Floor opening",2),
        ("80x60","Bathroom | 80 × 60 | Sill 170","High bathroom window with a 170 cm sill",4),
        ("90x120","Bedroom | 90 × 120 | Sill 100","Bedroom window with a 100 cm sill to allow for a desk",5),
        ("160x150_Sill90","Dining | 160 × 150 | Sill 90","Dining room window with a 90 cm sill",6),
        ("CUSTOM","Custom","Enter opening dimensions in cm",3)],default="160x150",update=apply_preset)
    opening_width_cm: FloatProperty(name="Opening Width (cm)",default=PRESETS["160x150"]["opening_width"]*100,precision=2,step=100,soft_min=0)
    opening_height_cm: FloatProperty(name="Opening Height (cm)",default=PRESETS["160x150"]["opening_height"]*100,precision=2,step=100,soft_min=0)
    sill_height_cm: FloatProperty(name="Sill Height (cm)",default=PRESETS["160x150"]["sill_height"]*100,precision=2,step=100,soft_min=0)
    output_directory: StringProperty(name="Output Directory",subtype="DIR_PATH",default="//WallKit_CornerPivot/")
    output_mode: EnumProperty(name="Output Mode",items=[
        ("PRODUCTION","Production","Keep only the editable blend and validated FBXs"),
        ("DEBUG","Debug","Keep all reports, logs and shading diagnostics")],default="PRODUCTION")
    last_status: StringProperty(default="READY",options={"SKIP_SAVE"})
    last_message: StringProperty(default="",options={"SKIP_SAVE"})
    last_directory: StringProperty(default="",options={"SKIP_SAVE"})
    last_blend: StringProperty(default="",options={"SKIP_SAVE"})
    last_report: StringProperty(default="",options={"SKIP_SAVE"})


class WMK_OT_generate(bpy.types.Operator):
    bl_idname = "modular_kit.generate_export"
    bl_label = "Generate & Export"
    bl_description = "Generate, export and validate assets in a new numbered folder"

    @classmethod
    def poll(cls,context):
        return context.scene is not None and not jobs.busy()

    def execute(self,context):
        settings = context.scene.window_modular_kit
        try:
            jobs.start(settings)
        except Exception as exc:
            settings.last_status = "FAIL" if isinstance(exc,jobs.WorkerStartError) else "INVALID"
            settings.last_message = str(exc)
            self.report({"ERROR"},str(exc))
            return {"CANCELLED"}
        if not bpy.app.background and not bpy.app.timers.is_registered(jobs.poll):
            bpy.app.timers.register(jobs.poll,first_interval=.25)
        self.report({"INFO"},"Wall Kit started. Check the panel for results.")
        return {"FINISHED"}


class WMK_OT_open_result(bpy.types.Operator):
    bl_idname = "modular_kit.open_result"
    bl_label = "Open Result in New Blender"

    def execute(self,context):
        path = context.scene.window_modular_kit.last_blend
        if not path or not Path(path).is_file():
            self.report({"ERROR"},"No generated blend is available")
            return {"CANCELLED"}
        subprocess.Popen([bpy.app.binary_path,path])
        return {"FINISHED"}


class WMK_OT_open_folder(bpy.types.Operator):
    bl_idname = "modular_kit.open_folder"
    bl_label = "Open Output Folder"

    def execute(self,context):
        path = context.scene.window_modular_kit.last_directory
        if not path or not Path(path).is_dir():
            return {"CANCELLED"}
        bpy.ops.wm.path_open(filepath=path)
        return {"FINISHED"}


class WMK_OT_open_report(bpy.types.Operator):
    bl_idname = "modular_kit.open_report"
    bl_label = "View Validation Report"

    def execute(self,context):
        path = context.scene.window_modular_kit.last_report
        if not path or not Path(path).is_file():
            return {"CANCELLED"}
        text = bpy.data.texts.load(path)
        # Open a copy of the current window for the report, preserving its 3D View.
        previous_windows = {window.as_pointer() for window in context.window_manager.windows}
        bpy.ops.wm.window_new()
        new_window = next(window for window in context.window_manager.windows if window.as_pointer() not in previous_windows)
        area = max(new_window.screen.areas,key=lambda item:item.width*item.height)
        area.type = "TEXT_EDITOR"
        area.spaces.active.text = text
        return {"FINISHED"}


class WMK_PT_panel(bpy.types.Panel):
    bl_label = bl_info["name"] + " " + ".".join(map(str,bl_info["version"]))
    bl_idname = "WMK_PT_panel"
    bl_space_type = "VIEW_3D"
    bl_region_type = "UI"
    bl_category = bl_info["name"]

    def draw(self,context):
        layout = self.layout
        settings = context.scene.window_modular_kit
        controls = layout.column()
        controls.enabled = not jobs.busy()
        controls.prop(settings,"generation_mode")
        if settings.generation_mode == PLAIN_WALL:
            for field in ("wall_width_cm","wall_height_cm","wall_thickness_cm"):
                controls.prop(settings,field)
        else:
            self.draw_window_fields(controls,settings)
        controls.prop(settings,"output_directory")
        controls.prop(settings,"output_mode")
        controls.operator("modular_kit.generate_export",icon="EXPORT")
        self.draw_result(layout,settings)

    def draw_window_fields(self,controls,settings):
        controls.prop(settings,"preset")
        dimensions = controls.column(align=True)
        dimensions.enabled = settings.preset=="CUSTOM"
        for field in ("opening_width_cm","opening_height_cm","sill_height_cm"):
            dimensions.prop(settings,field)
        fixed = controls.box()
        fixed.label(text="Wall {:g} x {:g} x {:g} cm".format(*(STANDARDS[key]*100 for key in ("wall_width","wall_depth","wall_height"))))
        fixed.label(text="Frame {:g} x {:g} cm | Glass {:g} mm".format(STANDARDS["frame_visible_width"]*100,STANDARDS["frame_depth"]*100,STANDARDS["glass_thickness"]*1000))
        fixed.label(text="Bevel {:g} mm / {:g} | Smooth {:g} deg".format(STANDARDS["bevel_width"]*1000,STANDARDS["bevel_segments"],STANDARDS["smooth_angle_degrees"]))

    def draw_result(self,layout,settings):
        if settings.last_message:
            result = layout.box()
            result.label(text=settings.last_status,icon="CHECKMARK" if settings.last_status=="PASS" else "ERROR" if settings.last_status in {"FAIL","INVALID"} else "INFO")
            # UI width is limited: wrap messages and paths instead of silently clipping.
            import textwrap
            for line in textwrap.wrap(settings.last_message,width=43):
                result.label(text=line)
            for line in textwrap.wrap(settings.last_directory,width=43,break_long_words=True):
                result.label(text=line)
            if settings.last_directory:
                result.operator("modular_kit.open_folder",icon="FILE_FOLDER")
            if settings.last_report:
                result.operator("modular_kit.open_report",icon="TEXT")
            if settings.last_status=="PASS" and settings.last_blend:
                result.operator("modular_kit.open_result",icon="BLENDER")


CLASSES = (WMK_Settings,WMK_OT_generate,WMK_OT_open_result,WMK_OT_open_folder,WMK_OT_open_report,WMK_PT_panel)


def register():
    check_runtime()
    for cls in CLASSES:
        bpy.utils.register_class(cls)
    bpy.types.Scene.window_modular_kit = PointerProperty(type=WMK_Settings)


def unregister():
    if bpy.app.timers.is_registered(jobs.poll):
        bpy.app.timers.unregister(jobs.poll)
    if hasattr(bpy.types.Scene,"window_modular_kit"):
        del bpy.types.Scene.window_modular_kit
    for cls in reversed(CLASSES):
        bpy.utils.unregister_class(cls)


if __name__=="__main__":
    register()
