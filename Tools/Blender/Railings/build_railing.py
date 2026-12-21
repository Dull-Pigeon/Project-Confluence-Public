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

"""Build the four railing FBXs with Blender 5.2.3 LTS in a fresh background process.
blender --background --factory-startup --python-exit-code 1 --python build_railing.py -- ./railing-output
All design dimensions below are in cm. Blender +Y maps to Unreal -Y.
"""
from pathlib import Path
import math
import sys
import bpy
import bmesh
from mathutils import Vector

assert bpy.app.background and bpy.app.version >= (5, 2, 3)
if '--' not in sys.argv or len(sys.argv) != sys.argv.index('--') + 2:
    raise SystemExit("Pass one new output directory after --")
OUT = Path(sys.argv[-1]).expanduser().resolve()
OUT.mkdir(parents=True, exist_ok=False)
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.context.scene.unit_settings.system = 'METRIC'
bpy.context.scene.unit_settings.scale_length = 0.01
metal = bpy.data.materials.new('M_Railing_PaintedMetal')
metal.diffuse_color = (0.036, 0.081, 0.085, 1)
metal.roughness = 0.37
metal.metallic = 0.28


def part(bm, center, size, radius, sides=0, extrusion=None):
    # Keep horizontal extrusion ends planar even at very large X scales.
    if sides:
        verts = bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False,
            segments=sides, radius1=0.5, radius2=0.5, depth=1)['verts']
    else:
        verts = bmesh.ops.create_cube(bm, size=1)['verts']
    for v in verts:
        v.co = Vector([(c + a * d) for c, a, d in zip(center, v.co, size)])
    edges = {e for v in verts for e in v.link_edges}
    if sides:
        edges = {e for e in edges if all(v.co.z > center[2] for v in e.verts)}
    elif extrusion is not None:
        edges = {e for e in edges if abs(e.verts[1].co[extrusion] - e.verts[0].co[extrusion]) > 0.5}
    bmesh.ops.bevel(bm, geom=list(edges), offset=radius,
                    segments=3 if not sides else 1, affect='EDGES', profile=0.5)


def export(kind, size, bevel):
    name = 'SM_Railing_' + kind
    bm = bmesh.new()
    if kind == 'Post':
        part(bm, (4, 4, 0.4), (8, 8, 0.8), 0.12)
        part(bm, (4, 4, 53.9), (4, 4, 106.2), bevel)
        for x in (1.12, 6.88):
            for y in (1.12, 6.88):
                part(bm, (x, y, 0.89), (1.56, 1.56, 0.18), 0.035, 12)
                part(bm, (x, y, 1.28), (1.23, 1.23, 0.6), 0.055, 6)
    else:
        part(bm, [d/2 for d in size], size, bevel, extrusion=2 if kind == 'Picket' else 0)
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    assert all(e.is_manifold and e.is_contiguous for e in bm.edges)
    assert bm.calc_volume(signed=True) > 0
    for face in bm.faces:
        face.smooth = True
    for edge in bm.edges:
        edge.smooth = edge.calc_face_angle() < math.radians(48)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    bpy.ops.object.select_all(action='DESELECT')
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    mesh.materials.append(metal)
    bpy.ops.object.mode_set(mode='EDIT')
    bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.uv.smart_project(angle_limit=math.radians(55), island_margin=0.003,
                             margin_method='FRACTION', scale_to_bounds=False)
    bpy.ops.object.mode_set(mode='OBJECT')
    normal = obj.modifiers.new('Preserve planar highlights', 'WEIGHTED_NORMAL')
    normal.keep_sharp = True
    normal.weight = 75
    bpy.ops.object.modifier_apply(modifier=normal.name)
    assert not mesh.validate() and mesh.uv_layers.active
    for axis, dim in enumerate(size):
        assert abs(obj.dimensions[axis]-dim) < 0.001
        assert abs(min(v.co[axis] for v in mesh.vertices)) < 1e-6
    print(name, len(mesh.loop_triangles), 'triangles', tuple(obj.dimensions))
    bpy.ops.export_scene.fbx(filepath=str(OUT/(name+'.fbx')), use_selection=True,
        object_types={'MESH'}, apply_unit_scale=True, apply_scale_options='FBX_SCALE_UNITS',
        axis_forward='-Y', axis_up='Z', use_space_transform=True, bake_space_transform=False,
        use_mesh_modifiers=False, mesh_smooth_type='FACE', use_triangles=True,
        bake_anim=False, add_leaf_bones=False, path_mode='STRIP')


export('Post', (8, 8, 107), 0.16)
export('Picket', (1.5, 1.5, 97), 0.085)
export('Handrail', (100, 5, 3), 0.36)
export('BottomRail', (100, 3, 2), 0.19)
