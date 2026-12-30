# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Dull-Pigeon

"""Validate the saved .blend and exported FBXs in background Blender.

Never saves over the .blend or FBXs. Each invocation reserves a new report directory.
Ray tests measure evaluated geometry; UV intersections use triangle clipping.
"""
import argparse
from dataclasses import replace
from datetime import datetime, timezone
import hashlib
import json
import math
from pathlib import Path
import sys
import traceback
import bpy
import bmesh
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from mathutils.kdtree import KDTree

sys.path.insert(0,str(Path(__file__).resolve().parent))
from window_kit import (Parameters, PlainWallParameters, NAMES, REVISION, BLEND_FILENAME,
                        PLAIN_WALL, WINDOW_WALL, PIVOT_CONVENTION, check_runtime,
                        make_wall, new_collection, select_only, asset_names, asset_tag, blend_filename,
                        corner_offset)

TOL = {"length_m":1e-5,"transform":1e-6,"normal":2e-4,
       "triangle_area_m2":1e-12,"uv_triangle_area":1e-12,
       "uv_overlap_area":1e-10,"uv_bounds":1e-6,"uv_projection":1e-6,
       "uv_area_ratio":1e-5,"ray_edge_inset_m":1e-4,"wall_volume_m3":1e-6}


def require(condition, message):
    if not condition:
        raise AssertionError(message)


def near(actual,expected,tol=None):
    tol = TOL["length_m"] if tol is None else tol
    require(abs(actual-expected)<=tol,f"Expected {expected}, got {actual} (tolerance {tol})")


def evaluated_mesh(obj):
    depsgraph = bpy.context.evaluated_depsgraph_get()
    return bpy.data.meshes.new_from_object(obj.evaluated_get(depsgraph),preserve_all_data_layers=True,depsgraph=depsgraph)


def bounds(obj,mesh=None):
    points = [obj.matrix_world @ v.co for v in (mesh or obj.data).vertices]
    return [min(v[i] for v in points) for i in range(3)], [max(v[i] for v in points) for i in range(3)]


def compare_bounds(actual,expected):
    for a,e in zip(actual[0]+actual[1],expected[0]+expected[1]):
        near(a,e)
    return {"min_m":actual[0],"max_m":actual[1],"dimensions_m":[b-a for a,b in zip(*actual)]}


def tree_for(obj,p,mesh=None):
    # Subtract the corner offset to cast rays in centered coordinates.
    mesh = mesh or obj.data
    offset = corner_offset(p)
    return BVHTree.FromPolygons([obj.matrix_world @ v.co - offset for v in mesh.vertices],
                               [tuple(face.vertices) for face in mesh.polygons],all_triangles=False,epsilon=0.0)


def ray(tree,start,direction,length=10):
    return tree.ray_cast(Vector(start),Vector(direction),length)[0]


def geometry_quality(obj,mesh=None):
    mesh = mesh or obj.data
    mesh.calc_loop_triangles()
    require(all(all(math.isfinite(c) for c in v.co) for v in mesh.vertices),"Non-finite coordinates")
    min_area = min(t.area for t in mesh.loop_triangles)
    require(min_area>TOL["triangle_area_m2"],f"Degenerate triangles, min area {min_area}")
    bm = bmesh.new()
    try:
        bm.from_mesh(mesh)
        bad = [e.index for e in bm.edges if not e.is_manifold or not e.is_contiguous]
        require(not bad,f"Non-manifold or inconsistent winding edges: {bad[:20]}")
        require(all(v.is_manifold for v in bm.verts),"Non-manifold vertices")
        volume = bm.calc_volume(signed=True)
        require(volume>0,"Inward normals or zero/negative signed volume")
        pending = set(bm.faces)
        components = 0
        while pending:
            components += 1
            stack = [pending.pop()]
            while stack:
                face = stack.pop()
                for edge in face.edges:
                    for other in edge.link_faces:
                        if other in pending:
                            pending.remove(other)
                            stack.append(other)
        require(components==1,f"Expected one connected solid, got {components}")
    finally:
        bm.free()
    minimum_dot = 1.0
    flat_error = 0.0
    for face in mesh.polygons:
        for index in face.loop_indices:
            normal = mesh.corner_normals[index].vector
            require(all(math.isfinite(v) for v in normal),"Non-finite corner normal")
            near(normal.length,1,TOL["normal"])
            dot = normal.dot(face.normal)
            minimum_dot = min(minimum_dot,dot)
            require(dot>0,"Corner normal faces against geometric normal")
            if face.area > .01:
                flat_error = max(flat_error,(normal-face.normal).length)
    require(flat_error<TOL["normal"],f"Large planar faces have bent normals: {flat_error}")
    return {"vertices":len(mesh.vertices),"polygons":len(mesh.polygons),"triangles":len(mesh.loop_triangles),
            "signed_volume_m3":volume,"components":components,"min_triangle_area_m2":min_area,
            "min_corner_normal_dot":minimum_dot,"max_large_plane_normal_error":flat_error,
            "non_manifold_edges":0}


def cross(a,b,c):
    return (b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0])


def signed_area(poly):
    return sum(poly[i][0]*poly[(i+1)%len(poly)][1]-poly[(i+1)%len(poly)][0]*poly[i][1]
               for i in range(len(poly)))/2 if len(poly)>=3 else 0


def intersection_area(first,second):
    clip = second if signed_area(second)>0 else list(reversed(second))
    polygon = list(first)
    for i in range(3):
        a,b = clip[i],clip[(i+1)%3]
        previous = polygon
        polygon = []
        if not previous:
            break
        for j,end in enumerate(previous):
            start = previous[j-1]
            ds,de = cross(a,b,start),cross(a,b,end)
            if (ds>=0)!=(de>=0):
                t = ds/(ds-de)
                polygon.append((start[0]+t*(end[0]-start[0]),start[1]+t*(end[1]-start[1])))
            if de>=0:
                polygon.append(end)
    return abs(signed_area(polygon))


def uv_quality(mesh,tiled_cube=False):
    require(bool(mesh.uv_layers),"No UV map")
    mesh.calc_loop_triangles()
    uv = mesh.uv_layers.active.data
    require(len(uv)==len(mesh.loops),"UV loop count differs from mesh loop count")
    triangles = []
    min_area = 1.0
    all_points = [tuple(item.uv) for item in uv]
    outside = sum(any(c < -TOL["uv_bounds"] or c > 1+TOL["uv_bounds"] for c in point) for point in all_points)
    for t in mesh.loop_triangles:
        poly = [tuple(uv[index].uv) for index in t.loops]
        require(all(math.isfinite(c) for point in poly for c in point),"UV is non-finite")
        if not tiled_cube:
            require(all(-TOL["uv_bounds"]<=c<=1+TOL["uv_bounds"] for point in poly for c in point),"UV outside 0..1")
        area = abs(signed_area(poly))
        min_area = min(min_area,area)
        require(area>TOL["uv_triangle_area"],f"Degenerate UV triangle {t.index}: {area}")
        xs,ys = zip(*poly)
        triangles.append((min(xs),max(xs),min(ys),max(ys),t.index,poly))
    triangles.sort(key=lambda x:x[0])
    overlaps = []
    max_overlap = 0.0
    for i,a in enumerate(triangles):
        for b in triangles[i+1:]:
            if b[0]>=a[1]:
                break
            if b[2]>=a[3] or a[2]>=b[3]:
                continue
            area = intersection_area(a[5],b[5])
            max_overlap = max(max_overlap,area)
            if area>TOL["uv_overlap_area"]:
                overlaps.append([a[4],b[4],area])
    if not tiled_cube:
        require(not overlaps,f"UV triangle overlaps: {overlaps[:10]}")
    return {"layer":mesh.uv_layers.active.name,"triangles_checked":len(triangles),
            "min_triangle_area":min_area,"max_pair_intersection_area":max_overlap,"overlapping_pairs":len(overlaps),
            "uv_min":[min(point[i] for point in all_points) for i in range(2)],
            "uv_max":[max(point[i] for point in all_points) for i in range(2)],"loops_outside_01":outside,
            "usage":("Tiling Cube UV0: projected overlap and UV outside 0..1 permitted; exact projection checked separately; not lightmap UV"
                     if tiled_cube else "Unique non-overlapping 0..1 UV0 per mesh")}


def cube_uv_projection_check(obj,p):
    """Reproject an unsaved clone and compare every actual loop UV, plus meter density."""
    require(bool(obj.data.uv_layers),"No UV map for Cube Projection")
    original = [tuple(item.uv) for item in obj.data.uv_layers.active.data]
    mesh = obj.data.copy()
    offset = corner_offset(p)
    for vertex in mesh.vertices:
        vertex.co -= offset
    clone = bpy.data.objects.new("TEST_CubeProjection_Recompute",mesh)
    bpy.context.scene.collection.objects.link(clone)
    try:
        select_only(clone)
        bpy.ops.object.mode_set(mode="EDIT")
        bpy.ops.mesh.select_all(action="SELECT")
        bpy.ops.uv.cube_project(cube_size=2.0,correct_aspect=True,
                               clip_to_bounds=False,scale_to_bounds=False)
        bpy.ops.object.mode_set(mode="OBJECT")
        expected = [tuple(item.uv) for item in mesh.uv_layers.active.data]
        require(len(original)==len(expected),"Projection loop count mismatch")
        error = max(abs(a-b) for x,y in zip(original,expected) for a,b in zip(x,y))
        require(error<=TOL["uv_projection"],f"Wall UV differs from Cube Size=2, Scale/Clip Off: {error}")
        near(p.wall_uv_cube_size,2.0)
        obj.data.calc_loop_triangles()
        ratios = []
        for tri in obj.data.loop_triangles:
            coords = [original[index] for index in tri.loops]
            ratio = abs(signed_area(coords))/tri.area
            near(ratio,.25,TOL["uv_area_ratio"])
            ratios.append(ratio)
        return {"operator":"bpy.ops.uv.cube_project","cube_size":2.0,"scale_to_bounds":False,
                "clip_to_bounds":False,"max_recomputed_loop_uv_error":error,
                "UV_area_per_m2_min":min(ratios),"UV_area_per_m2_max":max(ratios),
                "linear_density_UV_per_meter":0.5}
    finally:
        if clone.mode!="OBJECT":
            bpy.ops.object.mode_set(mode="OBJECT")
        bpy.data.objects.remove(clone,do_unlink=True)
        bpy.data.meshes.remove(mesh)


def uv_method_check(obj,p):
    expected_method = "CUBE" if obj.name==asset_names(p)[0] else "SMART"
    require(obj.get("uv_projection_method")==expected_method,"UV projection provenance mismatch")
    settings = json.loads(obj["uv_projection_settings_json"])
    if expected_method=="CUBE":
        require(settings==dict(cube_size=2.0,correct_aspect=True,clip_to_bounds=False,scale_to_bounds=False),"Wrong Cube Projection settings")
        details = cube_uv_projection_check(obj,p)
    else:
        near(settings["angle_limit"],math.radians(66),1e-6)
        near(settings["island_margin"],p.uv_island_margin,1e-6)
        require(settings["margin_method"]=="FRACTION" and not settings["scale_to_bounds"],"Wrong Smart Project settings")
        details = {"operator":"bpy.ops.uv.smart_project","settings":settings}
    return {"method":expected_method,**details}


def origin_scale(obj):
    for v in obj.matrix_world.translation:
        near(v,0,TOL["transform"])
    for v in obj.location:
        near(v,0,TOL["transform"])
    for v in obj.scale:
        near(v,1,TOL["transform"])
    for v in obj.rotation_euler:
        near(v,0,TOL["transform"])
    require(obj.parent is None,"Unexpected parent transform")
    return {"origin_m":list(obj.matrix_world.translation),"scale":list(obj.scale),"rotation_radians":list(obj.rotation_euler)}


def opening_measurements(obj,p,mesh=None,floor=None):
    floor = p.sill_height==0 if floor is None else floor
    tree = tree_for(obj,p,mesh)
    zc = p.sill_height+p.opening_height/2
    left,right = ray(tree,(0,0,zc),(-1,0,0)),ray(tree,(0,0,zc),(1,0,0))
    top = ray(tree,(0,0,zc),(0,0,1))
    require(left is not None and right is not None and top is not None,"Opening boundaries absent")
    near(left.x,-p.opening_width/2)
    near(right.x,p.opening_width/2)
    near(top.z,p.sill_height+p.opening_height)
    bottom = ray(tree,(0,0,zc),(0,0,-1))
    if floor:
        require(bottom is None,"Floor opening has residual bottom surface")
    else:
        require(bottom is not None,"Window sill surface absent")
        near(bottom.z,p.sill_height)
        near(top.z-bottom.z,p.opening_height)
    samples = 0
    # Rays pass through the whole 20cm wall in both directions, including near edges.
    fractions = [.0001,.01,.15,.33,.5,.67,.85,.99,.9999]
    for fx in fractions:
        for fz in fractions:
            x = -p.opening_width/2+p.opening_width*fx
            z = p.sill_height+p.opening_height*fz
            for sign in (-1,1):
                require(ray(tree,(x,sign*(p.wall_depth/2+.1),z),(0,-sign,0),p.wall_depth+.2) is None,
                        f"Opening occluded at x={x}, z={z}, direction={sign}")
                samples += 1
    bottom_probes = 0
    if floor:
        xs = [-p.opening_width/2+1e-6]+[-p.opening_width/2+p.opening_width*i/18 for i in range(1,18)]+[p.opening_width/2-1e-6]
        for x in xs:
            for z in (0,1e-7,1e-5,1e-4):
                for sign in (-1,1):
                    require(ray(tree,(x,sign*(p.wall_depth/2+.1),z),(0,-sign,0),p.wall_depth+.2) is None,
                            f"Residual floor sliver at x={x}, z={z}")
                    bottom_probes += 1
            for y in (-p.wall_depth/2+1e-5,-p.wall_depth/4,0,p.wall_depth/4,p.wall_depth/2-1e-5):
                require(ray(tree,(x,y,zc),(0,0,-1),zc+.1) is None,
                        f"Residual threshold/bottom plane at x={x}, y={y}")
                bottom_probes += 1
    side_x = (p.wall_width+p.opening_width)/4
    top_z = (p.wall_height+p.sill_height+p.opening_height)/2
    for x,z in ((-side_x,zc),(side_x,zc),(0,top_z)):
        hit = ray(tree,(x,-.3,z),(0,1,0),.6)
        require(hit is not None,"Expected solid wall outside opening")
        near(hit.y,-p.wall_depth/2)
        rear = ray(tree,(x,.3,z),(0,-1,0),.6)
        require(rear is not None,"Wall rear face absent")
        near(rear.y,p.wall_depth/2)
    return {"opening_width_m":right.x-left.x,"opening_top_m":top.z,
            "opening_bottom_m":0.0 if floor else bottom.z,"opening_height_m":top.z-(0.0 if floor else bottom.z),
            "through_rays":samples,"floor_bottom_surface_absent":floor,
            "bottom_edge_additional_rays":bottom_probes,"corner_rays_excluded":0}


def wall_exact_volume(obj,p,mesh=None):
    mesh = mesh or obj.data
    bm = bmesh.new()
    try:
        bm.from_mesh(mesh)
        actual = bm.calc_volume(signed=True)
    finally:
        bm.free()
    expected = p.wall_width*p.wall_depth*p.wall_height-p.opening_width*p.opening_height*p.wall_depth
    near(actual,expected,TOL["wall_volume_m3"])
    return {"expected_volume_m3":expected,"actual_volume_m3":actual,"absolute_error_m3":abs(actual-expected)}


def plain_wall_geometry(obj,p,triangulated=False):
    details = geometry_quality(obj)
    require((details["vertices"],details["polygons"])==(8,12 if triangulated else 6),
            "Plain Wall must be a solid rectangular block")
    volume = p.wall_width*p.wall_depth*p.wall_height
    near(details["signed_volume_m3"],volume,max(volume*1e-5,1e-12))
    for face in obj.data.polygons:
        for index in face.loop_indices:
            near((obj.data.corner_normals[index].vector-face.normal).length,0,TOL["normal"])
    return details


def material_slots(obj):
    return [slot.material.name if slot.material else None for slot in obj.material_slots]


def preserve_existing_assets(workspace,record):
    snapshot = json.loads(record.read_text(encoding="utf-8"))
    require(snapshot["status"]=="PASS","Baseline inspection did not pass")
    for relative,digest in snapshot["preserved_assets"].items():
        path = (workspace/relative).resolve()
        require(path.is_relative_to(workspace.resolve()),"Preservation path leaves workspace")
        require(path.is_file(),f"Existing asset missing: {relative}")
        require(hashlib.sha256(path.read_bytes()).hexdigest()==digest,f"Existing asset changed: {relative}")
    return {"preserved_asset_count":len(snapshot["preserved_assets"]),"all_hashes_unchanged":True,
            "inspection_record":str(record)}


def preserve_handmade_reference(record):
    measurements = json.loads(record.read_text(encoding="utf-8-sig"))
    folder = Path(measurements["reference_directory"])
    expected_names = {"SM_Wall_200_Window_120x140.fbx","SM_Window_Frame_120x140.fbx"}
    require(set(measurements["files"])==expected_names,"Unexpected manual reference file list")
    for name,entry in measurements["files"].items():
        actual = hashlib.sha256((folder/name).read_bytes()).hexdigest()
        require(actual==entry["sha256_before"]==entry["sha256_after"],f"Handmade reference changed: {name}")
    return {"reference_file_count":2,"all_hashes_unchanged":True,"reference_directory":str(folder)}


def measured_120x140_parameter_match(record,p):
    measured = json.loads(record.read_text(encoding="utf-8-sig"))["files"]
    wall = measured["SM_Wall_200_Window_120x140.fbx"]["objects"][0]
    frame = measured["SM_Window_Frame_120x140.fbx"]["objects"][0]
    for actual,expected in zip(wall["dimensions_m"],(p.wall_width,p.wall_depth,p.wall_height)):
        near(actual,expected)
    for actual,expected in zip(wall["opening_width_height_m"],(p.opening_width,p.opening_height)):
        near(actual,expected)
    near(wall["sill_height_world_m"],p.sill_height)
    for width in frame["rail_widths_left_right_bottom_top_m"]:
        near(width,p.frame_visible_width)
    near(frame["dimensions_m"][1],p.frame_depth)
    near(frame["world_bounds_m"][0][1],p.frame_front)
    near(frame["world_bounds_m"][1][1],p.frame_front+p.frame_depth)
    near(frame["world_bounds_m"][0][2],p.sill_height)
    near(frame["world_bounds_m"][1][2],p.sill_height+p.opening_height)
    for obj in (wall,frame):
        for coordinate in obj["origin_world_m"]:
            near(coordinate,0)
    return {"wall_opening_frame_and_installation_match":True,"sill_height_m":p.sill_height,
            "frame_visible_width_m":p.frame_visible_width,"frame_depth_m":p.frame_depth,
            "glass_source":"The design specifies 8 mm glass centered in the frame with 10 mm overlap per edge. No original glass reference was available."}


def modifier_policy(obj,p=None):
    p = p or Parameters()
    frame_types = ["BEVEL"]+(["WEIGHTED_NORMAL"] if p.frame_use_weighted_normals else [])+["NODES"]
    expected = {"SRC_Wall":["BOOLEAN"],"SRC_Frame":frame_types,"SRC_Glass":[]}[obj.name]
    types = [m.type for m in obj.modifiers]
    require(types==expected,f"Modifier policy mismatch for {obj.name}: {types}, expected {expected}")
    require(all(m.show_viewport and m.show_render for m in obj.modifiers),"Disabled source modifier")
    return {"modifiers":[{"name":m.name,"type":m.type} for m in obj.modifiers],
            "has_bevel":"BEVEL" in types,"has_weighted_normal":"WEIGHTED_NORMAL" in types}


def weighted_normal_evidence(run,manifest,p):
    if not p.frame_use_weighted_normals:
        return {"weighted_normal_retained":False}
    evidence = json.loads((run/"shading_comparison.json").read_text(encoding="utf-8"))
    require(evidence==manifest["weighted_normal_justification"],"Evidence differs from manifest")
    retained_standard = manifest.get("workflow")=="BLENDER_NATIVE_UI" and evidence.get("confirmed_stack_retained")
    require(evidence.get("status")=="PASS" and (evidence.get("weighted_normal_justified") or retained_standard),"No passing A/B evidence")
    require(evidence["blender_version"]==bpy.app.version_string and evidence["build_hash"]==bpy.app.build_hash.decode(),"A/B build mismatch")
    actual_parameters = dict(manifest["parameters"])
    comparison_parameters = dict(evidence["parameters"])
    actual_parameters.pop("frame_use_weighted_normals")
    comparison_parameters.pop("frame_use_weighted_normals")
    require(actual_parameters==comparison_parameters,"A/B geometry parameters differ")
    require(evidence["fbx_settings"]==manifest["fbx_settings"],"A/B FBX settings differ")
    without = evidence["variants"]["without_weighted_normal"]["FBX_reimport"]["max_large_plane_normal_error"]
    with_weighted = evidence["variants"]["with_weighted_normal"]["FBX_reimport"]["max_large_plane_normal_error"]
    require(with_weighted<=TOL["normal"] and (retained_standard or (without>TOL["normal"] and with_weighted<without*.1)),
            "Frame normals failed the applicable FBX tolerance or improvement check")
    return {"weighted_normal_retained":True,"without_weighted_normal_error":without,
            "with_weighted_normal_error":with_weighted,"tolerance":TOL["normal"],
            "scope":"Comparison of frame normals after FBX reimport at the same size. Inspect highlights in Blender."}


def wall_modular_edges(obj,p):
    vertices = [v.co for v in obj.data.vertices]
    for x in (0,p.wall_width):
        for y in (0,p.wall_depth):
            for z in (0,p.wall_height):
                require(any((v-Vector((x,y,z))).length<TOL["length_m"] for v in vertices),
                        f"Square module corner missing: {(x,y,z)}")
    tree = tree_for(obj,p)
    checks = 0
    # Probe the full side planes very close to their outside perimeter; a bevel fails.
    for side in (-1,1):
        for y in (-p.wall_depth/2+1e-4,0,p.wall_depth/2-1e-4):
            for z in (1e-4,p.wall_height/2,p.wall_height-1e-4):
                hit = ray(tree,(side*(p.wall_width/2+.2),y,z),(-side,0,0),.4)
                require(hit is not None,"Modular side plane missing near outer edge")
                near(hit.x,side*p.wall_width/2)
                checks += 1
    return {"unchamfered_outer_corners":8,"side_plane_probes":checks,
            "adjacent_module_translation_x_m":p.wall_width,"geometric_side_plane_gap_m":0.0,
            "scope":"Geometric alignment only; engine lighting seam remains a visual review"}


def bevel_check(obj,p):
    modifiers = [m for m in obj.modifiers if m.type=="BEVEL"]
    require(len(modifiers)==1,"Expected one editable bevel")
    bevel = modifiers[0]
    near(bevel.width,p.bevel_width)
    require(bevel.segments==p.bevel_segments,"Bevel segment count mismatch")
    require(bevel.show_viewport and bevel.show_render,"Bevel disabled")
    return {"width_m":bevel.width,"segments":bevel.segments,"harden_normals":bevel.harden_normals}


def smooth_check(obj,p):
    modifiers = [m for m in obj.modifiers if m.type=="NODES" and m.node_group and "Smooth by Angle" in m.node_group.name]
    require(len(modifiers)==1,"Smooth by Angle geometry-nodes asset missing")
    modifier = modifiers[0]
    socket = next(s for s in modifier.node_group.interface.items_tree
                  if s.item_type=="SOCKET" and s.in_out=="INPUT" and s.name=="Angle")
    angle = getattr(modifier.properties.inputs,socket.identifier).value
    near(angle,math.radians(p.smooth_angle_degrees),1e-6)
    require(modifier.show_viewport and modifier.show_render,"Smooth by Angle disabled")
    return {"node_group":modifier.node_group.name,"angle_degrees":math.degrees(angle),"api":"object.shade_auto_smooth -> bundled geometry-nodes asset"}


def frame_measurements(obj,p):
    tree = tree_for(obj,p)
    zc = p.sill_height+p.opening_height/2
    yc = p.frame_front+p.frame_depth/2
    inner_x = ray(tree,(0,yc,zc),(1,0,0))
    outer_x = ray(tree,(p.wall_width,yc,zc),(-1,0,0))
    bottom = ray(tree,(0,yc,zc),(0,0,-1))
    top = ray(tree,(0,yc,zc),(0,0,1))
    require(all(v is not None for v in (inner_x,outer_x,bottom,top)),"Frame boundaries missing")
    near(inner_x.x,p.opening_width/2-p.frame_visible_width)
    near(outer_x.x,p.opening_width/2)
    near(outer_x.x-inner_x.x,p.frame_visible_width)
    near(bottom.z,p.sill_height+p.frame_visible_width)
    near(top.z,p.sill_height+p.opening_height-p.frame_visible_width)
    offset = corner_offset(p)
    points = [v.co - offset for v in obj.data.vertices]
    for x,y in ((p.opening_width/2,p.frame_front+p.bevel_width),
                (p.opening_width/2-p.bevel_width,p.frame_front)):
        require(any(abs(v.x-x)<TOL["length_m"] and abs(v.y-y)<TOL["length_m"] for v in points),
                f"Expected 5mm bevel endpoint absent: {x}, {y}")
    # Three curved intervals -> four vertices on the quarter-circle cross section.
    # Only the long straight vertical edges belong to this 2D cross section;
    # the spherical corner patches contain additional, unrelated (x,y) samples.
    straight_indices = set()
    for edge in obj.data.edges:
        a,b = (obj.data.vertices[index].co for index in edge.vertices)
        if abs(a.x-b.x)<1e-6 and abs(a.y-b.y)<1e-6 and abs(a.z-b.z)>p.opening_height*.5:
            straight_indices.update(edge.vertices)
    section = {(round(v.x,6),round(v.y,6)) for index,v in enumerate(points) if index in straight_indices
               if p.opening_width/2-p.bevel_width-1e-6<=v.x<=p.opening_width/2+1e-6
               and p.frame_front-1e-6<=v.y<=p.frame_front+p.bevel_width+1e-6}
    require(len(section)==p.bevel_segments+1,f"Bevel section has {len(section)} samples, expected {p.bevel_segments+1}")
    thickness_samples = []
    for x,z in ((-p.opening_width/2+p.frame_visible_width/2,zc),
                (p.opening_width/2-p.frame_visible_width/2,zc),
                (0,p.sill_height+p.frame_visible_width/2),
                (0,p.sill_height+p.opening_height-p.frame_visible_width/2)):
        front = ray(tree,(x,-.3,z),(0,1,0),.6)
        back = ray(tree,(x,.3,z),(0,-1,0),.6)
        require(front is not None and back is not None,"Frame rail front/back surface absent")
        near(front.y,p.frame_front)
        near(back.y,p.frame_front+p.frame_depth)
        thickness_samples.append({"front_y_m":front.y+offset.y,"back_y_m":back.y+offset.y,
                                  "thickness_m":back.y-front.y})
    return {"nominal_visible_rail_width_m":outer_x.x-inner_x.x,
            "inner_aperture_m":[2*inner_x.x,top.z-bottom.z],"bevel_cross_section_vertices":len(section),
            "four_rail_thickness_probes":thickness_samples,"center_y_m":yc+offset.y}


def glass_measurements(obj,p):
    local_lo,local_hi = bounds(obj)
    offset = corner_offset(p)
    lo,hi = Vector(local_lo) - offset, Vector(local_hi) - offset
    near(hi[1]-lo[1],p.glass_thickness)
    inner_x = p.opening_width/2-p.frame_visible_width
    inner_lo = p.sill_height+p.frame_visible_width
    inner_hi = p.sill_height+p.opening_height-p.frame_visible_width
    overlaps = [hi[0]-inner_x,-inner_x-lo[0],inner_lo-lo[2],hi[2]-inner_hi]
    for value in overlaps:
        near(value,p.glass_overlap)
    near((lo[1]+hi[1])/2,p.glass_y)
    front_gap = lo[1]-p.frame_front
    back_gap = p.frame_front+p.frame_depth-hi[1]
    require(min(front_gap,back_gap)>p.bevel_width,"Glass touches exposed bevel/front/back surface")
    wall_reveal_front = p.frame_front+p.wall_depth/2
    wall_reveal_back = p.wall_depth/2-(p.frame_front+p.frame_depth)
    require(min(wall_reveal_front,wall_reveal_back)>TOL["length_m"],"Frame not recessed within centered wall")
    return {"thickness_m":hi[1]-lo[1],"rail_overlaps_m":overlaps,
            "y_range_m":[local_lo[1],local_hi[1]],"center_y_m":(local_lo[1]+local_hi[1])/2,
            "front_surface_recess_m":front_gap,"back_surface_clearance_m":back_gap,
            "wall_reveals_front_back_m":[wall_reveal_front,wall_reveal_back],
            "intended_intersection":"Only hidden glass edges are buried in the frame rails"}


def fbx_metadata(path,expected_vertices):
    from io_scene_fbx.parse_fbx import parse
    root,version = parse(str(path))
    settings = next(c for c in root.elems if c.id==b"GlobalSettings")
    props = next(c for c in settings.elems if c.id==b"Properties70")
    values = {p.props[0].decode():(p.props[-1].decode() if isinstance(p.props[-1],bytes) else p.props[-1])
              for p in props.elems if p.id==b"P"}
    near(values["UnitScaleFactor"],100,1e-6)  # FBX centimeters per authored meter.
    axes = tuple(values[key] for key in ("UpAxis","UpAxisSign","FrontAxis","FrontAxisSign","CoordAxis","CoordAxisSign"))
    require(axes==(2,1,1,1,0,-1),"FBX axes differ from the R01 export convention")
    objects = next(c for c in root.elems if c.id==b"Objects")
    model, = [c for c in objects.elems if c.id==b"Model"]
    geometry, = [c for c in objects.elems if c.id==b"Geometry"]
    properties = next(c for c in model.elems if c.id==b"Properties70")
    model_properties = {entry.props[0]:entry.props[4:] for entry in properties.elems if entry.id==b"P"}
    transforms = {}
    for name in ("Lcl Translation","Lcl Rotation","Lcl Scaling","GeometricTranslation","GeometricRotation",
                 "GeometricScaling","PreRotation","PostRotation","RotationPivot","ScalingPivot",
                 "RotationOffset","ScalingOffset"):
        default = (1,1,1) if name.endswith("Scaling") else (0,0,0)
        # Blender already wrote this axis conversion for R01 with -Y forward.
        expected = (0,0,180) if name=="Lcl Rotation" else default
        actual = model_properties.get(name.encode(),default)
        require(len(actual)==3,f"Invalid FBX {name}")
        for a,e in zip(actual,expected):
            if name=="Lcl Rotation":
                near((a-e+180)%360-180,0,1e-4)
            else:
                near(a,e,TOL["transform"])
        transforms[name] = list(actual)
    coordinates = next(c.props[0] for c in geometry.elems if c.id==b"Vertices")
    require(len(coordinates)==3*len(expected_vertices),"FBX control point count differs from EXPORT")
    # Compare in exporter vertex order before any axis or node conversion by an importer.
    for index,expected in enumerate(expected_vertices):
        for a,e in zip(coordinates[3*index:3*index+3],expected):
            near(a,e)
    return {"fbx_version":version,"global_settings":values,"node_transforms":transforms,
            "matching_mesh_control_points":len(expected_vertices),
            "control_point_bounds_m":[[min(coordinates[i::3]) for i in range(3)],
                                      [max(coordinates[i::3]) for i in range(3)]]}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("run",type=Path)
    parser.add_argument("--baseline-inspection",type=Path)
    parser.add_argument("--reference-measurements",type=Path)
    args = sys.argv[sys.argv.index("--")+1:]
    opts = parser.parse_args(args)
    run = opts.run.resolve()
    for number in range(1,100000):
        report_dir = run/f"validation_{number:04d}"
        try:
            report_dir.mkdir(exist_ok=False)
            break
        except FileExistsError:
            continue
    report = {"status":"FAIL","revision":REVISION,"started_utc":datetime.now(timezone.utc).isoformat(),
              "run_directory":str(run),"blender_version":bpy.app.version_string,
              "tolerances":TOL,"checks":[],
              "unverified":[{"item":"Visual inspection in Blender","status":"UNVERIFIED"},
                            {"item":"UE5 import/materials/collision/lighting","status":"UNVERIFIED"}],
              "manual_blender":["Inspect front/back opening, frame miters, bevel highlights and glass seating",
                                "Toggle SOURCE/EXPORT visibility one at a time; confirm silhouette and smooth shading",
                                "Inspect UV0 in the UV Editor using a checker texture."],
              "manual_ue5":["Import separately and compare centimeter dimensions with the measured bounds table",
                             "Confirm pivot, axis/facing, smoothing/tangents and material transparency",
                             "Choose collision that preserves the opening. An automatic convex hull may block it.",
                             "Check Lumen, Nanite, glass rendering, lightmap UV1 and lightmap resolution in the target project."]}
    def check(label,fn):
        try:
            details = fn()
            report["checks"].append({"name":label,"status":"PASS","details":details})
            print("PASS "+label,flush=True)
            return details
        except Exception as exc:
            report["checks"].append({"name":label,"status":"FAIL","error":str(exc),"traceback":traceback.format_exc()})
            print("FAIL "+label+": "+str(exc),flush=True)
            return None
    try:
        check("runtime_operator_API",lambda:(check_runtime(),{"version":bpy.app.version_string,"build_hash":bpy.app.build_hash.decode()})[1])
        manifest = json.loads((run/"manifest.json").read_text(encoding="utf-8"))
        require(manifest.get("revision")==REVISION,"Use the archived validator for earlier revisions")
        require(manifest.get("pivot")==PIVOT_CONVENTION,"Unexpected manifest pivot convention")
        mode = manifest.get("generation_mode",WINDOW_WALL)
        require(mode in (PLAIN_WALL,WINDOW_WALL),"Unknown generation mode")
        plain = mode==PLAIN_WALL
        parameter_type = PlainWallParameters if plain else Parameters
        p = parameter_type(**json.loads((run/"parameters.json").read_text(encoding="utf-8")))
        p.validate()
        NAMES = asset_names(p)
        BLEND_FILENAME = blend_filename(p)
        report["asset_tag"] = asset_tag(p)
        report["generation_mode"] = mode
        if plain:
            report["manual_blender"] = ["Inspect the solid wall and UV0 using a checker texture"]
            report["manual_ue5"] = ["Review collision and lighting with the target build configuration"]
        report["parameters"] = manifest["parameters"]
        def hashes():
            for name,digest in manifest["sha256"].items():
                require(hashlib.sha256((run/name).read_bytes()).hexdigest()==digest,f"Artifact changed: {name}")
            require(manifest["parameters"]==json.loads((run/"parameters.json").read_text(encoding="utf-8")),"Parameter snapshot mismatch")
            return manifest["sha256"]
        check("on_disk_artifact_hashes_and_parameters",hashes)
        if opts.baseline_inspection:
            check("safety/all_existing_blend_and_FBX_hashes_unchanged",lambda:preserve_existing_assets(run.parent.parent,opts.baseline_inspection))
        else:
            report["unverified"].append({"item":"Historical asset preservation (no baseline record supplied)","status":"UNVERIFIED"})
        if opts.reference_measurements:
            check("safety/handmade_120x140_reference_FBX_hashes_unchanged",lambda:preserve_handmade_reference(opts.reference_measurements))
            if not plain and asset_tag(p)=="120x140_Sill_90":
                check("120x140/measured_handmade_reference_parameters_match",lambda:measured_120x140_parameter_match(opts.reference_measurements,p))
                report["unverified"].append({"item":"Glass dimensions follow the design specification. No original glass reference was available for comparison.","status":"UNVERIFIED"})
        if not plain:
            check("frame/Weighted_Normal_retention_justified_by_AB_roundtrip",lambda:weighted_normal_evidence(run,manifest,p))
        bpy.ops.wm.open_mainfile(filepath=str(run/BLEND_FILENAME))
        source_names = ("SRC_Wall",) if plain else ("SRC_Wall","SRC_Frame","SRC_Glass")
        helper_count = 0 if plain else 1
        def structure():
            require(set(bpy.data.collections)=={bpy.data.collections[n] for n in ("SOURCE","EXPORT","HELPERS")},"Unexpected collections")
            exports = list(bpy.data.collections["EXPORT"].objects)
            require(len(exports)==len(NAMES) and {o.name for o in exports}==set(NAMES),"Unexpected EXPORT objects")
            require(all(o.type=="MESH" and not o.modifiers for o in exports),"EXPORT contains non-mesh or unapplied modifiers")
            require(set(bpy.data.collections["SOURCE"].objects.keys())==set(source_names),"Unexpected SOURCE objects")
            require(len(bpy.data.collections["HELPERS"].objects)==helper_count,"HELPERS count mismatch")
            require(len(bpy.data.objects)==len(NAMES)+len(source_names)+helper_count,"Unexpected scene objects")
            require(all(o.hide_get() and o.hide_render for o in exports),"EXPORT must be hidden to avoid duplicate surfaces in saved scene")
            require(json.loads(bpy.context.scene["window_parameters_json"])==manifest["parameters"],"Embedded parameters differ")
            require(bpy.context.scene.get("window_kit_revision")==REVISION,"Saved scene revision mismatch")
            require(bpy.context.scene.get("window_kit_pivot")==PIVOT_CONVENTION,"Saved scene pivot mismatch")
            require(bpy.context.scene.get("window_kit_generation_mode",WINDOW_WALL)==mode,"Saved scene mode mismatch")
            require({"window_kit.py","generate_window.py","validate_window.py","parameters.json"}<=set(bpy.data.texts.keys()),"Embedded reproducibility sources missing")
            near(bpy.context.scene.unit_settings.scale_length,1)
            require(bpy.context.scene.unit_settings.system=="METRIC","Scene not metric")
            return {"export_meshes":sorted(o.name for o in exports),"source_meshes":len(source_names),
                    "helper_meshes_excluded":helper_count,"units":"meters"}
        check("saved_blend_collections_names_units_and_editability",structure)
        def independence():
            sources = list(bpy.data.collections["SOURCE"].objects)
            exports = list(bpy.data.collections["EXPORT"].objects)
            require(not set(sources)&set(exports),"SOURCE/EXPORT share objects")
            count = len(sources)+len(exports)
            require(len({o.data.as_pointer() for o in sources+exports})==count,"SOURCE/EXPORT share Mesh datablocks")
            for obj in exports:
                require(obj.get("source_object") in {o.name for o in sources},"Export source mapping missing")
            return {"distinct_objects":count,"distinct_mesh_datablocks":count,"source_geometry_editable":True}
        check("SOURCE_EXPORT/object_and_mesh_datablock_independence",independence)
        expected = {NAMES[0]:([-p.wall_width/2,-p.wall_depth/2,0],[p.wall_width/2,p.wall_depth/2,p.wall_height])}
        if not plain:
            expected.update({NAMES[1]:([-p.opening_width/2,p.frame_front,p.sill_height],
                      [p.opening_width/2,p.frame_front+p.frame_depth,p.sill_height+p.opening_height]),
            NAMES[2]:([-p.opening_width/2+p.frame_visible_width-p.glass_overlap,p.glass_y-p.glass_thickness/2,p.sill_height+p.frame_visible_width-p.glass_overlap],
                      [p.opening_width/2-p.frame_visible_width+p.glass_overlap,p.glass_y+p.glass_thickness/2,p.sill_height+p.opening_height-p.frame_visible_width+p.glass_overlap])})
        offset = corner_offset(p)
        expected = {name:[list(Vector(point) + offset) for point in pair] for name,pair in expected.items()}
        report["asset_measurements"] = {}
        for name,source_name in zip(NAMES,source_names):
            obj = bpy.data.objects[name]
            transforms = check(name+"/origin_scale_rotation",lambda obj=obj:origin_scale(obj))
            dimensions = check(name+"/bounds",lambda obj=obj,name=name:compare_bounds(bounds(obj),expected[name]))
            check(name+"/manifold_winding_normals",lambda obj=obj:plain_wall_geometry(obj,p) if plain else geometry_quality(obj))
            uv = check(name+"/UV0_policy_degeneracy_overlap",lambda obj=obj,name=name:uv_quality(obj.data,tiled_cube=name==NAMES[0]))
            method = check(name+"/UV_projection_method_and_settings",lambda obj=obj:uv_method_check(obj,p))
            def source_policy():
                source = bpy.data.objects[source_name]
                require(material_slots(source)==[slot for slot in material_slots(obj) if slot is not None],
                        "SOURCE and EXPORT assigned material slots differ")
                if plain:
                    require(not source.modifiers,"Plain Wall SOURCE has unexpected modifiers")
                    require(material_slots(obj)==["M_Wall_Preview"],"Wrong Plain Wall material slots")
                    return {"modifiers":[],"material_slots":material_slots(obj)}
                return modifier_policy(source,p)
            modifiers = check(source_name+"/modifier_policy",source_policy)
            report["asset_measurements"][name] = {"transforms":transforms,"bounds":dimensions,"UV":uv,"UV_projection":method,"source_modifiers":modifiers,"export_modifiers":[]}
        def measured_top():
            obj = bpy.data.objects[NAMES[0]]
            hit = ray(tree_for(obj,p),(0,0,p.sill_height+p.opening_height/2),(0,0,1))
            require(hit is not None,"Opening top absent")
            near(hit.z,p.sill_height+p.opening_height)
            return {"top_z_m":hit.z,"requested_top_z_m":p.sill_height+p.opening_height}
        check("wall/square_modular_edges_no_bevel",lambda:wall_modular_edges(bpy.data.objects[NAMES[0]],p))
        if not plain:
            check("wall/measured_opening_and_through_depth",lambda:opening_measurements(bpy.data.objects[NAMES[0]],p))
            check("wall/exact_subtracted_volume_no_threshold",lambda:wall_exact_volume(bpy.data.objects[NAMES[0]],p))
            check("wall/opening_top_matches_parameters",measured_top)
            check("frame/rail_width_aperture_baked_bevel",lambda:frame_measurements(bpy.data.objects[NAMES[1]],p))
            check("glass/thickness_overlap_and_surface_clearances",lambda:glass_measurements(bpy.data.objects[NAMES[2]],p))
        for name,export_name in zip(source_names,NAMES):
            obj = bpy.data.objects[name]
            check(name+"/origin_scale_rotation",lambda obj=obj:origin_scale(obj))
            if name=="SRC_Frame":
                check(name+"/Smooth_by_Angle_45",lambda obj=obj:smooth_check(obj,p))
                check(name+"/editable_bevel",lambda obj=obj:bevel_check(obj,p))
            mesh = evaluated_mesh(obj)
            try:
                check(name+"/evaluated_geometry",lambda obj=obj,mesh=mesh:geometry_quality(obj,mesh))
                check(name+"/evaluated_export_bounds",lambda obj=obj,mesh=mesh,export_name=export_name:compare_bounds(bounds(obj,mesh),expected[export_name]))
                def source_export_match(mesh=mesh,export_name=export_name):
                    exported = bpy.data.objects[export_name].data
                    require(len(mesh.vertices)==len(exported.vertices) and len(mesh.polygons)==len(exported.polygons),"Evaluated source and EXPORT topology counts differ")
                    def max_distance(source,target):
                        tree = KDTree(len(target.vertices))
                        for vertex in target.vertices:
                            tree.insert(vertex.co,vertex.index)
                        tree.balance()
                        return max(tree.find(vertex.co)[2] for vertex in source.vertices)
                    error = max(max_distance(mesh,exported),max_distance(exported,mesh))
                    require(error<TOL["length_m"],"Evaluated source and EXPORT coordinates differ")
                    return {"maximum_vertex_coordinate_error_m":error,"vertex_count":len(mesh.vertices)}
                check(name+"/evaluated_source_matches_EXPORT",source_export_match)
                if name=="SRC_Wall" and not plain:
                    check(name+"/editable_boolean_and_cutter",lambda:check_boolean(obj,p))
                    check(name+"/evaluated_through_opening",lambda:opening_measurements(obj,p,mesh))
            finally:
                bpy.data.meshes.remove(mesh)
        def floor_regression():
            floor_p = replace(p,sill_height=0)
            collection = new_collection("TEST_FLOOR_TEMP")
            helpers = new_collection("TEST_FLOOR_HELPERS_TEMP")
            mesh = None
            try:
                obj,cutter = make_wall(floor_p,collection,helpers,"TEST_Wall_Floor")
                for item in (obj,cutter):
                    for vertex in item.data.vertices:
                        vertex.co += offset
                    item.data.update()
                lo,hi = bounds(cutter)
                require(lo[2]<-TOL["length_m"],"Zero-sill cutter does not cross floor")
                mesh = evaluated_mesh(obj)
                details = opening_measurements(obj,floor_p,mesh,floor=True)
                details["geometry"] = geometry_quality(obj,mesh)
                details["cutter_min_z_m"] = lo[2]
                details["saved_or_exported"] = False
                return details
            finally:
                if mesh:
                    bpy.data.meshes.remove(mesh)
                for coll in (collection,helpers):
                    for obj in list(coll.objects):
                        bpy.data.objects.remove(obj,do_unlink=True)
                    bpy.data.collections.remove(coll)
        if not plain:
            check("regression/zero_sill_no_bottom_sliver_temporary_only",floor_regression)
        export_vertices = {name:[tuple(v.co) for v in bpy.data.objects[name].data.vertices] for name in NAMES}
        # The Boolean may allocate an unused empty slot. FBX stores assigned materials.
        export_slots = {name:[slot for slot in material_slots(bpy.data.objects[name]) if slot is not None] for name in NAMES}
        # Remove the loaded scene's objects from this unsaved validation process so imported
        # names cannot acquire .001 suffixes. On-disk source remains untouched.
        for obj in list(bpy.data.objects):
            bpy.data.objects.remove(obj,do_unlink=True)
        for name in NAMES:
            path = run/(name+".fbx")
            check(name+"/FBX_binary_units_axes_legacy_rotation_and_corner_local_vertices",
                  lambda path=path,name=name:fbx_metadata(path,export_vertices[name]))
            def roundtrip(name=name,path=path):
                # Orphan meshes can still reference materials after removing objects.
                # This process does not save the loaded scene.
                for material in list(bpy.data.materials):
                    bpy.data.materials.remove(material,do_unlink=True)
                result = bpy.ops.import_scene.fbx(filepath=str(path),global_scale=1.0,
                           use_manual_orientation=False,bake_space_transform=False,
                           use_custom_normals=True,use_image_search=False,use_anim=False)
                require(result=={"FINISHED"},"FBX importer did not finish")
                objects = list(bpy.data.objects)
                require(len(objects)==1 and objects[0].type=="MESH",f"Expected one mesh only: {[o.name for o in objects]}")
                obj = objects[0]
                require(obj.name==name,f"Wrong FBX object name: {obj.name}")
                actual_slots = material_slots(obj)
                require(actual_slots==export_slots[name],f"FBX material slots {actual_slots} differ from EXPORT {export_slots[name]}")
                require(all(face.material_index<len(actual_slots) for face in obj.data.polygons),"FBX face has an invalid slot index")
                details = {"name":obj.name,"transforms":origin_scale(obj),"bounds":compare_bounds(bounds(obj),expected[name]),
                           "geometry":plain_wall_geometry(obj,p,triangulated=True) if plain else geometry_quality(obj),
                           "uv":uv_quality(obj.data,tiled_cube=name==NAMES[0]),"material_slots":material_slots(obj)}
                if name==NAMES[0]:
                    if not plain:
                        details["opening"] = opening_measurements(obj,p)
                        details["volume"] = wall_exact_volume(obj,p)
                    details["cube_projection"] = cube_uv_projection_check(obj,p)
                    details["modular_edges"] = wall_modular_edges(obj,p)
                if not plain and name==NAMES[1]:
                    details["frame"] = frame_measurements(obj,p)
                if not plain and name==NAMES[2]:
                    details["glass"] = glass_measurements(obj,p)
                return details
            try:
                check(name+"/FBX_reimport_name_transform_dimensions_geometry_UV",roundtrip)
            finally:
                for obj in list(bpy.data.objects):
                    bpy.data.objects.remove(obj,do_unlink=True)
    except Exception:
        report["checks"].append({"name":"validation_pipeline","status":"FAIL","traceback":traceback.format_exc()})
    failed = sum(c["status"]!="PASS" for c in report["checks"])
    report["status"] = "PASS" if failed==0 else "FAIL"
    report["summary"] = {"passed":len(report["checks"])-failed,"failed":failed,
                         "meaning":"Automated checks only. Visual inspection in Blender and UE5 integration remain unverified."}
    report["finished_utc"] = datetime.now(timezone.utc).isoformat()
    with (report_dir/"validation_report.json").open("x",encoding="utf-8") as stream:
        json.dump(report,stream,indent=2,ensure_ascii=False)
    lines = [f"# Wall Kit R{REVISION} validation", "", f"Automated result: **{report['status']}**",
             f"Specification: {report.get('asset_tag','unknown')}",
             f"Passed: {len(report['checks'])-failed}; failed: {failed}","",
             "Inspect the model in Blender and verify integration in UE5 separately.","", "Measured dimensions, origins, UVs and modifiers:","",
             "| Mesh | Size X/Y/Z (m) | Y range (m) | Origin / Scale | UV | SOURCE modifiers | EXPORT modifiers |",
             "| --- | --- | --- | --- | --- | --- | --- |"]
    for name,item in report.get("asset_measurements",{}).items():
        if not all(item.get(k) is not None for k in ("bounds","transforms","UV","UV_projection","source_modifiers")):
            lines.append(f"| {name} | FAILED - see JSON details | | | | | |")
            continue
        size = ", ".join(f"{v:.6f}" for v in item["bounds"]["dimensions_m"])
        y_range = f'{item["bounds"]["min_m"][1]:.6f} to {item["bounds"]["max_m"][1]:.6f}'
        modifiers = ", ".join(m["type"] for m in item["source_modifiers"]["modifiers"]) or "None"
        uv = "Cube 2.0; Scale/Clip Off; tiling overlap allowed" if item["UV_projection"]["method"]=="CUBE" else "Smart Project; unique 0-1"
        lines.append(f"| {name} | {size} | {y_range} | (0,0,0) / (1,1,1) | {uv} | {modifiers} | None (baked) |")
    lines += ["", "Wall Cube UV0 is for tiling materials, not lightmaps. Projection overlap and UVs outside 0-1 are intentional.",
              "All generated meshes use the full wall's bottom exterior start corner at world zero.",
              "", "Tolerances:","```json",json.dumps(TOL,indent=2),"```",""]
    lines += [f"- {c['status']}: {c['name']}"+(": "+c.get("error","") if c["status"]=="FAIL" else "") for c in report["checks"]]
    lines += ["", "Unverified items:"]+[f"- {item['status']}: {item['item']}" for item in report["unverified"]]
    lines += ["", "Blender GUI review pending:"]+["- "+x for x in report["manual_blender"]]
    lines += ["", "UE5 review pending:"]+["- "+x for x in report["manual_ue5"]]
    with (report_dir/"validation_report.md").open("x",encoding="utf-8") as stream:
        stream.write("\n".join(lines)+"\n")
    print(f"VALIDATION_{report['status']} reports: {report_dir}",flush=True)
    if failed:
        raise RuntimeError(f"{failed} automatic checks failed; see {report_dir}")


def check_boolean(obj,p):
    modifiers = [m for m in obj.modifiers if m.type=="BOOLEAN"]
    require(len(modifiers)==1 and modifiers[0].operation=="DIFFERENCE" and modifiers[0].solver=="EXACT","Editable exact Boolean missing")
    cutter = modifiers[0].object
    require(cutter is not None and cutter.name not in asset_names(p),"Boolean cutter is invalid")
    require(cutter.hide_get() and cutter.hide_render,"Cutter must be hidden")
    lo,hi = bounds(cutter)
    require(lo[1]<0 and hi[1]>p.wall_depth,"Cutter does not cross full wall depth")
    if p.sill_height==0:
        near(lo[2],-p.cutter_overshoot)
        require(lo[2]<0,"Floor cutter must cross wall bottom")
    return {"cutter":cutter.name,"bounds":(lo,hi),"solver":modifiers[0].solver}


if __name__=="__main__":
    main()
