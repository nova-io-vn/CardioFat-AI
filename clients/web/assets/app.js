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
  sceneKey: null, sceneRequestToken: 0, sceneLoading: false, sceneReference: null,
  seriesCatalog: new Map(), comparisonMode: "compare", overlayError: null,
};
let scene3DRenderer = null;
const canvas = $("viewer"), ctx = canvas.getContext("2d", {willReadFrequently: true});
const shell = $("viewerShell");
const referenceCanvas = $("referenceViewer");
const referenceCtx = referenceCanvas.getContext("2d");
const referenceShell = $("referenceShell");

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
function activeObject() { return state.workbenchActive ? "draft" : state.objectType === "roi" ? state.roiId : state.segmentationId; }
function activeRevision() { return state.objectType === "roi" ? state.roiRevision : state.segmentationRevision; }
function setActiveRevision(value) {
  if (state.objectType === "roi") state.roiRevision = value; else state.segmentationRevision = value;
}
function applyCanvasSize() {
  const spacing = state.geometry?.spacing_xyz_mm || [1, 1, 1];
  if (!state.width || !state.height) return;
  const aspectHeight = state.height * spacing[1] / spacing[0];
  const viewports = state.comparisonMode === "overlay" ? [shell] : [shell, referenceShell];
  const fit = Math.min(...viewports.map(viewport => Math.min(
    Math.max(1, (viewport.clientWidth || 536) - 24) / state.width,
    Math.max(1, (viewport.clientHeight || 536) - 24) / aspectHeight,
  )));
  for (const target of [canvas, referenceCanvas]) {
    target.style.width = `${state.width * fit * state.scale}px`;
    target.style.height = `${aspectHeight * fit * state.scale}px`;
    target.style.transform = `translate(${state.panX}px, ${state.panY}px)`;
  }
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
function caseDisplayName(id) {
  return `Ca CT ${String(id || "").replace(/[^a-z0-9]/gi, "").slice(-8).toUpperCase() || "—"}`;
}
function importTimeLabel(value) {
  const date = new Date(value);
  return Number.isFinite(date.getTime()) ? `Nạp ${date.toLocaleString("vi-VN", {dateStyle: "short", timeStyle: "short"})}` : "Chưa rõ thời điểm nạp";
}
function syncComparisonState(result) {
  const compare = state.comparisonMode !== "overlay";
  $("referencePane").hidden = !compare;
  $("comparisonGrid").classList.toggle("single-view", !compare);
  $("referenceEmpty").hidden = Boolean(state.seriesId);
  $("resultPaneTitle").textContent = state.workbenchActive ? "CT + mask đang chỉnh" : compare ? "CT + mask AI" : "CT + overlay / chỉnh sửa";
  $("comparisonStatus").textContent = state.overlayError ? "Lỗi tải ảnh/mask — chưa thể đối chiếu"
    : state.workbenchActive ? `${window.CardioFatWorkbench.patches.size} lát đã chỉnh · ${state.dirty ? "chưa lưu" : "nguồn đã lưu"}`
    : result?.status === "COMPLETED"
    ? ($("showAI").checked ? "Mask AI · chờ chuyên gia kiểm tra" : "Mask AI đang ẩn")
    : "Chưa có mask AI hoàn tất";
}
function aiTimingSummary(metadata) {
  const seconds = metadata.job_processing_seconds;
  return Number.isFinite(seconds) ? ` | ${metadata.device} | ${seconds.toFixed(1)} s (processing)` : "";
}
function showAIProgress(record) {
  const progress = record?.metadata?.progress;
  const stages = {QUEUED: "Chờ đến lượt", READING_CT: "Đọc HU volume", LOADING_MODEL: "Nạp model",
    PREPROCESSING: "Tiền xử lý", PREDICTING: "Phân đoạn từng patch", RESTORING_GEOMETRY: "Khôi phục geometry",
    QUANTIFYING: "Kiểm tra mask & tính thể tích", SAVING: "Lưu kết quả", COMPLETED: "Hoàn tất"};
  $("aiProgress").hidden = !record; $("aiProgressDetails").hidden = !record;
  if (!record) return;
  const percent = record.status === "COMPLETED" ? 100 : progress?.percent;
  if (Number.isFinite(percent)) $("aiProgress").value = Math.max(0, Math.min(100, percent));
  else $("aiProgress").removeAttribute("value");
  $("aiProgressValue").textContent = Number.isFinite(percent) ? `${percent}%` : "—";
  $("aiProgressStage").textContent = record.status === "FAILED" ? "Thất bại — chưa hoàn tất" : stages[progress?.stage] || record.status;
  $("aiProgressUnits").textContent = progress?.total_units
    ? `${progress.completed_units} / ${progress.total_units} patch · Tiến độ bước xử lý, không phải ETA`
    : "Tiến độ các bước xử lý; không phải phần trăm thời gian còn lại.";
}
function workflowAvailability(current, model) {
  const blocked = Boolean(current.importing || current.loadingSeries || current.savingMask);
  const hasSeries = Boolean(current.seriesId);
  const objectId = current.workbenchActive || (current.objectType === "roi" ? current.roiId : current.segmentationId);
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
  syncComparisonState(access.result);
  $("importButton").disabled = !access.canImport;
  $("runAIButton").disabled = !access.canRun;
  $("runAIButton").textContent = state.aiBusy ? "AI đang xử lý…" : "Chạy AI segmentation";
  $("aiModelSelect").disabled = Boolean(state.aiBusy || state.loadingSeries);
  $("aiDevice").disabled = Boolean(state.aiBusy || state.loadingSeries);
  $("exportAIButton").disabled = !access.canExportAI;
  $("build3DButton").disabled = !access.canExportAI || state.sceneLoading;
  $("refresh3DButton").disabled = !access.canExportAI || state.sceneLoading;
  const reference = state.sceneReference;
  const referenceChanged = reference && (reference.z !== state.z || reference.level !== $("windowLevel").value || reference.width !== $("windowWidth").value);
  $("sceneReferenceInfo").textContent = reference
    ? `CT tham chiếu: lát ${reference.z + 1}/${state.depth} · W/L ${reference.width}/${reference.level}${referenceChanged ? " · Đã đổi lát hoặc W/L: cập nhật để đồng bộ lại." : ""}`
    : "Chưa dựng preview";
  $("refreshAIResults").disabled = !state.seriesId || Boolean(state.loadingSeries);
  for (const id of ["toolSelect", "windowLevel", "windowWidth", "applyWindow", "resetWL", "zoom", "zoomIn", "zoomOut", "resetView", "sliceSlider", "opacity", "comparisonMode"]) {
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
  if (!state.aiBusy) showAIProgress(access.result);
  const resultText = {
    resultVoxels: Number.isFinite(measurement?.voxel_count) ? measurement.voxel_count.toLocaleString('vi-VN') : "—",
    resultVoxelVolume: Number.isFinite(measurement?.voxel_volume_mm3) ? `${measurement.voxel_volume_mm3.toFixed(4)} mm³` : "—",
    resultGeometry: measurement?.geometry_valid ? "Đã khớp physical grid CT" : "Chưa có kết quả hợp lệ",
    resultDimensions: state.geometry?.dimensions_xyz?.join(' × ') || "—",
    resultSpacing: state.geometry?.spacing_xyz_mm?.map(v => v.toFixed(4)).join(' × ') || "—",
    resultModel: measurement ? `${measurement.model_name} / ${measurement.model_version}` : "—",
    resultDevice: measurement?.device === 'cuda' ? "NVIDIA CUDA" : measurement?.device || "—",
    resultReview: measurement ? "AI-generated · Chờ chuyên gia review" : "Chưa kiểm tra",
  };
  for (const [id, text] of Object.entries(resultText)) $(id).textContent = text;
  const currentSceneKey = `${state.seriesId}|${state.aiInferenceId}`;
  if (state.sceneKey && state.sceneKey !== currentSceneKey) {
    state.sceneKey = null; state.sceneReference = null; state.sceneRequestToken++; $("scene3DPanel").hidden = true;
    if (scene3DRenderer) scene3DRenderer.clear();
  }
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
  window.CardioFatWorkbench?.sync();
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
  if (!data.items.length) { list.textContent = "Chưa có ca CT. Chọn folder DICOM để nạp ca đầu tiên."; return; }
  const catalog = new Map();
  for (const study of data.items) {
    const card = document.createElement("div"); card.className = "study-item";
    const title = document.createElement("strong"); title.textContent = caseDisplayName(study.id);
    title.title = `Mã ca nội bộ đầy đủ: ${study.id}`;
    const created = document.createElement("div"); created.className = "metadata";
    created.textContent = `${importTimeLabel(study.created_at)} · ${study.series_count} bộ ảnh`;
    card.append(title, created);
    const seriesResponse = await json(`/studies/${idPath(study.id)}/series`);
    for (const [index, series] of seriesResponse.items.entries()) {
      const button = document.createElement("button"); button.className = "series-button";
      button.dataset.seriesId = series.id;
      const label = `Bộ ảnh ${index + 1} · ${series.slice_count} lát CT`;
      catalog.set(series.id, {caseName: caseDisplayName(study.id), label});
      const heading = document.createElement("strong"); heading.textContent = label;
      const detail = document.createElement("span"); detail.className = "series-detail";
      detail.textContent = `${series.dimensions_xyz.slice(0, 2).join(" × ")} px · ${series.spacing_xyz_mm?.map(n => Number(n).toFixed(2)).join(" × ") || "—"} mm`;
      button.append(heading, detail);
      button.title = `${caseDisplayName(study.id)} · ${label}`;
      button.addEventListener("click", () => loadSeries(series.id)); card.append(button);
    }
    list.append(card);
  }
  state.seriesCatalog = catalog;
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
    state.aiError = null; state.overlayError = null;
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
    $("referenceViewer").width = state.width; $("referenceViewer").height = state.height;
    $("zoom").value = "100"; $("zoomLabel").textContent = "100%";
    $("seriesPanel").hidden = false; $("emptyState").hidden = true;
    const catalogEntry = state.seriesCatalog?.get(seriesId);
    $("activeCaseLabel").textContent = `${catalogEntry?.caseName || caseDisplayName(series.study_id)} / ${catalogEntry?.label || `Bộ ảnh CT · ${series.slice_count} lát`}`;
    $("seriesTitle").textContent = `Bộ ảnh đang mở · ${series.slice_count} lát`;
    $("geometryInfo").textContent = `${geometry.geometry_status} • ${geometry.dimensions_xyz.join("×")} voxels • spacing ${geometry.spacing_xyz_mm.map((n) => n.toFixed(3)).join(" × ")} mm • ${slices.count} ordered slices`;
    $("sliceSlider").max = String(state.depth - 1); $("sliceSlider").value = String(state.z);
    $("geometryStatus").textContent = `Geometry ${geometry.geometry_status} • HU ${geometry.hu_status}`;
    if (window.CardioFatWorkbench) await window.CardioFatWorkbench.onSeriesLoaded();
    await loadObjectMask(); await render(); await refreshHistory();
  } catch (error) { toast(error.message); }
  finally { if (loadToken === state.seriesLoadToken) { state.loadingSeries = false; syncWorkflow(); } }
}
async function loadObjectMask() {
  if (state.workbenchActive) return window.CardioFatWorkbench.loadSlice();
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
  const level = encodeURIComponent($("windowLevel").value || "50");
  const width = encodeURIComponent($("windowWidth").value || "350");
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
  const value = loadPng(url).catch(error => {
    if (state.overlayCache.get(url) === value) state.overlayCache.delete(url);
    throw error;
  });
  state.overlayCache.set(url, value);
  if (state.overlayCache.size > 96) state.overlayCache.delete(state.overlayCache.keys().next().value);
  return value;
}
async function render() {
  if (state.workbenchActive) window.CardioFatWorkbench.stash();
  syncWorkflow();
  if (!state.seriesId) return;
  const token = ++state.renderToken;
  let baseDrawn = false;
  try {
    const baseKey = imageUrlForSlice();
    if (!state.baseCache.has(baseKey)) {
      const pending = loadPng(baseKey).catch(error => {
        if (state.baseCache.get(baseKey) === pending) state.baseCache.delete(baseKey);
        throw error;
      });
      state.baseCache.set(baseKey, pending);
      if (state.baseCache.size > 96) state.baseCache.delete(state.baseCache.keys().next().value);
    }
    state.baseCacheKey = baseKey; state.baseBitmap = await state.baseCache.get(baseKey);
    const base = state.baseBitmap; if (token !== state.renderToken) return;
    // Both panes share the same source PNG and render token. Never put a mask on the reference pane.
    referenceCtx.clearRect(0, 0, referenceCanvas.width, referenceCanvas.height);
    referenceCtx.drawImage(base, 0, 0, referenceCanvas.width, referenceCanvas.height);
    ctx.clearRect(0, 0, canvas.width, canvas.height); ctx.drawImage(base, 0, 0, canvas.width, canvas.height);
    baseDrawn = true;
    $("sliceLabel").textContent = `${state.z + 1} / ${state.depth}`;
    const opacity = Number($("opacity").value) / 100;
    const manualLayers = !state.workbenchActive && state.comparisonMode === "overlay";
    if (manualLayers && $("showROI").checked && state.roiId && !(state.dirty && state.objectType === "roi")) {
      const url = `/api/v1/roi/${idPath(state.roiId)}/mask.png?slice_index=${state.z}`;
      const roiImg = await cachedPng(url); if (token !== state.renderToken) return;
      ctx.globalAlpha = opacity * 0.75; ctx.drawImage(roiImg, 0, 0, canvas.width, canvas.height); ctx.globalAlpha = 1;
    }
    if (manualLayers && $("showSeg").checked && state.segmentationId && !(state.dirty && state.objectType === "segmentation")) {
      const url = `/api/v1/segmentations/${idPath(state.segmentationId)}/mask.png?slice_index=${state.z}`;
      const segImg = await cachedPng(url); if (token !== state.renderToken) return;
      ctx.globalAlpha = opacity; ctx.drawImage(segImg, 0, 0, canvas.width, canvas.height); ctx.globalAlpha = 1;
    }
    if (!state.workbenchActive && $("showAI").checked && state.aiInferenceId) {
      const selected = state.aiInferences.find((item) => item.id === state.aiInferenceId);
      if (selected?.status === "COMPLETED") {
        const url = `/api/v1/ai-inferences/${idPath(state.aiInferenceId)}/mask.png?slice_index=${state.z}`;
        const aiImg = await cachedPng(url); if (token !== state.renderToken) return;
        ctx.globalAlpha = opacity; ctx.drawImage(aiImg, 0, 0, canvas.width, canvas.height); ctx.globalAlpha = 1;
      }
    }
    if (manualLayers && state.mask && state.dirty && ((state.objectType === "roi" && $("showROI").checked)
        || (state.objectType === "segmentation" && $("showSeg").checked))) drawLocalMask();
    if (state.workbenchActive && state.mask && $("showDraftMask").checked) drawLocalMask();
    if (state.polygon.length) {
      ctx.beginPath(); ctx.strokeStyle = "#ffe09a"; ctx.lineWidth = 1.5;
      state.polygon.forEach(([x, y], index) => index ? ctx.lineTo(x + .5, y + .5) : ctx.moveTo(x + .5, y + .5));
      ctx.stroke();
    }
    applyCanvasSize();
    $("sliceLabel").textContent = `${state.z + 1} / ${state.depth}`;
    state.overlayError = null;
    syncComparisonState(state.aiInferences.find(item => item.id === state.aiInferenceId));
  } catch (error) {
    if (token === state.renderToken) {
      if (!baseDrawn) {
        ctx.clearRect(0, 0, canvas.width, canvas.height);
        referenceCtx.clearRect(0, 0, referenceCanvas.width, referenceCanvas.height);
        $("sliceLabel").textContent = `${state.z + 1} / ${state.depth} · lỗi tải ảnh`;
      }
      state.overlayError = true;
      syncComparisonState(state.aiInferences.find(item => item.id === state.aiInferenceId));
      toast(error.message);
    }
  }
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
function pointFromEvent(event, target = canvas) {
  const rect = target.getBoundingClientRect();
  return [Math.max(0, Math.min(state.width - 1, Math.floor((event.clientX - rect.left) * state.width / rect.width))),
          Math.max(0, Math.min(state.height - 1, Math.floor((event.clientY - rect.top) * state.height / rect.height)))];
}
function pushUndo() { state.undo.push(state.mask.slice()); if (state.undo.length > 50) state.undo.shift(); state.redo = []; }
function paintDisk(point, value) {
  if(state.workbenchActive)window.CardioFatWorkbench.tools.add(value ? "brush" : "erase");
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
  if(state.workbenchActive)window.CardioFatWorkbench.tools.add(value ? "polygon" : "polygon_erase");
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
let huProbeTimer = null;
let huProbeGeneration = 0;
function cancelHUProbe() {
  if (huProbeTimer !== null) window.clearTimeout(huProbeTimer);
  huProbeTimer = null;
  huProbeGeneration++;
}
async function readHUProbe(point, generation = ++huProbeGeneration) {
  const series = state.seriesId, z = state.z;
  try {
    const value = await json(`/series/${idPath(series)}/probe?x=${point[0]}&y=${point[1]}&z=${z}`);
    if (generation !== huProbeGeneration || series !== state.seriesId || z !== state.z || $("toolSelect").value !== "probe") return;
    $("probeReadout").textContent = `HU ${value.hu.toFixed(1)} • Voxel ${value.voxel_xyz.join(", ")} • LPS ${value.physical_lps_mm.map(n => n.toFixed(2)).join(", ")} mm`;
  } catch (_) {
    if (generation === huProbeGeneration && series === state.seriesId && z === state.z) $("probeReadout").textContent = "Không đọc được HU tại vị trí này.";
  }
}
function scheduleHUProbe(event, target) {
  cancelHUProbe();
  const rect = target.getBoundingClientRect();
  if (!rect.width || !rect.height || event.clientX < rect.left || event.clientY < rect.top || event.clientX >= rect.left + rect.width || event.clientY >= rect.top + rect.height) return;
  const point = pointFromEvent(event, target), generation = huProbeGeneration;
  const series = state.seriesId, z = state.z;
  huProbeTimer = window.setTimeout(() => {
    huProbeTimer = null;
    if (series === state.seriesId && z === state.z && $("toolSelect").value === "probe") readHUProbe(point, generation);
  }, 60);
}
function bindViewerInteractions(target, readOnly = false) {
target.addEventListener("pointerdown", async (event) => {
  if (!state.seriesId || state.loadingSeries || state.importing || state.savingMask) return;
  if (event.button === 2) {
    const level = Number($("windowLevel").value);
    event.preventDefault(); state.wlStart = [event.clientX, event.clientY,
      Number($("windowWidth").value) || 350,
      $("windowLevel").value !== "" && Number.isFinite(level) ? level : 50];
    target.setPointerCapture(event.pointerId); return;
  }
  if (event.button === 1 || (event.button === 0 && ($("toolSelect").value === "pan" || (readOnly && $("toolSelect").value !== "probe")))) {
    event.preventDefault(); state.panStart = [event.clientX, event.clientY, state.panX, state.panY];
    target.setPointerCapture(event.pointerId); return;
  }
  if (event.button !== 0) return;
  const tool = $("toolSelect").value;
  const point = pointFromEvent(event, target);
  if (tool === "probe" || tool === "pan") {
    cancelHUProbe(); await readHUProbe(point); return;
  }
  if (!activeObject()) { toast("Create or select an ROI or baseline mask before editing."); return; }
  if (tool === "component_erase") {
    if (state.workbenchActive) window.CardioFatWorkbench.removeComponent(point);
    else toast("Mở bản chỉnh mask trước khi xóa vùng liên thông.");
    render(); return;
  }
  if (tool === "polygon" || tool === "polygon_erase") { state.polygon.push(point); render(); return; }
  if (readOnly) return;
  pushUndo(); state.drawing = true; state.lastPoint = point; target.setPointerCapture(event.pointerId);
  paintDisk(point, tool === "erase" ? 0 : 1); render();
});
target.addEventListener("pointermove", (event) => {
  if ($("toolSelect").value === "probe" && state.seriesId && !state.loadingSeries && !state.importing && !state.savingMask && !state.wlStart && !state.panStart && !state.drawing) {
    scheduleHUProbe(event, target); return;
  }
  cancelHUProbe();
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
  if (readOnly || !state.drawing) return;
  const point = pointFromEvent(event, target), previous = state.lastPoint;
  const dx = point[0] - previous[0], dy = point[1] - previous[1], steps = Math.max(1, Math.ceil(Math.hypot(dx, dy) / 2));
  const value = $("toolSelect").value === "erase" ? 0 : 1;
  for (let i = 1; i <= steps; i++) paintDisk([Math.round(previous[0] + dx * i / steps), Math.round(previous[1] + dy * i / steps)], value);
  state.lastPoint = point; render();
});
function finishPointer() { state.drawing = false; state.lastPoint = null; state.panStart = null; state.wlStart = null; }
target.addEventListener("pointerup", finishPointer); target.addEventListener("pointercancel", finishPointer);
target.addEventListener("pointerleave", () => {
  cancelHUProbe();
  if ($("toolSelect").value === "probe") $("probeReadout").textContent = "Đo HU: rê chuột trên ảnh CT để đọc giá trị.";
});
target.addEventListener("contextmenu", (event) => event.preventDefault());
target.addEventListener("dblclick", event => {
  if (readOnly || state.savingMask || !activeObject()) return;
  const tool = $("toolSelect").value;
  if (["polygon", "polygon_erase"].includes(tool) && state.polygon.length >= 3) {
    event.preventDefault(); fillPolygon(state.polygon, tool === "polygon_erase" ? 0 : 1);
  }
});
target.addEventListener("wheel", (event) => {
  if (!state.seriesId) return;
  event.preventDefault();
  if (event.ctrlKey) {
    const rect = target.getBoundingClientRect(), factor = event.deltaY < 0 ? 1.12 : 1 / 1.12;
    const before = state.scale, next = Math.max(0.5, Math.min(5, before * factor));
    const imageX = (event.clientX - rect.left) / rect.width, imageY = (event.clientY - rect.top) / rect.height;
    state.scale = next; $("zoom").value = String(Math.round(next * 100));
    $("zoomLabel").textContent = String(Math.round(next * 100)) + "%"; applyCanvasSize();
    const after = target.getBoundingClientRect();
    state.panX += event.clientX - (after.left + imageX * after.width);
    state.panY += event.clientY - (after.top + imageY * after.height);
    applyCanvasSize();
    return;
  }
  if (state.dirty && !state.workbenchActive) { toast("Save mask edits before changing slices."); return; }
  if (state.workbenchActive) window.CardioFatWorkbench.stash();
  const now = performance.now(); if (now - state.lastWheelAt < 80) return;
  state.lastWheelAt = now; state.z = Math.max(0, Math.min(state.depth - 1, state.z + (event.deltaY < 0 ? 1 : -1)));
  $("sliceSlider").value = String(state.z); loadObjectMask().then(render);
}, {passive: false});
}
bindViewerInteractions(canvas);
bindViewerInteractions(referenceCanvas, true);
function navigateViewerKey(event) {
  if(event.ctrlKey||event.metaKey||event.altKey)return;
  if (!state.seriesId || ["INPUT", "SELECT", "TEXTAREA"].includes(event.target.tagName)) return;
  let next = state.z;
  if (event.key === "ArrowUp") next++;
  else if (event.key === "ArrowDown") next--;
  else if (event.key === "Home") next = 0;
  else if (event.key === "End") next = state.depth - 1;
  else return;
  event.preventDefault();
  if (state.dirty && !state.workbenchActive) { toast("Save mask edits before changing slices."); return; }
  if (state.workbenchActive) window.CardioFatWorkbench.stash();
  state.z = Math.max(0, Math.min(state.depth - 1, next));
  $("sliceSlider").value = String(state.z); loadObjectMask().then(render);
}
shell.addEventListener("keydown", navigateViewerKey);
referenceShell.addEventListener("keydown", navigateViewerKey);
$("comparisonMode").addEventListener("change", () => {
  if (state.dirty && !state.workbenchActive && $("comparisonMode").value === "compare") {
    $("comparisonMode").value = state.comparisonMode;
    return toast("Lưu revision của mask đang chỉnh trước khi quay về so sánh CT + AI.");
  }
  state.comparisonMode = $("comparisonMode").value;
  if (state.comparisonMode === "compare") $("toolSelect").value = "probe";
  state.polygon = []; state.drawing = false; state.lastPoint = null;
  state.panX = 0; state.panY = 0;
  syncWorkflow(); applyCanvasSize();
});
if (typeof ResizeObserver !== "undefined") {
  const resize = new ResizeObserver(applyCanvasSize);
  resize.observe(shell); resize.observe(referenceShell);
}
$("toolSelect").addEventListener("change", () => {
  state.polygon = [];
  if (!state.workbenchActive && ["brush", "erase", "polygon", "polygon_erase"].includes($("toolSelect").value)) {
    state.comparisonMode = "overlay"; $("comparisonMode").value = "overlay";
    state.panX = 0; state.panY = 0; render();
  }
});
$("sliceSlider").addEventListener("input", async () => {
  if (state.dirty && !state.workbenchActive) { $("sliceSlider").value = String(state.z); toast("Save mask edits before changing slices."); return; }
  if (state.workbenchActive) window.CardioFatWorkbench.stash();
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
 $("resetWL").addEventListener("click", () => { $("windowLevel").value = "50"; $("windowWidth").value = "350"; render(); });
for (const id of ["opacity", "showROI", "showSeg", "showAI", "applyWindow"]) $(id).addEventListener("change", render);
$("opacity").addEventListener("input", render);
$("applyWindow").addEventListener("click", render);
$("undoButton").addEventListener("click", () => { if (state.undo.length) { if(state.workbenchActive)window.CardioFatWorkbench.tools.add("undo"); state.redo.push(state.mask.slice()); state.mask = state.undo.pop(); state.dirty = true; render(); } });
$("redoButton").addEventListener("click", () => { if (state.redo.length) { if(state.workbenchActive)window.CardioFatWorkbench.tools.add("redo"); state.undo.push(state.mask.slice()); state.mask = state.redo.pop(); state.dirty = true; render(); } });
$("clearEditButton").addEventListener("click", () => {
  if (!activeObject() || !state.mask) return;
  if(state.workbenchActive)window.CardioFatWorkbench.tools.add("clear_slice");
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
function importReportText(details) {
  const count = value => Number.isFinite(Number(value)) ? Number(value).toLocaleString("vi-VN") : "—";
  let text = `Đã nhận ${count(details.uploaded_file_count)} file · Hợp lệ ${count(details.valid_file_count || 0)} · Không nạp ${count(details.rejected_file_count || 0)}.`;
  const labels = {
    VOLUME_SIZE_LIMIT: "Bộ ảnh vượt giới hạn voxel của ứng dụng",
    INVALID_INSTANCE_UID: "UID DICOM không hợp lệ", MISSING_INSTANCE_UID: "Thiếu UID DICOM",
    NON_DICOM_FILES_SKIPPED: "File không đọc được như DICOM",
    IRREGULAR_SLICE_SPACING: "Khoảng cách lát cắt không đều",
    DUPLICATE_SOP_INSTANCE_UID: "Trùng DICOM instance", SERIES_LOAD_FAILED: "Không nạp hoặc giải mã được bộ ảnh",
  };
  for (const [code, number] of Object.entries(details.issue_counts || {})) {
    text += ` ${labels[code] || code}: ${count(number)}.`;
  }
  for (const item of details.series_results || []) {
    if (item.issue_codes?.includes("VOLUME_SIZE_LIMIT")) {
      text += ` Bộ ảnh ${count(item.instance_count)} lát có ${count(item.volume_voxel_count)} voxel; giới hạn hiện tại ${count(item.max_volume_voxels ?? details.max_volume_voxels)} voxel. Đây là giới hạn tài nguyên, không phải kết luận DICOM hỏng.`;
    }
  }
  return text;
}
function uploadFolder(files) {
  return new Promise((resolve, reject) => {
    const body = new FormData(); for (const file of files) body.append("files", file, "instance");
    const xhr = new XMLHttpRequest(); xhr.open("POST", "/api/v1/studies/import");
    xhr.upload.onprogress = (event) => {
      if (event.lengthComputable) {
        $("uploadProgress").hidden = false;
        $("uploadProgress").value = Math.round(100 * event.loaded / event.total);
        $("importStatus").textContent = "Đang nạp file: " + $("uploadProgress").value + "%";
      }
    };
    xhr.onload = () => {
      let data = {}; try { data = JSON.parse(xhr.responseText); } catch (_) { /* sanitized response */ }
      if (xhr.status >= 200 && xhr.status < 300) resolve(data);
      else reject(Object.assign(new Error(data.error || "Import failed (" + xhr.status + ")"), {details: data.details || {}}));
    };
    xhr.onerror = () => reject(new Error("Local import connection failed"));
    xhr.upload.onload = () => { $("importStatus").textContent = "Đã nhận file; đang kiểm tra DICOM, geometry và giải mã pixel…"; };
    xhr.send(body);
  });
}
$("importButton").addEventListener("click", async () => {
  if (state.importing || state.aiBusy || state.loadingSeries || state.dirty ||
      state.aiInferences.some((item) => ["PENDING", "RUNNING"].includes(item.status))) return;
  const files = state.uploadFiles; if (!files.length) return toast("Choose a folder or files first.");
  state.importing = true; syncWorkflow();
  $("importButton").disabled = true; $("uploadProgress").hidden = false;
  $("uploadProgress").value = 0; $("importStatus").textContent = "Đang chuẩn bị nạp CT…";
  try {
    const result = await uploadFolder(files);
    $("importStatus").textContent = importReportText(result);
    $("geometryStatus").textContent = `Đã nạp ${result.valid_series_count} bộ ảnh hợp lệ · ${result.rejected_file_count} file không nạp.`;
    await refreshStudies();
    state.importing = false;
    if (result.series.length === 1) await loadSeries(result.series[0].id);
    else if (result.series.length > 1) toast("Có nhiều bộ ảnh hợp lệ. Chọn bộ ảnh cần xem trong Ca CT đã nạp.");
    else toast("Không có bộ ảnh CT hợp lệ. Xem chi tiết ở trạng thái nạp.");
  } catch (error) {
    const details = error.details || {};
    $("importStatus").textContent = details.uploaded_file_count !== undefined
      ? importReportText(details)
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
    showAIProgress(item);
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
    if (window.CardioFatWorkbench) await window.CardioFatWorkbench.refreshSources();
    if (result.status === "COMPLETED") {
      const m = result.metadata;
      $("aiStatus").textContent = `Completed ? ${m.model_name} ${m.model_version} ? ${m.review_status}`;
      $("aiSummary").textContent = `${m.segmentation_type || "UNSPECIFIED"} • ${m.voxel_count} voxels • ${Number(m.volume_ml).toFixed(4)} mL • EXPERIMENTAL / PENDING REVIEW${aiTimingSummary(m)}`;
      $("exportAIButton").disabled = false;
    } else { $("aiStatus").textContent = result.metadata.error_message || "Inference failed."; }
    await render();
  } catch (error) { state.aiError = error.message; $("aiStatus").textContent = error.message; toast(error.message); }
  finally { state.aiBusy = false; await refreshModels(); syncWorkflow(); }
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
async function build3DPreview() {
  if (window.CardioFatWorkbench?.view === "2d") await window.CardioFatWorkbench.setView("both", false);
  if (window.CardioFatWorkbench?.active) return window.CardioFatWorkbench.buildScene();
  if (window.CardioFatWorkbench && !state.aiInferences.some(item => item.id === state.aiInferenceId && item.status === "COMPLETED")) return window.CardioFatWorkbench.buildScene(true);
  const selected = state.aiInferences.find(item => item.id === state.aiInferenceId);
  if (!state.seriesId || selected?.status !== 'COMPLETED' || state.sceneLoading) return;
  const key = `${state.seriesId}|${state.aiInferenceId}`, token = ++state.sceneRequestToken;
  state.sceneLoading = true; state.sceneKey = key; $("scene3DPanel").hidden = false;
  $("scene3DStatus").textContent = "Đang dựng preview từ mask và geometry gốc…"; syncWorkflow();
  try {
    const params = new URLSearchParams({inference_id: state.aiInferenceId, slice_index: state.z,
      window_level: $("windowLevel").value, window_width: $("windowWidth").value});
    const scene = await json(`/series/${idPath(state.seriesId)}/scene3d?${params}`);
    if (token !== state.sceneRequestToken || key !== `${state.seriesId}|${state.aiInferenceId}`) return;
    if (!scene3DRenderer) scene3DRenderer = new window.CardioFatScene3D($("scene3DCanvas"));
    scene3DRenderer.load(scene); state.sceneKey = key;
    state.sceneReference = {z: Number(params.get("slice_index")), level: params.get("window_level"), width: params.get("window_width")};
    scene3DRenderer.showCT = $("show3DCT").checked; scene3DRenderer.showFat = $("show3DFat").checked;
    scene3DRenderer.opacity = Number($("opacity3D").value) / 100;
    scene3DRenderer.ctOpacity = Number($("opacity3DCT").value) / 100; scene3DRenderer.draw();
    $("scene3DStatus").textContent = `${scene.mesh.empty ? "Mask rỗng: không có bề mặt mỡ." : `${scene.mesh.faces.toLocaleString('vi-VN')} tam giác hiển thị.`} ${scene.warnings.join(' ')}`;
  } catch (error) {
    if (token === state.sceneRequestToken) {
      $("scene3DStatus").textContent = error.message; if (scene3DRenderer) scene3DRenderer.clear();
    }
  }
  finally {state.sceneLoading = false; syncWorkflow();}
}
$("build3DButton").addEventListener("click", build3DPreview);
$("refresh3DButton").addEventListener("click", build3DPreview);
$("close3DButton").addEventListener("click", () => {state.sceneRequestToken++; $("scene3DPanel").hidden = true; if (scene3DRenderer) scene3DRenderer.clear(); state.sceneKey = null; state.sceneReference = null;});
$("reset3DButton").addEventListener("click", () => {if (scene3DRenderer) scene3DRenderer.reset();});
$("fit3DMask").addEventListener("click", () => {if (scene3DRenderer) scene3DRenderer.fit("mask");});
$("fit3DCT").addEventListener("click", () => {if (scene3DRenderer) scene3DRenderer.fit("volume");});
for (const button of document.querySelectorAll("[data-scene-view]")) button.addEventListener("click", () => {
  if (scene3DRenderer) scene3DRenderer.setView(button.dataset.sceneView);
});
for (const id of ["show3DFat", "show3DCT", "opacity3D", "opacity3DCT"]) $(id).addEventListener("input", () => {
  if (!scene3DRenderer) return;
  scene3DRenderer.showFat = $("show3DFat").checked; scene3DRenderer.showCT = $("show3DCT").checked;
  scene3DRenderer.opacity = Number($("opacity3D").value) / 100;
  scene3DRenderer.ctOpacity = Number($("opacity3DCT").value) / 100; scene3DRenderer.draw();
});

$("newROIButton").addEventListener("click", async () => {
  if (window.CardioFatWorkbench) return window.CardioFatWorkbench.start("empty_roi");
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
  if (window.CardioFatWorkbench) return window.CardioFatWorkbench.preview(true, true);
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
  if (window.CardioFatWorkbench) return window.CardioFatWorkbench.startBaseline();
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
