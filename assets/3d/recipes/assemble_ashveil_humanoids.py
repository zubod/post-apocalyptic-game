import bpy
import os
import sys
from mathutils import Vector, Matrix

ARCHER_BODY = {
    "Ranger_Pauldron", "Ranger_Arms", "Ranger_Bracers", "Ranger_Body",
    "Ranger_Belt_1", "Ranger_Belt_2", "Ranger_Feet", "Ranger_Hood", "Ranger_Legs",
}
ARCHER_HAIR = {"Hair_Woman_Long"}

FIGHTER_BODY = {
    "Ranger_Arms", "Ranger_Body", "Ranger_Belt_2", "Ranger_Legs", "Ranger_Feet",
}
FIGHTER_HAIR = {"Beard_Short"}
FIGHTER_ARMOUR = {
    "Plate_Body", "Tassets", "Plate_Shoulders", "Gorget",
    "Plate_Cuffs", "Plate_Knees", "Great_Brow", "Storm_Crest",
}
FIGHTER_DECIMATION = {
    "Beard_Short": 0.25,
    "Ranger_Arms": 0.35, "Ranger_Body": 0.40, "Ranger_Belt_2": 0.70, "Ranger_Legs": 0.60,
    "Plate_Body": 0.50, "Tassets": 0.60, "Plate_Shoulders": 0.50, "Gorget": 0.50,
    "Plate_Cuffs": 0.50, "Plate_Knees": 0.45,
    "Great_Brow": 0.45, "Storm_Crest": 0.45,
}

def import_glb(path):
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=path)
    return [obj for obj in bpy.data.objects if obj not in before]

def delete_objects(objects):
    # Direct data removal is reliable in headless Blender even when imported
    # helpers are linked outside the active view layer. Selection-based
    # object.delete can leave such objects behind and contaminate skin bounds.
    for obj in list(objects):
        try:
            live = bpy.data.objects.get(obj.name)
            if live is not None:
                bpy.data.objects.remove(live, do_unlink=True)
        except ReferenceError:
            pass

def remove_source_nodes(names, target_armature):
    for name in names:
        obj = bpy.data.objects.get(name)
        if obj is not None and obj != target_armature and obj.type in {"ARMATURE", "EMPTY", "CAMERA", "LIGHT"}:
            delete_objects([obj])

def decimate_mesh(mesh, ratio):
    if mesh.data.shape_keys is not None:
        print("ASHVEIL_DECIMATE_SKIPPED_SHAPE_KEYS", mesh.name)
        return
    bpy.context.view_layer.objects.active = mesh
    mesh.select_set(True)
    modifier = mesh.modifiers.new(name="ASHVEIL Mobile Detail", type="DECIMATE")
    modifier.ratio = ratio
    while mesh.modifiers.find(modifier.name) > 0:
        bpy.ops.object.modifier_move_up(modifier=modifier.name)
    bpy.ops.object.modifier_apply(modifier=modifier.name)
    mesh.select_set(False)
    print("ASHVEIL_DECIMATED", mesh.name, "ratio", ratio)

def rebind_mesh(mesh, target_armature, skin_anchor):
    # Match the base skin's transform exactly. Wearable/head GLBs can have
    # their own root and inverse-parent transforms; preserving those offsets
    # makes their bind pose diverge from the target skeleton after export.
    arm_mods = [m for m in mesh.modifiers if m.type == "ARMATURE"]
    if not arm_mods:
        arm_mods = [mesh.modifiers.new(name="ASHVEIL Shared Rig", type="ARMATURE")]
    for mod in arm_mods:
        mod.object = target_armature
    mesh.parent = skin_anchor.parent
    mesh.matrix_parent_inverse = skin_anchor.matrix_parent_inverse.copy()
    mesh.matrix_world = skin_anchor.matrix_world.copy()
    bone_names = set(target_armature.data.bones.keys())
    for group in list(mesh.vertex_groups):
        if group.name in bone_names:
            continue
        candidates = [name for name in bone_names if group.name.startswith(name + ".")]
        if candidates:
            group.name = max(candidates, key=len)
    missing = sorted({group.name for group in mesh.vertex_groups} - bone_names)
    if missing:
        raise RuntimeError(f"{mesh.name} has unmapped vertex groups: {missing[:12]}")

def keep_selected_meshes(objects, keep_names, target_armature=None, skin_anchor=None, decimation=None):
    for obj in objects:
        if obj.type != "MESH":
            continue
        if obj.name in keep_names:
            if target_armature:
                if skin_anchor is None:
                    raise RuntimeError(f"{obj.name}: missing base skin anchor")
                rebind_mesh(obj, target_armature, skin_anchor)
            if decimation and obj.name in decimation:
                decimate_mesh(obj, decimation[obj.name])
        else:
            delete_objects([obj])

def resolve_constant_color(socket, depth=0):
    """Resolve constant Mix nodes to a glTF-friendly base-color factor.

    Texture-driven inputs are deliberately left connected so the authored
    albedo maps survive export. Only fully constant Mix chains are flattened.
    """
    if depth > 8:
        return None
    if not socket.is_linked:
        value = getattr(socket, "default_value", None)
        if value is None or len(value) < 3:
            return None
        return tuple(float(value[i]) for i in range(4)) if len(value) > 3 else (
            float(value[0]), float(value[1]), float(value[2]), 1.0
        )
    node = socket.links[0].from_node
    if node.type != "MIX" or getattr(node, "data_type", None) != "RGBA":
        return None
    if getattr(node, "blend_type", "MIX") != "MIX":
        return None
    color_inputs = [item for item in node.inputs if item.type == "RGBA"]
    if len(color_inputs) < 2:
        return None
    a = resolve_constant_color(color_inputs[0], depth + 1)
    b = resolve_constant_color(color_inputs[1], depth + 1)
    if a is None or b is None:
        return None
    factor_socket = next((item for item in node.inputs if item.name == "Factor" and item.type == "VALUE"), None)
    factor = float(factor_socket.default_value) if factor_socket and not factor_socket.is_linked else None
    if factor is None:
        return None
    factor = max(0.0, min(1.0, factor))
    return tuple(a[i] * (1.0 - factor) + b[i] * factor for i in range(4))


def tint_material(mat, tint, metallic=None, roughness=None):
    if not mat.use_nodes:
        mat.use_nodes = True
    nodes = mat.node_tree.nodes
    bsdf = next((n for n in nodes if n.type == "BSDF_PRINCIPLED"), None)
    if not bsdf:
        return
    base = bsdf.inputs.get("Base Color")
    if base:
        # Blender's newer Mix node is not represented by glTF's core PBR
        # material model. If it blends only constants, bake that result into
        # the Principled factor; leave any texture-backed graph untouched.
        resolved = resolve_constant_color(base)
        if resolved is not None:
            for link in list(base.links):
                mat.node_tree.links.remove(link)
            base.default_value = resolved
        elif not base.is_linked:
            base.default_value = tint
    for socket_name, value in (("Metallic", metallic), ("Roughness", roughness)):
        socket = bsdf.inputs.get(socket_name)
        if value is not None and socket is not None and not socket.is_linked:
            socket.default_value = value

def apply_palette(kind):
    if kind == "archer":
        palette = {
            "MI_Ranger": ((0.055, 0.15, 0.105, 1), 0.0, 0.82),
            "trim": ((0.38, 0.27, 0.12, 1), 0.25, 0.55),
            "lining": ((0.06, 0.075, 0.07, 1), 0.0, 0.86),
            "strap": ((0.13, 0.075, 0.04, 1), 0.0, 0.78),
            "MI_Hair_1": ((0.07, 0.035, 0.018, 1), 0.0, 0.78),
            "MI_Hair_2": ((0.07, 0.035, 0.018, 1), 0.0, 0.78),
        }
    else:
        palette = {
            "MI_Ranger": ((0.045, 0.05, 0.065, 1), 0.0, 0.86),
            "trim": ((0.40, 0.29, 0.13, 1), 0.3, 0.48),
            "lining": ((0.025, 0.03, 0.04, 1), 0.0, 0.88),
            "strap": ((0.10, 0.055, 0.03, 1), 0.0, 0.82),
            "forge_trim": ((0.58, 0.44, 0.2, 1), 0.62, 0.34),
            "forge_steel": ((0.28, 0.32, 0.38, 1), 0.82, 0.3),
            "forge_strap": ((0.09, 0.045, 0.025, 1), 0.0, 0.84),
            "forge_lining": ((0.025, 0.03, 0.04, 1), 0.0, 0.9),
            "forge_links": ((0.40, 0.44, 0.5, 1), 0.84, 0.36),
            "MI_Hair_1": ((0.045, 0.025, 0.015, 1), 0.0, 0.8),
            "MI_Hair_2": ((0.045, 0.025, 0.015, 1), 0.0, 0.8),
        }
    for mat in bpy.data.materials:
        if mat.name in palette:
            tint, metallic, roughness = palette[mat.name]
            tint_material(mat, tint, metallic, roughness)

def normalize_character(armature, meshes, target_height=1.85):
    # All skinned meshes are children of the armature. Scale that single
    # hierarchy root; parenting every mesh separately breaks skin transforms.
    depsgraph = bpy.context.evaluated_depsgraph_get()
    # Normalize against the actual deforming skin only. Imported accessory or
    # rigid meshes can extend beyond the body bounds and must not shrink the hero.
    skinned_meshes = [
        obj for obj in meshes
        if any(mod.type == "ARMATURE" and mod.object == armature for mod in obj.modifiers)
    ]
    if not skinned_meshes:
        raise RuntimeError("No meshes are bound to the target armature")
    points = []
    for obj in skinned_meshes:
        ev = obj.evaluated_get(depsgraph)
        mesh = ev.to_mesh()
        points.extend(ev.matrix_world @ v.co for v in mesh.vertices)
        ev.to_mesh_clear()
    lo = Vector((min(p.x for p in points), min(p.y for p in points), min(p.z for p in points)))
    hi = Vector((max(p.x for p in points), max(p.y for p in points), max(p.z for p in points)))
    center = (lo + hi) * 0.5
    height = max(hi.z - lo.z, 0.001)
    factor = target_height / height
    def bounds_for(objects):
        rows = []
        for obj in objects:
            ev = obj.evaluated_get(depsgraph)
            mesh = ev.to_mesh()
            if mesh is None or not mesh.vertices:
                if mesh is not None:
                    ev.to_mesh_clear()
                continue
            world = [ev.matrix_world @ v.co for v in mesh.vertices]
            rows.append({
                "name": obj.name,
                "parent": obj.parent.name if obj.parent else None,
                "modifier_targets": [m.object.name if m.type == "ARMATURE" and m.object else None for m in obj.modifiers if m.type == "ARMATURE"],
                "min": [round(min(getattr(v, axis) for v in world), 4) for axis in ("x", "y", "z")],
                "max": [round(max(getattr(v, axis) for v in world), 4) for axis in ("x", "y", "z")],
                "verts": len(mesh.vertices),
            })
            ev.to_mesh_clear()
        return rows
    print("ASHVEIL_PRE_ROOT_MESH_BOUNDS", bounds_for(skinned_meshes), flush=True)
    print("ASHVEIL_PRE_ROOT_TRANSFORMS", {
        "armature_world": [list(row) for row in armature.matrix_world],
        "armature_basis": [list(row) for row in armature.matrix_basis],
        "armature_parent": armature.parent.name if armature.parent else None,
        "mesh_samples": [{
            "name": obj.name,
            "parent": obj.parent.name if obj.parent else None,
            "world": [list(row) for row in obj.matrix_world],
            "parent_inverse": [list(row) for row in obj.matrix_parent_inverse],
            "basis": [list(row) for row in obj.matrix_basis],
        } for obj in meshes[:3]],
    }, flush=True)

    bpy.ops.object.empty_add(type="PLAIN_AXES", location=(0, 0, 0))
    root = bpy.context.object
    root.name = "ASHVEIL_CharacterRoot"
    root.empty_display_size = 0.18
    # Keep the glTF skin hierarchy valid: the armature remains the direct
    # parent of every skinned mesh. The new common root scales the armature
    # subtree as a whole; never reparent skinned meshes beside the armature.
    armature_world = armature.matrix_world.copy()
    armature.parent = root
    armature.matrix_parent_inverse = Matrix.Identity(4)
    # Preserve the armature's local transform, not its old world transform.
    # Assigning matrix_world here would cancel the new root scale.
    armature.matrix_basis = armature_world
    for mesh_obj in meshes:
        # Preserve the original base body's skin bind hierarchy unchanged.
        # Only imported meshes that are not already under the target armature
        # are reparented; compute their local basis explicitly, as in the
        # proven Mage assembly path. Resetting parent_inverse on base skins
        # changes their exported inverse-bind transforms and clips the lower
        # body after GLB re-import.
        if mesh_obj.parent != armature:
            mesh_world = mesh_obj.matrix_world.copy()
            mesh_obj.parent = armature
            mesh_obj.matrix_parent_inverse = Matrix.Identity(4)
            mesh_obj.matrix_basis = armature_world.inverted() @ mesh_world
    root.scale = (factor, factor, factor)
    root.location = (-center.x * factor, -center.y * factor, -lo.z * factor)
    bpy.context.view_layer.update()
    print("ASHVEIL_NORMALIZED", {"source_height": round(height, 3), "target_height": target_height, "scale": round(factor, 4)})
    return root


def setup_render(out_path, armature, character_meshes):
    # Keep preview floor and lighting helpers out of camera bounds and GLB export.
    meshes = list(character_meshes)
    depsgraph = bpy.context.evaluated_depsgraph_get()
    points = []
    for obj in meshes:
        ev = obj.evaluated_get(depsgraph)
        mesh = ev.to_mesh()
        points.extend(ev.matrix_world @ v.co for v in mesh.vertices)
        ev.to_mesh_clear()
    lo = Vector((min(p.x for p in points), min(p.y for p in points), min(p.z for p in points)))
    hi = Vector((max(p.x for p in points), max(p.y for p in points), max(p.z for p in points)))
    center = (lo + hi) * 0.5
    scale = max((hi - lo).x, (hi - lo).y, (hi - lo).z, 1.0)

    scene = bpy.context.scene
    scene.render.engine = "BLENDER_EEVEE_NEXT"
    scene.eevee.taa_render_samples = 32
    scene.render.resolution_x = 1200
    scene.render.resolution_y = 1200
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.view_settings.view_transform = "AgX"

    bpy.ops.mesh.primitive_plane_add(size=max(6.0, scale * 4), location=(center.x, center.y, 0.0))
    floor = bpy.context.object
    floor.name = "PreviewFloor"
    floor_mat = bpy.data.materials.new("PreviewFloorMat")
    floor_mat.use_nodes = True
    floor_mat.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.055, 0.065, 0.085, 1)
    floor_mat.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.9
    floor.data.materials.append(floor_mat)

    world = bpy.data.worlds.new("ASHVEIL Preview World") if not bpy.data.worlds else bpy.data.worlds[0]
    scene.world = world
    world.use_nodes = True
    world.node_tree.nodes["Background"].inputs["Color"].default_value = (0.12, 0.14, 0.19, 1)
    world.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.55

    bpy.ops.object.camera_add(location=center + Vector((scale * 2.2, -scale * 3.2, scale * 1.3)))
    cam = bpy.context.object
    cam.rotation_euler = (center - cam.location).to_track_quat("-Z", "Y").to_euler()
    cam.data.type = "ORTHO"
    cam.data.ortho_scale = scale * 1.12
    scene.camera = cam

    for name, offset, power, size in [
        ("Key", (scale * 1.5, -scale * 2.0, scale * 2.6), 1200, scale * 1.4),
        ("Fill", (-scale * 2.0, -scale * 0.7, scale * 1.1), 600, scale * 1.8),
        ("Rim", (scale * 0.2, scale * 2.0, scale * 2.2), 1400, scale * 1.2),
    ]:
        bpy.ops.object.light_add(type="AREA", location=center + Vector(offset))
        lamp = bpy.context.object
        lamp.name = name
        lamp.data.energy = power
        lamp.data.shape = "DISK"
        lamp.data.size = size
        lamp.rotation_euler = (center - lamp.location).to_track_quat("-Z", "Y").to_euler()

    scene.render.filepath = out_path
    bpy.ops.render.render(write_still=True)
    return meshes, armature, (hi - lo).z

def build(kind, body_path, head_path, hair_path, armour_path, out_glb, preview_dir):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    body_objects = import_glb(body_path)
    target_armature = next((o for o in body_objects if o.type == "ARMATURE"), None)
    if target_armature is None:
        raise RuntimeError(f"{kind}: base outfit has no armature")

    keep_body = ARCHER_BODY if kind == "archer" else FIGHTER_BODY
    skin_anchor = next((o for o in body_objects if o.type == "MESH" and o.name == "Ranger_Body"), None)
    if skin_anchor is None:
        candidates = [o for o in body_objects if o.type == "MESH"]
        skin_anchor = max(candidates, key=lambda o: len(o.data.polygons)) if candidates else None
    if skin_anchor is None:
        raise RuntimeError(f"{kind}: base outfit has no skinned mesh anchor")
    keep_selected_meshes(body_objects, keep_body, decimation=FIGHTER_DECIMATION if kind == "fighter" else None)

    head_objects = import_glb(head_path)
    head_nodes = [o.name for o in head_objects if o.type in {"ARMATURE", "EMPTY", "CAMERA", "LIGHT"}]
    keep_selected_meshes(head_objects, {o.name for o in head_objects if o.type == "MESH"}, target_armature, skin_anchor, FIGHTER_DECIMATION if kind == "fighter" else None)
    remove_source_nodes(head_nodes, target_armature)

    hair_objects = import_glb(hair_path)
    hair_nodes = [o.name for o in hair_objects if o.type in {"ARMATURE", "EMPTY", "CAMERA", "LIGHT"}]
    keep_hair = ARCHER_HAIR if kind == "archer" else FIGHTER_HAIR
    keep_selected_meshes(hair_objects, keep_hair, target_armature, skin_anchor, FIGHTER_DECIMATION if kind == "fighter" else None)
    remove_source_nodes(hair_nodes, target_armature)

    if armour_path != "NONE":
        armour_objects = import_glb(armour_path)
        armour_nodes = [o.name for o in armour_objects if o.type in {"ARMATURE", "EMPTY", "CAMERA", "LIGHT"}]
        keep_selected_meshes(armour_objects, FIGHTER_ARMOUR, target_armature, skin_anchor, FIGHTER_DECIMATION)
        remove_source_nodes(armour_nodes, target_armature)

    apply_palette(kind)
    os.makedirs(preview_dir, exist_ok=True)
    preview_path = os.path.join(preview_dir, f"ashveil_{kind}_candidate.png")
    # Imported rigs may contain helper meshes with an Armature modifier but
    # no vertex weights (for example Icosphere.001). They are not character
    # geometry and must not affect normalization or GLB skin bounds.
    stray_helpers = []
    for obj in [o for o in bpy.context.scene.objects if o.type == "MESH"]:
        has_target_armature = any(
            mod.type == "ARMATURE" and mod.object == target_armature
            for mod in obj.modifiers
        )
        has_weighted_vertices = bool(obj.vertex_groups) and any(
            len(vertex.groups) > 0 for vertex in obj.data.vertices
        )
        if has_target_armature and not has_weighted_vertices:
            stray_helpers.append(obj.name)
            delete_objects([obj])
    if stray_helpers:
        print("ASHVEIL_REMOVED_UNWEIGHTED_RIG_HELPERS", stray_helpers, flush=True)
    meshes = [
        o for o in bpy.context.scene.objects
        if o.type == "MESH" and any(
            mod.type == "ARMATURE" and mod.object == target_armature
            for mod in o.modifiers
        )
    ]
    root = normalize_character(target_armature, meshes, 1.85)
    meshes, armature, height = setup_render(preview_path, target_armature, meshes)

    os.makedirs(os.path.dirname(out_glb), exist_ok=True)
    bpy.ops.object.select_all(action="DESELECT")
    root.select_set(True)
    armature.select_set(True)
    for obj in meshes:
        obj.select_set(True)
    bpy.context.view_layer.objects.active = armature
    bpy.ops.export_scene.gltf(
        filepath=out_glb,
        export_format="GLB",
        use_selection=True,
        export_animations=True,
        export_skins=True,
    )

    triangles = sum(sum(len(poly.vertices) - 2 for poly in obj.data.polygons) for obj in meshes)
    print("ASHVEIL_HUMANOID_ASSEMBLED", {
        "class": kind,
        "mesh_objects": len(meshes),
        "triangles": triangles,
        "bones": len(armature.data.bones),
        "height": round(height, 3),
        "glb": out_glb,
    })

if __name__ == "__main__":
    argv = sys.argv[sys.argv.index("--") + 1:]
    if len(argv) != 7:
        raise SystemExit("usage: assemble_ashveil_humanoids.py -- <archer|fighter> <body.glb> <head.glb> <hair.glb> <armour.glb|NONE> <out.glb> <preview_dir>")
    build(*argv)

# Stage 208: retain full assembly script with constant Mix-node flattening.
