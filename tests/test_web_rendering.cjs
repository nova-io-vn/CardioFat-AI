// Functional regressions for the actual viewer functions with a canvas test double.
const fs = require('node:fs');
const vm = require('node:vm');
const assert = require('node:assert/strict');
const source = fs.readFileSync('clients/web/assets/app.js', 'utf8');
const modelStart = source.indexOf('function modelCanRun(');
const modelEnd = source.indexOf('async function refreshModels()', modelStart);
const eligibility = {};
vm.runInNewContext(source.slice(modelStart, modelEnd), eligibility);
assert.equal(eligibility.modelCanRun({status: 'EXPERIMENTAL', runnable: true}), true);
assert.equal(eligibility.modelCanRun({status: 'EXPERIMENTAL', runnable: false}), false);
assert.equal(eligibility.modelCanRun({status: 'DISABLED', runnable: true}), false);
assert.equal(eligibility.modelCanRun(null), false);
assert.equal(eligibility.aiTimingSummary({device: 'cuda', job_processing_seconds: 12.34}),
  ' | cuda | 12.3 s (processing)');
assert.equal(eligibility.aiTimingSummary({}), '');
console.log('PASS: only explicitly runnable experimental models can be selected');
const baseWorkflow = {seriesId: 'series', uploadFiles: [{}], aiInferences: [], objectType: 'roi', roiId: 'roi'};
const experimental = {status: 'EXPERIMENTAL', runnable: true};
assert.equal(eligibility.workflowAvailability(baseWorkflow, experimental).canRun, true);
for (const flag of ['aiBusy', 'importing', 'loadingSeries', 'savingMask', 'dirty']) {
  assert.equal(eligibility.workflowAvailability({...baseWorkflow, [flag]: true}, experimental).canRun, false, flag);
}
assert.equal(eligibility.workflowAvailability({...baseWorkflow, seriesId: null}, experimental).canRun, false);
assert.equal(eligibility.workflowAvailability({...baseWorkflow, aiBusy: true}, experimental).canImport, false);
assert.equal(eligibility.workflowAvailability({...baseWorkflow,
  aiInferences: [{id: 'pending', status: 'RUNNING'}]}, experimental).canRun, false);
assert.equal(eligibility.workflowAvailability({...baseWorkflow, aiInferenceId: 'other',
  aiInferences: [{id: 'done', status: 'COMPLETED'}]}, experimental).canExportAI, false);
assert.equal(eligibility.workflowAvailability({...baseWorkflow, aiInferenceId: 'done',
  aiInferences: [{id: 'done', status: 'COMPLETED'}]}, experimental).canExportAI, true);
console.log('PASS: workflow blocks duplicate runs, import races, dirty masks and wrong-result export');
const start = source.indexOf('function drawLocalMask()');
const end = source.indexOf('function pointFromEvent', start);
let composites = 0, layerWrites = 0;
const context = {
  state: {width: 2, height: 1, mask: [1, 0], objectType: 'roi'},
  canvas: {width: 2, height: 1},
  $: () => ({value: 45}),
  ctx: {
    createImageData: () => ({data: new Uint8ClampedArray(8)}),
    putImageData: () => {throw new Error('Must not replace source CT pixels');},
    drawImage: () => {composites++;},
  },
  document: {createElement: () => ({getContext: () => ({putImageData: (image) => {
    assert.equal(image.data[7], 0); // Background stays transparent.
    assert.ok(image.data[3] > 0); layerWrites++;
  }})})},
};
vm.runInNewContext(source.slice(start, end) + '\ndrawLocalMask();', context);
assert.equal(composites, 1); assert.equal(layerWrites, 1);
console.log('PASS: edited overlay composites without replacing CT background');

const targetStart = source.indexOf('$("editTarget").addEventListener("change"');
const targetEnd = source.indexOf('async function refreshHistory()', targetStart);
const select = {value: 'segmentation', addEventListener: (_, callback) => {select.handler = callback;}};
const targetState = {objectType: 'roi', segmentationId: 'synthetic-mask', dirty: false};
const sandbox = {state: targetState, $: () => select, toast: () => {},
  loadObjectMask: async () => {}, render: async () => {}};
vm.runInNewContext(source.slice(targetStart, targetEnd), sandbox);
(async () => {
  await select.handler();
  assert.equal(targetState.objectType, 'segmentation');
  targetState.dirty = true; select.value = 'roi';
  await select.handler();
  assert.equal(targetState.objectType, 'segmentation');
  assert.equal(select.value, 'segmentation');
  console.log('PASS: edit target updates and refuses to discard unsaved edits');
})().catch(error => {console.error(error); process.exitCode = 1;});

// Exercise the real series-opening path, not only the model eligibility helper.
const loadStart = source.indexOf('async function loadSeries(');
const loadEnd = source.indexOf('async function loadObjectMask(', loadStart);
async function verifySeriesOpeningEnablesExperimentalModel() {
  for (const [status, runnable, disabled] of [
    ['EXPERIMENTAL', true, false], ['AVAILABLE', true, false],
    ['EXPERIMENTAL', false, true], ['DISABLED', true, true],
  ]) {
    const elements = new Map();
    const element = id => {
      if (!elements.has(id)) elements.set(id, {value: '', disabled: true, classList: {toggle() {}},
        replaceChildren() {}, add() {}});
      return elements.get(id);
    };
    element('aiModelSelect').value = 'pilot';
    const seriesState = {dirty: false, seriesLoadToken: 0, overlayCache: new Map(), baseCache: new Map(),
      aiModels: [{model_id: 'pilot', status, runnable}]};
    const seriesContext = {
      state: seriesState, $: element, canvas: {},
      document: {querySelectorAll: () => []},
      Option: function(label, value) {this.value = value;},
      idPath: encodeURIComponent, window: {confirm: () => true},
      toast: message => {throw new Error(message);},
      loadObjectMask: async () => {}, render: async () => {}, refreshHistory: async () => {},
      json: async path => {
        if (path.endsWith('/geometry')) return {dimensions_xyz: [512, 512, 41],
          spacing_xyz_mm: [.7, .8, 3], geometry_status: 'VALID', hu_status: 'RESCALE_APPLIED_ONCE_BY_PHASE1'};
        if (path.endsWith('/slices')) return {count: 41};
        if (/\/(rois|segmentations|ai-inferences)$/.test(path)) return {items: []};
        return {study_id: 'synthetic-study', slice_count: 41};
      },
    };
    vm.runInNewContext(source.slice(modelStart, modelEnd) + source.slice(loadStart, loadEnd), seriesContext);
    await seriesContext.loadSeries('synthetic-series');
    assert.equal(seriesState.seriesId, 'synthetic-series');
    assert.equal(element('runAIButton').disabled, disabled, `${status} runnable=${runnable}`);
  }
  console.log('PASS: opening a CT series enables runnable experimental models and blocks unavailable models');
}
verifySeriesOpeningEnablesExperimentalModel().catch(error => {console.error(error); process.exitCode = 1;});
