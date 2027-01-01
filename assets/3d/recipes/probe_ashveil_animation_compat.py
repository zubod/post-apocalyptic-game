import bpy
import os
import sys
import zipfile
import tempfile
from mathutils import Vector


def reset_scene():
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete(use_global=False)


def import_glb(path):
    bpy.ops.import_scene.gltf(filepath=path)
    rigs = [o for o in bpy.context.scene.objects if o.type == "ARMATURE"]
    if not rigs:
        raise RuntimeError(f"No armature found in {path}")
    return max(rigs, key=lambda o: len(o.data.bones))


def import_fbx(path):
    before_actions = set(bpy.data.actions.keys())
    before_objects = set(bpy.data.objects)
    bpy.ops.import_scene.fbx(filepath=path, use_anim=True)
    rigs = [o for o in bpy.data.objects if o.type == "ARMATURE" and o not in before_objects]
    rig = max(rigs, key=lambda o: len(o.data.bones)) if rigs else None
    actions = [a for a in bpy.data.actions if a.name not in before_actions]
    imported_objects = [o for o in bpy.data.objects if o not in before_objects]
    print("ASHVEIL_IMPORTED_FBX_OBJECTS", [o.name for o in imported_objects], flush=True)
    return rig, actions, imported_objects


def remove_imported_source(rig, actions, imported_objects):
    for obj in imported_objects:
        if obj.name in bpy.data.objects:
            bpy.data.objects.remove(obj, do_unlink=True)
    for action in actions:
        if action.users == 0:
            bpy.data.actions.remove(action)


def setup_camera_and_lights():
    scene = bpy.context.scene
    bpy.ops.object.camera_add(location=(3.0, -5.2, 2.65))
    camera = bpy.context.object
    direction = Vector((0, 0, 0.92)) - camera.location
    camera.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    # Use orthographic framing so the complete 1.85 m hero is large and readable.
    camera.data.type = "ORTHO"
    camera.data.ortho_scale = 2.45
    scene.camera = camera
    for name, location, energy, size in [
        ("Key", (2.5, -3.5, 5.0), 520, 4.0),
        ("Fill", (-3.0, -1.0, 2.8), 240, 3.0),
        ("Rim", (0.5, 3.0, 4.0), 620, 3.0),
    ]:
        bpy.ops.object.light_add(type="AREA", location=location)
        light = bpy.context.object
        light.name = name
        light.data.energy = energy
        light.data.shape = "DISK"
        light.data.size = size
        light.rotation_euler = (Vector((0, 0, 0.95)) - light.location).to_track_quat("-Z", "Y").to_euler()
    scene.render.engine = "BLENDER_EEVEE_NEXT"
    scene.render.resolution_x = 760
    scene.render.resolution_y = 760
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.film_transparent = False
    scene.world.color = (0.055, 0.055, 0.055)


def render_action_preview(target_rig, action, out_path):
    # Render only the skinned meshes belonging to the candidate GLB. FBX importers
    # can leave source meshes linked through auxiliary collections; explicitly
    # hide every other mesh so previews cannot accidentally show the mannequin.
    target_meshes = []
    for obj in bpy.data.objects:
        if obj.type != "MESH":
            continue
        bound = any(mod.type == "ARMATURE" and mod.object == target_rig for mod in obj.modifiers)
        weighted = any(group.name in target_rig.data.bones for group in obj.vertex_groups)
        obj.hide_render = not (bound and weighted)
        if bound and weighted:
            target_meshes.append(obj.name)
    if not target_meshes:
        raise RuntimeError("No target GLB skinned meshes found for animation preview")
    print("ASHVEIL_PREVIEW_TARGET_MESHES", target_meshes, flush=True)
    target_rig.animation_data_create()
    target_rig.animation_data.action = action
    # Blender 4.4+ actions use slots. Assigning only the Action can leave the
    # target armature on its rest pose when the imported slot is not selected.
    slots = list(action.slots)
    if slots:
        target_rig.animation_data.action_slot = slots[0]
    start, end = [int(round(v)) for v in action.frame_range]
    frame = max(start, min(end, start + max(1, int((end - start) * 0.55))))
    bpy.context.scene.frame_set(frame)
    bpy.context.view_layer.update()
    bpy.context.scene.render.filepath = out_path
    bpy.ops.render.render(write_still=True)
    print("ASHVEIL_ANIMATION_PREVIEW", {
        "action": action.name,
        "slot": getattr(target_rig.animation_data.action_slot, "identifier", str(target_rig.animation_data.action_slot)) if target_rig.animation_data.action_slot else None,
        "frame": frame,
        "file": out_path,
    }, flush=True)


def main(candidate_glb, archive_path, preview_dir=None):
    with zipfile.ZipFile(archive_path) as archive:
        files = sorted(n for n in archive.namelist() if n.lower().endswith(".fbx"))
        if not files:
            raise RuntimeError("CC0 animation archive contains no FBX files")
        temp_root = tempfile.mkdtemp(prefix="ashveil-animation-probe-")
        extracted = []
        for index, name in enumerate(files):
            fbx_path = os.path.join(temp_root, f"{index:02d}_{os.path.basename(name)}")
            with archive.open(name) as src, open(fbx_path, "wb") as dst:
                dst.write(src.read())
            extracted.append((name, fbx_path))

    print("ASHVEIL_ANIMATION_ARCHIVE_FBX_COUNT", len(files), flush=True)
    reset_scene()
    target_rig = import_glb(candidate_glb)
    target_bones = set(target_rig.data.bones.keys())
    target_meshes = [
        obj for obj in bpy.data.objects
        if obj.type == "MESH" and any(
            mod.type == "ARMATURE" and mod.object == target_rig for mod in obj.modifiers
        )
    ]
    material_report = []
    for obj in target_meshes:
        for slot in obj.material_slots:
            mat = slot.material
            if mat is None:
                continue
            bsdf = next((node for node in mat.node_tree.nodes if node.type == "BSDF_PRINCIPLED"), None) if mat.use_nodes else None
            base = bsdf.inputs.get("Base Color") if bsdf else None
            base_links = []
            if base and base.is_linked:
                for link in mat.node_tree.links:
                    if link.to_socket == base:
                        source = link.from_node
                        image = getattr(source, "image", None)
                        base_links.append({
                            "node": source.name,
                            "type": source.type,
                            "image": image.name if image else None,
                            "image_size": tuple(image.size) if image else None,
                            "image_packed": bool(image and image.packed_file),
                            "image_source": image.source if image else None,
                            "from_socket": link.from_socket.name,
                        })
            material_report.append({
                "mesh": obj.name,
                "material": mat.name,
                "base_color": tuple(round(float(v), 4) for v in base.default_value) if base else None,
                "base_color_linked": bool(base and base.is_linked),
                "base_color_sources": base_links,
                "metallic": round(float(bsdf.inputs["Metallic"].default_value), 4) if bsdf else None,
                "metallic_linked": bool(bsdf and bsdf.inputs["Metallic"].is_linked) if bsdf else None,
                "roughness": round(float(bsdf.inputs["Roughness"].default_value), 4) if bsdf else None,
                "roughness_linked": bool(bsdf and bsdf.inputs["Roughness"].is_linked) if bsdf else None,
            })
    print("ASHVEIL_REIMPORTED_TARGET_MATERIALS", material_report, flush=True)
    print("ASHVEIL_TARGET_RIG", target_rig.name, len(target_bones), flush=True)

    inventory = []
    preview_names = {
        "FBX/Idle_with_a_sword.fbx": "01_idle_sword.png",
        "FBX/Walk_forwards.fbx": "02_walk.png",
        "FBX/Sword_slash.fbx": "03_sword_slash.png",
        "FBX/Block_with_the_sword.fbx": "04_sword_block.png",
        "FBX/Hit_knockback.fbx": "05_hit_reaction.png",
        "FBX/Dodge_roll.fbx": "06_dodge_roll.png",
    }
    if preview_dir:
        os.makedirs(preview_dir, exist_ok=True)
        setup_camera_and_lights()

    for name, fbx_path in extracted:
        rig, actions, imported_objects = import_fbx(fbx_path)
        source_bones = set(rig.data.bones.keys()) if rig else set()
        shared = target_bones & source_bones
        result = {
            "file": name,
            "rig_bones": len(source_bones),
            "shared_bones": len(shared),
            "target_coverage": round(len(shared) / max(1, len(target_bones)), 4),
            "actions": [
                {"name": action.name, "fcurves": len(action.fcurves),
                 "frame_range": tuple(round(float(v), 2) for v in action.frame_range)}
                for action in actions
            ],
        }
        inventory.append(result)
        print("ASHVEIL_ANIMATION_FBX", result, flush=True)

        if preview_dir and name in preview_names and actions and result["target_coverage"] >= 0.98:
            action = actions[0].copy()
            action.name = os.path.splitext(preview_names[name])[0]
            remove_imported_source(rig, actions, imported_objects)
            render_action_preview(target_rig, action, os.path.join(preview_dir, preview_names[name]))
            bpy.data.actions.remove(action)
        else:
            remove_imported_source(rig, actions, imported_objects)

    clips = [item for item in inventory if item["actions"]]
    compatible = [item for item in clips if item["target_coverage"] >= 0.98]
    print("ASHVEIL_ANIMATION_INVENTORY_SUMMARY", {
        "fbx_files": len(files),
        "files_with_actions": len(clips),
        "compatible_files": len(compatible),
        "action_count": sum(len(item["actions"]) for item in clips),
    }, flush=True)


if __name__ == "__main__":
    argv = sys.argv[sys.argv.index("--") + 1:]
    if len(argv) not in (2, 3):
        raise SystemExit("usage: probe_ashveil_animation_compat.py -- <candidate.glb> <animations.zip> [preview_dir]")
    main(*argv)

# Stage 207 probe: retain upstream texture-node diagnostics for the next Actions render.
