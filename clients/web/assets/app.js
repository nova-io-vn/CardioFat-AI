"use strict";

const $ = (id) => document.getElementById(id);
const state = {
  studyId: null, seriesId: null, roiId: null, roiRevision: 1,
  segmentationId: null, segmentationRevision: 1, objectType: "roi",
  width: 0, height: 0, depth: 0, z: 0, mask: null,
  undo: [], redo: [], dirty: false, drawing: false, lastPoint: null,
  polygon: [], scale: 1, panStart: null, geometry: null, renderToken: 0,
  baseCacheKey: null, baseBitmap: null, baseCache: new Map(), overlayCache: new Map(),
  uploadFiles: [], lastWheelAt: 0, wlStart: null, panX: 0, panY: 0, wlRenderTimer: null,
  aiModels: [], aiInferences: [], aiInferenceId: null,
  importing: false, aiBusy: false, loadingSeries: false, savingMask: false, seriesLoadToken: 0,
  aiError: null, modelError: null,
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
  canvas.style.transform = `translate(${state.panX}px, ${state.panY}px)`;
}

async function checkHealth() {
  try {
    await json("/health"); $("apiDot").classList.add("ok"); $("apiStatus").textContent = "Local API connected";
  } catch (_) { $("apiStatus").textContent = "API unavailable"; }
}
function modelCanRun(model) {
  return Boolean(model && ["AVAILABLE", "EXPERIMENTAL"].includes(model.status) &&
    (model.runnable ?? model.status === "AVAILABLE"));
}
function aiTimingSummary(metadata) {
  const seconds = metadata.job_processing_seconds;
  return Number.isFinite(seconds) ? ` | ${metadata.device} | ${seconds.toFixed(1)} s (processing)` : "";
}
function workflowAvailability(current, model) {
  const blocked = Boolean(current.importing || current.loadingSeries || current.savingMask);
  const hasSeries = Boolean(current.seriesId);
  const objectId = current.objectType === "roi" ? current.roiId : current.segmentationId;
  const result = (current.aiInferences || []).find((item) => item.id === current.aiInferenceId);
  const hasActiveJob = (current.aiInferences || []).some((item) => ["PENDING", "RUNNING"].includes(item.status));
  return {
    canImport: Boolean(current.uploadFiles?.length) && !blocked && !current.aiBusy && !hasActiveJob && !current.dirty,
    canRun: hasSeries && modelCanRun(model) && !blocked && !current.aiBusy && !hasActiveJob && !current.dirty,
    canEdit: hasSeries && Boolean(objectId) && !blocked,
    canCreateROI: hasSeries && !blocked && !current.dirty,
    canExportAI: !blocked && result?.status === "COMPLETED",
    result, hasActiveJob,
  };
}
function syncWorkflow() {
  const model = state.aiModels.find((item) => item.model_id === $("aiModelSelect").value);
  const access = workflowAvailability(state, model);
  $("importButton").disabled = !access.canImport;
  $("runAIButton").disabled = !access.canRun;
  $("runAIButton").textContent = state.aiBusy ? "AI đang xử lý…" : "Chạy AI segmentation";
  $("aiModelSelect").disabled = Boolean(state.aiBusy || state.loadingSeries);
  $("aiDevice").disabled = Boolean(state.aiBusy || state.loadingSeries);
  $("exportAIButton").disabled = !access.canExportAI;
  $("refreshAIResults").disabled = !state.seriesId || Boolean(state.loadingSeries);
  for (const id of ["toolSelect", "windowLevel", "windowWidth", "applyWindow", "resetWL", "zoom", "zoomIn", "zoomOut", "resetView", "sliceSlider", "opacity"]) {
    $(id).disabled = !state.seriesId || Boolean(state.loadingSeries);
  }
  $("showAI").disabled = !access.canExportAI;
  for (const id of ["roiSelect", "segSelect", "editTarget"]) {
    $(id).disabled = !state.seriesId || Boolean(state.loadingSeries || state.importing || state.savingMask || state.dirty);
  }
  $("newROIButton").disabled = !access.canCreateROI;
  $("saveMaskButton").disabled = !access.canEdit || !state.dirty;
  $("clearEditButton").disabled = !access.canEdit;
  $("undoButton").disabled = !access.canEdit || !state.undo?.length;
  $("redoButton").disabled = !access.canEdit || !state.redo?.length;
  $("exportButton").disabled = !access.canEdit || Boolean(state.dirty);
  const bounds = [$("lowerHU").value, $("upperHU").value];
  $("runBaseline").disabled = !access.canCreateROI || !state.roiId ||
    bounds.some((value) => value === "" || !Number.isFinite(Number(value))) || Number(bounds[0]) > Number(bounds[1]);
  for (const button of document.querySelectorAll("[data-review]")) button.disabled = !access.canEdit || Boolean(state.dirty);
  for (const button of document.querySelectorAll(".series-button")) {
    button.disabled = Boolean(state.loadingSeries || state.importing || state.savingMask);
    button.classList.toggle("selected", button.dataset.seriesId === state.seriesId);
  }
  let hint = "Chọn folder CT, sau đó nhấn Nạp & kiểm tra DICOM.";
  if (state.importing) hint = "Đang nạp và kiểm tra DICOM. Chưa chạy AI.";
  else if (state.loadingSeries) hint = "Đang mở series và kiểm tra thông tin ảnh…";
  else if (state.aiBusy) hint = "AI đang xử lý. Bạn vẫn có thể xem các lát CT; không cần bấm chạy lại.";
  else if (access.hasActiveJob) hint = "Có lượt AI đang xử lý. Bấm Cập nhật kết quả để kiểm tra; không chạy lặp.";
  else if (state.dirty) hint = "Có thay đổi mask chưa lưu. Lưu revision hoặc Undo trước khi tiếp tục.";
  else if (state.seriesId && !modelCanRun(model)) hint = "CT đã mở. Chọn model khả dụng để chạy AI.";
  else if (access.result?.status === "COMPLETED") hint = "Kiểm tra mask trên từng lát, sau đó xuất kết quả AI.";
  else if (state.seriesId) hint = "CT đã sẵn sàng. Nhấn Chạy AI segmentation ở bảng bên phải.";
  else if (state.uploadFiles?.length) hint = "Đã chọn file. Nhấn Nạp & kiểm tra DICOM; kéo folder chưa phải import.";
  $("workflowHint").textContent = hint;
  const currentStep = state.seriesId ? (access.result?.status === "COMPLETED" && !state.aiBusy ? 3 : 2) : (state.uploadFiles?.length ? 1 : 0);
  ["stepImport", "stepSeries", "stepAI", "stepResult"].forEach((id, index) => {
    $(id).classList.toggle("active", index === currentStep);
    $(id).classList.toggle("done", index < currentStep);
  });
  const measurement = access.result?.status === "COMPLETED" ? access.result.metadata : null;
  $("aiVolume").textContent = Number.isFinite(measurement?.volume_ml) ? `${Number(measurement.volume_ml).toFixed(2)} mL` : "—";
  $("aiElapsed").textContent = Number.isFinite(measurement?.job_processing_seconds)
    ? `${measurement.device} · ${measurement.job_processing_seconds.toFixed(1)} s xử lý (chưa gồm import)`
    : "Chưa có phép đo thời gian";
  $("aiSummary").textContent = measurement
    ? `${measurement.model_name || "AI"} · ${measurement.voxel_count} voxels · EXPERIMENTAL / PENDING REVIEW`
    : "Chưa có kết quả hoàn tất được chọn. Không có phép đo để sử dụng.";
  if (!state.aiBusy) {
    $("aiStatus").textContent = state.aiError || (access.result?.status === "FAILED"
      ? (access.result.metadata?.error_message || "AI thất bại. Chưa có mask hợp lệ.")
      : access.hasActiveJob ? "AI đang xử lý; dùng Cập nhật kết quả để xem trạng thái."
      : measurement ? "AI hoàn tất. Kiểm tra overlay trước khi sử dụng kết quả."
      : state.modelError || (modelCanRun(model) ? "Model sẵn sàng — chờ series hoặc lệnh chạy AI." : "Chưa có model khả dụng."));
  }
}
async function refreshModels() {
  try {
    const data = await json("/models"); state.aiModels = data.items; state.modelError = null;
    const select = $("aiModelSelect"); select.replaceChildren(new Option("Select available model", ""));
    for (const model of state.aiModels) {
      const option = new Option(`${model.name} ${model.version} ? ${model.status}`, model.model_id);
      option.disabled = !modelCanRun(model); select.add(option);
    }
    const available = state.aiModels.filter(modelCanRun);
    if (!$("aiModelSelect").value && available.length === 1) $("aiModelSelect").value = available[0].model_id;
    const selected = available.find((model) => model.model_id === $("aiModelSelect").value);
    $("aiDevice").querySelector('option[value="cuda"]').disabled = !selected?.supported_devices.includes("cuda");
    if ($("aiDevice").value === "cuda" && !selected?.supported_devices.includes("cuda")) $("aiDevice").value = "cpu";
    $("runAIButton").disabled = !state.seriesId || !selected;
    $("aiStatus").textContent = selected
      ? (state.seriesId ? `${selected.status} model ready; output requires human review.` : "Model ready. Import a CT folder, then open a series to enable Run AI.")
      : "No runnable local model weights registered.";
  } catch (_) { state.aiModels = []; state.modelError = "Không kết nối được danh sách model. Thử tải lại trang."; }
  syncWorkflow();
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
      button.dataset.seriesId = series.id;
      button.textContent = `CT • ${series.slice_count} slices • ${series.dimensions_xyz.join("×")}`;
      button.addEventListener("click", () => loadSeries(series.id)); card.append(button);
    }
    list.append(card);
  }
  syncWorkflow();
}
async function loadSeries(seriesId) {
  if (state.importing || state.savingMask) return toast("Chờ thao tác hiện tại hoàn tất trước khi mở series khác.");
  if (state.dirty && !window.confirm("Discard unsaved mask edits and open another series?")) return;
  const loadToken = ++state.seriesLoadToken;
  state.loadingSeries = true; syncWorkflow();
  try {
    const [series, geometry, slices, rois, segmentations, aiInferences] = await Promise.all([
      json(`/series/${idPath(seriesId)}`), json(`/series/${idPath(seriesId)}/geometry`),
      json(`/series/${idPath(seriesId)}/slices`),
      json(`/series/${idPath(seriesId)}/rois`), json(`/series/${idPath(seriesId)}/segmentations`),
      json(`/series/${idPath(seriesId)}/ai-inferences`),
    ]);
    if (loadToken !== state.seriesLoadToken) return;
    state.seriesId = seriesId; state.studyId = series.study_id; state.geometry = geometry;
    state.aiError = null;
    state.overlayCache.clear(); state.baseCache.clear(); state.baseBitmap = null; state.baseCacheKey = null;
    [state.width, state.height, state.depth] = geometry.dimensions_xyz;
    state.z = 0; state.roiId = null; state.segmentationId = null;
    state.aiInferences = aiInferences.items; state.aiInferenceId = null;
    state.objectType = "roi"; state.mask = null; state.undo = []; state.redo = []; state.dirty = false;
    $("editTarget").value = "roi";
    const roiSelect = $("roiSelect"), segSelect = $("segSelect"), aiSelect = $("aiResultSelect");
    aiSelect.replaceChildren(new Option("Select AI result", ""));
    for (const item of state.aiInferences) {
      aiSelect.add(new Option(`${item.metadata.model_name || item.model_id} ? ${item.status}`, item.id));
    }
    if (state.aiInferences.length) { state.aiInferenceId = state.aiInferences.at(-1).id; aiSelect.value = state.aiInferenceId; }
    $("exportAIButton").disabled = !state.aiInferenceId || state.aiInferences.at(-1)?.status !== "COMPLETED";
    const selectedModel = state.aiModels.find((model) => model.model_id === $("aiModelSelect").value);
    $("runAIButton").disabled = !modelCanRun(selectedModel);
    $("aiStatus").textContent = modelCanRun(selectedModel)
      ? `${selectedModel.status} model ready. Choose CPU or CUDA, then Run AI segmentation.`
      : "Select a runnable local model to enable Run AI.";
    roiSelect.replaceChildren(new Option("Select ROI", "")); segSelect.replaceChildren(new Option("Select baseline", ""));
    for (const roi of rois.items) roiSelect.add(new Option(`ROI • rev ${roi.revision} • ${roi.metadata.draft ? "draft" : "saved"}`, roi.id));
    for (const seg of segmentations.items) segSelect.add(new Option(`Baseline • rev ${seg.revision} • ${seg.metadata.review_status}`, seg.id));
    if (rois.items.length) { state.roiId = rois.items.at(-1).id; state.roiRevision = rois.items.at(-1).revision; roiSelect.value = state.roiId; }
    if (segmentations.items.length) { state.segmentationId = segmentations.items.at(-1).id; state.segmentationRevision = segmentations.items.at(-1).revision; segSelect.value = state.segmentationId; }
    canvas.width = state.width; canvas.height = state.height; state.scale = 1; state.panX = 0; state.panY = 0;
    $("zoom").value = "100"; $("zoomLabel").textContent = "100%";
    $("seriesPanel").hidden = false; $("emptyState").hidden = true;
    $("seriesTitle").textContent = `CT series • ${series.slice_count} slices`;
    $("geometryInfo").textContent = `${geometry.geometry_status} • ${geometry.dimensions_xyz.join("×")} voxels • spacing ${geometry.spacing_xyz_mm.map((n) => n.toFixed(3)).join(" × ")} mm • ${slices.count} ordered slices`;
    $("sliceSlider").max = String(state.depth - 1); $("sliceSlider").value = String(state.z);
    $("geometryStatus").textContent = `Geometry ${geometry.geometry_status} • HU ${geometry.hu_status}`;
    await loadObjectMask(); await render(); await refreshHistory();
  } catch (error) { toast(error.message); }
  finally { if (loadToken === state.seriesLoadToken) { state.loadingSeries = false; syncWorkflow(); } }
}
async function loadObjectMask() {
  const objectId = activeObject();
  if (!objectId || !state.seriesId) { state.mask = new Uint8Array(state.width * state.height); return; }
  const slice = state.z, series = state.seriesId, type = state.objectType;
  const data = await json(`/${type === "roi" ? "roi" : "segmentations"}/${idPath(objectId)}/mask?slice_index=${slice}`);
  if (slice !== state.z || series !== state.seriesId || type !== state.objectType || objectId !== activeObject()) return;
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
  if (state.overlayCache.has(url)) {
    const value = state.overlayCache.get(url); state.overlayCache.delete(url); state.overlayCache.set(url, value); return value;
  }
  const value = loadPng(url); state.overlayCache.set(url, value);
  if (state.overlayCache.size > 96) state.overlayCache.delete(state.overlayCache.keys().next().value);
  return value;
}
async function render() {
  syncWorkflow();
  if (!state.seriesId) return;
  const token = ++state.renderToken;
  try {
    const baseKey = imageUrlForSlice();
    if (!state.baseCache.has(baseKey)) {
      state.baseCache.set(baseKey, loadPng(baseKey));
      if (state.baseCache.size > 96) state.baseCache.delete(state.baseCache.keys().next().value);
    }
    state.baseCacheKey = baseKey; state.baseBitmap = await state.baseCache.get(baseKey);
    const base = state.baseBitmap; if (token !== state.renderToken) return;
    ctx.clearRect(0, 0, canvas.width, canvas.height); ctx.drawImage(base, 0, 0, canvas.width, canvas.height);
    const opacity = Number($("opacity").value) / 100;
    if ($("showROI").checked && state.roiId && !(state.dirty && state.objectType === "roi")) {
      const url = `/api/v1/roi/${idPath(state.roiId)}/mask.png?slice_index=${state.z}`;
      const roiImg = await cachedPng(url); if (token !== state.renderToken) return;
      ctx.globalAlpha = opacity * 0.75; ctx.drawImage(roiImg, 0, 0, canvas.width, canvas.height); ctx.globalAlpha = 1;
    }
    if ($("showSeg").checked && state.segmentationId && !(state.dirty && state.objectType === "segmentation")) {
      const url = `/api/v1/segmentations/${idPath(state.segmentationId)}/mask.png?slice_index=${state.z}`;
      const segImg = await cachedPng(url); if (token !== state.renderToken) return;
      ctx.globalAlpha = opacity; ctx.drawImage(segImg, 0, 0, canvas.width, canvas.height); ctx.globalAlpha = 1;
    }
    if ($("showAI").checked && state.aiInferenceId) {
      const selected = state.aiInferences.find((item) => item.id === state.aiInferenceId);
      if (selected?.status === "COMPLETED") {
        const url = `/api/v1/ai-inferences/${idPath(state.aiInferenceId)}/mask.png?slice_index=${state.z}`;
        const aiImg = await cachedPng(url); if (token !== state.renderToken) return;
        ctx.globalAlpha = opacity; ctx.drawImage(aiImg, 0, 0, canvas.width, canvas.height); ctx.globalAlpha = 1;
      }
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
  // putImageData replaces CT pixels, including transparent mask background.
  // Composite on a separate canvas so the HU display remains visible.
  const layer = document.createElement("canvas");
  layer.width = state.width; layer.height = state.height;
  layer.getContext("2d").putImageData(overlay, 0, 0);
  ctx.drawImage(layer, 0, 0, canvas.width, canvas.height);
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
  if (!state.seriesId || state.loadingSeries || state.importing || state.savingMask) return;
  if (event.button === 2) {
    event.preventDefault(); state.wlStart = [event.clientX, event.clientY,
      Number($("windowWidth").value) || 1500, Number($("windowLevel").value) || -500];
    canvas.setPointerCapture(event.pointerId); return;
  }
  if (event.button === 1 || (event.button === 0 && $("toolSelect").value === "pan")) {
    event.preventDefault(); state.panStart = [event.clientX, event.clientY, state.panX, state.panY];
    canvas.setPointerCapture(event.pointerId); return;
  }
  if (event.button !== 0) return;
  const tool = $("toolSelect").value;
  const point = pointFromEvent(event);
  if (tool === "probe" || tool === "pan") {
    try { const value = await json(`/series/${idPath(state.seriesId)}/probe?x=${point[0]}&y=${point[1]}&z=${state.z}`); $("probeReadout").textContent = `Voxel ${value.voxel_xyz.join(", ")} • HU ${value.hu.toFixed(1)} • LPS ${value.physical_lps_mm.map((n) => n.toFixed(2)).join(", ")} mm`; }
    catch (error) { toast(error.message); } return;
  }
  if (!activeObject()) { toast("Create or select an ROI or baseline mask before editing."); return; }
  if (tool === "polygon" || tool === "polygon_erase") { state.polygon.push(point); if (event.detail === 2) fillPolygon(state.polygon, tool === "polygon_erase" ? 0 : 1); return; }
  pushUndo(); state.drawing = true; state.lastPoint = point; canvas.setPointerCapture(event.pointerId);
  paintDisk(point, tool === "erase" ? 0 : 1); render();
});
canvas.addEventListener("pointermove", (event) => {
  if (state.wlStart) {
    const dx = event.clientX - state.wlStart[0], dy = event.clientY - state.wlStart[1];
    $("windowWidth").value = String(Math.max(1, Math.min(10000, state.wlStart[2] + dx * 4)));
    $("windowLevel").value = String(Math.max(-10000, Math.min(10000, state.wlStart[3] - dy * 4)));
    if (state.wlRenderTimer) window.clearTimeout(state.wlRenderTimer);
    state.wlRenderTimer = window.setTimeout(() => render(), 80); return;
  }
  if (state.panStart) {
    state.panX = state.panStart[2] + (event.clientX - state.panStart[0]);
    state.panY = state.panStart[3] + (event.clientY - state.panStart[1]);
    applyCanvasSize(); return;
  }
  if (!state.drawing) return;
  const point = pointFromEvent(event), previous = state.lastPoint;
  const dx = point[0] - previous[0], dy = point[1] - previous[1], steps = Math.max(1, Math.ceil(Math.hypot(dx, dy) / 2));
  const value = $("toolSelect").value === "erase" ? 0 : 1;
  for (let i = 1; i <= steps; i++) paintDisk([Math.round(previous[0] + dx * i / steps), Math.round(previous[1] + dy * i / steps)], value);
  state.lastPoint = point; render();
});
function finishPointer() { state.drawing = false; state.lastPoint = null; state.panStart = null; state.wlStart = null; }
canvas.addEventListener("pointerup", finishPointer); canvas.addEventListener("pointercancel", finishPointer);
canvas.addEventListener("contextmenu", (event) => event.preventDefault());
canvas.addEventListener("wheel", (event) => {
  if (!state.seriesId) return;
  event.preventDefault();
  if (event.ctrlKey) {
    const rect = canvas.getBoundingClientRect(), factor = event.deltaY < 0 ? 1.12 : 1 / 1.12;
    const before = state.scale, next = Math.max(0.5, Math.min(5, before * factor));
    const imageX = (event.clientX - rect.left) / before, imageY = (event.clientY - rect.top) / before;
    state.scale = next; $("zoom").value = String(Math.round(next * 100));
    $("zoomLabel").textContent = String(Math.round(next * 100)) + "%"; applyCanvasSize();
    const after = canvas.getBoundingClientRect();
    state.panX += event.clientX - (after.left + imageX * next);
    state.panY += event.clientY - (after.top + imageY * next);
    applyCanvasSize();
    return;
  }
  if (state.dirty) { toast("Save mask edits before changing slices."); return; }
  const now = performance.now(); if (now - state.lastWheelAt < 80) return;
  state.lastWheelAt = now; state.z = Math.max(0, Math.min(state.depth - 1, state.z + (event.deltaY < 0 ? 1 : -1)));
  $("sliceSlider").value = String(state.z); loadObjectMask().then(render);
}, {passive: false});
shell.addEventListener("keydown", (event) => {
  if (!state.seriesId || ["INPUT", "SELECT", "TEXTAREA"].includes(event.target.tagName)) return;
  let next = state.z;
  if (event.key === "ArrowUp") next++;
  else if (event.key === "ArrowDown") next--;
  else if (event.key === "Home") next = 0;
  else if (event.key === "End") next = state.depth - 1;
  else return;
  event.preventDefault();
  if (state.dirty) { toast("Save mask edits before changing slices."); return; }
  state.z = Math.max(0, Math.min(state.depth - 1, next));
  $("sliceSlider").value = String(state.z); loadObjectMask().then(render);
});
$("toolSelect").addEventListener("change", () => { state.polygon = []; });
$("sliceSlider").addEventListener("input", async () => {
  if (state.dirty) { $("sliceSlider").value = String(state.z); toast("Save mask edits before changing slices."); return; }
  state.z = Number($("sliceSlider").value); await loadObjectMask(); await render();
});
$("roiSelect").addEventListener("change", async () => {
  if (state.dirty) { $("roiSelect").value = state.roiId || ""; return toast("Save mask edits before selecting another mask."); }
  state.roiId = $("roiSelect").value || null;
  if (state.roiId) state.roiRevision = Number((await json(`/roi/${idPath(state.roiId)}`)).revision);
  if (state.objectType === "roi") await loadObjectMask(); await render(); await refreshHistory();
});
$("segSelect").addEventListener("change", async () => {
  if (state.dirty) { $("segSelect").value = state.segmentationId || ""; return toast("Save mask edits before selecting another mask."); }
  state.segmentationId = $("segSelect").value || null;
  if (state.segmentationId) state.segmentationRevision = Number((await json(`/segmentations/${idPath(state.segmentationId)}`)).revision);
  if (state.objectType === "segmentation") await loadObjectMask(); await render(); await refreshHistory();
});
$("zoom").addEventListener("input", () => { state.scale = Number($("zoom").value) / 100; $("zoomLabel").textContent = String(Math.round(state.scale * 100)) + "%"; applyCanvasSize(); });
$("zoomIn").addEventListener("click", () => { $("zoom").value = String(Math.min(500, Number($("zoom").value) + 25)); $("zoom").dispatchEvent(new Event("input")); });
$("zoomOut").addEventListener("click", () => { $("zoom").value = String(Math.max(50, Number($("zoom").value) - 25)); $("zoom").dispatchEvent(new Event("input")); });
$("resetView").addEventListener("click", () => {
  state.scale = 1; state.panX = 0; state.panY = 0; $("zoom").value = "100"; $("zoomLabel").textContent = "100%"; shell.scrollLeft = 0; shell.scrollTop = 0; applyCanvasSize();
});
 $("resetWL").addEventListener("click", () => { $("windowLevel").value = "-500"; $("windowWidth").value = "1500"; render(); });
for (const id of ["opacity", "showROI", "showSeg", "showAI", "applyWindow"]) $(id).addEventListener("change", render);
$("applyWindow").addEventListener("click", render);
$("undoButton").addEventListener("click", () => { if (state.undo.length) { state.redo.push(state.mask.slice()); state.mask = state.undo.pop(); state.dirty = true; render(); } });
$("redoButton").addEventListener("click", () => { if (state.redo.length) { state.undo.push(state.mask.slice()); state.mask = state.redo.pop(); state.dirty = true; render(); } });
$("clearEditButton").addEventListener("click", () => {
  if (!activeObject() || !state.mask) return;
  pushUndo(); state.mask.fill(0); state.dirty = true; render();
});

$("refreshButton").addEventListener("click", () => refreshStudies().catch((e) => toast(e.message)));
function setUploadFiles(files) {
  if (state.importing) return;
  state.uploadFiles = Array.from(files || []);
  const count = state.uploadFiles.length;
  $("fileCount").textContent = count ? count + " file" + (count === 1 ? "" : "s") + " selected" : "No files selected";
  syncWorkflow();
}
$("dicomFiles").addEventListener("change", () => setUploadFiles($("dicomFiles").files));
$("dicomFileFallback").addEventListener("change", () => setUploadFiles($("dicomFileFallback").files));
$("chooseFilesButton").addEventListener("click", () => $("dicomFileFallback").click());
const dropZone = $("dropZone");
for (const eventName of ["dragenter", "dragover"]) dropZone.addEventListener(eventName, (event) => {
  event.preventDefault(); dropZone.classList.add("dragging");
});
for (const eventName of ["dragleave", "drop"]) dropZone.addEventListener(eventName, (event) => {
  event.preventDefault(); dropZone.classList.remove("dragging");
});
function readDirectory(entry) {
  return new Promise((resolve) => {
    const reader = entry.createReader(), files = [];
    const next = () => reader.readEntries(async (entries) => {
      if (!entries.length) return resolve(files);
      for (const child of entries) {
        if (child.isFile) files.push(await new Promise((done) => child.file(done, () => done(null))));
        else if (child.isDirectory) files.push(...await readDirectory(child));
      }
      next();
    }, () => resolve(files));
    next();
  });
}
dropZone.addEventListener("drop", async (event) => {
  const items = Array.from(event.dataTransfer.items || []);
  const entries = items.map((item) => item.webkitGetAsEntry?.()).filter(Boolean);
  if (!entries.length) { setUploadFiles(event.dataTransfer.files); return; }
  const files = [];
  for (const entry of entries) {
    if (entry.isFile) files.push(await new Promise((done) => entry.file(done, () => done(null))));
    else if (entry.isDirectory) files.push(...await readDirectory(entry));
  }
  setUploadFiles(files.filter(Boolean));
});
function uploadFolder(files) {
  return new Promise((resolve, reject) => {
    const body = new FormData(); for (const file of files) body.append("files", file, "instance");
    const xhr = new XMLHttpRequest(); xhr.open("POST", "/api/v1/studies/import");
    xhr.upload.onprogress = (event) => {
      if (event.lengthComputable) {
        $("uploadProgress").hidden = false;
        $("uploadProgress").value = Math.round(100 * event.loaded / event.total);
        $("importStatus").textContent = "Uploading folder contents: " + $("uploadProgress").value + "%";
      }
    };
    xhr.onload = () => {
      let data = {}; try { data = JSON.parse(xhr.responseText); } catch (_) { /* sanitized response */ }
      if (xhr.status >= 200 && xhr.status < 300) resolve(data);
      else reject(Object.assign(new Error(data.error || "Import failed (" + xhr.status + ")"), {details: data.details || {}}));
    };
    xhr.onerror = () => reject(new Error("Local import connection failed"));
    xhr.upload.onload = () => { $("importStatus").textContent = "Upload received; validating DICOM and series geometry..."; };
    xhr.send(body);
  });
}
$("importButton").addEventListener("click", async () => {
  if (state.importing || state.aiBusy || state.loadingSeries || state.dirty ||
      state.aiInferences.some((item) => ["PENDING", "RUNNING"].includes(item.status))) return;
  const files = state.uploadFiles; if (!files.length) return toast("Choose a folder or files first.");
  state.importing = true; syncWorkflow();
  $("importButton").disabled = true; $("uploadProgress").hidden = false;
  $("uploadProgress").value = 0; $("importStatus").textContent = "Preparing local import...";
  try {
    const result = await uploadFolder(files);
    $("importStatus").textContent = "Received " + result.uploaded_file_count + "; valid " + result.valid_file_count + "; rejected " + result.rejected_file_count + ".";
    $("geometryStatus").textContent = "Imported " + result.valid_series_count + " valid series; " + result.rejected_file_count + " files rejected.";
    await refreshStudies();
    state.importing = false;
    if (result.series.length === 1) await loadSeries(result.series[0].id);
    else if (result.series.length > 1) toast("Multiple valid series found. Select the intended series from Studies and series.");
    else toast("No valid CT series found. Review the import status.");
    if (result.issue_counts && Object.keys(result.issue_counts).length) {
      $("importStatus").textContent += " Issues: " + Object.entries(result.issue_counts).map(([key, value]) => key + " " + value).join(", ");
    }
  } catch (error) {
    const details = error.details || {};
    $("importStatus").textContent = details.uploaded_file_count !== undefined
      ? "Received " + details.uploaded_file_count + "; valid " + (details.valid_file_count || 0) + "; rejected " + (details.rejected_file_count ?? details.uploaded_file_count) + ". Issues: " + (Object.keys(details.issue_counts || {}).join(", ") || "no valid series")
      : error.message;
    toast(error.message);
  } finally { state.importing = false; syncWorkflow(); }
});
$("aiModelSelect").addEventListener("change", () => {
  const model = state.aiModels.find((item) => item.model_id === $("aiModelSelect").value);
  const available = modelCanRun(model);
  $("aiDevice").querySelector('option[value="cuda"]').disabled = !available || !model.supported_devices.includes("cuda");
  if ($("aiDevice").value === "cuda" && $("aiDevice").querySelector('option[value="cuda"]').disabled) $("aiDevice").value = "cpu";
  $("runAIButton").disabled = !state.seriesId || !available;
  $("aiStatus").textContent = model
    ? `${model.architecture} ${model.version} ? ${model.status} ? ${model.clinical_status}`
    : "No available model weights registered.";
  syncWorkflow();
});
$("aiResultSelect").addEventListener("change", async () => {
  state.aiInferenceId = $("aiResultSelect").value || null;
  const item = state.aiInferences.find((candidate) => candidate.id === state.aiInferenceId);
  $("exportAIButton").disabled = !item || item.status !== "COMPLETED";
  if (item?.status === "COMPLETED") {
    const m = item.metadata;
    $("aiSummary").textContent = `${m.model_name} ${m.model_version} • ${m.segmentation_type || "UNSPECIFIED"} • ${m.voxel_count} voxels • ${m.volume_ml === null ? "volume unavailable" : `${Number(m.volume_ml).toFixed(4)} mL`} • EXPERIMENTAL / PENDING REVIEW${aiTimingSummary(m)}`;
  } else { $("aiSummary").textContent = item ? `Inference ${item.status}` : "AI outputs remain experimental and require human review."; }
  await render();
});
async function pollAIInference(inferenceId) {
  for (let attempt = 0; attempt < 3600; attempt++) {
    const item = await json(`/ai-inferences/${idPath(inferenceId)}`);
    $("aiStatus").textContent = `Inference ${item.status}`;
    if (item.status === "COMPLETED" || item.status === "FAILED") return item;
    await new Promise((resolve) => window.setTimeout(resolve, 500));
  }
  throw new Error("Inference status polling timed out; the job may still be running.");
}
$("runAIButton").addEventListener("click", async () => {
  const selectedModel = state.aiModels.find((item) => item.model_id === $("aiModelSelect").value);
  if (!workflowAvailability(state, selectedModel).canRun) return toast("Mở series, chọn model khả dụng và lưu mọi thay đổi trước khi chạy AI.");
  if (!state.seriesId) return toast("Select a CT series first.");
  const modelId = $("aiModelSelect").value;
  const sourceSeriesId = state.seriesId;
  state.aiError = null;
  state.aiBusy = true; syncWorkflow();
  if (!modelId) return toast("No available model is selected.");
  $("runAIButton").disabled = true; $("aiProgress").hidden = false; $("aiProgress").removeAttribute("value");
  $("aiStatus").textContent = "Inference PENDING";
  try {
    const started = await json(`/series/${idPath(state.seriesId)}/ai-inferences`, {method: "POST",
      headers: {"Content-Type": "application/json"},
      body: JSON.stringify({model_id: modelId, device: $("aiDevice").value, parameters: {}})});
    if (state.seriesId === sourceSeriesId) {
      state.aiInferences.push(started); state.aiInferenceId = started.id; syncWorkflow();
    }
    const result = await pollAIInference(started.id);
    if (state.seriesId !== sourceSeriesId) {
      return toast("Inference belongs to the previous series. Open that series to review its result.");
    }
    state.aiInferences = await json(`/series/${idPath(state.seriesId)}/ai-inferences`).then((data) => data.items);
    const select = $("aiResultSelect"); select.replaceChildren(new Option("Select AI result", ""));
    for (const item of state.aiInferences) select.add(new Option(`${item.metadata.model_name || item.model_id} ? ${item.status}`, item.id));
    state.aiInferenceId = result.id; select.value = result.id; state.overlayCache.clear();
    if (result.status === "COMPLETED") {
      const m = result.metadata;
      $("aiStatus").textContent = `Completed ? ${m.model_name} ${m.model_version} ? ${m.review_status}`;
      $("aiSummary").textContent = `${m.segmentation_type || "UNSPECIFIED"} • ${m.voxel_count} voxels • ${Number(m.volume_ml).toFixed(4)} mL • EXPERIMENTAL / PENDING REVIEW${aiTimingSummary(m)}`;
      $("exportAIButton").disabled = false;
    } else { $("aiStatus").textContent = result.metadata.error_message || "Inference failed."; }
    await render();
  } catch (error) { state.aiError = error.message; $("aiStatus").textContent = error.message; toast(error.message); }
  finally { state.aiBusy = false; $("aiProgress").hidden = true; await refreshModels(); syncWorkflow(); }
});
$("refreshAIResults").addEventListener("click", async () => {
  if (!state.seriesId || state.loadingSeries) return;
  const series = state.seriesId;
  try {
    const data = await json(`/series/${idPath(series)}/ai-inferences`);
    if (series !== state.seriesId) return;
    state.aiInferences = data.items;
    if (!data.items.some((item) => item.id === state.aiInferenceId)) state.aiInferenceId = data.items.at(-1)?.id || null;
    const select = $("aiResultSelect"); select.replaceChildren(new Option("Chọn kết quả AI", ""));
    for (const item of data.items) select.add(new Option(`${item.metadata.model_name || item.model_id} · ${item.status}`, item.id));
    select.value = state.aiInferenceId || ""; state.aiError = null;
    syncWorkflow(); await render();
  } catch (error) { toast(error.message); }
});
$("exportAIButton").addEventListener("click", async () => {
  if (!state.aiInferenceId) return toast("Select a completed AI inference first.");
  try {
    const result = await json("/exports", {method: "POST", headers: {"Content-Type": "application/json"},
      body: JSON.stringify({object_type: "ai_inference", object_id: state.aiInferenceId, include_mask: true})});
    window.location.assign(result.download_url);
  } catch (error) { toast(error.message); }
});

$("newROIButton").addEventListener("click", async () => {
  if (state.dirty || state.savingMask || state.loadingSeries || state.importing) return toast("Lưu thay đổi hiện tại trước khi tạo ROI mới.");
  if (!state.seriesId) return toast("Select a series first.");
  state.savingMask = true; syncWorkflow();
  try { const result = await json(`/series/${idPath(state.seriesId)}/roi`, {method: "POST", headers: {"Content-Type": "application/json"}, body: JSON.stringify({})});
    state.roiId = result.id; state.roiRevision = result.revision; state.objectType = "roi"; $("editTarget").value = "roi";
    $("roiSelect").add(new Option(`ROI • rev ${result.revision} • draft`, result.id)); $("roiSelect").value = result.id;
    state.overlayCache.clear();
    await loadObjectMask(); await render(); await refreshHistory(); toast("Manual ROI draft created; protocol remains unverified."); }
  catch (error) { toast(error.message); }
  finally { state.savingMask = false; syncWorkflow(); }
});
function packBits(bits) {
  const packed = new Uint8Array(Math.ceil(bits.length / 8));
  for (let i = 0; i < bits.length; i++) if (bits[i]) packed[i >> 3] |= 1 << (i & 7);
  let binary = ""; for (let i = 0; i < packed.length; i += 0x8000) binary += String.fromCharCode(...packed.subarray(i, i + 0x8000));
  return btoa(binary);
}
$("saveMaskButton").addEventListener("click", async () => {
  if (state.savingMask) return;
  const objectId = activeObject(); if (!objectId || !state.dirty) return toast("There are no mask edits to save.");
  const kind = state.objectType === "roi" ? "roi" : `segmentations/${idPath(state.segmentationId)}/mask`;
  const path = state.objectType === "roi" ? `/roi/${idPath(objectId)}` : `/${kind}`;
  state.savingMask = true; syncWorkflow();
  try {
    const result = await json(path, {method: "PUT", headers: {"Content-Type": "application/json"},
      body: JSON.stringify({expected_revision: activeRevision(), slices: [{z_index: state.z, packed_bits_base64: packBits(state.mask)}]})});
    setActiveRevision(result.revision); state.dirty = false; state.overlayCache.clear();
    await render(); await refreshHistory(); toast(`Saved immutable revision ${result.revision}.`);
  } catch (error) { toast(error.message); }
  finally { state.savingMask = false; syncWorkflow(); }
});
$("runBaseline").addEventListener("click", async () => {
  if (state.savingMask || state.dirty || state.loadingSeries || state.importing) return;
  if (!state.seriesId || !state.roiId) return toast("Create a non-empty manual ROI first.");
  const lower = Number($("lowerHU").value), upper = Number($("upperHU").value);
  if ($("lowerHU").value === "" || $("upperHU").value === "" || !Number.isFinite(lower) || !Number.isFinite(upper)) return toast("Both HU bounds must be supplied explicitly.");
  state.savingMask = true; syncWorkflow();
  try { const result = await json(`/series/${idPath(state.seriesId)}/segmentations`, {method: "POST", headers: {"Content-Type": "application/json"},
    body: JSON.stringify({roi_id: state.roiId, lower_hu: lower, upper_hu: upper, postprocessing: $("postprocessing").value, iterations: 1})});
    state.segmentationId = result.id; state.segmentationRevision = result.revision; state.overlayCache.clear();
    $("segSelect").add(new Option(`Baseline • rev ${result.revision} • EXPERIMENTAL`, result.id)); $("segSelect").value = result.id;
    $("segSummary").textContent = `${result.voxel_count} voxels • ${result.volume_ml === null ? "volume unavailable" : `${result.volume_ml.toFixed(4)} mL`} • EXPERIMENTAL`;
    state.objectType = "segmentation"; $("editTarget").value = "segmentation"; await loadObjectMask(); await render(); await refreshHistory();
    toast("Experimental baseline created; it is not a validated EAT segmentation."); }
  catch (error) { toast(error.message); }
  finally { state.savingMask = false; syncWorkflow(); }
});
$("editTarget").addEventListener("change", async () => {
  if (state.dirty) { $("editTarget").value = state.objectType; return toast("Save mask edits before changing edit target."); }
  const selected = $("editTarget").value;
  if (selected === "segmentation" && !state.segmentationId) { $("editTarget").value = state.objectType; return toast("No baseline segmentation exists yet."); }
  state.objectType = selected;
  await loadObjectMask(); await render();
});
async function refreshHistory() {
  const list = $("historyList"); list.replaceChildren();
  $("reviewState").textContent = "Expert: UNVERIFIED · Clinical: NOT_VALIDATED";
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

for (const id of ["lowerHU", "upperHU"]) $(id).addEventListener("input", syncWorkflow);
syncWorkflow(); checkHealth(); refreshStudies().catch(() => {}); refreshModels();
