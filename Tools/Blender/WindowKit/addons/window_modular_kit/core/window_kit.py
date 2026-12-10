"""Window and plain wall construction for Blender 5.2.3 LTS. Geometry is in meters.

No file writes on import. Scene operations affect only the launched Blender process.
X = width from the start edge, +Y = inward from the exterior face, +Z = up.
Wall, frame and glass share the wall's bottom exterior corner at world zero.
"""
from dataclasses import dataclass, asdict
import math
import bpy
import bmesh
from mathutils import Matrix, Vector

WINDOW_WALL = "WINDOW_WALL"
PLAIN_WALL = "PLAIN_WALL"
REVISION = "02"
BLEND_FILENAME = f"Window_Modular_Kit_160x150_R{REVISION}.blend"
PIVOT_CONVENTION = "BOTTOM_EXTERIOR_START_CORNER"
NAMES = ("SM_Wall_Window_160x150", "SM_Window_Frame_160x150",
         "SM_Window_Glass_160x150")
FBX_SETTINGS = dict(use_selection=True, object_types={"MESH"}, global_scale=1.0,
                    apply_unit_scale=True, apply_scale_options="FBX_SCALE_UNITS",
                    axis_forward="-Y", axis_up="Z", use_space_transform=True,
                    bake_space_transform=False, use_mesh_modifiers=False,
                    mesh_smooth_type="FACE", use_triangles=True, use_tspace=False,
                    bake_anim=False, add_leaf_bones=False, path_mode="STRIP",
                    embed_textures=False, use_custom_props=False)


def cm(value):
    return f"{value * 100:.6f}".rstrip("0").rstrip(".").replace(".", "p")


def asset_tag(p):
    if p.generation_mode == PLAIN_WALL:
        return "x".join(cm(value) for value in (p.wall_width,p.wall_height,p.wall_depth))
    tag = f"{cm(p.opening_width)}x{cm(p.opening_height)}"
    approved = ((1.2,1.4,.9),(1.6,1.5,.8),(1.6,2.3,0))
    if not any(all(abs(a-b)<1e-7 for a,b in zip((p.opening_width,p.opening_height,p.sill_height),spec)) for spec in approved):
        tag += f"_Sill_{cm(p.sill_height)}"
    return tag


def asset_names(p):
    tag = asset_tag(p)
    if p.generation_mode == PLAIN_WALL:
        return (f"SM_Wall_Plain_{tag}",)
    return (f"SM_Wall_Window_{tag}",
            f"SM_Window_Frame_{tag}", f"SM_Window_Glass_{tag}")


def blend_filename(p):
    label = "Plain_Wall" if p.generation_mode == PLAIN_WALL else "Window_Modular_Kit"
    return f"{label}_{asset_tag(p)}_R{REVISION}.blend"


def require_authorized_production(p):
    """Only the two newly authorized specifications; approved 160x150 stays untouched."""
    p.validate()
    specification = (p.opening_width,p.opening_height,p.sill_height)
    if not any(all(abs(a-b)<1e-9 for a,b in zip(specification,approved))
               for approved in ((1.6,2.3,0.0),(1.2,1.4,0.9))):
        raise ValueError("Production is limited to approved 160x230/120x140 parameters; 160x150 is protected")
    confirmed = dict(wall_width=2.0,wall_depth=.2,wall_height=3.2,
                     frame_visible_width=.08,frame_depth=.08,frame_center_y=0,
                     bevel_width=.005,bevel_segments=3,smooth_angle_degrees=45,
                     glass_thickness=.008,glass_overlap=.01,glass_center_offset_y=0,
                     wall_uv_cube_size=2)
    if any(abs(getattr(p,key)-value)>1e-9 for key,value in confirmed.items()):
        raise ValueError("Production parameters differ from the confirmed Wall Kit standard")
    if not p.frame_use_weighted_normals:
        raise ValueError("Preserve the confirmed frame shading stack including evidenced Weighted Normal")


@dataclass(frozen=True)
class Parameters:
    generation_mode = WINDOW_WALL
    wall_width: float = 2.0
    wall_depth: float = 0.2
    wall_height: float = 3.2
    opening_width: float = 1.6
    opening_height: float = 1.5
    sill_height: float = 0.8
    frame_visible_width: float = 0.08
    frame_depth: float = 0.08
    frame_center_y: float = 0.0
    frame_use_weighted_normals: bool = False
    bevel_width: float = 0.005
    bevel_segments: int = 3
    smooth_angle_degrees: float = 45.0
    glass_thickness: float = 0.008
    glass_overlap: float = 0.01
    glass_center_offset_y: float = 0.0
    wall_uv_cube_size: float = 2.0
    cutter_overshoot: float = 0.05
    uv_island_margin: float = 0.015

    def validate(self):
        if not isinstance(self.frame_use_weighted_normals,bool):
            raise ValueError("frame_use_weighted_normals must be boolean")
        for key, value in asdict(self).items():
            if not isinstance(value, (int, float)) or not math.isfinite(value):
                raise ValueError(f"Invalid numeric parameter {key}: {value!r}")
        positive = ("wall_width", "wall_depth", "wall_height", "opening_width",
                    "opening_height", "frame_visible_width", "frame_depth", "bevel_width",
                    "glass_thickness", "cutter_overshoot", "uv_island_margin", "wall_uv_cube_size")
        if any(getattr(self, key) <= 0 for key in positive):
            raise ValueError("Positive lengths and UV margin are required")
        if self.sill_height < 0 or self.opening_width >= self.wall_width:
            raise ValueError("Opening must fit wall; sill cannot be negative")
        if self.sill_height + self.opening_height >= self.wall_height:
            raise ValueError("Opening top must be below wall top")
        if 2 * self.frame_visible_width >= min(self.opening_width, self.opening_height):
            raise ValueError("Frame leaves no clear opening")
        if min(self.opening_width,self.opening_height) <= 2*(self.frame_visible_width+self.bevel_width)+1e-5:
            raise ValueError("Opening must exceed 17.001cm to preserve the 8cm frame and full 5mm bevel")
        if (self.wall_width-self.opening_width)/2 < 1e-5 or self.wall_height-self.sill_height-self.opening_height < 1e-5:
            raise ValueError("Keep at least 0.001cm of wall at each side and above the opening")
        if not 0 <= self.glass_overlap < self.frame_visible_width - self.bevel_width:
            raise ValueError("Glass overlap must stay inside frame rail")
        if self.bevel_segments != int(self.bevel_segments) or self.bevel_segments < 1:
            raise ValueError("Bevel segments must be a positive integer")
        if 2 * self.bevel_width >= min(self.frame_depth, self.frame_visible_width):
            raise ValueError("Bevel is too large for frame cross section")
        if not 0 < self.smooth_angle_degrees < 180:
            raise ValueError("Smooth angle must be between 0 and 180")
        r = self.frame_depth / 2 + self.glass_center_offset_y
        t, b = self.glass_thickness, self.bevel_width
        if r - t / 2 <= b or r + t / 2 >= self.frame_depth - b:
            raise ValueError("Glass must be seated between frame bevels")

    @property
    def frame_front(self):
        return self.frame_center_y - self.frame_depth / 2

    @property
    def glass_y(self):
        return self.frame_center_y + self.glass_center_offset_y


@dataclass(frozen=True)
class PlainWallParameters:
    generation_mode = PLAIN_WALL
    wall_uv_cube_size = 2.0
    wall_width: float = 2.0
    wall_depth: float = 0.2
    wall_height: float = 3.2

    def validate(self):
        for name,value in asdict(self).items():
            if isinstance(value,bool) or not isinstance(value,(int,float)) or not math.isfinite(value) or value<.001:
                raise ValueError(f"{name} must be finite and at least 0.1 cm")


def check_runtime():
    for op in (bpy.ops.object.shade_auto_smooth, bpy.ops.object.shade_smooth_by_angle,
               bpy.ops.export_scene.fbx, bpy.ops.import_scene.fbx, bpy.ops.uv.cube_project):
        op.get_rna_type()


def select_only(obj):
    bpy.ops.object.select_all(action="DESELECT")
    obj.hide_set(False)
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj


def new_collection(name):
    collection = bpy.data.collections.new(name)
    bpy.context.scene.collection.children.link(collection)
    return collection


def mesh_object(name, vertices, faces, collection):
    mesh = bpy.data.meshes.new(name + "_Mesh")
    mesh.from_pydata(vertices, [], faces)
    mesh.update()
    bm = bmesh.new()
    bm.from_mesh(mesh)
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    collection.objects.link(obj)
    return obj


def box(name, low, high, collection):
    x0, y0, z0 = low
    x1, y1, z1 = high
    vertices = [(x0,y0,z0),(x1,y0,z0),(x1,y1,z0),(x0,y1,z0),
                (x0,y0,z1),(x1,y0,z1),(x1,y1,z1),(x0,y1,z1)]
    faces = [(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]
    return mesh_object(name, vertices, faces, collection)


def finish_surface(obj, p, bevel=True, weighted_normals=False):
    if bevel:
        modifier = obj.modifiers.new("Bevel_5mm_3segments", "BEVEL")
        modifier.width = p.bevel_width
        modifier.segments = int(p.bevel_segments)
        modifier.limit_method = "ANGLE"
        modifier.angle_limit = math.radians(30)
        modifier.affect = "EDGES"
        # Stable non-sliding profile; wall has no bevel in Revision 01.
        modifier.loop_slide = False
        modifier.use_clamp_overlap = True
        modifier.harden_normals = True
        if weighted_normals:
            modifier = obj.modifiers.new("Weighted_Normals_Proven_FBX_Shading", "WEIGHTED_NORMAL")
            modifier.keep_sharp = True
            modifier.weight = 50
    # Blender 5.2's operator appends the bundled Smooth by Angle geometry-nodes asset.
    # This is intentionally not Mesh.use_auto_smooth (removed in modern Blender).
    select_only(obj)
    bpy.ops.object.shade_auto_smooth(use_auto_smooth=True, angle=math.radians(p.smooth_angle_degrees))
    smooth = obj.modifiers[-1]
    if smooth.type != "NODES" or smooth.node_group is None or "Smooth by Angle" not in smooth.node_group.name:
        raise RuntimeError("Blender did not add the expected Smooth by Angle node asset")
    angle_inputs = [item for item in smooth.node_group.interface.items_tree
                    if item.item_type == "SOCKET" and item.in_out == "INPUT" and item.name == "Angle"]
    if len(angle_inputs) != 1:
        raise RuntimeError("Cannot identify Smooth by Angle Angle socket")
    getattr(smooth.properties.inputs, angle_inputs[0].identifier).value = math.radians(p.smooth_angle_degrees)
    obj["smooth_angle_degrees"] = p.smooth_angle_degrees
    return obj


def make_wall_shell(p, collection, name="SRC_Wall"):
    return box(name, (-p.wall_width/2, -p.wall_depth/2, 0),
               (p.wall_width/2, p.wall_depth/2, p.wall_height), collection)


def make_wall(p, collection, helpers, name="SRC_Wall"):
    wall = make_wall_shell(p, collection, name)
    bottom = p.sill_height - p.cutter_overshoot if p.sill_height == 0 else p.sill_height
    cutter = box("CUT_Opening", (-p.opening_width/2, -p.wall_depth/2-p.cutter_overshoot, bottom),
                 (p.opening_width/2, p.wall_depth/2+p.cutter_overshoot, p.sill_height+p.opening_height), helpers)
    cutter.display_type = "WIRE"
    cutter.hide_render = True
    modifier = wall.modifiers.new("Editable_Through_Opening", "BOOLEAN")
    modifier.operation = "DIFFERENCE"
    modifier.solver = "EXACT"
    modifier.object = cutter
    # Modular exterior edges stay square. Flat face normals need no shading modifier.
    cutter.hide_set(True)
    return wall, cutter


def make_frame(p, collection):
    outer = [(-p.opening_width/2,p.sill_height), (p.opening_width/2,p.sill_height),
             (p.opening_width/2,p.sill_height+p.opening_height), (-p.opening_width/2,p.sill_height+p.opening_height)]
    inner = [(-p.opening_width/2+p.frame_visible_width,p.sill_height+p.frame_visible_width),
             (p.opening_width/2-p.frame_visible_width,p.sill_height+p.frame_visible_width),
             (p.opening_width/2-p.frame_visible_width,p.sill_height+p.opening_height-p.frame_visible_width),
             (-p.opening_width/2+p.frame_visible_width,p.sill_height+p.opening_height-p.frame_visible_width)]
    vertices = [(x, y, z) for y in (p.frame_front, p.frame_front+p.frame_depth) for loop in (outer, inner) for x,z in loop]
    faces = []
    for i in range(4):
        j = (i+1) % 4
        faces.extend([(i,j,j+4,i+4),(i+8,i+12,j+12,j+8),
                      (i,i+8,j+8,j),(i+4,j+4,j+12,i+12)])
    # A single continuous ring: welded miter corners, no intersecting rail boxes.
    return finish_surface(mesh_object("SRC_Frame", vertices, faces, collection), p,
                          weighted_normals=p.frame_use_weighted_normals)


def make_glass(p, collection):
    half_width = p.opening_width/2 - p.frame_visible_width + p.glass_overlap
    lower = p.sill_height+p.frame_visible_width-p.glass_overlap
    upper = p.sill_height+p.opening_height-p.frame_visible_width+p.glass_overlap
    glass = box("SRC_Glass", (-half_width,p.glass_y-p.glass_thickness/2,lower),
                (half_width,p.glass_y+p.glass_thickness/2,upper), collection)
    return glass


def material(name, rgba, metallic=0, roughness=.5, transmission=0):
    mat = bpy.data.materials.new(name)
    mat.diffuse_color = rgba
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    for key, value in (("Base Color",rgba),("Metallic",metallic),("Roughness",roughness),
                       ("Transmission Weight",transmission),("IOR",1.45)):
        bsdf.inputs[key].default_value = value
    return mat


def export_copy(source, name, collection, p):
    depsgraph = bpy.context.evaluated_depsgraph_get()
    mesh = bpy.data.meshes.new_from_object(source.evaluated_get(depsgraph), preserve_all_data_layers=True, depsgraph=depsgraph)
    obj = bpy.data.objects.new(name, mesh)
    collection.objects.link(obj)
    select_only(obj)
    # Author UVs only on final EXPORT geometry, keeping SOURCE editable.
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    if name == asset_names(p)[0]:
        settings = dict(cube_size=p.wall_uv_cube_size, correct_aspect=True,
                        clip_to_bounds=False, scale_to_bounds=False)
        bpy.ops.uv.cube_project(**settings)
        method = "CUBE"
    else:
        settings = dict(angle_limit=math.radians(66), island_margin=p.uv_island_margin,
                        margin_method="FRACTION", area_weight=0.0,
                        correct_aspect=True, scale_to_bounds=False)
        bpy.ops.uv.smart_project(**settings)
        method = "SMART"
    bpy.ops.object.mode_set(mode="OBJECT")
    obj.data.uv_layers.active.name = "UV0"
    obj["source_object"] = source.name
    obj["uv_projection_method"] = method
    obj["uv_projection_settings_json"] = __import__("json").dumps(settings,sort_keys=True)
    obj["uv_usage"] = ("Tiling Cube Projection UV0; out-of-bounds and projected overlap intentional; not lightmap UV"
                       if method == "CUBE" else "Unique non-overlapping UV0 per mesh; no shared atlas")
    return obj


def corner_offset(p):
    return Vector((p.wall_width / 2, p.wall_depth / 2, 0))


def configure_view(offset):
    # Three-quarter view from front (-Y), default solid material colors.
    direction = Vector((4.2, -7.5, 4.0)) - Vector((0,0,1.6))
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type == "VIEW_3D":
                space = area.spaces.active
                space.region_3d.view_rotation = direction.to_track_quat("Z", "Y")
                space.region_3d.view_location = Vector((0,0,1.6)) + offset
                space.region_3d.view_distance = 5.8
                space.clip_end = 100
                space.shading.color_type = "MATERIAL"


def build(p):
    p.validate()
    # The CLI runs factory-startup in a separate Blender process, never the user's GUI scene.
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete(use_global=False)
    for collection in list(bpy.data.collections):
        bpy.data.collections.remove(collection)
    scene = bpy.context.scene
    scene.unit_settings.system = "METRIC"
    scene.unit_settings.scale_length = 1.0
    scene.unit_settings.length_unit = "METERS"
    source, exports, helpers = (new_collection(name) for name in ("SOURCE", "EXPORT", "HELPERS"))
    plain = p.generation_mode == PLAIN_WALL
    if plain:
        sources = (make_wall_shell(p,source),)
        cutter = None
    else:
        wall, cutter = make_wall(p, source, helpers)
        sources = (wall,make_frame(p,source),make_glass(p,source))
    mats = [material("M_Wall_Preview",(.58,.54,.47,1))]
    if not plain:
        mats.extend((material("M_Frame_Preview",(.09,.12,.15,1), metallic=.65,roughness=.28),
                     material("M_Glass_Preview",(.3,.62,.75,1),roughness=.06,transmission=1)))
    for obj, mat in zip(sources,mats):
        obj.data.materials.append(mat)
    copies = [export_copy(obj, name, exports, p) for obj,name in zip(sources,asset_names(p))]
    # Keep the reviewed Boolean, bevel and UV authoring in the original basis.
    # Translate mesh data only, including the Boolean operand, so no FBX node
    # transform is needed and all six meshes keep identical object transforms.
    offset = corner_offset(p)
    translation = Matrix.Translation(offset)
    for obj in (*sources, *copies, *helpers.objects):
        obj.data.transform(translation)
        obj.data.update()
    scene["window_parameters_json"] = __import__("json").dumps(asdict(p),sort_keys=True)
    scene["window_kit_revision"] = REVISION
    scene["window_kit_pivot"] = PIVOT_CONVENTION
    scene["window_kit_generation_mode"] = p.generation_mode
    scene["review_status"] = "AUTOMATED VALIDATION REQUIRED; GUI AND UE5 REVIEW PENDING"
    configure_view(offset)
    return sources, copies, cutter
