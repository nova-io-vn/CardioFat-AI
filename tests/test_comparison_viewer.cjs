// Execute the shipped Web app with synthetic images and API responses.
const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');
const html = fs.readFileSync('clients/web/index.html', 'utf8');
const source = fs.readFileSync('clients/web/assets/app.js', 'utf8');
const contexts = new Map(), elements = new Map(), held = [], requests = [];
const timers = new Map(); let nextTimer = 1;
let holdImages = false, failMaskImages = false, failBaseImages = false;
const element = (id = '') => ({
  id, value: '', checked: true, disabled: false, style: {}, dataset: {}, children: [], handlers: {},
  clientWidth: 300, clientHeight: 360, tagName: 'DIV',
  classList: {add() {}, remove() {}, toggle() {}},
  addEventListener(event, fn) {this.handlers[event] = fn;},
  append(...items) {this.children.push(...items);},
  replaceChildren(...items) {this.children = items; this.value = items[0]?.value || '';},
  add(item) {this.children.push(item);}, querySelector() {return {disabled: false};},
  removeAttribute() {}, setPointerCapture() {},
  getBoundingClientRect() {
    const width = parseFloat(this.style.width) || 4, height = parseFloat(this.style.height) || 3;
    const pan = /translate\(([-\d.e]+)px, ([-\d.e]+)px\)/.exec(this.style.transform || '');
    return {left: (id === 'referenceViewer' ? 0 : 400) + (300-width)/2 + Number(pan?.[1] || 0),
      top: (360-height)/2 + Number(pan?.[2] || 0), width, height};
  },
  getContext() {
    if (!contexts.has(id)) contexts.set(id, {images: [], globalAlpha: 1,
      clearRect() {this.images = [];}, drawImage(image) {this.images.push(image);},
      createImageData(w,h) {return {data: new Uint8ClampedArray(w*h*4)};}, putImageData() {},
    });
    return contexts.get(id);
  },
});
for (const [, id] of html.matchAll(/\bid="([^"]+)"/g)) elements.set(id, element(id));
const scenePresets = [...html.matchAll(/data-scene-view="([^"]+)"/g)].map(([,view]) => {
  const button=element(); button.dataset.sceneView=view; return button;
});
const get = id => {assert.ok(elements.has(id), `Missing HTML #${id}`); return elements.get(id);};
get('windowLevel').value = '50'; get('windowWidth').value = '350';
get('opacity').value = '45'; get('toolSelect').value = 'probe';
get('comparisonMode').value = 'compare'; get('aiDevice').value = 'cpu';
const geom = {dimensions_xyz: [4,3,3], spacing_xyz_mm: [.7,1.4,2],
  geometry_status: 'VALID', hu_status: 'RESCALE_APPLIED_ONCE_BY_PHASE1'};
const inference = {id: 'synthetic-result', status: 'COMPLETED', metadata: {
  model_name: 'Synthetic QA', voxel_count: 4, volume_ml: .00784, geometry_valid: true,
}};
const sandbox = {
  console, Uint8Array, Uint8ClampedArray, performance: {now: () => 1000},
  Option: function(text, value) {this.textContent = text; this.value = value;},
  Image: class {set src(value) {this.url = value; const failed = (failMaskImages && value.includes('/ai-inferences/')) || (failBaseImages && value.includes('/slices/'));
    const done = () => failed ? this.onerror() : this.onload();
    if (holdImages) held.push(done); else queueMicrotask(done);} get src() {return this.url;}},
  document: {getElementById: get, querySelectorAll: selector => selector==='[data-scene-view]' ? scenePresets : [], createElement: () => element()},
  window: {location: {hostname: '127.0.0.1'}, setTimeout: fn => {const id=nextTimer++;timers.set(id,fn);return id;}, clearTimeout(id) {timers.delete(id);}, confirm: () => true},
  fetch: async path => {
    requests.push(path);
    let data;
    if (path.endsWith('/health')) data = {status: 'ok'};
    else if (path.endsWith('/models')) data = {items: []};
    else if (path.endsWith('/studies')) data = {items: [{id:'opaque1234abcd', series_count:2,
      created_at:'2026-11-17T12:00:00Z', PatientName:'SYNTHETIC_DO_NOT_DISPLAY'}]};
    else if (path.includes('/studies/') && path.endsWith('/series')) data = {items: [1,2].map(n => ({
      id:`synthetic-series-${n}`, slice_count:3, dimensions_xyz:[4,3,3], spacing_xyz_mm:[.7,1.4,2]}))};
    else if (path.endsWith('/geometry')) data = geom;
    else if (path.endsWith('/slices')) data = {count:3};
    else if (/\/(rois|segmentations)$/.test(path)) data = {items:[]};
    else if (path.endsWith('/ai-inferences')) data = {items:[inference]};
    else if (path.includes('/probe?')) data = {voxel_xyz:[2,1,1],hu:-100,physical_lps_mm:[1.4,1.4,2]};
    else if (path.includes('/series/') && !path.includes('/probe')) data = {study_id:'opaque1234abcd',slice_count:3};
    else throw Error(`Unexpected synthetic API ${path}`);
    return {ok:true, json:async () => data};
  },
};
const context = vm.createContext(sandbox);
vm.runInContext(source, context);
const run = code => vm.runInContext(code, context);
const flush = () => new Promise(resolve => setImmediate(resolve));
const textTree = node => [node.textContent || '', ...node.children.map(textTree)].join(' ');

async function check() {
  await flush();
  assert.equal(run("caseDisplayName('opaque1234abcd')"), 'Ca CT 1234ABCD');
  assert.ok(!run("importTimeLabel('invalid')").includes('Invalid'));
  const listText = textTree(get('studyList'));
  assert.ok(listText.includes('Bộ ảnh 1 · 3 lát CT'));
  assert.ok(listText.includes('Bộ ảnh 2 · 3 lát CT'));
  assert.ok(!listText.includes('SYNTHETIC_DO_NOT_DISPLAY'));
  await run("loadSeries('synthetic-series-1')");
  const left = contexts.get('referenceViewer'), right = contexts.get('viewer');
  assert.equal(left.images.length, 1, 'Reference is only the CT PNG');
  assert.equal(right.images.length, 2, 'Result pane contains CT plus AI PNG');
  assert.equal(left.images[0], right.images[0], 'Both panes share one source frame');
  assert.equal(get('referenceViewer').style.width, get('viewer').style.width);
  assert.equal(get('referenceViewer').style.height, get('viewer').style.height);
  assert.ok(Math.abs(parseFloat(get('viewer').style.height)/parseFloat(get('viewer').style.width)-1.5)<1e-9);
  assert.ok(get('activeCaseLabel').textContent.includes('Ca CT 1234ABCD / Bộ ảnh 1'));
  run("state.sceneReference={z:0,level:'50',width:'350'}; syncWorkflow();");
  assert.ok(!get('sceneReferenceInfo').textContent.includes('Đã đổi'));
  get('showAI').checked = false; await run('render()');
  assert.equal(right.images.length, 1); assert.equal(left.images.length, 1);
  assert.ok(get('comparisonStatus').textContent.includes('ẩn'));
  get('showAI').checked = true;
  await get('referenceViewer').handlers.wheel({deltaY:-100, ctrlKey:false, preventDefault(){}});
  await flush();
  assert.equal(run('state.z'),1);
  assert.ok(get('sceneReferenceInfo').textContent.includes('Đã đổi'),'3D reference explicitly marks an older slice snapshot');
  assert.equal(left.images[0], right.images[0]);
  assert.ok(left.images[0].src.includes('/slices/1?'));
  const target = get('referenceViewer');
  const before = target.getBoundingClientRect();
  const cursor = {clientX:before.left+before.width*.4,clientY:before.top+before.height*.6};
  target.handlers.wheel({...cursor,ctrlKey:true,deltaY:-1,preventDefault(){}});
  const after = target.getBoundingClientRect();
  assert.ok(Math.abs((cursor.clientX-after.left)/after.width-.4)<1e-9);
  assert.ok(Math.abs((cursor.clientY-after.top)/after.height-.6)<1e-9);
  assert.equal(target.style.transform,get('viewer').style.transform);
  get('toolSelect').value='probe';
  for (const pane of [target,get('viewer')]) {
    const rect=pane.getBoundingClientRect();
    await pane.handlers.pointerdown({button:0,clientX:rect.left+rect.width*.6,
      clientY:rect.top+rect.height*.5,pointerId:1,preventDefault(){}});
  }
  const probeRequests=requests.filter(path=>path.includes('/probe?'));
  assert.equal(probeRequests.length,2);
  assert.equal(probeRequests[0],probeRequests[1],'Both panes probe the same source voxel');
  run("state.mask = new Uint8Array(12); state.roiId='synthetic-roi';");
  get('toolSelect').value = 'brush';
  await target.handlers.pointerdown({button:0,clientX:10,clientY:10,pointerId:1,preventDefault(){}});
  target.handlers.pointermove({clientX:34,clientY:25}); target.handlers.pointerup();
  assert.equal(run('state.dirty'),false, 'Reference pane cannot edit a mask');
  assert.equal(run('state.mask.reduce((sum,n)=>sum+n,0)'),0);
  assert.equal(target.style.transform,get('viewer').style.transform);
  await run('render()');
  assert.equal(right.images.length,2,'Comparison pane excludes saved/manual ROI layers');
  assert.ok(right.images.at(-1).src.includes('/ai-inferences/'));
  get('toolSelect').handlers.change(); await flush();
  assert.equal(run('state.comparisonMode'),'overlay','Editing opens the explicit manual-overlay view');
  run('state.dirty=true;');
  get('comparisonMode').value='compare'; get('comparisonMode').handlers.change();
  assert.equal(run('state.comparisonMode'),'overlay','Unsaved edits stay visible');
  run('state.dirty=false;');
  get('comparisonMode').value='compare'; get('comparisonMode').handlers.change();
  run("state.roiId=null; state.mask=null; state.z=0;");
  await target.handlers.pointerdown({button:2,clientX:10,clientY:10,pointerId:1,preventDefault(){}});
  target.handlers.pointermove({clientX:20,clientY:15}); target.handlers.pointerup();
  assert.equal(Number(get('windowWidth').value),390);
  assert.equal(Number(get('windowLevel').value),30);
  get('windowLevel').value='0';
  await target.handlers.pointerdown({button:2,clientX:10,clientY:10,pointerId:1,preventDefault(){}});
  target.handlers.pointermove({clientX:10,clientY:5}); target.handlers.pointerup();
  assert.equal(Number(get('windowLevel').value),20,'A valid zero WL must not be replaced by the default');
  get('resetWL').handlers.click();
  assert.equal(get('windowLevel').value,'50');
  assert.equal(get('windowWidth').value,'350');
  assert.ok(run('imageUrlForSlice()').includes('window_level=50&window_width=350'));
  assert.ok(/id="windowLevel"[^>]*value="50"/.test(html));
  assert.ok(/id="windowWidth"[^>]*value="350"/.test(html));
  await run('render()');
  assert.equal(left.images[0], right.images[0]);
  get('referenceShell').handlers.keydown({key:'End',target:{tagName:'CANVAS'},preventDefault(){}});
  await flush(); assert.equal(run('state.z'),2);
  get('comparisonMode').value='overlay'; get('comparisonMode').handlers.change();
  assert.equal(get('referencePane').hidden,true);
  get('comparisonMode').value='compare'; get('comparisonMode').handlers.change();
  assert.equal(get('referencePane').hidden,false);
  // A late older PNG must not repaint either pane after a newer slice is ready.
  run('state.baseCache.clear(); state.z=1;'); holdImages=true;
  const oldRender=run('render()'); await flush();
  holdImages=false; run('state.z=0;'); await run('render()');
  held.splice(0).forEach(done=>done()); await oldRender;
  assert.ok(left.images[0].src.includes('/slices/0?'));
  assert.equal(left.images[0],right.images[0]);
  run('state.overlayCache.clear();'); failMaskImages=true;
  await run('render()');
  assert.ok(get('comparisonStatus').textContent.includes('Lỗi'));
  assert.equal(left.images.length,1,'CT remains usable when AI overlay fails');
  failMaskImages=false; await run('render()');
  assert.equal(right.images.length,2,'A failed PNG is retried rather than cached permanently');
  assert.ok(!get('comparisonStatus').textContent.includes('Lỗi'));
  failBaseImages=true; run('state.baseCache.clear();'); await run('render()');
  assert.equal(left.images.length,0,'A failed current CT must not leave an older slice visible');
  assert.equal(right.images.length,0);
  assert.ok(get('sliceLabel').textContent.includes('lỗi'));
  failBaseImages=false; await run('render()'); assert.equal(right.images.length,2);
  run("scene3DRenderer={views:[],fits:[],setView(name){this.views.push(name);},fit(name){this.fits.push(name);},reset(){},draw(){}};");
  for (const button of scenePresets) button.handlers.click();
  assert.equal(run("scene3DRenderer.views.join(',')"),'oblique,xy,xz,yz');
  get('fit3DMask').handlers.click(); get('fit3DCT').handlers.click();
  assert.equal(run("scene3DRenderer.fits.join(',')"),'mask,volume');
  get('opacity3D').value='80'; get('opacity3DCT').value='23'; get('show3DCT').checked=false;
  get('opacity3DCT').handlers.input();
  assert.equal(run('scene3DRenderer.opacity'),.8);
  assert.equal(run('scene3DRenderer.ctOpacity'),.23);
  assert.equal(run('scene3DRenderer.showCT'),false);
  get('toolSelect').value='probe';
  const rect=target.getBoundingClientRect();
  const hover={clientX:rect.left+rect.width*.5,clientY:rect.top+rect.height*.5};
  const beforeHover=requests.filter(path=>path.includes('/probe?')).length;
  target.handlers.pointermove(hover);
  target.handlers.pointermove(hover);
  const timer=run('huProbeTimer');
  assert.ok(timers.has(timer)); timers.get(timer)(); await flush();
  assert.equal(requests.filter(path=>path.includes('/probe?')).length,beforeHover+1,'Hover is debounced and reads source HU');
  assert.ok(get('probeReadout').textContent.includes('HU -100.0'));
  target.handlers.pointermove(hover);
  const staleTimer=run('huProbeTimer'); run('state.z=1;');
  timers.get(staleTimer)(); await flush();
  assert.equal(requests.filter(path=>path.includes('/probe?')).length,beforeHover+1,'Pending probe must not cross slices');
  target.handlers.pointermove(hover); const leaveTimer=run('huProbeTimer'); target.handlers.pointerleave();
  assert.ok(!timers.has(leaveTimer),'Leaving cancels the request');
  const maskBefore=run('state.mask');
  target.handlers.pointermove({clientX:rect.left-1,clientY:rect.top});
  assert.equal(run('huProbeTimer'),null,'Outside image must not clamp to an edge voxel');
  assert.equal(run('state.mask'),maskBefore,'Hover never edits the mask');
  console.log('PASS: comparison viewer and debounced source-HU hover, slice guards, bounds and leave cancellation');
}
check().catch(error=>{console.error(error);process.exitCode=1;});
