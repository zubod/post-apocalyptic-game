import bpy
import os
import sys
from mathutils import Vector, Matrix

def import_glb(path):
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=path)
    return [obj for obj in bpy.data.objects if obj not in before]

def delete_objects(objects):
    bpy.ops.object.select_all(action="DESELECT")
    for obj in objects:
        if obj.name in bpy.data.objects:
            obj.select_set(True)
    bpy.ops.object.delete(use_global=False)

def tint_material(mat, tint, metallic=None, roughness=None):
    if not mat.use_nodes:
        mat.use_nodes = True
    nodes = mat.node_tree.nodes
    bsdf = next((n for n in nodes if n.type == "BSDF_PRINCIPLED"), None)
    if not bsdf:
        return
    base = bsdf.inputs.get("Base Color")
    if base:
        incoming = [link for link in mat.node_tree.links if link.to_socket == base]
        if incoming:
            source = incoming[0].from_socket
            for link in incoming:
                mat.node_tree.links.remove(link)
            mix = nodes.new("ShaderNodeMixRGB")
            mix.blend_type = "MULTIPLY"
            mix.inputs["Fac"].default_value = 1.0
            mix.inputs["Color1"].default_value = tint
            mat.node_tree.links.new(source, mix.inputs["Color2"])
            mat.node_tree.links.new(mix.outputs["Color"], base)
        else:
            base.default_value = tint
    if metallic is not None:
        bsdf.inputs["Metallic"].default_value = metallic
    if roughness is not None:
        bsdf.inputs["Roughness"].default_value = roughness

def tint_all_materials():
    palette = {
        "cloth": ((0.075, 0.085, 0.17, 1), 0.0, 0.78),
        "trim": ((0.52, 0.36, 0.14, 1), 0.52, 0.38),
        "leather": ((0.10, 0.055, 0.032, 1), 0.0, 0.82),
        "plate": ((0.14, 0.18, 0.24, 1), 0.72, 0.32),
        "mail": ((0.30, 0.34, 0.40, 1), 0.78, 0.44),
        "under": ((0.035, 0.04, 0.06, 1), 0.0, 0.86),
        "hair": ((0.38, 0.42, 0.48, 1), 0.0, 0.82),
    }
    for mat in bpy.data.materials:
        key = mat.name.split(".")[0]
        if key in palette:
            tint, metallic, roughness = palette[key]
            tint_material(mat, tint, metallic, roughness)

def rebind_mesh(mesh, target_armature, skin_anchor):
    arm_mods = [m for m in mesh.modifiers if m.type == "ARMATURE"]
    if not arm_mods:
        mod = mesh.modifiers.new(name="ASHVEIL Shared Rig", type="ARMATURE")
        arm_mods = [mod]
    for mod in arm_mods:
        mod.object = target_armature
    # Match the base body's SkinnedMesh transform exactly, as the source game's
    # fitToSkeleton path does, instead of preserving the wearable GLB's root offset.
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


def decimate_mesh(mesh, ratio):
    bpy.context.view_layer.objects.active = mesh
    mesh.select_set(True)
    modifier = mesh.modifiers.new(name="ASHVEIL Mobile Detail", type="DECIMATE")
    modifier.ratio = ratio
    while mesh.modifiers.find(modifier.name) > 0:
        bpy.ops.object.modifier_move_up(modifier=modifier.name)
    bpy.ops.object.modifier_apply(modifier=modifier.name)
    mesh.select_set(False)
    print("ASHVEIL_DECIMATED", mesh.name, "ratio", ratio)

def remove_source_rigs(source_node_names, target_armature):
    for name in source_node_names:
        obj = bpy.data.objects.get(name)
        if obj is not None and obj != target_armature and obj.type in {"ARMATURE", "EMPTY", "CAMERA", "LIGHT"}:
            delete_objects([obj])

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

    bpy.ops.object.empty_add(type="PLAIN_AXES", location=(0, 0, 0))
    root = bpy.context.object
    root.name = "ASHVEIL_CharacterRoot"
    root.empty_display_size = 0.18
    # Keep the glTF skin hierarchy valid: every skinned mesh must remain
    # beneath its deforming armature. The common root scales the full subtree.
    armature_world = armature.matrix_world.copy()
    armature.parent = root
    armature.matrix_parent_inverse = Matrix.Identity(4)
    # Preserve the armature's local transform, not its old world transform.
    # Assigning matrix_world here would cancel the new root scale.
    armature.matrix_basis = armature_world
    for mesh_obj in meshes:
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


def setup_camera_and_lights(center, scale):
    bpy.ops.mesh.primitive_plane_add(size=max(6.0, scale * 4), location=(center.x, center.y, 0.0))
    floor = bpy.context.object
    floor.name = "PreviewFloor"
    floor_mat = bpy.data.materials.new("PreviewFloorMat")
    floor_mat.diffuse_color = (0.055, 0.065, 0.085, 1)
    floor_mat.use_nodes = True
    floor_mat.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.055, 0.065, 0.085, 1)
    floor_mat.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.9
    floor.data.materials.append(floor_mat)

    world = bpy.data.worlds.new("ASHVEIL Preview World") if not bpy.data.worlds else bpy.data.worlds[0]
    bpy.context.scene.world = world
    world.use_nodes = True
    world.node_tree.nodes["Background"].inputs["Color"].default_value = (0.12, 0.14, 0.19, 1)
    world.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.55

    bpy.ops.object.camera_add(location=center + Vector((scale * 2.2, -scale * 3.2, scale * 1.3)))
    cam = bpy.context.object
    cam.rotation_euler = (center - cam.location).to_track_quat("-Z", "Y").to_euler()
    cam.data.type = "ORTHO"
    cam.data.ortho_scale = scale * 1.12
    bpy.context.scene.camera = cam

    def area(name, offset, power, size):
        bpy.ops.object.light_add(type="AREA", location=center + Vector(offset))
        lamp = bpy.context.object
        lamp.name = name
        lamp.data.energy = power
        lamp.data.shape = "DISK"
        lamp.data.size = size
        lamp.rotation_euler = (center - lamp.location).to_track_quat("-Z", "Y").to_euler()

    area("Key", (scale * 1.5, -scale * 2.0, scale * 2.6), 1200, scale * 1.4)
    area("Fill", (-scale * 2.0, -scale * 0.7, scale * 1.1), 600, scale * 1.8)
    area("Rim", (scale * 0.2, scale * 2.0, scale * 2.2), 1400, scale * 1.2)

def main(base_path, wardrobe_path, hoods_path, out_glb, out_dir):
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete(use_global=False)

    base_objects = import_glb(base_path)
    target_armature = next((o for o in base_objects if o.type == "ARMATURE"), None)
    if target_armature is None:
        raise RuntimeError("Dawn Mage base GLB has no armature")
    base_meshes = [o for o in base_objects if o.type == "MESH"]
    print("ASHVEIL_MAGE_BASE_MESHES", [(o.name, len(o.data.polygons)) for o in base_meshes])
    skin_anchor = next((o for o in base_meshes if o.name.lower().split(".")[0] == "body"), None)
    if skin_anchor is None and base_meshes:
        skin_anchor = max(base_meshes, key=lambda o: len(o.data.polygons))
    if skin_anchor is None:
        raise RuntimeError("Dawn Mage base GLB has no mesh skin anchor")

    # Keep only the body and the hair variant designed to sit under a hood.
    base_keep = {"body", "hair_hood"}
    delete_objects([o for o in base_objects if o.type == "MESH" and o.name.lower().split(".")[0] not in base_keep])

    wardrobe_objects = import_glb(wardrobe_path)
    wardrobe_source_nodes = [o.name for o in wardrobe_objects if o.type in {"ARMATURE", "EMPTY", "CAMERA", "LIGHT"}]
    wardrobe_keep = {
        "Mage_Robe_Gala_Body",
        "Mage_Robe_Gala_Trim",
        "Mage_Plate_Skirt",
        "Mage_Plate_Trim",
        "Mage_Plate_Under",
        "Mage_Woven_Legs",
        "Mage_Woven_Boots",
        "Mage_Woven_Boots_Trim",
        "Mage_Woven_Hands",
        "Mage_Woven_Hands_Trim",
    }
    for obj in wardrobe_objects:
        if obj.type == "MESH":
            if obj.name in wardrobe_keep:
                rebind_mesh(obj, target_armature, skin_anchor)
                if obj.name == "Mage_Woven_Legs":
                    decimate_mesh(obj, 0.45)
                elif obj.name in {"Mage_Woven_Hands", "Mage_Woven_Boots"}:
                    decimate_mesh(obj, 0.7)
            else:
                delete_objects([obj])
    remove_source_rigs(wardrobe_source_nodes, target_armature)

    hood_objects = import_glb(hoods_path)
    hood_source_nodes = [o.name for o in hood_objects if o.type in {"ARMATURE", "EMPTY", "CAMERA", "LIGHT"}]
    for obj in hood_objects:
        if obj.type == "MESH":
            if obj.name == "Mage_Wayfarer_Hood":
                rebind_mesh(obj, target_armature, skin_anchor)
            else:
                delete_objects([obj])
    remove_source_rigs(hood_source_nodes, target_armature)

    tint_all_materials()

    meshes = [o for o in bpy.context.scene.objects if o.type == "MESH"]
    if not meshes:
        raise RuntimeError("No meshes survived Mage assembly")
    root = normalize_character(target_armature, meshes, 1.85)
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
    setup_camera_and_lights(center, scale)

    # Render one natural casting pose if the source clip is present, then restore rest pose for export.
    action = next((a for a in bpy.data.actions if "mage_cast_bolt" in a.name.lower()), None)
    if action:
        target_armature.animation_data_create()
        target_armature.animation_data.action = action
        scene.frame_set(12)
        scene.render.filepath = os.path.join(out_dir, "ashveil_mage_cast_preview.png")
        bpy.ops.render.render(write_still=True)
        target_armature.animation_data.action = None
    scene.frame_set(0)
    scene.render.filepath = os.path.join(out_dir, "ashveil_mage_idle_preview.png")
    bpy.ops.render.render(write_still=True)

    os.makedirs(os.path.dirname(out_glb), exist_ok=True)
    bpy.ops.object.select_all(action="DESELECT")
    root.select_set(True)
    target_armature.select_set(True)
    for obj in meshes:
        obj.select_set(True)
    bpy.context.view_layer.objects.active = target_armature
    bpy.ops.export_scene.gltf(
        filepath=out_glb,
        export_format="GLB",
        use_selection=True,
        export_animations=True,
        export_animation_mode="ACTIONS",
        export_skins=True,
    )

    triangles = sum(sum(len(poly.vertices) - 2 for poly in obj.data.polygons) for obj in meshes)
    print("ASHVEIL_MAGE_ASSEMBLED", {
        "mesh_objects": len(meshes),
        "triangle_count": triangles,
        "bones": len(target_armature.data.bones),
        "actions": len(bpy.data.actions),
        "glb": out_glb,
        "height": round((hi - lo).z, 3),
    })

if __name__ == "__main__":
    argv = sys.argv[sys.argv.index("--") + 1:]
    if len(argv) != 5:
        raise SystemExit("usage: assemble_ashveil_mage.py -- <base.glb> <wardrobe.glb> <hoods.glb> <out.glb> <preview_dir>")
    main(*argv)
