# Hardening and model preparation report

## Implemented

- Backend request body bounded before multipart parsing, using local spooled temporary storage with cleanup, declared/chunked size regression tests. Existing service file limits retained.
- Model anatomical output type carried through registry API, inference metadata and Web display. AVAILABLE models cannot omit type. Pericardium/heart masks are not silently named EAT.
- ROI import now compares recorded spacing/origin/direction with file geometry, rejecting tampered metadata; regression added.
- Web Edit target state fixed; functional Node regression verifies actual handler and protects unsaved edits. Slice navigation/ROI/baseline selection guards prevent silent loss of edited mask. Async stale load/overlay protections from audit retained.
- Desktop wheel/arrow/Home/End navigation, middle-pan, Ctrl-wheel zoom, right-drag W/L and unsaved-edit guards. Three logic tests are synthetic; they are not mouse-driven GUI acceptance tests. Ctrl-wheel zoom is not yet cursor-anchored; high-frequency wheel throttling and right-drag request throttling remain UX limitations.
- Explicit RGB decoder, exact-palette decoder and complete confirmed slice assembly, with unknown-color/missing-slice rejection. No medical HU threshold selected.
- TrainingCase gates and immutable nnU-Net export, patient leakage refusal, no double HU rescale, metadata-scrubbed image creation, NIfTI voxel/geometry read-back, test labels kept separate, provenance/checksums and caller-defined development split. CLI refuses export inside repository. Synthetic integration tests exercise oblique/anisotropic geometry.
- Colab handoff notebook and guide; no install/train/upload automatically executes. Updated README/data flow/dataset/protocol/model card and VAMIN abstract.

## Actual dataset observations

The owner reports all annotations accepted by a physician. This work does not dispute that anatomical review or fabricate written sign-off. Nine sampled BMPs all failed a pure-channel RGB encoding test due to mixed colors. The complete source palette/export convention must be recovered before decoding, or an exact palette must be explicitly confirmed. Matching DICOM/BMP and authorized patient grouping remain necessary. No real training dataset was exported, and no patient images were put in tests or Git.

## Model and GPU status

Local Python 3.12.5; torch 2.15.0+cpu; CUDA unavailable; MONAI 1.6.1; nnU-Net absent. No dependency installed, pretrained weights downloaded or training run. Generic pretrained candidates are not EAT-specific and cannot be registered as an approved EAT model. No accuracy claims.

At the actual training step, ask the user for a Colab GPU runtime. We are not at that step: technical mapping/encoding and explicit patient partitions block a valid training set. Do not upload patient data merely because a GPU is connected; require explicit transfer authorization for the exact derived data/destination. Current notebook is preparation only, not an executed Colab run.

## Verification and remaining work

120 pytest tests passed, zero failed/skipped, three SWIG deprecation warnings. JavaScript functional regressions passed. Ruff/compileall/node syntax/diff checks repeated before handoff. New Desktop mouse behavior and Web interactions have not been visually accepted in this work. Codec/multiframe support, complete series verification, clinical protocol formalization, quantitative real-data benchmark, comprehensive auth/encryption/concurrency protections and production readiness remain incomplete. Binary mask QA is not clinical validation.

No automatic UID repair, geometric registration/resizing, dataset split ratio, threshold, production model selection or physician approval was invented. Original files unchanged by design: real data accessed only read-only for aggregate encoding inspection. No commit/push in this work.
