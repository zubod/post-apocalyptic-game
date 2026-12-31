import bpy
import os
import sys
import math
from mathutils import Vector, Matrix

def import_glb(path):
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=path)
    return [obj for obj in bpy.data.objects if obj not in before]

def delete_objects(objects):
    bpy.ops.object.select_all(action="DESELECT")
    live = []
    for obj in objects:
        try:
            if bpy.data.objects.get(obj.name) is not None:
                live.append(obj)
        except ReferenceError:
            pass
    for obj in live:
        obj.select_set(True)
    if live:
        bpy.ops.object.delete(use_global=False)

def bounds(meshes):
    depsgraph = bpy.context.evaluated_depsgraph_get()
    points = []
    for obj in meshes:
        ev = obj.evaluated_get(depsgraph)
        mesh = ev.to_mesh()
        points.extend(ev.matrix_world @ v.co for v in mesh.vertices)
        ev.to_mesh_clear()
    lo = Vector((min(p.x for p in points), min(p.y for p in points), min(p.z for p in points)))
    hi = Vector((max(p.x for p in points), max(p.y for p in points), max(p.z for p in points)))
    return lo, hi

def decimate_prop(mesh, ratio):
    if mesh.data.shape_keys is not None:
        return
    bpy.context.view_layer.objects.active = mesh
    mesh.select_set(True)
    mod = mesh.modifiers.new(name="ASHVEIL_Prop_LOD", type="DECIMATE")
    mod.ratio = ratio
    while mesh.modifiers.find(mod.name) > 0:
        bpy.ops.object.modifier_move_up(modifier=mod.name)
    bpy.ops.object.modifier_apply(modifier=mod.name)
    mesh.select_set(False)

def attach_prop(armature, path, bone_name, prop_name, location, rotation, scale=1.0, decimate_ratio=None):
    if bone_name not in armature.data.bones:
        raise RuntimeError(f"Missing attachment bone {bone_name} on {armature.name}")
    imported = import_glb(path)
    meshes = [o for o in imported if o.type == "MESH"]
    if not meshes:
        raise RuntimeError(f"No mesh in prop {path}")

    # Keep the source GLB's internal mesh transforms together under one socket root.
    bpy.ops.object.empty_add(type="PLAIN_AXES", location=(0, 0, 0))
    socket = bpy.context.object
    socket.name = prop_name
    socket.empty_display_size = 0.08
    for obj in meshes:
        world = obj.matrix_world.copy()
        obj.parent = socket
        obj.matrix_world = world
        if decimate_ratio is not None:
            decimate_prop(obj, decimate_ratio)

    non_mesh = [o for o in imported if o.type != "MESH"]
    delete_objects(non_mesh)

    socket.parent = armature
    socket.parent_type = "BONE"
    socket.parent_bone = bone_name
    socket.matrix_parent_inverse = Matrix.Identity(4)
    socket.location = Vector(location)
    socket.rotation_euler = rotation
    socket.scale = (scale, scale, scale)
    bpy.context.view_layer.update()
    print("ASHVEIL_PROP_ATTACHED", {
        "prop": prop_name,
        "bone": bone_name,
        "meshes": len(meshes),
        "triangles": sum(sum(len(p.vertices)-2 for p in o.data.polygons) for o in meshes),
    })
    return socket

def render_preview(path):
    meshes = [o for o in bpy.context.scene.objects if o.type == "MESH"]
    lo, hi = bounds(meshes)
    center = (lo + hi) * 0.5
    scale = max((hi-lo).x, (hi-lo).y, (hi-lo).z, 1.0)
    scene = bpy.context.scene
    scene.render.engine = "BLENDER_EEVEE_NEXT"
    scene.eevee.taa_render_samples = 32
    scene.render.resolution_x = 1200
    scene.render.resolution_y = 1200
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.view_settings.view_transform = "AgX"

    bpy.ops.mesh.primitive_plane_add(size=max(6.0, scale*4), location=(center.x, center.y, 0))
    floor = bpy.context.object
    floor.name = "PreviewFloor"
    fm = bpy.data.materials.new("PreviewFloorMat")
    fm.use_nodes = True
    fm.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.055,0.065,0.085,1)
    fm.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.9
    floor.data.materials.append(fm)

    world = bpy.data.worlds.new("ASHVEIL Weapon Preview") if not bpy.data.worlds else bpy.data.worlds[0]
    scene.world = world
    world.use_nodes = True
    world.node_tree.nodes["Background"].inputs["Color"].default_value = (0.12,0.14,0.19,1)
    world.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.55

    bpy.ops.object.camera_add(location=center + Vector((scale*2.2,-scale*3.2,scale*1.3)))
    cam = bpy.context.object
    cam.rotation_euler = (center-cam.location).to_track_quat("-Z","Y").to_euler()
    cam.data.type = "ORTHO"
    cam.data.ortho_scale = scale*1.55
    scene.camera = cam

    for name, offset, power, size in [
        ("Key",(scale*1.5,-scale*2.0,scale*2.6),1200,scale*1.4),
        ("Fill",(-scale*2.0,-scale*0.7,scale*1.1),600,scale*1.8),
        ("Rim",(scale*0.2,scale*2.0,scale*2.2),1400,scale*1.2),
    ]:
        bpy.ops.object.light_add(type="AREA", location=center+Vector(offset))
        lamp=bpy.context.object
        lamp.name=name
        lamp.data.energy=power
        lamp.data.shape="DISK"
        lamp.data.size=size
        lamp.rotation_euler=(center-lamp.location).to_track_quat("-Z","Y").to_euler()

    scene.render.filepath=path
    bpy.ops.render.render(write_still=True)

def build(kind, character_path, bow_path, quiver_path, sword_path, scabbard_path, staff_path, output_path, preview_dir):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    imported = import_glb(character_path)
    armature = next((o for o in imported if o.type == "ARMATURE"), None)
    if armature is None:
        raise RuntimeError(f"{kind}: candidate character has no armature")
    meshes = [o for o in imported if o.type == "MESH"]
    os.makedirs(preview_dir, exist_ok=True)

    if kind == "archer":
        attach_prop(armature, bow_path, "hand_l", "ASHVEIL_Bow",
                    (0.0, 0.0, 0.0), (math.radians(90), 0.0, math.radians(90)), 0.82)
        attach_prop(armature, quiver_path, "spine_03", "ASHVEIL_Quiver",
                    (0.08, 0.02, 0.04), (math.radians(90), 0.0, math.radians(18)), 0.72, 0.12)
    elif kind == "fighter":
        attach_prop(armature, sword_path, "hand_r", "ASHVEIL_ArmingSword",
                    (0.0, 0.0, 0.0), (math.radians(90), 0.0, 0.0), 0.82)
        attach_prop(armature, scabbard_path, "pelvis", "ASHVEIL_Scabbard",
                    (0.12, 0.0, 0.08), (math.radians(90), 0.0, math.radians(28)), 0.78)
    elif kind == "mage":
        attach_prop(armature, staff_path, "DEF-wep_hand.r", "ASHVEIL_CrystalStaff",
                    (0.0, 0.0, 0.0), (0.0, 0.0, 0.0), 0.85)
    else:
        raise RuntimeError(f"Unknown class {kind}")

    preview = os.path.join(preview_dir, f"ashveil_{kind}_weapons_preview.png")
    render_preview(preview)

    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    bpy.ops.object.select_all(action="DESELECT")
    for obj in bpy.context.scene.objects:
        if obj.type in {"ARMATURE", "EMPTY"} or (obj.type == "MESH" and obj.name != "PreviewFloor"):
            obj.select_set(True)
    bpy.context.view_layer.objects.active = armature
    bpy.ops.export_scene.gltf(
        filepath=output_path,
        export_format="GLB",
        use_selection=True,
        export_animations=True,
        export_skins=True,
    )
    print("ASHVEIL_WEAPON_CHARACTER_EXPORTED", kind, output_path)

if __name__ == "__main__":
    argv = sys.argv[sys.argv.index("--") + 1:]
    if len(argv) != 9:
        raise SystemExit("usage: attach_ashveil_weapon_props.py -- <archer|fighter|mage> <character.glb> <bow.glb> <quiver.glb> <sword.glb> <scabbard.glb> <staff.glb> <output.glb> <preview_dir>")
    build(*argv)
