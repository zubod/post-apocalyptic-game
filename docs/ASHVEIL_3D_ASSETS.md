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

The archive is delivered separately in the conversation. The current game runtime has not yet been changed to load these GLBs, and no deployment was made. Next work: bring the binary assets into the active repository branch, then replace matching primitive meshes incrementally and validate scale/orientation/materials before broad rollout.
