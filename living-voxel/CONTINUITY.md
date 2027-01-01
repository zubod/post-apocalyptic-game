# Living Voxel — continuity log

## Current working state — 2027-01-02

### Active experiment
Region-based photo color transfer on top of the original 7.2 geometry.

- Working branch: `living-voxel-regional-color-72-20270102`
- Working file: `living-voxel/index.html`
- Content blob: `bae975acddb1d07882b3717bd91ad98b30350267`
- Working commit: `c5cddd3fc15e31e85d9198a3f8172087f58db92e`
- Published branch: `living-voxel-prototype`
- Published content blob in both `living-voxel/index.html` and `docs/index.html`: `bae975acddb1d07882b3717bd91ad98b30350267`
- Published commits: `c27ab726951d13e8bcfcc8d30b4ac7aaeb7a23ce` and `f41806be6fcce13fa88913dc4867f1e9c1d35e77`
- Preview: https://zubod.github.io/post-apocalyptic-game/?v=20270102-regional-color-72

### Implementation notes
- Replaced one global linear photo-coordinate mapping with anatomical region landmarks.
- Each landmark stores model height, source-photo vertical coordinate, model half-width and source-photo half-width.
- Coordinates are interpolated between landmarks for shoulders/chest, upper abdomen, waist, navel, lower abdomen, pelvis, thighs, knees, calves, ankles and feet.
- Kept the face exclusion (`y > 1.60`) and front-facing body-only sampling.
- Kept the original 7.2 geometry and did not change form/SDF generation.
- Garment color transitions remain softly blended toward adjacent body tones.

### Restore points and safety
- Primary original 7.2 restore branch: `living-voxel-primary-restore-72-20270102`
- Original 7.2 file blob: `b0bee255492ece7250b4630a9a7b845ca95645a5`
- Previous published enlarged-recess experiment backup: `living-voxel-checkpoint-before-photo-color-20270102`
- Earlier global photo-color experiment: `living-voxel-photo-color-hybrid-72-20270102`
- Do not overwrite or delete the original restore branch.

### Verification status
- Confirmed the regional landmark function exists in the working source.
- Confirmed the old global mapping expression was removed.
- Confirmed the published `living-voxel/index.html` and `docs/index.html` are byte-identical.
- Confirmed the primary 7.2 restore file still has its original blob hash.
- Browser rendering and visual color accuracy have **not** yet been verified. User feedback from the preview is still required.

### Next step
Inspect the regional color mapping in the browser. If colors still drift, adjust landmark coordinates and silhouette widths using the visible result; do not modify geometry or the face.
