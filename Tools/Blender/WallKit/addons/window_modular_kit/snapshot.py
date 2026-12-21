# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Dull-Pigeon

"""Geometry/UV/transform/modifier record used for original-versus-UI regression."""
import bpy


def scene_snapshot():
    result = {}
    for name in ("SOURCE","EXPORT","HELPERS"):
        collection = bpy.data.collections[name]
        objects = {}
        for obj in collection.objects:
            modifiers = []
            for modifier in obj.modifiers:
                item = {"type":modifier.type,"name":modifier.name,"viewport":modifier.show_viewport,"render":modifier.show_render}
                if modifier.type=="BEVEL":
                    item.update(width=modifier.width,segments=modifier.segments,limit_method=modifier.limit_method,
                                harden_normals=modifier.harden_normals,loop_slide=modifier.loop_slide)
                if modifier.type=="WEIGHTED_NORMAL":
                    item.update(keep_sharp=modifier.keep_sharp,weight=modifier.weight)
                if modifier.type=="BOOLEAN":
                    item.update(operation=modifier.operation,solver=modifier.solver)
                if modifier.type=="NODES":
                    socket = next(s for s in modifier.node_group.interface.items_tree
                                  if s.item_type=="SOCKET" and s.in_out=="INPUT" and s.name=="Angle")
                    item.update(angle=getattr(modifier.properties.inputs,socket.identifier).value)
                modifiers.append(item)
            mesh = obj.data
            objects[obj.name] = {"location":list(obj.location),"scale":list(obj.scale),
                                 "rotation":list(obj.rotation_euler),"origin":list(obj.matrix_world.translation),
                                 "vertices":[list(v.co) for v in mesh.vertices],
                                 "faces":[list(face.vertices) for face in mesh.polygons],
                                 "uv":{layer.name:[list(item.uv) for item in layer.data] for layer in mesh.uv_layers},
                                 "normals":[list(normal.vector) for normal in mesh.corner_normals],
                                 "modifiers":modifiers,"hidden":obj.hide_get(),"hide_render":obj.hide_render}
        # Helper cutter names may differ due to historical editing. Its geometry is what matters.
        result[name] = list(objects.values()) if name=="HELPERS" else objects
    return result
