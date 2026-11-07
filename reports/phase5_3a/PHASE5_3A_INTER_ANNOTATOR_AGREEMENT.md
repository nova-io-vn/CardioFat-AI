# Phase 5.3A — Inter-Annotator Agreement

## Preconditions

`compare_annotations` requires explicit caller confirmation that the source CT mapping is correct. It then requires at least two annotations with distinct pseudonymous reviewer IDs, same opaque case/study/series and protocol version, eligible review states, binary masks, and physical grids exactly matching the same supplied CT. Any grid or label mismatch is rejected. These checks cannot independently verify source identity or reviewer credentials.

## Metrics

For every annotator pair, `PairAgreement` reports opaque case/protocol IDs, both reviewer pseudonyms, annotation IDs and versions, voxel counts, physical volumes, Dice, IoU, absolute volume difference (mL), symmetric relative volume difference, mean surface distance (mm), HD95 (mm), status and notes.

- Dice = `2 × intersection / (count_a + count_b)`.
- IoU = `intersection / union`.
- Absolute volume difference = `abs(Va − Vb)` using the source CT voxel volume.
- Relative volume difference is symmetric: `100 × abs(Va − Vb) / ((Va + Vb)/2)`. It is not a model-vs-reference signed error.
- Surface distances use Euclidean distance transform sampled with physical voxel spacing (array z-y-x sampling order). Direction matrices are validated orthonormal, so orientation does not change Euclidean distances.
- HD95 is the 95th percentile of the pooled bidirectional surface distances.

## Empty-mask handling

- Both masks empty: overlap, volume-relative and surface metrics are `null`/undefined; status is `UNDEFINED_EMPTY_MASK`.
- Exactly one empty: Dice and IoU are 0; absolute volume difference is the non-empty mask volume; symmetric relative volume difference is 200% if non-empty volume is positive; surface metrics are undefined.
- The caller may request `empty_policy="raise"` instead. No empty pair receives an implicit perfect score.

The JSON writer emits detailed non-identifying pair rows, metric definitions and an explicit `NOT_PROVIDED` clinical interpretation. Agreement measures consistency only; they do not establish anatomical correctness or choose which annotator is right. Expert/statistical leads must determine any acceptance criteria and adjudication policy.
