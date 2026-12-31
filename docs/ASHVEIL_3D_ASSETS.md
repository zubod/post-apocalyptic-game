# ASHVEIL — 3D asset pipeline

## Batch 01 — 2026-12-31

A first procedural low-poly dark-fantasy asset batch was created as a single master scene and exported into separate GLB files.

- 3 playable class silhouettes: fighter, mage, archer.
- 3 creatures/guardians: ash wolf, rift brute, gate warden.
- 4 environment/objective pieces: rebirth tree, essence plant, basalt cluster, rift shrine.
- 5 equipment pieces: iron sword, rune staff, hunter bow, round shield, warden helmet.
- 27 card-specific skill-effect meshes covering the full existing skill roster, including projectile, area, dash, control, mark, chain, defensive and multi-wave families.
- 12 arena pieces: fortress base, wall, gate, tower, road tile/edge, energy barrier, ancient tree, shrubs, grass, spawn rune and crystal obelisk.
- Total: 54 separate GLB files plus one 210-geometry master scene.

## Style and technical notes

Original dark-fantasy palette: charcoal basalt, worn steel, leather, bronze, restrained teal and violet magical accents. Geometry is intentionally lightweight and split into named mesh parts. GLB files use embedded PBR material definitions.

The current batch is a **procedural visual blockout**, not final sculpted production art. Hero models are not yet rigged or animated. Skill meshes are reusable visual assets only; gameplay damage, collision, cooldowns and timing remain code-driven. No new skills or buttons were introduced.

## Validation

- All 54 individual GLBs re-imported successfully.
- Master GLB re-imported successfully and contains 210 geometry nodes.
- ZIP archive integrity check passed.
- Browser/Three.js rendering and mobile-device visual tests have not yet been performed.

## Integration status

The ZIP archive is committed at the repository root as `ashveil_asset_pack_batch01.zip` (243,337 bytes; Git blob SHA `7e094e25abe5ee57ae07df66538c2f3bec5037f7`). The runtime now imports Three.js `GLTFLoader` and the `fflate` ZIP decoder, downloads/decompresses the archive on demand, and caches parsed GLB scenes. The first replacement is the three playable hero classes. If the CDN, archive URL, ZIP decoding or a particular GLB fails, the existing procedural hero remains visible. Team rings and existing gameplay logic are retained.

This is the first integration slice only: environment structures, creatures, equipment and the 27 skill visuals are present in the archive but have not yet replaced their runtime counterparts. The hero GLBs are static blockout meshes with no rig/skeleton, so the existing procedural limb animation is not transferred to them. Browser/WebGL/iPhone rendering has not yet been tested; no deployment was made.

### Stage 181 — archive committed and first GLB runtime loader (31.12.2026)
- The user uploaded `ashveil_asset_pack_batch01.zip` to the root of `ashveil-development`. Verified the branch head is commit `cf05f785742f8b624b99ea7d1bd828675a73b979`; GitHub tree reports 243,337 bytes and blob SHA `7e094e25abe5ee57ae07df66538c2f3bec5037f7`. The local archive's Git blob SHA matches exactly.
- Added a Three.js 0.160.0 GLTFLoader import and fflate ZIP decoder. The archive is fetched lazily from the repository root, decompressed once, and parsed GLB scenes are cached. A model-load failure leaves the procedural model in place.
- The first visual replacement targets the fighter, mage and archer hero meshes. Existing team rings, actor roots, hitboxes, skills, damage, controls and gameplay code are retained. The model fit is normalized to a common 2.05-unit base height.
- Validation: module syntax compilation — PASS; focused source checks for import map, loader/decoder, archive URL, lazy cache, hero mapping, procedural fallback and retained team rings — PASS; archive byte count and Git blob SHA match — PASS. No browser/WebGL, CDN fetch, Render URL or iPhone visual test was run.
- Changes only in `ashveil-development`. No Preview/deploy was created; Render auto-deploy remains disabled. `main`, `ashveil-moba`, Production and the other Render service were not changed.
- Next: verify the loader in a staging browser build when explicitly authorized, then integrate environment/creature/equipment assets in small groups and preserve procedural fallbacks. Hero animation/rigging remains a separate art task.


## Runtime integration decision — Stage 182
The first GLB hero integration was removed because the supplied procedural low-poly blockout characters were visually inferior to the game's established models. Keep the archive as a preserved source/reference pack, but do not use its hero GLBs as runtime replacements. Any future replacement must be visually reviewed and materially improve on the existing character art; preserve original models as fallback.


## Stage 183 — automated rigged hero art benchmark (31.12.2026)

A new isolated art-production pipeline was added after the first GLB blockout was rejected. It does not replace or load any model in the game runtime.

- Added `assets/3d/recipes/hero_showcase.py`: one deterministic recipe with three original class variants (fighter, mage, archer), built on a rigged 21-bone human base, with class-specific armor/clothing, weapons, materials and silhouettes.
- Added `.github/workflows/ashveil-hero-art.yml`: a GitHub Actions workflow that installs Blender 4.5.3 and the MIT-licensed `blender-asset-forge` 0.4.0 toolchain, builds three GLBs, renders multi-view preview sheets and checks mobile polygon/bone budgets. No hosted image-generation API, paid model credits or user upload is required.
- The first workflow runs were started by the commits that introduced the workflow and then refined the recipe. Build/render/inspection results are pending; no model is approved for runtime use yet.
- Existing procedural hero models, animation code, combat, skills and UI are unchanged. No deployment was made.
- The recipe uses a 12,000-triangle upper budget and 24-bone upper budget per hero; these are technical ceilings, not proof of visual quality.
- Next: inspect the three rendered sheets and GLB reports, fix visible issues, verify rig/geometry, then create a separate in-game preview only after the models clearly outperform the existing heroes. Preserve the existing heroes as fallback.


### Benchmark diagnostics update (31.12.2026)

- First fighter export completed: 797.3 KB GLB, 6,198 triangles, 21 bones, 3 materials, 2 weights/vertex, height 1.822 m. Polygon, skeleton, material, weight and size budgets passed.
- The geometric quality gate rejected four floating/disconnected pieces. The model is not approved for integration.
- Workflow was hardened so fighter/mage/archer builds continue independently after a per-model error, diagnostics always run, and the GLB/PNG artifacts are uploaded even when checks fail. This prevents a single failed fighter check from hiding mage and archer results.
- The next full run is still in progress; only the fighter step has completed so far. Its visual preview and the other two model reports are not yet inspected.
