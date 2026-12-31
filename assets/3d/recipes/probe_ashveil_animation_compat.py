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

def main(candidate_glb, archive_path):
    with zipfile.ZipFile(archive_path) as archive:
        files = [n for n in archive.namelist() if n.lower().endswith(".fbx")]
        if not files:
            raise RuntimeError("CC0 animation archive contains no FBX files")
        mannequin = [n for n in files if "mannequin" in os.path.basename(n).lower()]
        chosen = sorted(mannequin or files)[0]
        temp_root = tempfile.mkdtemp(prefix="ashveil-animation-probe-")
        fbx_path = os.path.join(temp_root, os.path.basename(chosen))
        with archive.open(chosen) as src, open(fbx_path, "wb") as dst:
            dst.write(src.read())
    print("ASHVEIL_ANIMATION_ARCHIVE_FBX_COUNT", len(files), flush=True)
    print("ASHVEIL_ANIMATION_PROBE_FILE", chosen, flush=True)

    target_rig, target_bones = import_glb(candidate_glb)
    print("ASHVEIL_TARGET_RIG", target_rig.name, len(target_bones), sorted(target_bones), flush=True)
    reset_scene()
    bpy.ops.import_scene.fbx(filepath=fbx_path, use_anim=True)
    source_rigs = [o for o in bpy.context.scene.objects if o.type == "ARMATURE"]
    if not source_rigs:
        raise RuntimeError("CC0 animation FBX has no armature")
    source_rig = max(source_rigs, key=lambda o: len(o.data.bones))
    source_bones = set(source_rig.data.bones.keys())
    shared = sorted(target_bones & source_bones)
    print("ASHVEIL_SOURCE_RIG", source_rig.name, len(source_bones), sorted(source_bones), flush=True)
    print("ASHVEIL_RIG_BONE_MATCH", {
        "target_count": len(target_bones),
        "source_count": len(source_bones),
        "shared_count": len(shared),
        "target_coverage": round(len(shared) / max(1, len(target_bones)), 4),
        "source_coverage": round(len(shared) / max(1, len(source_bones)), 4),
        "shared": shared,
        "target_only": sorted(target_bones - source_bones),
        "source_only": sorted(source_bones - target_bones),
    }, flush=True)
    print("ASHVEIL_IMPORTED_ACTIONS", [
        {"name": action.name, "fcurves": len(action.fcurves)}
        for action in bpy.data.actions
    ], flush=True)

if __name__ == "__main__":
    argv = sys.argv[sys.argv.index("--") + 1:]
    if len(argv) != 2:
        raise SystemExit("usage: probe_ashveil_animation_compat.py -- <candidate.glb> <animations.zip>")
    main(*argv)
