const assert = require('node:assert/strict');
const {bindViewerFullscreen} = require('../clients/web/assets/fullscreen.js');

function fixture() {
  const events={}, handlers={}, attributes={}, classes=new Set();
  const button={addEventListener:(name,fn)=>handlers[name]=fn,setAttribute:(name,value)=>attributes[name]=value};
  const status={};
  const doc={fullscreenElement:null,documentElement:{classList:{toggle(name,active){active?classes.add(name):classes.delete(name);}}},
    getElementById:id=>id==='fullscreenViewer'?button:status,
    addEventListener:(name,fn)=>events[name]=fn};
  doc.documentElement.requestFullscreen=async()=>{doc.fullscreenElement=doc.documentElement;events.fullscreenchange();};
  doc.exitFullscreen=async()=>{doc.fullscreenElement=null;events.fullscreenchange();};
  bindViewerFullscreen(doc);
  return {doc,button,status,events,handlers,attributes,classes};
}
(async()=>{
  const f=fixture();
  let stopped=false;
  f.handlers.pointerdown({stopPropagation(){stopped=true;}});
  assert.equal(stopped,true,'Image button must not trigger viewport mask editing');
  await f.handlers.click();
  assert.equal(f.attributes['aria-pressed'],'true');
  assert.ok(f.classes.has('viewer-fullscreen'));
  // Native Esc changes fullscreenElement and emits fullscreenchange.
  f.doc.fullscreenElement=null;f.events.fullscreenchange();
  assert.equal(f.attributes['aria-pressed'],'false');
  assert.ok(!f.classes.has('viewer-fullscreen'));
  await f.handlers.click();await f.handlers.click();
  assert.equal(f.doc.fullscreenElement,null,'Exit button restores normal layout');
  f.doc.documentElement.requestFullscreen=async()=>{throw Error('Denied');};
  await f.handlers.click();
  assert.equal(f.button.disabled,false);assert.ok(f.status.textContent.includes('F11'));
  assert.ok(!f.classes.has('viewer-fullscreen'),'Denied request must not apply fullscreen styles');
  delete f.doc.documentElement.requestFullscreen;
  await f.handlers.click();assert.ok(f.status.textContent.includes('F11'));
  const fs=require('node:fs');
  const html=fs.readFileSync('clients/web/index.html','utf8');
  const shellStart=html.indexOf('id="viewerShell"');
  const imageButton=html.indexOf('id="fullscreenViewer"');
  assert.ok(imageButton>shellStart&&imageButton<html.indexOf('<canvas id="viewer"',shellStart),'Expand control belongs inside the CT image');
  assert.equal((html.match(/id="fullscreenViewer"/g)||[]).length,1);
  const css=fs.readFileSync('clients/web/assets/app.css','utf8');
  assert.ok(css.includes('.viewer-fullscreen #comparisonGrid #viewerShell'));
  assert.ok(css.includes('.viewer-fullscreen .result-sidebar'));
  console.log('PASS: fullscreen entry, button exit, native Esc state, rejection and unsupported-browser handling');
})().catch(error=>{console.error(error);process.exitCode=1;});
