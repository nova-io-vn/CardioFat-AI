// Functional regressions for the actual viewer functions with a canvas test double.
const fs = require('node:fs');
const vm = require('node:vm');
const assert = require('node:assert/strict');
const source = fs.readFileSync('clients/web/assets/app.js', 'utf8');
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
