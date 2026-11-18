# AI inference and scientific conclusions

VERIFIED within synthetic tests: ZYX HU input, CZYX score output, finite-score/shape validation, patch padding/cropping restoration, physical quantification, background completion/failure, absent-model errors and immutable saved outputs. Registry validates AVAILABLE weight path confinement, SHA-256 and provenance fields. No real checkpoint was loaded. Arbitrary adapter implementations remain trusted executable local code; do not register untrusted factories.

No resampling/inverse registration implementation exists: padding is reversed exactly and original geometry copied. Models needing changed spacing/orientation need explicit tested transforms before adoption. Numeric and runtime tests do not establish EAT label semantics. Model task/segmentation-type contract remains incomplete; keep registry empty for real clinical use until explicit target semantics are enforced.

Scientific recheck (direct repository pages accessed during audit):
- [TotalSegmentator](https://github.com/wasserth/TotalSegmentator): trunk_cavities includes pericardium, not a direct EAT label. Exact task-weight rights must be checked separately from Apache-2.0 code license.
- [DeepHeartSeg](https://github.com/AIM-Harvard/DeepHeartSeg): repository currently displays MIT license and heart-segmentation code/model references. This corrects any implication that its source license is absent. README research-use restrictions and artifact rights still require reconciliation; no archive downloaded/inspected.
- [3D attention U-Net study](https://pubmed.ncbi.nlm.nih.gov/32182595/): prior Phase 5.4B citation retained as historical, not independently revalidated in this audit. Checkpoint availability/license remains NOT_TESTED here.

No qualified direct EAT checkpoint was verified in the limited sources reviewed. This is not proof none exists on the Internet. No model selected, downloaded, trained or clinically approved.
