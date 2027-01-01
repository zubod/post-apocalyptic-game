import bpy
import os
import sys
import zipfile
import tempfile


def reset_scene():
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete(use_global=False)
    for datablocks in (bpy.data.actions, bpy.data.armatures, bpy.data.meshes):
        pass


def import_glb(path):
    bpy.ops.import_scene.gltf(filepath=path)
    rigs = [o for o in bpy.context.scene.objects if o.type == "ARMATURE"]
    if not rigs:
        raise RuntimeError(f"No armature found in {path}")
    rig = max(rigs, key=lambda o: len(o.data.bones))
    return rig, set(rig.data.bones.keys())


def import_fbx(path):
    reset_scene()
    before = set(bpy.data.actions.keys())
    bpy.ops.import_scene.fbx(filepath=path, use_anim=True)
    rigs = [o for o in bpy.context.scene.objects if o.type == "ARMATURE"]
    rig = max(rigs, key=lambda o: len(o.data.bones)) if rigs else None
    actions = [a for a in bpy.data.actions if a.name not in before]
    return rig, actions


def main(candidate_glb, archive_path):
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
    target_rig, target_bones = import_glb(candidate_glb)
    print("ASHVEIL_TARGET_RIG", target_rig.name, len(target_bones), flush=True)

    inventory = []
    for name, fbx_path in extracted:
        rig, actions = import_fbx(fbx_path)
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
    if len(argv) != 2:
        raise SystemExit("usage: probe_ashveil_animation_compat.py -- <candidate.glb> <animations.zip>")
    main(*argv)
