# Stage 184: preview the CC0 Quaternius standard rigged bases before custom class outfitting.
import bpy
import os
import sys
from mathutils import Vector

def args():
    return sys.argv[sys.argv.index("--") + 1:]

def clear_scene():
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete(use_global=False)
    for datablocks in (bpy.data.materials, bpy.data.meshes, bpy.data.curves, bpy.data.cameras, bpy.data.lights):
        for block in list(datablocks):
            if block.users == 0:
                datablocks.remove(block)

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
        raise RuntimeError("Imported GLTF contains no mesh geometry")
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
    height = max(size.z, 1.0)

    bpy.ops.mesh.primitive_plane_add(size=max(8.0, height * 5), location=(center.x, center.y, lo.z - 0.015))
    floor = bpy.context.object
    floor.name = "PreviewFloor"
    mat = bpy.data.materials.new("PreviewFloorMat")
    mat.diffuse_color = (0.20, 0.22, 0.25, 1)
    mat.use_nodes = True
    mat.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.20, 0.22, 0.25, 1)
    mat.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.86
    floor.data.materials.append(mat)

    world = bpy.data.worlds.new("PreviewWorld") if not bpy.data.worlds else bpy.data.worlds[0]
    bpy.context.scene.world = world
    world.use_nodes = True
    world.node_tree.nodes["Background"].inputs["Color"].default_value = (0.12, 0.14, 0.18, 1)
    world.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.65

    bpy.ops.object.camera_add(location=center + Vector((height * 2.2, -height * 3.2, height * 1.35)))
    cam = bpy.context.object
    look_at(cam, center)
    cam.data.type = "ORTHO"
    cam.data.ortho_scale = max(size.x, size.y, height) * 1.42
    bpy.context.scene.camera = cam

    def area(name, pos, power, size):
        bpy.ops.object.light_add(type="AREA", location=center + Vector(pos))
        lamp = bpy.context.object
        lamp.name = name
        lamp.data.energy = power
        lamp.data.shape = "DISK"
        lamp.data.size = size
        look_at(lamp, center)

    area("Key", (height * 1.6, -height * 2.0, height * 2.8), 900, height * 1.5)
    area("Fill", (-height * 2.0, -height * 0.8, height * 1.2), 520, height * 1.8)
    area("Rim", (height * 0.2, height * 2.0, height * 2.2), 1100, height * 1.2)

    scene = bpy.context.scene
    scene.render.engine = "BLENDER_EEVEE_NEXT"
    scene.eevee.taa_render_samples = 64
    scene.render.resolution_x = 1200
    scene.render.resolution_y = 1200
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.film_transparent = False
    scene.view_settings.view_transform = "AgX"
    scene.render.filepath = os.path.join(outdir, os.path.splitext(os.path.basename(src))[0] + "_preview.png")
    bpy.ops.render.render(write_still=True)

    out_glb = os.path.join(outdir, os.path.splitext(os.path.basename(src))[0] + "_source.glb")
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.export_scene.gltf(filepath=out_glb, export_format="GLB", use_selection=False)
    print("PREVIEW_DONE", src, "BOUNDS", tuple(size), "OUT", scene.render.filepath)

if __name__ == "__main__":
    files = args()
    if len(files) < 3:
        raise SystemExit("usage: preview_base_characters.py -- <male.gltf> <female.gltf> <outdir>")
    os.makedirs(files[2], exist_ok=True)
    render_asset(files[0], files[2])
    render_asset(files[1], files[2])

# Assets are pinned to the CC0 source revision recorded in the workflow.
