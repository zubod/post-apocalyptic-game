import { NodeIO } from '@gltf-transform/core';
import { ALL_EXTENSIONS } from '@gltf-transform/extensions';
import { MeshoptDecoder } from 'meshoptimizer';

await MeshoptDecoder.ready;
const io = new NodeIO()
  .registerExtensions(ALL_EXTENSIONS)
  .registerDependencies({ 'meshopt.decoder': MeshoptDecoder });

for (const path of process.argv.slice(2)) {
  const document = await io.read(path);
  const root = document.getRoot();
  const meshes = root.listMeshes().map((mesh) => ({
    name: mesh.getName(),
    primitives: mesh.listPrimitives().map((primitive) => {
      const positions = primitive.getAttribute('POSITION');
      const indices = primitive.getIndices();
      const count = indices ? indices.getCount() : (positions?.getCount() ?? 0);
      return {
        vertices: positions?.getCount() ?? 0,
        triangles: Math.floor(count / 3),
        material: primitive.getMaterial()?.getName() ?? null,
      };
    }),
  }));
  const skins = root.listSkins().map((skin) => ({
    name: skin.getName(),
    joints: skin.listJoints().map((joint) => joint.getName()),
  }));
  console.log('GLTF_ASSET_REPORT', JSON.stringify({
    file: path,
    meshes,
    skins: skins.map((skin) => ({ name: skin.name, jointCount: skin.joints.length, joints: skin.joints })),
    materials: root.listMaterials().map((material) => material.getName()),
    animations: root.listAnimations().map((animation) => animation.getName()),
  }));
}
