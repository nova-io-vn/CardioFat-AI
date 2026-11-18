# Segmentation and physical volume

VERIFIED within synthetic tests: ROI dimension/spacing/origin/direction mismatch rejection, threshold parameters explicit, geometry-preserving crop/storage, immutable baseline revisions, anisotropic volume and MHA export read-back.

Volume mL = nonzero binary voxel count * spacing_x * spacing_y * spacing_z / 1000, only on matching validated regular grids.

P1 fixed: measure_mask_volume previously counted any nonzero value, including NaN/Inf and invalid labels. It now returns INVALID_MASK and no measurement for nonbinary or nonscalar masks. Four regression cases cover 2, -1, NaN and Inf.

Threshold masks are experimental candidate masks. A pericardial compartment is not an EAT tissue label. No biological accuracy, optimal morphology parameters or clinical threshold is established. Irregular grids require a separately validated method.
