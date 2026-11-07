"use strict";

const $ = (id) => document.getElementById(id);
const state = {
  studyId: null, seriesId: null, roiId: null, roiRevision: 1,
  segmentationId: null, segmentationRevision: 1, objectType: "roi",
  width: 0, height: 0, depth: 0, z: 0, mask: null,
  undo: [], redo: [], dirty: false, drawing: false, lastPoint: null,
  polygon: [], scale: 1, panStart: null, geometry: null, renderToken: 0,
  baseCacheKey: null, baseBitmap: null, overlayCache: new Map(),
};
const canvas = $("viewer"), ctx = canvas.getContext("2d", {willReadFrequently: true});
const shell = $("viewerShell");

function toast(message) {
  const box = $("toast"); box.textContent = message; box.classList.add("show");
  window.setTimeout(() => box.classList.remove("show"), 4200);
}
async function api(path, options = {}) {
  if (!["localhost", "127.0.0.1", "::1"].includes(window.location.hostname)) {
    throw new Error("The Web client only connects to a loopback backend.");
  }
  const response = await fetch(`/api/v1${path}`, {cache: "no-store", ...options});
  if (!response.ok) {
    let message = `Request failed (${response.status})`;
    try { const data = await response.json(); message = data.error || message; } catch (_) { /* sanitized */ }
    throw new Error(message);
  }
  return response;
}
async function json(path, options) { return (await api(path, options)).json(); }
function idPath(value) { return encodeURIComponent(value); }
function activeObject() { return state.objectType === "roi" ? state.roiId : state.segmentationId; }
function activeRevision() { return state.objectType === "roi" ? state.roiRevision : state.segmentationRevision; }
function setActiveRevision(value) {
  if (state.objectType === "roi") state.roiRevision = value; else state.segmentationRevision = value;
}
function applyCanvasSize() {
  const spacing = state.geometry?.spacing_xyz_mm || [1, 1, 1];
  canvas.style.width = `${state.width * state.scale}px`;
  canvas.style.height = `${state.height * state.scale * spacing[1] / spacing[0]}px`;
}

async function checkHealth() {
  try {
    await json("/health"); $("apiDot").classList.add("ok"); $("apiStatus").textContent = "Local API connected";
  } catch (_) { $("apiStatus").textContent = "API unavailable"; }
}
async function refreshStudies() {
  const list = $("studyList"); list.replaceChildren();
  const data = await json("/studies");
  if (!data.items.length) { list.textContent = "No imported studies."; return; }
  for (const study of data.items) {
    const card = document.createElement("div"); card.className = "study-item";
    const title = document.createElement("strong"); title.textContent = `Study • ${study.series_count} series`;
    const created = document.createElement("div"); created.className = "metadata"; created.textContent = study.created_at;
    card.append(title, created);
    const seriesResponse = await json(`/studies/${idPath(study.id)}/series`);
    for (const series of seriesResponse.items) {
      const button = document.createElement("button"); button.className = "series-button";
      button.textContent = `CT • ${series.slice_count} slices • ${series.dimensions_xyz.join("×")}`;
      button.addEventListener("click", () => loadSeries(series.id)); card.append(button);
    }
    list.append(card);
  }
}
async function loadSeries(seriesId) {
  try {
    const [series, geometry, slices, rois, segmentations] = await Promise.all([
      json(`/series/${idPath(seriesId)}`), json(`/series/${idPath(seriesId)}/geometry`),
      json(`/series/${idPath(seriesId)}/slices`),
      json(`/series/${idPath(seriesId)}/rois`), json(`/series/${idPath(seriesId)}/segmentations`),
    ]);
    state.seriesId = seriesId; state.studyId = series.study_id; state.geometry = geometry;
    state.overlayCache.clear(); state.baseBitmap = null; state.baseCacheKey = null;
    [state.width, state.height, state.depth] = geometry.dimensions_xyz;
    state.z = Math.floor(state.depth / 2); state.roiId = null; state.segmentationId = null;
    state.objectType = "roi"; state.mask = null; state.undo = []; state.redo = []; state.dirty = false;
    $("editTarget").value = "roi";
    const roiSelect = $("roiSelect"), segSelect = $("segSelect");
    roiSelect.replaceChildren(new Option("Select ROI", "")); segSelect.replaceChildren(new Option("Select baseline", ""));
    for (const roi of rois.items) roiSelect.add(new Option(`ROI • rev ${roi.revision} • ${roi.metadata.draft ? "draft" : "saved"}`, roi.id));
    for (const seg of segmentations.items) segSelect.add(new Option(`Baseline • rev ${seg.revision} • ${seg.metadata.review_status}`, seg.id));
    if (rois.items.length) { state.roiId = rois.items.at(-1).id; state.roiRevision = rois.items.at(-1).revision; roiSelect.value = state.roiId; }
    if (segmentations.items.length) { state.segmentationId = segmentations.items.at(-1).id; state.segmentationRevision = segmentations.items.at(-1).revision; segSelect.value = state.segmentationId; }
    canvas.width = state.width; canvas.height = state.height; state.scale = 1;
    $("seriesPanel").hidden = false; $("emptyState").hidden = true;
    $("seriesTitle").textContent = `CT series • ${series.slice_count} slices`;
    $("geometryInfo").textContent = `${geometry.geometry_status} • ${geometry.dimensions_xyz.join("×")} voxels • spacing ${geometry.spacing_xyz_mm.map((n) => n.toFixed(3)).join(" × ")} mm • ${slices.count} ordered slices`;
    $("sliceSlider").max = String(state.depth - 1); $("sliceSlider").value = String(state.z);
    $("geometryStatus").textContent = `Geometry ${geometry.geometry_status} • HU ${geometry.hu_status}`;
    await loadObjectMask(); await render(); await refreshHistory();
  } catch (error) { toast(error.message); }
}
async function loadObjectMask() {
  const objectId = activeObject();
  if (!objectId || !state.seriesId) { state.mask = new Uint8Array(state.width * state.height); return; }
  const data = await json(`/${state.objectType === "roi" ? "roi" : "segmentations"}/${idPath(objectId)}/mask?slice_index=${state.z}`);
  const packed = Uint8Array.from(atob(data.packed_bits_base64), (c) => c.charCodeAt(0));
  const bits = new Uint8Array(state.width * state.height);
  for (let i = 0; i < bits.length; i++) bits[i] = (packed[i >> 3] >> (i & 7)) & 1;
  state.mask = bits; setActiveRevision(data.revision); state.undo = []; state.redo = []; state.dirty = false;
}
function imageUrlForSlice() {
  const level = encodeURIComponent($("windowLevel").value || "-500");
  const width = encodeURIComponent($("windowWidth").value || "1500");
  return `/api/v1/series/${idPath(state.seriesId)}/slices/${state.z}?window_level=${level}&window_width=${width}`;
}
function loadPng(url) {
  return new Promise((resolve, reject) => {
    const img = new Image(); img.onload = () => resolve(img); img.onerror = () => reject(new Error("Image rendering failed")); img.src = url;
  });
}
function cachedPng(url) {
  if (!state.overlayCache.has(url)) state.overlayCache.set(url, loadPng(url));
  return state.overlayCache.get(url);
}
async function render() {
  if (!state.seriesId) return;
  const token = ++state.renderToken;
  try {
    const baseKey = imageUrlForSlice();
    if (state.baseCacheKey !== baseKey || !state.baseBitmap) {
      state.baseBitmap = await loadPng(baseKey); state.baseCacheKey = baseKey;
    }
    const base = state.baseBitmap; if (token !== state.renderToken) return;
    ctx.clearRect(0, 0, canvas.width, canvas.height); ctx.drawImage(base, 0, 0, canvas.width, canvas.height);
    const opacity = Number($("opacity").value) / 100;
    if ($("showROI").checked && state.roiId && !(state.dirty && state.objectType === "roi")) {
      const url = `/api/v1/roi/${idPath(state.roiId)}/mask.png?slice_index=${state.z}`;
      const roiImg = await cachedPng(url); ctx.globalAlpha = opacity * 0.75; ctx.drawImage(roiImg, 0, 0, canvas.width, canvas.height); ctx.globalAlpha = 1;
    }
    if ($("showSeg").checked && state.segmentationId && !(state.dirty && state.objectType === "segmentation")) {
      const url = `/api/v1/segmentations/${idPath(state.segmentationId)}/mask.png?slice_index=${state.z}`;
      const segImg = await cachedPng(url); ctx.globalAlpha = opacity; ctx.drawImage(segImg, 0, 0, canvas.width, canvas.height); ctx.globalAlpha = 1;
    }
    if (state.mask && state.dirty && ((state.objectType === "roi" && $("showROI").checked)
        || (state.objectType === "segmentation" && $("showSeg").checked))) drawLocalMask();
    applyCanvasSize();
    $("sliceLabel").textContent = `${state.z + 1} / ${state.depth}`;
  } catch (error) { toast(error.message); }
}
function drawLocalMask() {
  const overlay = ctx.createImageData(state.width, state.height);
  const target = state.objectType === "roi" ? [50, 150, 255] : [255, 60, 60];
  const alpha = Math.round(Number($("opacity").value) * 2.55);
  for (let i = 0; i < state.mask.length; i++) if (state.mask[i]) {
    const offset = i * 4; overlay.data[offset] = target[0]; overlay.data[offset + 1] = target[1];
    overlay.data[offset + 2] = target[2]; overlay.data[offset + 3] = alpha;
  }
  ctx.putImageData(overlay, 0, 0);
}
function pointFromEvent(event) {
  const rect = canvas.getBoundingClientRect();
  return [Math.max(0, Math.min(state.width - 1, Math.floor((event.clientX - rect.left) * state.width / rect.width))),
          Math.max(0, Math.min(state.height - 1, Math.floor((event.clientY - rect.top) * state.height / rect.height)))];
}
function pushUndo() { state.undo.push(state.mask.slice()); if (state.undo.length > 50) state.undo.shift(); state.redo = []; }
function paintDisk(point, value) {
  const radius = Math.max(0.5, Number($("brushSize").value) / 2), r2 = radius * radius;
  const [cx, cy] = point;
  for (let y = Math.max(0, Math.floor(cy - radius)); y <= Math.min(state.height - 1, Math.ceil(cy + radius)); y++) {
    for (let x = Math.max(0, Math.floor(cx - radius)); x <= Math.min(state.width - 1, Math.ceil(cx + radius)); x++) {
      if ((x - cx) ** 2 + (y - cy) ** 2 <= r2) state.mask[y * state.width + x] = value;
    }
  }
  state.dirty = true;
}
function fillPolygon(points, value) {
  if (points.length < 3) return;
  pushUndo();
  const xs = points.map((point) => point[0]), ys = points.map((point) => point[1]);
  const minX = Math.min(...xs), maxX = Math.max(...xs), minY = Math.min(...ys), maxY = Math.max(...ys);
  for (let y = minY; y <= maxY; y++) for (let x = minX; x <= maxX; x++) {
    let inside = false;
    for (let i = 0, j = points.length - 1; i < points.length; j = i++) {
      const [xi, yi] = points[i], [xj, yj] = points[j];
      if (((yi > y) !== (yj > y)) && x < ((xj - xi) * (y - yi)) / ((yj - yi) || 1e-9) + xi) inside = !inside;
    }
    if (inside) state.mask[y * state.width + x] = value;
  }
  state.dirty = true; state.polygon = []; render();
}
canvas.addEventListener("pointerdown", async (event) => {
  if (!state.seriesId) return;
  const tool = $("toolSelect").value;
  if (tool === "pan") { state.panStart = [event.clientX, event.clientY, shell.scrollLeft, shell.scrollTop]; canvas.setPointerCapture(event.pointerId); return; }
  const point = pointFromEvent(event);
  if (tool === "probe") {
    try { const value = await json(`/series/${idPath(state.seriesId)}/probe?x=${point[0]}&y=${point[1]}&z=${state.z}`); $("probeReadout").textContent = `Voxel ${value.voxel_xyz.join(", ")} • HU ${value.hu.toFixed(1)} • LPS ${value.physical_lps_mm.map((n) => n.toFixed(2)).join(", ")} mm`; }
    catch (error) { toast(error.message); } return;
  }
  if (!activeObject()) { toast("Create or select an ROI or baseline mask before editing."); return; }
  if (tool === "polygon" || tool === "polygon_erase") { state.polygon.push(point); if (event.detail === 2) fillPolygon(state.polygon, tool === "polygon_erase" ? 0 : 1); return; }
  pushUndo(); state.drawing = true; state.lastPoint = point; canvas.setPointerCapture(event.pointerId);
  paintDisk(point, tool === "erase" ? 0 : 1); render();
});
canvas.addEventListener("pointermove", (event) => {
  if (state.panStart) {
    shell.scrollLeft = state.panStart[2] - (event.clientX - state.panStart[0]);
    shell.scrollTop = state.panStart[3] - (event.clientY - state.panStart[1]); return;
  }
  if (!state.drawing) return;
  const point = pointFromEvent(event), previous = state.lastPoint;
  const dx = point[0] - previous[0], dy = point[1] - previous[1], steps = Math.max(1, Math.ceil(Math.hypot(dx, dy) / 2));
  const value = $("toolSelect").value === "erase" ? 0 : 1;
  for (let i = 1; i <= steps; i++) paintDisk([Math.round(previous[0] + dx * i / steps), Math.round(previous[1] + dy * i / steps)], value);
  state.lastPoint = point; render();
});
function finishPointer() { state.drawing = false; state.lastPoint = null; state.panStart = null; }
canvas.addEventListener("pointerup", finishPointer); canvas.addEventListener("pointercancel", finishPointer);
canvas.addEventListener("contextmenu", (event) => event.preventDefault());
$("toolSelect").addEventListener("change", () => { state.polygon = []; });
$("sliceSlider").addEventListener("input", async () => {
  state.z = Number($("sliceSlider").value); await loadObjectMask(); await render();
});
$("roiSelect").addEventListener("change", async () => {
  state.roiId = $("roiSelect").value || null;
  if (state.roiId) state.roiRevision = Number((await json(`/roi/${idPath(state.roiId)}`)).revision);
  if (state.objectType === "roi") await loadObjectMask(); await render(); await refreshHistory();
});
$("segSelect").addEventListener("change", async () => {
  state.segmentationId = $("segSelect").value || null;
  if (state.segmentationId) state.segmentationRevision = Number((await json(`/segmentations/${idPath(state.segmentationId)}`)).revision);
  if (state.objectType === "segmentation") await loadObjectMask(); await render(); await refreshHistory();
});
$("zoom").addEventListener("input", () => { state.scale = Number($("zoom").value) / 100; applyCanvasSize(); });
$("resetView").addEventListener("click", () => {
  state.scale = 1; $("zoom").value = "100"; shell.scrollLeft = 0; shell.scrollTop = 0; applyCanvasSize();
});
for (const id of ["opacity", "showROI", "showSeg", "applyWindow"]) $(id).addEventListener("change", render);
$("applyWindow").addEventListener("click", render);
$("undoButton").addEventListener("click", () => { if (state.undo.length) { state.redo.push(state.mask.slice()); state.mask = state.undo.pop(); state.dirty = true; render(); } });
$("redoButton").addEventListener("click", () => { if (state.redo.length) { state.undo.push(state.mask.slice()); state.mask = state.redo.pop(); state.dirty = true; render(); } });
$("clearEditButton").addEventListener("click", () => {
  if (!activeObject() || !state.mask) return;
  pushUndo(); state.mask.fill(0); state.dirty = true; render();
});

$("refreshButton").addEventListener("click", () => refreshStudies().catch((e) => toast(e.message)));
$("dicomFiles").addEventListener("change", () => {
  const count = $("dicomFiles").files.length;
  $("fileCount").textContent = count ? `${count} file${count === 1 ? "" : "s"} selected` : "No files selected";
});
$("importButton").addEventListener("click", async () => {
  const files = $("dicomFiles").files; if (!files.length) return toast("Select DICOM files first.");
  const body = new FormData(); for (const file of files) body.append("files", file);
  try { const result = await json("/studies/import", {method: "POST", body}); await refreshStudies();
    $("geometryStatus").textContent = `Imported ${result.series.length} series • issues ${JSON.stringify(result.issue_counts)}`;
    toast("DICOM series imported to local derived storage."); }
  catch (error) { toast(error.message); }
});
$("newROIButton").addEventListener("click", async () => {
  if (!state.seriesId) return toast("Select a series first.");
  try { const result = await json(`/series/${idPath(state.seriesId)}/roi`, {method: "POST", headers: {"Content-Type": "application/json"}, body: JSON.stringify({})});
    state.roiId = result.id; state.roiRevision = result.revision; state.objectType = "roi"; $("editTarget").value = "roi";
    $("roiSelect").add(new Option(`ROI • rev ${result.revision} • draft`, result.id)); $("roiSelect").value = result.id;
    state.overlayCache.clear();
    await loadObjectMask(); await render(); await refreshHistory(); toast("Manual ROI draft created; protocol remains unverified."); }
  catch (error) { toast(error.message); }
});
function packBits(bits) {
  const packed = new Uint8Array(Math.ceil(bits.length / 8));
  for (let i = 0; i < bits.length; i++) if (bits[i]) packed[i >> 3] |= 1 << (i & 7);
  let binary = ""; for (let i = 0; i < packed.length; i += 0x8000) binary += String.fromCharCode(...packed.subarray(i, i + 0x8000));
  return btoa(binary);
}
$("saveMaskButton").addEventListener("click", async () => {
  const objectId = activeObject(); if (!objectId || !state.dirty) return toast("There are no mask edits to save.");
  const kind = state.objectType === "roi" ? "roi" : `segmentations/${idPath(state.segmentationId)}/mask`;
  const path = state.objectType === "roi" ? `/roi/${idPath(objectId)}` : `/${kind}`;
  try {
    const result = await json(path, {method: "PUT", headers: {"Content-Type": "application/json"},
      body: JSON.stringify({expected_revision: activeRevision(), slices: [{z_index: state.z, packed_bits_base64: packBits(state.mask)}]})});
    setActiveRevision(result.revision); state.dirty = false; state.overlayCache.clear();
    await render(); await refreshHistory(); toast(`Saved immutable revision ${result.revision}.`);
  } catch (error) { toast(error.message); }
});
$("runBaseline").addEventListener("click", async () => {
  if (!state.seriesId || !state.roiId) return toast("Create a non-empty manual ROI first.");
  const lower = Number($("lowerHU").value), upper = Number($("upperHU").value);
  if ($("lowerHU").value === "" || $("upperHU").value === "" || !Number.isFinite(lower) || !Number.isFinite(upper)) return toast("Both HU bounds must be supplied explicitly.");
  try { const result = await json(`/series/${idPath(state.seriesId)}/segmentations`, {method: "POST", headers: {"Content-Type": "application/json"},
    body: JSON.stringify({roi_id: state.roiId, lower_hu: lower, upper_hu: upper, postprocessing: $("postprocessing").value, iterations: 1})});
    state.segmentationId = result.id; state.segmentationRevision = result.revision; state.overlayCache.clear();
    $("segSelect").add(new Option(`Baseline • rev ${result.revision} • EXPERIMENTAL`, result.id)); $("segSelect").value = result.id;
    $("segSummary").textContent = `${result.voxel_count} voxels • ${result.volume_ml === null ? "volume unavailable" : `${result.volume_ml.toFixed(4)} mL`} • EXPERIMENTAL`;
    state.objectType = "segmentation"; $("editTarget").value = "segmentation"; await loadObjectMask(); await render(); await refreshHistory();
    toast("Experimental baseline created; it is not a validated EAT segmentation."); }
  catch (error) { toast(error.message); }
});
$("editTarget").addEventListener("change", async () => {
  if (state.objectType === "segmentation" && !state.segmentationId) { state.objectType = "roi"; $("editTarget").value = "roi"; return toast("No baseline segmentation exists yet."); }
  await loadObjectMask(); await render();
});
async function refreshHistory() {
  const list = $("historyList"); list.replaceChildren();
  const objectId = activeObject(); if (!objectId) return;
  try {
    const kind = state.objectType === "roi" ? "roi" : "segmentations";
    const data = await json(`/${kind}/${idPath(objectId)}/history`);
    for (const item of data.items) { const li = document.createElement("li"); li.textContent = `${item.action} • ${item.created_at}`; list.append(li); }
    if (state.seriesId) {
      const reviews = await json(`/series/${idPath(state.seriesId)}/reviews`);
      const current = reviews.items.filter((item) => item.object_id === objectId).at(-1);
      if (current) $("reviewState").textContent = `${current.workflow_status} • Expert status: ${current.expert_status} • ${current.clinical_status}`;
    }
  } catch (_) { /* no persisted history yet */ }
}
for (const button of document.querySelectorAll("[data-review]")) button.addEventListener("click", async () => {
  const objectId = activeObject(); if (!objectId) return toast("Select an ROI or segmentation first.");
  try {
    const result = await json("/reviews", {method: "POST", headers: {"Content-Type": "application/json"},
      body: JSON.stringify({object_type: state.objectType, object_id: objectId, action: button.dataset.review})});
    $("reviewState").textContent = `${result.workflow_status} • Expert status: ${result.expert_status} • ${result.clinical_status}`;
    await refreshHistory(); toast(`Review action saved: ${result.workflow_status}.`);
  } catch (error) { toast(error.message); }
});
$("exportButton").addEventListener("click", async () => {
  const objectId = activeObject(); if (!objectId) return toast("Select an ROI or segmentation first.");
  try { const result = await json("/exports", {method: "POST", headers: {"Content-Type": "application/json"},
    body: JSON.stringify({object_type: state.objectType, object_id: objectId, include_mask: true})});
    window.location.assign(result.download_url); }
  catch (error) { toast(error.message); }
});

checkHealth(); refreshStudies().catch(() => {});
