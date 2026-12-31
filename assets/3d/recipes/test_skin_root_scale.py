import bpy
import os
import sys
from mathutils import Vector, Matrix


def bounds_of_skinned_meshes():
    bpy.context.scene.frame_set(0)
    bpy.context.view_layer.update()
    depsgraph = bpy.context.evaluated_depsgraph_get()
    points = []
    for obj in bpy.context.scene.objects:
        if obj.type != "MESH" or not any(m.type == "ARMATURE" for m in obj.modifiers):
            continue
        ev = obj.evaluated_get(depsgraph)
        mesh = ev.to_mesh()
        if mesh:
            points.extend(ev.matrix_world @ v.co for v in mesh.vertices)
            ev.to_mesh_clear()
    if not points:
        raise RuntimeError("No evaluated skinned vertices after GLB re-import")
    return min(p.z for p in points), max(p.z for p in points)


def main(out_path):
    print("ASHVEIL_SCALE_PROBE_REVISION", "shared-armature-mesh-root-v3")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    arm_data = bpy.data.armatures.new("ScaleProbeRig")
    arm = bpy.data.objects.new("ScaleProbeRig", arm_data)
    bpy.context.collection.objects.link(arm)
    bpy.context.view_layer.objects.active = arm
    arm.select_set(True)
    bpy.ops.object.mode_set(mode="EDIT")
    bone = arm_data.edit_bones.new("root")
    bone.head = (0, 0, 0)
    bone.tail = (0, 0, 2)
    bpy.ops.object.mode_set(mode="OBJECT")

    mesh_data = bpy.data.meshes.new("ScaleProbeMesh")
    verts = [(-0.2,-0.2,0),(0.2,-0.2,0),(0.2,0.2,0),(-0.2,0.2,0),
             (-0.2,-0.2,2),(0.2,-0.2,2),(0.2,0.2,2),(-0.2,0.2,2)]
    faces = [(0,1,2,3),(4,7,6,5),(0,4,5,1),(1,5,6,2),(2,6,7,3),(3,7,4,0)]
    mesh_data.from_pydata(verts, [], faces)
    mesh = bpy.data.objects.new("ScaleProbeMesh", mesh_data)
    bpy.context.collection.objects.link(mesh)
    group = mesh.vertex_groups.new(name="root")
    group.add(list(range(len(verts))), 1.0, "REPLACE")
    mod = mesh.modifiers.new("ScaleProbeSkin", "ARMATURE")
    mod.object = arm
    mesh.parent = arm

    root = bpy.data.objects.new("ScaleProbeRoot", None)
    bpy.context.collection.objects.link(root)
    # Mirror the candidate export hierarchy: armature and skinned mesh
    # become siblings under one scaled root, with both world matrices intact.
    arm_world = arm.matrix_world.copy()
    mesh_world = mesh.matrix_world.copy()
    arm.parent = root
    arm.matrix_parent_inverse = Matrix.Identity(4)
    arm.matrix_world = arm_world
    mesh.parent = root
    mesh.matrix_parent_inverse = Matrix.Identity(4)
    mesh.matrix_world = mesh_world
    root.scale = (0.925, 0.925, 0.925)
    bpy.context.view_layer.update()

    bpy.ops.object.select_all(action="DESELECT")
    for obj in (root, arm, mesh):
        obj.select_set(True)
    bpy.context.view_layer.objects.active = arm
    os.makedirs(os.path.dirname(out_path) or ".", exist_ok=True)
    bpy.ops.export_scene.gltf(filepath=out_path, export_format="GLB",
                              use_selection=True, export_skins=True,
                              export_animations=False)

    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=out_path)
    lo, hi = bounds_of_skinned_meshes()
    height = hi - lo
    print("ASHVEIL_SHARED_ROOT_SKIN_SCALE_PROBE", {"min_z": round(lo, 5),
          "max_z": round(hi, 5), "height": round(height, 5)})
    if abs(height - 1.85) > 0.02:
        raise RuntimeError(f"Shared armature/mesh root-scale probe exported {height:.3f}m, expected 1.850m")


if __name__ == "__main__":
    args = sys.argv[sys.argv.index("--") + 1:]
    if len(args) != 1:
        raise SystemExit("usage: test_skin_root_scale.py -- <output.glb>")
    try:
        main(args[0])
    except Exception as exc:
        print("ASHVEIL_MINIMAL_SKIN_SCALE_PROBE_FAILED", repr(exc))
        sys.exit(1)

# Diagnostic rerun marker: imported-rig transform tracing.
