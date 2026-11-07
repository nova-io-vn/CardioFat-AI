# Phase 5.4A - Viewer Integration

The Web client now has an AI model selector, device selector, Run AI action, job progress/status, AI result selector, overlay toggle, volume/model summary and AI result export. It polls the local API while work runs in the background. Model options with status other than `AVAILABLE` are disabled in the UI. The default registry is empty, so the shipped application reports that no available weights are registered and cannot run an EAT model.

The AI overlay uses the backend mask PNG endpoint, which verifies mask dimensions, spacing, origin and direction against the CT before rendering. The endpoint exports no HU processing to the browser; the browser does not recalculate model output or volume. Each inference creates a new result and mask; baseline segmentation records are not overwritten.

JavaScript syntax was checked, and synthetic API tests exercise model listing, job execution, mask persistence, physical alignment, overlay image retrieval and export. Browser interaction/visual layout was not manually verified in this phase.
