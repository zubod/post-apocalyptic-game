import { NodeIO } from '@gltf-transform/core';
import { EXTMeshoptCompression } from '@gltf-transform/extensions';
import { MeshoptDecoder } from 'meshoptimizer';

const [input, output] = process.argv.slice(2);
if (!input || !output) {
  throw new Error('Usage: decode_meshopt.mjs <input.glb> <output.glb>');
}

await MeshoptDecoder.ready;
const io = new NodeIO()
  .registerExtensions([EXTMeshoptCompression])
  .registerDependencies({ 'meshopt.decoder': MeshoptDecoder });

const document = await io.read(input);
const extension = document.getRoot().listExtensionsUsed()
  .find((item) => item.extensionName === 'EXT_meshopt_compression');
if (extension) extension.dispose();
await io.write(output, document);
console.log('DECODED_MESHOPT', input, '->', output);
