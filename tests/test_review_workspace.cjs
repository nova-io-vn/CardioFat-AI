const assert=require('node:assert/strict'), fs=require('node:fs'), vm=require('node:vm');
const {removeConnected2D,sliceFromPackedVolume}=require('../clients/web/assets/review-workspace.js');
const bits=new Uint8Array([1,0,0,0,1,0,0,0,1]);
assert.equal(removeConnected2D(bits,3,3,0,0),1,'Diagonal neighbors are not four-connected');
assert.deepEqual(Array.from(bits),[0,0,0,0,1,0,0,0,1]);
assert.deepEqual(Array.from(sliceFromPackedVolume(new Uint8Array([0b10101010,0]),3,1,1)),[1,0,1], 'Non-byte-aligned planes decode correctly');
const html=fs.readFileSync('clients/web/index.html','utf8'), elements=new Map();
const element=id=>({id,value:'',checked:true,disabled:false,hidden:false,style:{},dataset:{},handlers:{},children:[],options:[],clientWidth:300,clientHeight:350,
  classList:{add(){},remove(){},toggle(){}},addEventListener(name,handler){this.handlers[name]=handler;},
  setAttribute(){},focus(){},removeAttribute(){},setPointerCapture(){},
  append(...items){this.children.push(...items);},add(item){this.options.push(item);},
  replaceChildren(...items){this.children=items;this.options=[...items];this.value=items[0]?.value||'';},
  dispatchEvent(event){return this.handlers[event.type]?.(event);},querySelector(){return{disabled:false};},
  getContext(){return{clearRect(){},drawImage(){},createImageData(w,h){return{data:new Uint8ClampedArray(w*h*4)};},putImageData(){}};},
});
for(const [,id] of html.matchAll(/\bid="([^"]+)"/g)){assert.ok(!elements.has(id));elements.set(id,element(id));}
const get=id=>{assert.ok(elements.has(id),id);return elements.get(id);};
get('draftSourceSelect').value='empty_roi';get('draftReason').value='TECHNICAL_REVIEW';get('windowLevel').value='0';get('windowWidth').value='1000';get('opacity').value='45';get('toolSelect').value='erase';
const viewButtons=['2d','3d','both'].map(view=>{const e=element();e.dataset.workspaceView=view;return e;});
const pack=values=>{const data=Buffer.alloc(Math.ceil(values.length/8));values.forEach((value,i)=>{if(value)data[i>>3]|=1<<(i&7);});return data.toString('base64');};
const geometry={dimensions_xyz:[5,4,3],spacing_xyz_mm:[.7,.8,2.5],origin_lps_mm:[11,-7,25],direction_lps:[1,0,0,0,1,0,0,0,1]};
const original=new Uint8Array(60);original[0]=1;original[20]=1;original[40]=1;
let saves=0, previewBodies=[], sourceBodies=[], storedReports=[];
const report={case_id:'opaque12345678',target:'EAT_CANDIDATE',source_type:'ai',source_revision:0,provenance:{model_name:'Synthetic'},geometry,
  volume_ml:.0014,source_volume_ml:.0042,volume_change_ml:-.0028,voxel_count:1,added_voxels:0,removed_voxels:2,modified_slices:[0,1],workflow_status:'DRAFT',expert_status:'UNVERIFIED',clinical_status:'NOT_VALIDATED',warnings:['Synthetic only']};
const makeReport=body=>({...report,report_review:body.report_review||{},narrative:{engine:'LOCAL_TEMPLATE',sections:[{title:'Synthetic report',text:'Measured from source HU; no diagnosis.'}]}});
const sandbox={console,Uint8Array,Uint8ClampedArray,Int32Array,atob:s=>Buffer.from(s,'base64').toString('binary'),btoa:s=>Buffer.from(s,'binary').toString('base64'),
  Event:class{constructor(type){this.type=type;}},Option:function(text,value){this.textContent=text;this.value=value;},
  Image:class{set src(value){queueMicrotask(()=>this.onload());}},
  document:{getElementById:get,createElement:()=>element(),querySelectorAll:selector=>selector==='[data-workspace-view]'?viewButtons:[]},
  window:{location:{hostname:'127.0.0.1'},setTimeout:()=>1,confirm:()=>true},
  fetch:async(path,options={})=>{let data;
    if(path.endsWith('/health')) data={status:'ok'};
    else if(path.endsWith('/studies')||path.endsWith('/models')) data={items:[]};
    else if(path.endsWith('/results')) data={items:storedReports};
    else if(path.endsWith('/source')){const body=JSON.parse(options.body);sourceBodies.push(body);data={packed_bits_zyx_base64:pack(original),report:makeReport(body)};}
    else if(path.endsWith('/preview')){const body=JSON.parse(options.body);previewBodies.push(body);data={report:makeReport(body),preview_token:'synthetic-proof',persisted:false};}
    else if(path.endsWith('/save')){saves++;const body=JSON.parse(options.body);assert.equal(body.acknowledged,true);data={id:'saved1',revision:1,created_at:'2026-11-18T01:00:00Z',report:makeReport(body)};storedReports.push(data);}
    else throw Error('Unexpected API '+path);
    return{ok:true,json:async()=>data};},
};
const context=vm.createContext(sandbox),run=code=>vm.runInContext(code,context);
run(fs.readFileSync('clients/web/assets/app.js','utf8'));
run(fs.readFileSync('clients/web/assets/review-workspace.js','utf8'));
const flush=()=>new Promise(resolve=>setImmediate(resolve));
async function check(){
  await flush();
  run(`state.seriesId='series';state.studyId='study';state.geometry=${JSON.stringify(geometry)};state.width=5;state.height=4;state.depth=3;state.z=0;state.polygon=[];state.aiInferences=[];`);
  await run("ReviewWorkspace.start('ai','ai-source',0)");
  assert.equal(sourceBodies.length,1,'Load full packed source once, not once per wheel event');
  assert.equal(run('state.workbenchActive'),true);
  assert.equal(run('state.mask[0]'),1);
  run('pushUndo();state.mask[0]=0;state.dirty=true;');await run('render()');
  run('state.z=1;');await run('loadObjectMask()');
  assert.equal(run('state.mask[0]'),1);
  run('pushUndo();state.mask[0]=0;state.dirty=true;');await run('render()');
  run('state.z=0;');await run('loadObjectMask()');
  assert.equal(run('state.mask[0]'),0,'Edits survive navigation');
  assert.equal(run('state.undo.length'),1,'Per-slice Undo history survives navigation');
  get('undoButton').handlers.click();await flush();
  assert.equal(run('state.mask[0]'),1);
  get('redoButton').handlers.click();await flush();
  assert.equal(run('state.mask[0]'),0);
  await run('ReviewWorkspace.preview(true)');
  assert.equal(previewBodies[0].slices.length,2,'Full-volume preview receives all edited slices');
  assert.equal(get('reportPreviewPanel').hidden,false);
  assert.equal(saves,0,'Preview does not save');
  assert.equal(get('confirmReportSave').disabled,true,'User acknowledgement required');
  assert.equal(get('reportNarrative').children[0].children[1].textContent,'Measured from source HU; no diagnosis.');
  get('reportNote').value='<img src=x onerror=alert(1)> synthetic note';
  get('reportAnatomy').value='CHECKED';
  get('reportNote').handlers.input();
  assert.equal(run('ReviewWorkspace.previewResult'),null,'Editing report notes invalidates the signed preview');
  assert.equal(get('reportNarrative').children.length,0,'Do not leave stale narrative visible');
  await run('ReviewWorkspace.preview(true)');
  assert.equal(get('reportNotePreview').textContent,get('reportNote').value,'Notes use textContent, never HTML');
  assert.equal(previewBodies.at(-1).report_review.anatomy,'CHECKED');
  get('reportAcknowledge').checked=true;get('reportAcknowledge').handlers.change();
  assert.equal(get('confirmReportSave').disabled,false);
  // Another edit invalidates the capability and displayed measurement.
  run('state.mask[1]=1;');await run('render()');
  assert.equal(run('ReviewWorkspace.previewResult'),null);
  assert.equal(get('confirmReportSave').disabled,true);
  assert.equal(get('draftVolume').textContent,'—');
  // View changes preserve draft data and do not save/re-run AI.
  const editsBefore=run('ReviewWorkspace.patches.size');
  await run("ReviewWorkspace.setView('both',false)");
  assert.equal(get('imageWorkspace').dataset.view,'both');
  await run("ReviewWorkspace.setView('3d',false)");
  assert.equal(get('imageWorkspace').dataset.view,'3d');
  await run("ReviewWorkspace.setView('2d',false)");
  assert.equal(get('scene3DPanel').hidden,true);
  assert.equal(run('ReviewWorkspace.patches.size'),editsBefore);
  await run('ReviewWorkspace.preview(true)');get('reportAcknowledge').checked=true;
  await run('ReviewWorkspace.save()');
  assert.equal(saves,1);
  assert.equal(run('ReviewWorkspace.source.source_type'),'saved');
  assert.equal(run('state.dirty'),false);
  assert.equal(sourceBodies.length,2,'Reload saved revision without touching original');
  assert.equal(get('reportNote').value,'<img src=x onerror=alert(1)> synthetic note','Saved note reloads on the same immutable revision');
  assert.equal(get('savedReportSelect').options.length,2,'Saved report history is available');
  get('savedReportSelect').value='saved1';get('viewSavedReportButton').handlers.click();
  assert.equal(run('ReviewWorkspace.reportReadOnly'),true);
  assert.equal(get('confirmReportSave').disabled,true);
  get('reportAcknowledge').checked=true;await run('ReviewWorkspace.save()');
  assert.equal(saves,1,'Viewing old report must not save another mask');
  console.log('PASS: multi-slice draft/Undo, explicit preview-ack-save, stale-preview invalidation, view modes, packed-source caching and immutable reload');
}
check().catch(error=>{console.error(error);process.exitCode=1;});
