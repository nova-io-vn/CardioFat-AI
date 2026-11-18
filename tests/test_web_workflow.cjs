// Execute the entire shipped Web script with the shipped HTML IDs and a synthetic API.
const fs = require('node:fs');
const vm = require('node:vm');
const assert = require('node:assert/strict');
const html = fs.readFileSync('clients/web/index.html', 'utf8');
const source = fs.readFileSync('clients/web/assets/app.js', 'utf8');
const ids = [...html.matchAll(/\bid="([^"]+)"/g)].map(match => match[1]);
assert.equal(new Set(ids).size, ids.length, 'No duplicate HTML IDs');
const elements = new Map(ids.map(id => [id, {
  id, value: '', disabled: false, checked: true, handlers: {}, dataset: {}, style: {},
  classList: {add() {}, remove() {}, toggle() {}},
  addEventListener(name, callback) {this.handlers[name] = callback;},
  querySelector() {return {disabled: false};},
  replaceChildren(first) {this.value = first?.value || '';}, add() {}, append() {},
  removeAttribute() {}, getContext() {return {};},
}]));
elements.get('aiDevice').value = 'cuda';
elements.get('opacity').value = '45';
const get = id => {assert.ok(elements.has(id), `HTML missing #${id}`); return elements.get(id);};
let jobs = 0, failed = false;
const metadata = {model_name: 'Synthetic model', voxel_count: 100, volume_ml: 12.5,
  device: 'cuda', job_processing_seconds: 1.25, error_message: 'Synthetic inference failure'};
const completed = () => ({id: `job-${jobs}`, status: failed ? 'FAILED' : 'COMPLETED', metadata});
const sandbox = {
  console, Option: function(label, value) {this.value = value;},
  document: {getElementById: get, querySelectorAll: () => [], createElement: () => ({})},
  window: {location: {hostname: '127.0.0.1'}, setTimeout() {}, confirm: () => true},
  fetch: async (path, options = {}) => {
    let data;
    if (path.endsWith('/health')) data = {status: 'ok'};
    else if (path.endsWith('/models')) data = {items: [{model_id: 'pilot', name: 'Synthetic', version: '1',
      status: 'EXPERIMENTAL', runnable: true, supported_devices: ['cpu', 'cuda']}]};
    else if (path.endsWith('/studies')) data = {items: []};
    else if (path.endsWith('/ai-inferences') && options.method === 'POST') {
      jobs++; data = {id: `job-${jobs}`, status: 'PENDING', metadata: {}};
    } else if (path.includes('/ai-inferences/job-')) data = completed();
    else if (path.endsWith('/ai-inferences')) data = {items: [completed()]};
    else throw new Error(`Unexpected synthetic API request ${path}`);
    return {ok: true, json: async () => data};
  },
};
const context = vm.createContext(sandbox);
vm.runInContext(source, context);
async function check() {
  await new Promise(resolve => setImmediate(resolve));
  assert.equal(get('runAIButton').disabled, true);
  assert.equal(get('importButton').disabled, true);
  assert.equal(get('saveMaskButton').disabled, true);
  assert.equal(get('aiModelSelect').value, 'pilot');
  vm.runInContext("render = async () => {syncWorkflow();}; state.seriesId = 'synthetic'; syncWorkflow();", context);
  assert.equal(get('runAIButton').disabled, false);
  const run = get('runAIButton').handlers.click;
  const first = run();
  assert.equal(get('runAIButton').disabled, true);
  await run(); // A duplicate click must not submit another job.
  await first;
  assert.equal(jobs, 1);
  assert.equal(get('exportAIButton').disabled, false);
  assert.equal(get('aiVolume').textContent, '12.50 mL');
  assert.ok(get('aiStatus').textContent.includes('hoàn tất'));
  assert.equal(get('aiProgressValue').textContent, '100%');
  vm.runInContext("showAIProgress({status:'RUNNING', metadata:{progress:{stage:'PREDICTING',percent:36,completed_units:1,total_units:3}}});", context);
  assert.equal(get('aiProgressValue').textContent, '36%');
  vm.runInContext("state.sceneKey = 'other|job'; state.sceneLoading = true; syncWorkflow();", context);
  assert.equal(get('scene3DPanel').hidden, true, 'Changing result hides pending stale scene');
  vm.runInContext('state.sceneLoading = false;', context);
  failed = true;
  await run();
  assert.equal(jobs, 2);
  assert.equal(get('exportAIButton').disabled, true);
  assert.equal(get('aiStatus').textContent, 'Synthetic inference failure');
  assert.equal(get('aiVolume').textContent, '—');
  vm.runInContext("state.dirty = true; state.roiId = 'roi'; syncWorkflow();", context);
  assert.equal(get('runAIButton').disabled, true);
  assert.equal(get('saveMaskButton').disabled, false);
  assert.equal(get('newROIButton').disabled, true);
  console.log('PASS: whole-app startup, duplicate-click protection, success/failure result states and dirty edits');
}
check().catch(error => {console.error(error); process.exitCode = 1;});
