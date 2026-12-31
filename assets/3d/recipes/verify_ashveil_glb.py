import bpy
import sys
from mathutils import Vector

def main(path, expected_height=1.85, tolerance=0.02):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=path)
    bpy.context.scene.frame_set(0)
    bpy.context.view_layer.update()
    depsgraph = bpy.context.evaluated_depsgraph_get()
    points = []
    details = []
    # Measure only skeleton-bound meshes; preview geometry must not affect the gate.
    skinned = [o for o in bpy.context.scene.objects if o.type == "MESH" and any(m.type == "ARMATURE" for m in o.modifiers)]
    if not skinned:
        raise RuntimeError("GLB re-import contains no armature-skinned meshes")
    for obj in skinned:
        # Compare undeformed bind-mesh bounds with evaluated armature output.
        # This distinguishes a broken exported skin deformation from a bad
        # source/root transform without relaxing the height gate.
        raw_points = [obj.matrix_world @ vertex.co for vertex in obj.data.vertices]
        evaluated = obj.evaluated_get(depsgraph)
        mesh = evaluated.to_mesh()
        if mesh is None:
            continue
        world_points = [evaluated.matrix_world @ vertex.co for vertex in mesh.vertices]
        if world_points:
            points.extend(world_points)
            lo = Vector((min(p.x for p in world_points), min(p.y for p in world_points), min(p.z for p in world_points)))
            hi = Vector((max(p.x for p in world_points), max(p.y for p in world_points), max(p.z for p in world_points)))
            raw_lo = min((v.z for v in raw_points), default=0.0)
            raw_hi = max((v.z for v in raw_points), default=0.0)
            details.append((obj.name, round((hi-lo).z, 4), round(raw_hi-raw_lo, 4), len(mesh.vertices)))
        evaluated.to_mesh_clear()
    if not points:
        raise RuntimeError("GLB re-import produced no measurable mesh vertices")
    lo = Vector((min(p.x for p in points), min(p.y for p in points), min(p.z for p in points)))
    hi = Vector((max(p.x for p in points), max(p.y for p in points), max(p.z for p in points)))
    height = hi.z - lo.z
    print("ASHVEIL_GLB_REIMPORT_BOUNDS", {
        "file": path, "min": tuple(round(v, 4) for v in lo),
        "max": tuple(round(v, 4) for v in hi), "height": round(height, 4),
        "skinned_mesh_count": len(skinned), "mesh_details": details,
    })
    if abs(height - expected_height) > tolerance:
        raise RuntimeError(f"Exported GLB evaluated height {height:.3f}m is outside {expected_height:.2f}±{tolerance:.2f}m")

if __name__ == "__main__":
    args = sys.argv[sys.argv.index("--") + 1:]
    if len(args) not in (1, 2, 3):
        raise SystemExit("usage: verify_ashveil_glb.py -- <candidate.glb> [expected_height] [tolerance]")
    try:
        main(args[0], float(args[1]) if len(args) > 1 else 1.85, float(args[2]) if len(args) > 2 else 0.02)
    except Exception as exc:
        print("ASHVEIL_GLB_VALIDATION_FAILED", repr(exc))
        sys.exit(1)
