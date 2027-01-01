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


## Stage 184 — replace procedural blockouts with licensed character foundations (31.12.2026)

The first Forge-generated hero previews were visually rejected: despite passing polygon/rig limits, they looked like generic low-detail mannequins. They remain archived as a failed experiment and are not used by the game.

### Verified base characters

- Benchmarked Quaternius Universal Base Characters [Standard], CC0 1.0, using the male and female full-body GLTFs.
- Blender 4.5.3 import/render succeeded. Mesh inspection: male 14,320 triangles, female 15,062 triangles; each has a 65-joint humanoid rig and 4 materials. GLB preview exports were 10.7 MB and 15.4 MB respectively, including the studio floor/camera in this benchmark export.
- Both bases have detailed anatomy, face and skin textures, but are bald and in a T-pose. They are foundations only, not approved hero models.
- Preview artifact from Actions run 5: `18332841586`.

### Additional CC0 sources under evaluation

Pinned source snapshot: `marginsystems/the-lost-storm@b4c23648723b07ea745545d5d6b9ba3b50126346`.

- Quaternius Modular Character Outfits — Fantasy: male/female Ranger outfits and hair assets, CC0 1.0.
- Custom male field armour geometry/materials in that repository, CC0 1.0.
- Dawn to Dusk Games 3D Anime Female Mage base, plus project refinements in `dawn-mage.glb`; the underlying base license is CC0 1.0.
- These are being previewed and inspected before deciding whether to adapt them into original ASHVEIL class designs. They are not yet approved or integrated.
- The source GLBs use `EXT_meshopt_compression` and `EXT_texture_webp`; a pinned glTF-Transform/Meshopt decode step was added before Blender preview.

### Current safeguards

- The active workflow now benchmarks licensed sources and keeps each preview independently; the rejected Forge blockout-generation steps were removed from the workflow.
- Existing ASHVEIL runtime models, animation code, combat, skills and UI are unchanged. No Render deployment was made.
- Next: visually inspect the armour, Ranger outfit, hair and mage previews; choose one coherent art direction; assemble a single fighter prototype with a compatible rig; render multiple angles and compare at the actual overhead gameplay scale. No model is integrated until it clearly outperforms the current hero.


### External asset preview findings (31.12.2026)

- Successful Blender preview artifact: Actions run 21, `18333058166`.
- The Quaternius Ranger outfit is a coherent hooded tunic/trousers/boots/arm guards set and is a promising archer foundation.
- The field armour is a separate modular set of helmet, chest, shoulder, arm, waist and leg pieces. It is not a standalone full-body character; it must be fitted to a compatible skinned body.
- The hair asset is a separate mesh set, intended to be fitted to the matching head/skeleton.
- The Dawn Mage source preview is only the head/upper-body portion in isolation. It needs its mage wardrobe and hood assets to become a complete character.
- Added a glTF asset inspector to report mesh names, triangle counts, materials, animation clips and joint names. Added unique output names so male/female Ranger and hair previews do not overwrite each other. A new run includes the Mage wardrobe and hoods. Skeleton compatibility is not yet confirmed.


### Skeleton compatibility report

- Quaternius Universal Base Characters, Quaternius Ranger outfits, Quaternius hair and the modular field-armour GLB share the same 65-joint skeleton and matching bone names (`root`, `pelvis`, `spine_01`…`Head`, arms, hands/fingers and legs). They can share one rig by remapping skin indices by bone name, following the documented CC0-compatible wearable workflow.
- `ranger.glb` is a library of separate outfit variants, not one single outfit. It contains distinct `Ranger_*`, `Traveller_*`, `Warden_*`, `Penitent_Cowl` and `Wayfarer_Hood` meshes. The archer prototype should select only the Ranger set.
- `armour.glb` is a library of armour variants: Field, Hide, Mail and Plate pieces, plus Gate body, Tassets, Great Brow/Storm Crest and Gorget. The fighter prototype should select a coherent set (initial candidate: Plate body/shoulders/cuffs/knees/boots plus the matching helm and tassets), not render the whole library at once.
- `hair.glb` contains nine separate hairstyles/beard meshes on the same 65-joint rig. Choose one style per hero.
- `dawn-mage.glb` uses a different 130-joint rig with cloth/skirt/hair chains and includes 50+ clips, including idle/run, dodge, hit/defeat and several mage casts. Its body/face/hair meshes total roughly 40k triangles before adding the wardrobe. It is a separate mage pipeline and will need mobile optimization and a wardrobe/hood assembly.
- A simple Three.js-compatible fit method is now identified: remap each wearable's skin indices from its source joint order to the base skeleton's joint order by matching bone names, then bind the wearable mesh to the shared skeleton. This is preferable to rigid primitive attachments.


### Exact rig match and outfit selection

- Verified against the Quaternius male base GLB: all 65 joint names match exactly in the Ranger, armour and hair GLBs, not merely the joint count. The shared list starts `root, pelvis, spine_01, spine_02, spine_03, neck_01, Head` and includes matching arm/hand/finger/leg joints.
- Ranger outfit mesh selection can be limited to `Ranger_Pauldron`, `Ranger_Arms`, `Ranger_Bracers`, `Ranger_Body`, `Ranger_Belt_1/2`, `Ranger_Feet`, `Ranger_Hood` and `Ranger_Legs` (about 14.9k triangles total). Traveller/Warden/Penitent/Wayfarer meshes are alternate looks and must not be layered on top accidentally.
- Hair styles are independent low-cost meshes (roughly 500–2,000 triangles each); choose one matching style rather than loading the full hair library.
- The armour GLB contains several complete modular families. Plate boots alone are about 14.5k triangles, so the mobile fighter should use a selective medium/heavy mix and reuse Ranger boots/underlayers where possible rather than stacking every plate piece.


### Mage wardrobe compatibility

- The Dawn Mage base has 130 joints and 50+ animation clips. The Mage wardrobe and hood GLBs use a 106-joint subset whose names all match the corresponding bones in the 130-joint base. They can be attached to the Mage skeleton by name-based skin-index remapping.
- The wardrobe contains modest robe candidates separate from the revealing default outfit: `Mage_Robe_Body` (4,990 tris), `Mage_Robe_Trim` (732), `Mage_Robe_Gala_Body` (5,341), `Mage_Robe_Gala_Trim` (1,432), plus `Mage_Wayfarer_Hood` / `Mage_Penitent_Cowl` (1,174 each). These are the candidates for the ASHVEIL mage; the default outfit and unrelated variants will be excluded.
- The Mage model also contains alternative hair meshes (`hair`, `hair_crown`, `hair_hood`); select one appropriate variant to avoid loading all hairstyles at once.


### Matching head meshes confirmed

- The Lost Storm male and female head GLBs use the exact same 65-joint skeleton as the Ranger/armour/hair assets.
- Male head package: `Head` 11,376 tris, `Eyebrows` 2,216, `Eyes` 768. Female: `Head` 3,338, `Eyebrows` 1,480, `Eyes` 768.
- This completes the modular assembly plan for fighter/archer: Ranger body outfit + matching head/face + selected hair/hood + optional armour, all on the same 65-bone rig. The male head will need some polygon reduction for mobile.


### First assembled Mage candidate — rejected pending lower-body fix

- The first assembled Mage GLB exported successfully: 11 skinned mesh objects, 29,772 triangles, 130 bones and 53 animation actions. The build took about 43 seconds for GLB export after rendering two pose previews.
- Visual review rejected this candidate: the selected robe mesh was only an upper-body piece, leaving a large gap between torso and legs; the hood also retained a pale material because Blender created suffixed duplicate material names.
- Updated the assembly recipe to use the Gala robe, a plate skirt/trim/underlayer, decimated woven legs, boots and gloves; material tinting now normalizes Blender duplicate suffixes so hood/robe pieces share the intended dark indigo and muted gold palette.
- This revised Mage candidate has not yet been rendered or approved.


### First assembled humanoid benchmark and mobile corrections

- Archer candidate exported: 22,346 triangles, 65 bones, 16 mesh objects, 2.794 m source height. Its hooded silhouette is coherent; it is still a static T-pose and has no bow/quiver or animation clips.
- Fighter candidate exported: 161,866 triangles, 65 bones, 23 mesh objects, 2.854 m source height. The visual reads as a plated guard, but the raw model is too heavy for mobile and the palette was too dark.
- Added Fighter-specific decimation before the armature modifier, removed hidden under-boot geometry and under-helmet hair, switched to plate cuffs/knees/boots, and brightened the steel/gold palette. This optimized recipe has not yet been rendered.
- Added a shared character-root normalization pass to target 1.85 m and center the feet at ground level for Mage/Fighter/Archer.
- Mage anchor alignment now uses the base body's transform, following the original source project's `fitToSkeleton` behavior. The exact-name anchor lookup was also made robust to Blender's object-name suffixes. The next Mage build will validate both changes.


### Weapon props — CC0 sources selected (31.12.2026)

- Archer bow: Tevy Recurve Bow, CC0-1.0, LOD1 2,256 tris; includes a separate nocked arrow and movable upper/lower string parts. Source: `https://tevy.dev/models/recurve-bow/v1/lod1.glb`.
- Fighter sword: Tevy Arming Sword, CC0-1.0, LOD1 2,872 tris. Matching scabbard: CC0-1.0, LOD1 1,762 tris. Sources: `https://tevy.dev/models/arming-sword/v1/lod1.glb`, `https://tevy.dev/models/sword-scabbard/v1/lod1.glb`.
- Archer quiver: Mint Archery Quiver, CC0-1.0; source endpoint `https://mint.gg/api/v1/models/archery-quiver-3d-model/glb`. The source is about 19k tris and will be decimated for mobile after visual review.
- Mage staff: The Lost Storm `public/models/weapons/crystal_staff.glb`, CC0-1.0, pinned to the same source commit used by the current asset pipeline.
- Planned attachment sockets: Ranger rig `hand_l` for bow, `spine_03` for quiver, `hand_r` for sword and `pelvis` for scabbard; Dawn Mage rig `DEF-wep_hand.r` for staff. Attachment transforms still need preview-based fitting.
- These props are not yet merged into candidate characters or the game runtime.


### Run 41 — hierarchy scale and preview framing correction (31.12.2026)

- Run 40 exported all three candidates. The renders exposed that the characters occupied too little of the frame; the reported post-normalization height also remained at the source 2.85 m, so the first root-normalization implementation did not actually scale the skinned hierarchy.
- Corrected normalization to parent only the armature hierarchy root and scale that root, preserving the mesh-to-armature skin hierarchy. Imported wearable meshes remain children of the rig.
- Tightened the humanoid and Mage orthographic preview framing from 1.55× to 1.12× the character bounds.
- Updated the workflow path filter so changes to Blender recipes automatically launch the benchmark.
- Run 41 is rebuilding all three candidates with the corrected root transform and closer previews. Awaiting render inspection; these are still isolated candidates and have not been integrated into the game.


## Stage 184 — Run 42 export validation (2026-12-31)

- Run 42 completed successfully and produced all three candidate GLBs and preview renders.
- Artifact: `ashveil-hero-art-benchmark` (Run 52999590972).
- External GLB inspection with trimesh found actual exported bounds:
  - Archer: 0.729 × 0.788 × 0.164 m.
  - Fighter: 0.756 × 0.767 × 0.151 m.
  - Mage: 0.657 × 0.849 × 0.163 m.
- These bounds are inconsistent with the 1.85 m target and the Blender-side pre-export height logs. Export hierarchy / skin transform preservation is therefore still incorrect.
- Visual previews also show T-pose / incomplete equipment; fighter footwear needs correction. No candidate is approved for runtime integration.
- Next: fix the mesh/armature transform bake and validate dimensions from the exported GLB itself; then attach CC0 weapon props and create pose/animation previews.
- Existing runtime hero models remain untouched. No Render deployment.


### Run 43 — exported GLB re-import quality gate (31.12.2026)

- Added `assets/3d/recipes/verify_ashveil_glb.py`: imports each exported candidate into a clean Blender scene, evaluates the skinned meshes and measures the resulting world-space height.
- The workflow now runs this check on every candidate GLB after export; target height is 1.85 m with a ±0.20 m tolerance.
- This replaces reliance on pre-export Blender measurements and raw unskinned vertex bounds from third-party GLB inspectors.
- Workflow update is committed; the first automated result is pending. Until the re-import check passes, no hero candidate is approved for integration.
- Runtime models and Render staging remain untouched.


### Run 46 — validator false-positive and preview contamination (31.12.2026)

- Run 46's overall GitHub Actions status was green, but its log showed all three Blender re-import checks raising exceptions. Blender background mode returned a successful process status despite the Python exceptions, so the shell did not detect the failed validation.
- The re-import bounds also included a non-character preview mesh named `Icosphere` (2.0 m high), which falsely dominated the measured 2.85 m total. The prior 0.8 m bounds from raw trimesh inspection were likewise not a valid skinned-world measurement.
- Corrected the validator to measure only meshes with an Armature modifier and to explicitly exit non-zero when validation raises. Corrected the humanoid preview/export path to use only the captured character meshes, excluding the preview floor from framing and GLB selection.
- Commits: `04378aeb` (skinned mesh filtering), `c057324b` (propagate Blender errors), `6fc37508` (exclude preview floor from humanoid export).
- New workflow runs 47–49 started automatically from these commits. Run 49 is the latest combined candidate; its output must be inspected before considering the scale issue resolved.
- The current renders remain incomplete (T-pose, no weapons, Mage wardrobe/pose needs work). No runtime integration and no Render deployment.

### Runs 47–49 — post-export scale gate and workflow control (31.12.2026)

- Runs 47–49 completed after the validator and preview-selection fixes. Runs 47 and 48 failed; Run 49 also failed. The re-import gate now correctly stops the pipeline at the first invalid candidate instead of reporting a false green result.
- The first checked Archer GLB measures 1.1905 m high (expected 1.85 m ±0.20 m). The candidate's evaluated bounds are Z=0.6595…1.85 m. This confirms that the scale/skin transform is still wrong after GLB export. Because validation uses `set -e`, Fighter and Mage dimensions were not checked in these failed runs and must not be assumed valid.
- The run artifacts were retained for inspection. None of the three hero candidates is approved: do not integrate them, replace existing runtime models, or attach weapon props yet.
- Disabled automatic `push` triggering in `.github/workflows/ashveil-hero-art.yml`; the benchmark is now `workflow_dispatch` only. This prevents every incremental recipe edit from launching three redundant expensive Blender builds. New runs must be deliberately dispatched after a coherent fix is ready.
- Workflow commit: `491259a34d581b1649632e6a9b06993fccc4de4e`. No runtime changes and no Render deployment.
- Next: isolate the GLTF skin/root scale behavior in a minimal Blender export/re-import test; compare armature node transforms, mesh node transforms and inverse-bind matrices. Do not mask the problem by weakening the 1.85 m gate.


### Runs 47–49 — complete re-import measurements and visual rejection (31.12.2026)

- Corrected the earlier run summary: Run 47 was marked green only because Blender swallowed validation exceptions; its logs contain the same failed dimensions. Run 48 and Run 49 correctly failed after exception propagation was added.
- Run 47's logged evaluated GLB heights:
  - Archer: 1.1905 m (Z 0.6595…1.85).
  - Fighter: 1.1836 m (Z 0.6664…1.85).
  - Mage: 1.1087 m (Z 0.7413…1.85).
- Run 49's strict validation gate stopped at Archer (1.1905 m), so that run did not validate the later files. Run 47 is the source for the three per-class measurements above.
- Inspected the Run 49 preview renders: Archer and Fighter remain in T-pose; Mage is in a narrow, arms-forward pose; all three occupy too little of the 1200×1200 image. Fighter boots still look detached/incorrect. No weapon props are attached. These are not accepted as production-quality hero models.
- Added assets/3d/recipes/test_skin_root_scale.py, a minimal rigged two-metre mesh export/re-import probe with a known 0.925 root scale (expected final height 1.85 m). Added it as a mandatory first step in the manual benchmark workflow. This isolates Blender/glTF skin-root transform behavior before downloading/assembling the full licensed asset set.
- Commits: probe 3bee13e69664f334ed70dc7588e89b56b2c1fc9f; workflow gate 5ce226d05f5c4c518ca11ec78f01e8bfae8a2348.
- The new probe has not yet been run. Workflow is manual-only; no automatic build was started by these commits. Runtime models, game systems, Render staging and Production remain untouched.
- Next: manually dispatch the benchmark to run the minimal probe; if it passes, investigate source rig/object bind transforms in the real GLBs; if it fails, fix the root-scale/export strategy in isolation. Keep the 1.85 m gate strict.


### Run 50 — isolated scale probe and source-rig diagnosis (31.12.2026)

- Ran the Blender 4.5.3 minimal skinned-root-scale probe in GitHub Actions. It passed: the exported and re-imported two-metre skinned mesh measured exactly 1.850 m after a 0.925 root scale.
- The full candidate build completed for Mage, Archer and Fighter, but the strict post-export validation failed on Archer at 1.1905 m (Z 0.6595…1.85 m). This proves the basic Blender/glTF root-scale path works; the remaining defect is specific to imported source rig / mesh transforms or skin bind data.
- Added transform tracing to the humanoid assembly recipe to capture armature world/basis matrices and representative mesh parent, world, parent-inverse and basis matrices before normalization. This diagnostic change has not yet been executed in a subsequent run.
- Run 50 artifact retained: ashveil-hero-art-benchmark (artifact ID 18348022499). No candidate approved; runtime hero models and Render staging untouched.
- Workflow remains manual-dispatch only. Next: use the source-rig transform data to reproduce the imported hierarchy in a focused probe, then correct normalization and revalidate all three GLBs. Keep the 1.85 m gate strict.


### Run 51 preparation — shared export root (31.12.2026)

- Reviewed the Run 50 evidence and the humanoid rebind path. The current strategy scales the armature as a parent while imported meshes retain their own parent-inverse transforms; that is a plausible source of scale cancellation in the exported skin hierarchy, but it is not yet proven by a new Blender run.
- Updated both humanoid and Mage normalization recipes so a common `ASHVEIL_CharacterRoot` parents the armature and every skinned mesh. Each object's world matrix is preserved before applying the common root scale/translation. This makes the scale owner explicit for both skin and geometry rather than relying on imported mesh-parent inverses.
- Commits: humanoid recipe `f7246623a14f13a3f94af40f3fd54832c3b08f6a`; Mage recipe `df878a98d5525c655957f17a8e1cdc6f0f08ece1`. Added `flush=True` to the transform trace in `b6d13e595eadb2f51bf35bd7d29d4959cd8f84e5`.
- A scoped trigger attempt did not produce a confirmed workflow run. The workflow was restored to `workflow_dispatch` only in `10585dff293c33fc6778310df4414b6a0a342b07`; no further automatic build or Render deployment is claimed.
- No candidate has passed the new strategy yet. Existing in-game models remain unchanged. Next: execute the full Blender benchmark through an authorized manual workflow run, inspect re-imported dimensions for all three characters, then continue pose/weapon/visual quality work only if the strict 1.85 m gate passes.


### Shared-root regression probe (01.01.2027)

- Extended `assets/3d/recipes/test_skin_root_scale.py` to reproduce the revised hierarchy: skinned mesh and armature are siblings under one scaled root, with their world transforms preserved. The probe exports and re-imports the GLB and strictly checks for 1.850 m height (±0.02 m).
- This tests the exact structural hypothesis introduced in Stage 190 before spending time on the three full character assemblies. It has been committed but not executed; the hero-art workflow remains manual-dispatch only.
- Commit: `fced89e6243e652be44c13afc1f08fae3d150696`. No candidate approval, runtime integration or Render deployment.


### Stage 192 — restore strict exported-height acceptance gate (01.01.2027)

- Audited the current benchmark workflow against the stated 1.85 m ±0.02 m requirement and found a configuration drift: the workflow still passed 0.20 m to the validator, and the validator's fallback default was also 0.20 m. This made the actual gate ten times looser than the documented acceptance criterion.
- Corrected both the workflow invocation and validator default to 0.02 m. No tolerance was widened; the gate now matches the intended ±2 cm requirement.
- Commits: workflow `236fc23cc5ecca67bb138e7a9eac17d3c3565b16`; validator `dd7df81d9334b539129a33aa275683abc2fb6c3c`.
- Static source check confirms both paths now use 0.02 m. The Blender workflow has not been run, so no candidate is validated or approved. Workflow remains manual-dispatch only; no runtime changes and no Render deployment.
- Next: obtain an authorized Blender Actions run for the shared-root probe and all three candidate exports. Preserve the 1.85 m ±0.02 m gate; existing runtime hero models remain authoritative.


### Strict scale pass and CC0 animation compatibility investigation (01.01.2027)

- Run 66 (53037083332) produced the first complete technical scale pass for all three candidate GLBs after the unweighted rig-helper cleanup: Fighter 1.85 m / 17 skinned meshes, Archer 1.85 m / 13, Mage 1.85 m / 13. Re-import validation uses 1.85 m ±0.02 m. This does not constitute visual approval.
- Visual rejection remains unchanged: Fighter and Archer are still T-posed; Mage pose and framing need substantial work; Fighter footwear is malformed; weapon props are not attached. Keep all candidates out of the game runtime and retain the existing procedural models.
- Investigating a free animation source: KinemIQ's 35-animation pack is CC0 1.0, includes 66-bone humanoid FBX/GLB clips at 30 fps and permits commercial use. Useful candidate clips include locomotion, jump, roll, punches, hit reactions, death/get-up, sword slash, sword idle and block. Do not import its mannequin mesh.
- Added a Blender diagnostic that compares candidate and animation rig bone names/coverage and lists imported actions. Run 67 (53039896501) includes the probe after Fighter assembly; at last check the runner had not progressed beyond system dependency installation. No compatibility or retargeting result is yet established.
- Next: inspect Run 67 result. If bone mapping is compatible, create a separate retargeting test scene and preview a small representative set (idle, walk, run, sword slash, block, hit reaction) before adapting any clips to all classes. Preserve current candidate files and old runtime assets unchanged.


### Stage 203 — CC0 clip inventory and animated Fighter preview pipeline (01.01.2027)

- Run 68 (53096240896) successfully inspected all 36 FBX clips in the KinemIQ CC0 pack. Every clip had an Action; each source skeleton shared all 65 target bone names with the ASHVEIL Fighter rig (100% target coverage). This proves name-level compatibility, not correct deformation or runtime playback.
- The probe now assigns six representative clips to the ASHVEIL Fighter rig and renders previews for sword idle, walk, sword slash, sword block, hit reaction and dodge roll. It preserves the target armature while removing each temporary imported source rig.
- Preview pipeline commits: 213a2ae6d5f62164864be9793c4546b63b758185, workflow call d20bcdf09c3457c3835f421135fdfc2eacbee233, target-rig preservation fix 345ac76347ce6eb53b3fcdb74285d77bbc53ab7b. Run 71 (53100622811) includes the latest fix and was still running at this documentation update.
- Do not approve/integrate candidates based on bone-name compatibility alone. Inspect the actual animated renders for deformation, weapon visibility, floor contact and silhouette. Existing runtime models remain unchanged; no deployment.
