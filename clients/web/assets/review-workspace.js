"use strict";

// One editing controller over the existing viewer and the shared Python API.
// No HU conversion or physical-volume arithmetic is performed in this client.
function removeConnected2D(mask, width, height, x, y) {
  const first = y * width + x;
  if (!mask[first]) return 0;
  const queue = new Int32Array(mask.length); let head = 0, tail = 1;
  queue[0] = first; mask[first] = 0;
  while (head < tail) {
    const index = queue[head++], row = Math.floor(index / width), col = index % width;
    const neighbors = [col > 0 ? index - 1 : -1, col + 1 < width ? index + 1 : -1,
      row > 0 ? index - width : -1, row + 1 < height ? index + width : -1];
    for (const next of neighbors) if (next >= 0 && mask[next]) {mask[next] = 0; queue[tail++] = next;}
  }
  return tail;
}
function equalMask2D(a, b) {return a?.length === b?.length && a.every((value, index) => value === b[index]);}
function sliceFromPackedVolume(packed, width, height, z) {
  const result = new Uint8Array(width * height), offset = result.length * z;
  for (let i = 0; i < result.length; i++) result[i] = (packed[(offset + i) >> 3] >> ((offset + i) & 7)) & 1;
  return result;
}
const reviewTargetNames={ROI:"ROI · vùng quan tâm",EAT_CANDIDATE:"Mask EAT thử nghiệm",MASK_CANDIDATE:"Mask thử nghiệm"};
const reviewSourceNames={ai:"AI gốc",roi:"ROI đã lưu",segmentation:"Baseline đã lưu",saved:"Bản chỉnh đã lưu",empty_roi:"ROI thủ công",threshold:"Lọc HU trong ROI"};

const ReviewWorkspace = {
  active: false, busy: false, version: 0, generation: 0, source: null, packed: null,
  patches: new Map(), history: new Map(), sourcePlanes: new Map(), tools: new Set(),
  previewResult: null, previewPayload: null, saved: [], view: "2d", sceneVersion: null, metadataDirty: false, reportReadOnly:false,
  geometry() {
    return Object.fromEntries(["dimensions_xyz", "spacing_xyz_mm", "origin_lps_mm", "direction_lps"]
      .map(key => [key, [...state.geometry[key]]]));
  },
  reviewFields() {
    return {anatomy:$("reportAnatomy").value||"NOT_ASSESSED",coverage:$("reportCoverage").value||"NOT_ASSESSED",
      artifacts:$("reportArtifacts").value||"NOT_ASSESSED",note:$("reportNote").value||""};
  },
  setReviewFields(review = {}) {
    for (const [key,id] of [["anatomy","reportAnatomy"],["coverage","reportCoverage"],["artifacts","reportArtifacts"]]) $(id).value=review[key]||"NOT_ASSESSED";
    $("reportNote").value=review.note||"";
  },
  payload(includeEdits = true) {
    return {...this.source, geometry: this.geometry(), reason: $("draftReason").value, report_review:this.reviewFields(),
      tools: [...this.tools], slices: includeEdits ? [...this.patches].sort((a,b) => a[0]-b[0])
        .map(([z, bits]) => ({z_index: z, packed_bits_base64: packBits(bits)})) : []};
  },
  original(z) {
    if (!this.sourcePlanes.has(z)) {
      this.sourcePlanes.set(z, sliceFromPackedVolume(this.packed, state.width, state.height, z));
      if (this.sourcePlanes.size > 8) this.sourcePlanes.delete(this.sourcePlanes.keys().next().value);
    }
    return this.sourcePlanes.get(z);
  },
  invalidate() {
    this.version++; this.previewResult = null; this.previewPayload = null;
    $("reportAcknowledge").checked = false;
    $("draftVolume").textContent = "—";
    $("draftMeasureStatus").textContent = "Mask đã thay đổi · cần tính lại";
    if (!$("reportPreviewPanel").hidden) {
      $("reportNarrative").replaceChildren();
      $("reportSaveStatus").textContent="Bản nháp đã thay đổi. Đóng cửa sổ và tạo lại báo cáo trước khi lưu.";
    }
  },
  stash() {
    if (!this.active || !state.mask || !this.packed) return;
    const z = this.loadedZ;
    if (!Number.isInteger(z)) return;
    const previous = this.patches.get(z) || this.original(z);
    if (!equalMask2D(previous, state.mask)) {
      if (equalMask2D(this.original(z), state.mask)) this.patches.delete(z);
      else this.patches.set(z, state.mask.slice());
      this.invalidate();
    }
    this.history.set(z, {undo: state.undo, redo: state.redo});
    state.dirty = this.metadataDirty || this.patches.size > 0 || this.source.source_type === "empty_roi" || this.source.source_type === "threshold";
  },
  loadSlice() {
    const z = state.z;
    state.mask = (this.patches.get(z) || this.original(z)).slice();
    const history = this.history.get(z) || {undo: [], redo: []};
    state.undo = history.undo; state.redo = history.redo; this.loadedZ = z;
    return Promise.resolve();
  },
  async onSeriesLoaded() {
    this.generation++; this.active = false; state.workbenchActive = false;
    this.source = null; this.packed = null; this.patches.clear(); this.history.clear();
    this.sourcePlanes.clear(); this.previewResult = null; this.previewPayload = null;
    this.tools.clear(); this.loadedZ = null; this.sceneVersion = null;
    this.closeReport(); this.setView("2d", false);
    $("draftVolume").textContent = "—"; $("draftMeasureStatus").textContent = "Chưa tính · đơn vị mL";
    await this.refreshSources(); this.sync();
  },
  async refreshSources() {
    const series = state.seriesId, generation = this.generation;
    const select = $("draftSourceSelect"), previous = select.value;
    select.replaceChildren(new Option("ROI mới · vẽ thủ công", "empty_roi"));
    for (const [index, item] of state.aiInferences.entries()) if (item.status === "COMPLETED") {
      select.add(new Option(`Bản sao AI gốc #${index+1}`, `ai:${item.id}`));
    }
    for (const [kind, id, label] of [["roi","roiSelect","ROI"],["segmentation","segSelect","Baseline"]]) {
      for (const item of $(id).options) if (item.value) select.add(new Option(`${label} · ${item.textContent}`, `${kind}:${item.value}`));
    }
    try {
      const result = await json(`/series/${idPath(series)}/workbench/results`);
      if (series !== state.seriesId || generation !== this.generation) return;
      this.saved = result.items;
      const latest = result.items.filter(item => !result.items.some(child => child.parent_id === item.id));
      latest.forEach((item,index) => select.add(new Option(`Bản đã lưu ${index+1} · rev ${item.revision} · ${item.report.target}`, `saved:${item.id}`)));
    } catch (_) {this.saved = [];}
    const reports=$("savedReportSelect");reports.replaceChildren(new Option("Chọn báo cáo đã lưu", ""));
    for (const item of this.saved) reports.add(new Option(`rev ${item.revision} · ${reviewTargetNames[item.report.target]||item.report.target} · ${importTimeLabel(item.created_at)}`,item.id));
    if ([...select.options].some(item => item.value === previous)) select.value = previous;
    else if (state.aiInferenceId && state.aiInferences.some(item => item.id === state.aiInferenceId && item.status === "COMPLETED")) select.value = `ai:${state.aiInferenceId}`;
  },
  async start(kind, identifier = null, revision = 0, extra = {}, preserve = null) {
    if (!state.seriesId || this.busy || state.loadingSeries || state.importing) return;
    if (this.active) this.stash();
    if (state.dirty && !preserve && !window.confirm("Đóng bản chỉnh chưa lưu và mở nguồn mask khác?")) return;
    const source = {source_type: kind, source_id: identifier, expected_revision: revision, ...extra};
    const generation = ++this.generation, series = state.seriesId;
    this.busy = true; state.savingMask = true; syncWorkflow();
    try {
      const previousReview=kind==="saved" ? this.saved.find(item=>item.id===identifier)?.report.report_review : {};
      const body = {...source, geometry: this.geometry(), slices: [], reason: $("draftReason").value, tools: [],report_review:previousReview||{}};
      const result = await json(`/series/${idPath(series)}/workbench/source`, {method:"POST", headers:{"Content-Type":"application/json"}, body:JSON.stringify(body)});
      if (generation !== this.generation || series !== state.seriesId) return;
      this.source = source;
      this.target = result.report.target; this.metadataDirty = false;
      this.setReviewFields(result.report.report_review);
      this.closeReport(); this.sceneVersion=null;state.sceneReference=null;
      if(scene3DRenderer)scene3DRenderer.clear();
      const sourceValue=kind==="empty_roi"?"empty_roi":`${kind}:${identifier}`;
      if([...$("draftSourceSelect").options].some(option=>option.value===sourceValue))$("draftSourceSelect").value=sourceValue;
      this.packed = Uint8Array.from(atob(result.packed_bits_zyx_base64), c => c.charCodeAt(0));
      this.patches.clear(); this.history.clear(); this.sourcePlanes.clear(); this.tools.clear();
      this.loadedZ = null; this.active = true; state.workbenchActive = true;
      state.objectType = result.report.target === "ROI" ? "roi" : "segmentation";
      this.invalidate(); await this.loadSlice();
      $("draftVolume").textContent=`${result.report.volume_ml.toLocaleString("vi-VN",{maximumFractionDigits:3})} mL`;
      $("draftMeasureStatus").textContent="Đã đo nguồn trên grid CT · chưa xem báo cáo nháp";
      if (preserve) {state.mask = preserve; this.stash();}
      state.dirty = this.patches.size > 0 || ["empty_roi","threshold"].includes(kind);
      $("draftMeasureLabel").textContent = result.report.target === "ROI" ? "Thể tích ROI · không phải EAT" : "Thể tích mask đang chỉnh";
      $("draftStatus").textContent = `${reviewTargetNames[result.report.target]} · nguồn ${reviewSourceNames[kind]} · bản chỉnh chưa lưu`;
      state.comparisonMode = this.view === "both" ? "overlay" : "compare";
      $("comparisonMode").value = state.comparisonMode; state.panX = 0; state.panY = 0;
      await render();
    } catch (error) {toast(error.message);return false;}
    finally {this.busy = false; state.savingMask = false; syncWorkflow();}
    if(this.active&&this.view!=="2d")await this.buildScene();
    return generation===this.generation&&series===state.seriesId&&this.active;
  },
  async openSelected() {
    const [kind, identifier] = $("draftSourceSelect").value.split(":");
    let revision = 0;
    if (kind === "saved") revision = this.saved.find(item => item.id === identifier)?.revision || 0;
    if (["roi","segmentation"].includes(kind)) {
      revision = (await json(`/${kind === "roi" ? "roi" : "segmentations"}/${idPath(identifier)}`)).revision;
    }
    return this.start(kind, identifier || null, revision);
  },
  async adoptLegacy() {
    if (this.active) return;
    const kind = state.objectType, identifier = activeObject();
    if (!identifier) return this.openSelected();
    const preserve = state.dirty && state.mask ? state.mask.slice() : null;
    return this.start(kind, identifier, activeRevision(), {}, preserve);
  },
  async startBaseline() {
    const savedROI=this.active && this.source.source_type==="saved" && this.target==="ROI";
    const roiId=savedROI ? this.source.source_id : state.roiId;
    if (!roiId) return toast("Chọn ROI đã lưu để tạo baseline thử nghiệm.");
    if (this.active && state.dirty) return toast("Lưu hoặc đóng bản nháp đang chỉnh trước khi mở baseline.");
    const lower = Number($("lowerHU").value), upper = Number($("upperHU").value);
    if ($("lowerHU").value === "" || $("upperHU").value === "" || !Number.isFinite(lower) || !Number.isFinite(upper) || lower > upper) return toast("Cung cấp đầy đủ Lower/Upper HU hợp lệ; không có ngưỡng mặc định.");
    const revision=savedROI ? this.source.expected_revision : (await json(`/roi/${idPath(roiId)}`)).revision;
    return this.start("threshold", roiId, revision, {threshold:{roi_id:roiId,lower_hu:lower,upper_hu:upper,postprocessing:$("postprocessing").value,iterations:1}});
  },
  async preview(showReport = false, adopt = false) {
    if (!this.active && adopt) await this.adoptLegacy();
    if (!this.active || this.busy) return;
    this.stash();
    const version = this.version, generation = this.generation, series = state.seriesId, payload = this.payload();
    this.busy = true; state.savingMask = true; syncWorkflow();
    try {
      const result = await json(`/series/${idPath(series)}/workbench/preview`, {method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(payload)});
      if (version !== this.version || generation !== this.generation || series !== state.seriesId) return;
      this.previewResult = result; this.previewPayload = payload;
      $("draftVolume").textContent = `${result.report.volume_ml.toLocaleString("vi-VN",{maximumFractionDigits:3})} mL`;
      $("draftMeasureStatus").textContent = `${result.report.voxel_count.toLocaleString("vi-VN")} voxel · geometry khớp CT · chưa lưu`;
      if (showReport) this.showReport(result.report);
    } catch (error) {toast(error.message);}
    finally {this.busy = false; state.savingMask = false; syncWorkflow();}
  },
  showReport(report, saved = null) {
    this.reportReadOnly=Boolean(saved);
    $("reportPreviewTitle").textContent=saved ? `Báo cáo đã lưu · revision ${saved.revision}` : "Báo cáo bản nháp · chờ review";
    $("reportPreviewEyebrow").textContent=saved ? "BẢN ĐÃ LƯU · CHỈ ĐỌC" : "PREVIEW · CHƯA GHI DB";
    const fields = $("reportPreviewFields"); fields.replaceChildren();
    const labels = [["Ca / bộ ảnh",`${caseDisplayName(report.case_id)} · ${state.depth} lát`],
      ["Đối tượng",reviewTargetNames[report.target]],["Nguồn",`${reviewSourceNames[report.source_type]} · ${report.source_revision ? `rev ${report.source_revision}` : "bản gốc"}`],
      ["Model / thuật toán",report.provenance.model_name ? `${report.provenance.model_name} ${report.provenance.model_version||""}` : report.provenance.algorithm_name || "Thủ công / bản lưu"],
      ["Thể tích",`${report.volume_ml.toLocaleString("vi-VN",{maximumFractionDigits:4})} mL`],
      ["Thể tích nguồn",`${report.source_volume_ml.toLocaleString("vi-VN",{maximumFractionDigits:4})} mL`],
      ["Thay đổi",`${report.volume_change_ml.toLocaleString("vi-VN",{maximumFractionDigits:4})} mL`],
      ["Voxel thêm / xóa",`${report.added_voxels.toLocaleString("vi-VN")} / ${report.removed_voxels.toLocaleString("vi-VN")}`],
      ["Lát đã thay đổi",report.modified_slices.map(z=>z+1).join(", ") || "Không thay đổi so với nguồn"],
      ["Geometry",`${report.geometry.dimensions_xyz.join(" × ")} · spacing ${report.geometry.spacing_xyz_mm.map(v=>v.toFixed(4)).join(" × ")} mm`],
      ["Trạng thái",`${report.workflow_status} · ${report.expert_status} · ${report.clinical_status}`]];
    for (const [name,value] of labels) {const row=document.createElement("div"), dt=document.createElement("dt"), dd=document.createElement("dd");dt.textContent=name;dd.textContent=value;row.append(dt,dd);fields.append(row);}
    const warnings=$("reportPreviewWarnings"); warnings.replaceChildren();
    for (const text of report.warnings) {const li=document.createElement("li");li.textContent=text;warnings.append(li);}
    const narrative=$("reportNarrative");narrative.replaceChildren();
    for (const section of report.narrative?.sections||[]) {
      const block=document.createElement("section"),heading=document.createElement("h3"),text=document.createElement("p");
      heading.textContent=section.title;text.textContent=section.text;block.append(heading,text);narrative.append(block);
    }
    const review=report.report_review||{};
    const statuses={NOT_ASSESSED:"Chưa kiểm tra",CHECKED:"Đã xem theo tự khai",NEEDS_REVISION:"Cần chỉnh / xem lại"};
    $("reportReviewSummary").textContent=`Giải phẫu: ${statuses[review.anatomy]||statuses.NOT_ASSESSED} · Phạm vi CT: ${statuses[review.coverage]||statuses.NOT_ASSESSED} · Artifact: ${statuses[review.artifacts]||statuses.NOT_ASSESSED}. Checklist không xác nhận Ground Truth hoặc clinical validation.`;
    $("reportNotePreview").textContent=review.note||"Chưa có ghi chú. Có thể đóng preview để bổ sung trong mục Checklist & ghi chú báo cáo.";
    $("reportAcknowledge").checked=false; $("reportSaveStatus").textContent=saved ? "Bản đã lưu · nội dung cố định theo revision; không xác nhận chuyên môn" : "Chưa lưu vào DB";
    $("reportPreviewPanel").hidden=false; $("closeReportButton").focus(); this.sync();
  },
  closeReport() {$("reportPreviewPanel").hidden=true; $("reportAcknowledge").checked=false;this.reportReadOnly=false;},
  async save() {
    this.stash();
    if (!this.previewResult || !this.previewPayload || this.busy || this.reportReadOnly || !$("reportAcknowledge").checked) return;
    const payload = {...this.previewPayload,preview_token:this.previewResult.preview_token,acknowledged:true};
    this.busy=true; state.savingMask=true; this.sync();
    try {
      const result=await json(`/series/${idPath(state.seriesId)}/workbench/save`,{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(payload)});
      $("reportSaveStatus").textContent=`Đã lưu revision ${result.revision} · DRAFT`;
      this.closeReport(); state.dirty=false; this.active=false; state.workbenchActive=false;
      this.busy=false; state.savingMask=false;
      await this.refreshSources(); $("draftSourceSelect").value=`saved:${result.id}`;
      await this.start("saved",result.id,result.revision);
      $("draftStatus").textContent=`Đã lưu revision ${result.revision} · mở lại bản sao để chỉnh tiếp`;
      toast(`Đã lưu mask và báo cáo revision ${result.revision}. Chưa xác nhận chuyên môn.`);
    } catch(error) {$("reportSaveStatus").textContent=error.message;toast(error.message);}
    finally {this.busy=false;state.savingMask=false;syncWorkflow();}
  },
  discard() {
    if (this.busy || !this.active) return;
    this.stash();
    if (state.dirty && !window.confirm("Đóng bản nháp chưa lưu? Mask gốc vẫn giữ nguyên.")) return;
    this.generation++; this.active=false;state.workbenchActive=false;state.dirty=false;
    this.patches.clear(); this.history.clear();this.sourcePlanes.clear();this.packed=null;
    this.previewResult=null;this.previewPayload=null;this.closeReport();
    $("draftStatus").textContent="Đã đóng bản nháp · không lưu";
    $("draftVolume").textContent="—";
    loadObjectMask().then(render);
  },
  removeComponent([x,y]) {
    if (!this.active || this.busy || !state.mask[y*state.width+x]) return;
    pushUndo(); const count=removeConnected2D(state.mask,state.width,state.height,x,y);
    this.tools.add("component_erase"); state.dirty=true;
    toast(`Đã xóa ${count.toLocaleString("vi-VN")} voxel liên thông trên lát ${state.z+1}. Có thể Undo.`);
  },
  async setView(view, build = true) {
    this.view=view; $("imageWorkspace").dataset.view=view;
    for (const button of document.querySelectorAll("[data-workspace-view]")) button.setAttribute("aria-pressed",String(button.dataset.workspaceView===view));
    if (view==="both") {state.comparisonMode="overlay";$("comparisonMode").value="overlay";syncWorkflow();}
    $("scene3DPanel").hidden=view==="2d";
    applyCanvasSize();
    if (view!=="2d" && build && state.seriesId) {
      if (this.active) await this.buildScene();
      else if (state.aiInferences.some(item=>item.id===state.aiInferenceId&&item.status==="COMPLETED")) await build3DPreview();
      else await this.buildScene(true);
    }
  },
  async buildScene(empty = false) {
    if (this.busy || !state.seriesId) return;
    if (this.active) this.stash();
    const generation=this.generation,version=this.version,series=state.seriesId;
    const payload=empty ? {source_type:"empty_roi",source_id:null,expected_revision:0,geometry:this.geometry(),slices:[],tools:[],reason:"TECHNICAL_REVIEW"} : this.payload();
    this.busy=true;state.savingMask=true;syncWorkflow();$("scene3DPanel").hidden=false;
    $("scene3DStatus").textContent="Đang dựng preview từ mask hiện tại · chưa ghi DB…";
    try {
      const params=new URLSearchParams({slice_index:state.z,window_level:$("windowLevel").value,window_width:$("windowWidth").value});
      const result=await json(`/series/${idPath(series)}/workbench/scene3d?${params}`,{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(payload)});
      if (generation!==this.generation||version!==this.version||series!==state.seriesId) return;
      if (!scene3DRenderer) scene3DRenderer=new window.CardioFatScene3D($("scene3DCanvas"));
      scene3DRenderer.load(result);scene3DRenderer.opacity=Number($("opacity3D").value)/100;
      scene3DRenderer.ctOpacity=Number($("opacity3DCT").value)/100;
      scene3DRenderer.showFat=$("show3DFat").checked;scene3DRenderer.showCT=$("show3DCT").checked;scene3DRenderer.draw();
      state.sceneKey=`${state.seriesId}|${state.aiInferenceId}`;
      state.sceneReference={z:Number(params.get("slice_index")),level:params.get("window_level"),width:params.get("window_width")};
      this.sceneVersion=version;
      $("scene3DStatus").textContent=result.mesh.empty ? "Mask rỗng: chỉ hiển thị CT tham chiếu." : `Preview mask ${result.review_target} · chưa xác nhận chuyên môn · ${result.mesh.faces.toLocaleString("vi-VN")} tam giác`;
    } catch(error) {$("scene3DStatus").textContent=error.message;if(scene3DRenderer)scene3DRenderer.clear();}
    finally {this.busy=false;state.savingMask=false;syncWorkflow();}
  },
  sync() {
    const unavailable=!state.seriesId||this.busy||state.savingMask||state.loadingSeries||state.importing||state.aiBusy;
    for (const id of ["openDraftButton","newROIButton","draftSourceSelect"]) $(id).disabled=Boolean(unavailable);
    $("editAICopyButton").disabled=Boolean(unavailable||!state.aiInferences.some(item=>item.id===state.aiInferenceId&&item.status==="COMPLETED"));
    $("draftAIReportButton").disabled=Boolean(unavailable||!state.aiInferences.some(item=>item.id===state.aiInferenceId&&item.status==="COMPLETED"));
    for (const id of ["calculateDraftButton","previewReportButton","discardDraftButton"]) $(id).disabled=Boolean(unavailable||!this.active);
    $("confirmReportSave").disabled=Boolean(unavailable||this.reportReadOnly||!this.previewResult||!$("reportAcknowledge").checked);
    $("reportAcknowledge").disabled=this.reportReadOnly;
    $("viewSavedReportButton").disabled=Boolean(unavailable||!$("savedReportSelect").value);
    $("savedReportSelect").disabled=Boolean(unavailable);
    $("closeReportButton").disabled=this.busy;
    $("draftReason").disabled=this.busy;
    for (const id of ["reportAnatomy","reportCoverage","reportArtifacts","reportNote"]) $(id).disabled=Boolean(this.busy||!this.active);
    if (this.active) {
      $("saveMaskButton").disabled=Boolean(unavailable);
      for (const id of ["roiSelect","segSelect","editTarget","aiResultSelect","exportButton"]) $(id).disabled=true;
      $("runAIButton").disabled=true;
      for (const button of document.querySelectorAll("[data-review]")) button.disabled=true;
      $("comparisonStatus").textContent=this.busy ? "Đang xử lý bản nháp…" : `${this.patches.size} lát đã chỉnh · ${state.dirty ? "chưa lưu" : "nguồn đã lưu"}`;
      $("workflowHint").textContent=this.busy ? "Đang xử lý bản nháp; chưa ghi DB." : this.previewResult
        ? "Đã tính trên toàn mask. Xem báo cáo nháp và xác nhận trước khi lưu revision."
        : "Chỉnh mask theo từng lát, sau đó Tính lại thể tích → Xem báo cáo → Xác nhận lưu.";
      $("build3DButton").disabled=Boolean(unavailable);$("refresh3DButton").disabled=Boolean(unavailable);
      if (this.source.source_type==="saved"&&this.target==="ROI") {
        const lower=$("lowerHU").value, upper=$("upperHU").value;
        $("runBaseline").disabled=Boolean(unavailable||state.dirty||lower===""||upper===""||!Number.isFinite(Number(lower))||!Number.isFinite(Number(upper))||Number(lower)>Number(upper));
      }
      if (this.sceneVersion!==null&&this.sceneVersion!==this.version) $("sceneReferenceInfo").textContent="Mask nháp đã thay đổi · cập nhật 3D để xem đúng bản hiện tại.";
    }
    if (this.view!=="2d") $("refresh3DButton").disabled=Boolean(unavailable);
    for (const button of document.querySelectorAll("[data-edit-tool]")) {
      button.disabled=Boolean(unavailable);button.classList.toggle("selected",button.dataset.editTool===$("toolSelect").value);
    }
  },
};

if (typeof window!=="undefined" && typeof document!=="undefined") {
  window.CardioFatWorkbench=ReviewWorkspace;
  $("openDraftButton").addEventListener("click",()=>ReviewWorkspace.openSelected().catch(error=>toast(error.message)));
  $("editAICopyButton").addEventListener("click",()=>ReviewWorkspace.start("ai",state.aiInferenceId));
  $("draftAIReportButton").addEventListener("click",async()=>{
    const identifier=state.aiInferenceId,series=state.seriesId;
    const opened=await ReviewWorkspace.start("ai",identifier);
    if (opened&&series===state.seriesId&&ReviewWorkspace.active&&ReviewWorkspace.source.source_type==="ai"&&ReviewWorkspace.source.source_id===identifier) await ReviewWorkspace.preview(true);
  });
  $("savedReportSelect").addEventListener("change",()=>ReviewWorkspace.sync());
  $("viewSavedReportButton").addEventListener("click",()=>{
    const saved=ReviewWorkspace.saved.find(item=>item.id===$("savedReportSelect").value);
    if(saved)ReviewWorkspace.showReport(saved.report,saved);
  });
  $("calculateDraftButton").addEventListener("click",()=>ReviewWorkspace.preview());
  $("previewReportButton").addEventListener("click",()=>ReviewWorkspace.preview(true));
  $("discardDraftButton").addEventListener("click",()=>ReviewWorkspace.discard());
  $("confirmReportSave").addEventListener("click",()=>ReviewWorkspace.save());
  $("closeReportButton").addEventListener("click",()=>ReviewWorkspace.closeReport());
  $("reportAcknowledge").addEventListener("change",()=>ReviewWorkspace.sync());
  $("draftReason").addEventListener("change",()=>{if(ReviewWorkspace.active){ReviewWorkspace.metadataDirty=true;state.dirty=true;ReviewWorkspace.invalidate();ReviewWorkspace.sync();}});
  for (const [id,event] of [["reportAnatomy","change"],["reportCoverage","change"],["reportArtifacts","change"],["reportNote","input"]]) $(id).addEventListener(event,()=>{
    if(!ReviewWorkspace.active)return;
    ReviewWorkspace.metadataDirty=true;state.dirty=true;ReviewWorkspace.invalidate();
    $("draftMeasureStatus").textContent="Checklist / ghi chú đã thay đổi · cần tạo lại preview";
    ReviewWorkspace.sync();
  });
  $("showDraftMask").addEventListener("change",render);
  for (const button of document.querySelectorAll("[data-workspace-view]")) button.addEventListener("click",()=>ReviewWorkspace.setView(button.dataset.workspaceView));
  for (const button of document.querySelectorAll("[data-edit-tool]")) button.addEventListener("click",async()=>{
    const tool=button.dataset.editTool;
    if (!["pan","probe"].includes(tool)&&!ReviewWorkspace.active) await ReviewWorkspace.adoptLegacy();
    if (!["pan","probe"].includes(tool)&&!ReviewWorkspace.active) return;
    $("toolSelect").value=tool;$("toolSelect").dispatchEvent(new Event("change"));ReviewWorkspace.sync();
  });
  $("close3DButton").addEventListener("click",()=>ReviewWorkspace.setView("2d",false));
  $("reportPreviewPanel").addEventListener("keydown",event=>{if(event.key==="Escape"&&!ReviewWorkspace.busy)ReviewWorkspace.closeReport();});
  ReviewWorkspace.sync();
  $("runBaseline").textContent="Preview lọc HU trong ROI · chưa lưu";
}
if(typeof module!=="undefined") module.exports={removeConnected2D,sliceFromPackedVolume,equalMask2D,ReviewWorkspace};
