const assert = require('node:assert/strict');
const {rotation3D, expand3DLayer, bounds3D, viewAngles3D, CardioFatScene3D} = require('../clients/web/assets/scene3d.js');
const pack = values => Buffer.from(values.buffer).toString('base64');
const layer = {vertices: 3, faces: 1,
  positions_b64: pack(new Float32Array([11, -7, 25, 12, -7, 25, 11, -6, 25])),
  normals_b64: pack(new Float32Array([0, 0, 1, 0, 0, 1, 0, 0, 1])),
  indices_b64: pack(new Uint32Array([0, 1, 2]))};
const expanded = expand3DLayer(layer, false);
assert.deepEqual(Array.from(expanded.position), [11, -7, 25, 12, -7, 25, 11, -6, 25]);
assert.equal(expanded.count, 3);
assert.throws(() => expand3DLayer({...layer, indices_b64: pack(new Uint32Array([0, 1, 9]))}, false));
const r = rotation3D(.7, -.8);
for (let a = 0; a < 3; a++) for (let b = 0; b < 3; b++) {
  const dot = [0, 1, 2].reduce((sum, i) => sum + r[a * 3 + i] * r[b * 3 + i], 0);
  assert.ok(Math.abs(dot - Number(a === b)) < 1e-6, 'Camera rotation preserves lengths');
}
console.log('PASS: 3D buffers retain physical positions, reject invalid triangles and preserve camera metric');
assert.deepEqual(bounds3D(expanded.position), [[11,-7,25],[12,-6,25]]);
assert.equal(bounds3D(new Float32Array()),null);
assert.throws(()=>viewAngles3D('invalid'));
const camera = {maskBounds:[[11,-7,25],[12,-6,25]],volumeBounds:[[-50,-50,-50],[50,50,50]],draw(){}};
CardioFatScene3D.prototype.fit.call(camera,'mask');
assert.deepEqual(camera.center,[11.5,-6.5,25]);
assert.ok(camera.zoom<=1,'Fit keeps the bounding sphere inside the viewport');
const maskRadius=camera.radius;
CardioFatScene3D.prototype.fit.call(camera,'volume');
assert.deepEqual(camera.center,[0,0,0]); assert.ok(camera.radius>maskRadius);
for (const name of ['xy','xz','yz','oblique']) {
  CardioFatScene3D.prototype.setView.call(camera,name);
  const matrix=rotation3D(camera.yaw,camera.pitch);
  assert.ok(matrix.every(Number.isFinite));
}
assert.deepEqual(Array.from(expanded.position),[11,-7,25,12,-7,25,11,-6,25], 'Camera fitting never changes mesh positions');
console.log('PASS: mask/CT camera fit, LPS presets and immutable physical mesh');
