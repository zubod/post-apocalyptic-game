import bpy
import os
import sys
from mathutils import Vector

def clear_scene():
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete(use_global=False)
    for collection in (bpy.data.materials, bpy.data.meshes, bpy.data.curves, bpy.data.cameras, bpy.data.lights):
        for block in list(collection):
            if block.users == 0:
                collection.remove(block)

def bounds():
    depsgraph = bpy.context.evaluated_depsgraph_get()
    pts = []
    for obj in bpy.context.scene.objects:
        if obj.type != "MESH":
            continue
        ev = obj.evaluated_get(depsgraph)
        mesh = ev.to_mesh()
        for v in mesh.vertices:
            pts.append(ev.matrix_world @ v.co)
        ev.to_mesh_clear()
    if not pts:
        raise RuntimeError("No mesh geometry found in imported asset")
    lo = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
    hi = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
    return lo, hi

def look_at(obj, point):
    obj.rotation_euler = (Vector(point) - obj.location).to_track_quat("-Z", "Y").to_euler()

def render_asset(src, outdir):
    clear_scene()
    bpy.ops.import_scene.gltf(filepath=src)
    lo, hi = bounds()
    center = (lo + hi) * 0.5
    size = hi - lo
    scale = max(size.x, size.y, size.z, 0.5)

    bpy.ops.mesh.primitive_plane_add(size=max(6.0, scale * 4), location=(center.x, center.y, lo.z - 0.015))
    floor = bpy.context.object
    floor.name = "PreviewFloor"
    mat = bpy.data.materials.new("PreviewFloorMat")
    mat.use_nodes = True
    mat.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.18, 0.20, 0.24, 1)
    mat.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.88
    floor.data.materials.append(mat)

    world = bpy.data.worlds.new("PreviewWorld") if not bpy.data.worlds else bpy.data.worlds[0]
    bpy.context.scene.world = world
    world.use_nodes = True
    world.node_tree.nodes["Background"].inputs["Color"].default_value = (0.12, 0.14, 0.18, 1)
    world.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.65

    bpy.ops.object.camera_add(location=center + Vector((scale * 2.2, -scale * 3.2, scale * 1.35)))
    cam = bpy.context.object
    look_at(cam, center)
    cam.data.type = "ORTHO"
    cam.data.ortho_scale = scale * 1.42
    bpy.context.scene.camera = cam

    def area(name, pos, power, size):
        bpy.ops.object.light_add(type="AREA", location=center + Vector(pos))
        lamp = bpy.context.object
        lamp.name = name
        lamp.data.energy = power
        lamp.data.shape = "DISK"
        lamp.data.size = size
        look_at(lamp, center)

    area("Key", (scale * 1.6, -scale * 2.0, scale * 2.8), 900, scale * 1.5)
    area("Fill", (-scale * 2.0, -scale * 0.8, scale * 1.2), 520, scale * 1.8)
    area("Rim", (scale * 0.2, scale * 2.0, scale * 2.2), 1100, scale * 1.2)

    scene = bpy.context.scene
    scene.render.engine = "BLENDER_EEVEE_NEXT"
    scene.eevee.taa_render_samples = 24
    scene.render.resolution_x = 1000
    scene.render.resolution_y = 1000
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.view_settings.view_transform = "AgX"
    name = os.path.basename(os.path.dirname(src)) + "_" + os.path.splitext(os.path.basename(src))[0]
    scene.render.filepath = os.path.join(outdir, name + "_preview.png")
    bpy.ops.render.render(write_still=True)
    print("ASSET_PREVIEW_DONE", name, "BOUNDS", tuple(size), "OUT", scene.render.filepath)

if __name__ == "__main__":
    argv = sys.argv[sys.argv.index("--") + 1:]
    if len(argv) < 2:
        raise SystemExit("usage: preview_asset_collection.py -- <outdir> <asset.glb> [asset.glb ...]")
    outdir = argv[0]
    os.makedirs(outdir, exist_ok=True)
    completed = 0
    failed = []
    for src in argv[1:]:
        try:
            render_asset(src, outdir)
            completed += 1
        except Exception as error:
            failed.append(src)
            print("ASSET_PREVIEW_FAILED", src, repr(error))
    print("ASSET_PREVIEW_SUMMARY", "completed", completed, "failed", len(failed))
    if completed == 0:
        raise SystemExit("No external asset previews were produced")
