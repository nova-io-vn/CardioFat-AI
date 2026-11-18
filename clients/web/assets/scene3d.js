"use strict";

function decode3DBuffer(encoded, Type) {
  const raw = atob(encoded), buffer = new ArrayBuffer(raw.length), bytes = new Uint8Array(buffer);
  for (let i = 0; i < raw.length; i++) bytes[i] = raw.charCodeAt(i);
  if (bytes.length % Type.BYTES_PER_ELEMENT) throw new Error("Invalid 3D buffer length");
  return new Type(buffer);
}

function rotation3D(yaw, pitch) {
  const c = Math.cos(yaw), s = Math.sin(yaw), cp = Math.cos(pitch), sp = Math.sin(pitch);
  return new Float32Array([c, cp * s, sp * s, -s, cp * c, sp * c, 0, -sp, cp]);
}

function bounds3D(positions) {
  const lower = [Infinity, Infinity, Infinity], upper = [-Infinity, -Infinity, -Infinity];
  for (let i = 0; i < positions.length; i++) {
    lower[i % 3] = Math.min(lower[i % 3], positions[i]);
    upper[i % 3] = Math.max(upper[i % 3], positions[i]);
  }
  return positions.length ? [lower, upper] : null;
}

function viewAngles3D(name) {
  const views = {oblique: [-.65, -.9], xy: [0, 0], xz: [0, Math.PI / 2], yz: [Math.PI / 2, Math.PI / 2]};
  if (!Object.hasOwn(views, name)) throw new Error("Unknown LPS view");
  return views[name];
}

function expand3DLayer(layer, isCT) {
  const vertices = decode3DBuffer(layer.positions_b64, Float32Array);
  const indices = decode3DBuffer(layer.indices_b64, Uint32Array);
  const normals = isCT ? null : decode3DBuffer(layer.normals_b64, Float32Array);
  const gray = isCT ? decode3DBuffer(layer.gray_b64, Uint8Array) : null;
  if (vertices.length !== layer.vertices * 3 || indices.length !== layer.faces * 3 ||
      layer.faces > 150000 || (normals && normals.length !== vertices.length) ||
      (gray && gray.length !== layer.vertices) || !vertices.every(Number.isFinite)) {
    throw new Error("Invalid bounded 3D layer");
  }
  const position = new Float32Array(indices.length * 3), normal = new Float32Array(position.length);
  const color = new Float32Array(position.length);
  indices.forEach((index, n) => {
    if (index >= layer.vertices) throw new Error("3D triangle index out of bounds");
    for (let axis = 0; axis < 3; axis++) {
      position[n * 3 + axis] = vertices[index * 3 + axis];
      normal[n * 3 + axis] = normals ? normals[index * 3 + axis] : 0;
      color[n * 3 + axis] = gray ? gray[index] / 255 : [1, .28, .16][axis];
    }
  });
  return {position, normal, color, isCT, count: indices.length};
}

class CardioFatScene3D {
  constructor(canvas) {
    this.canvas = canvas;
    this.gl = canvas.getContext("webgl", {alpha: true, antialias: true});
    if (!this.gl) throw new Error("WebGL không khả dụng. Bạn vẫn có thể xem CT và mask ở chế độ 2D.");
    this.layers = []; this.showCT = true; this.showFat = true; this.opacity = .95; this.ctOpacity = .18;
    const gl = this.gl;
    const shader = (type, code) => {
      const s = gl.createShader(type); gl.shaderSource(s, code); gl.compileShader(s);
      if (!gl.getShaderParameter(s, gl.COMPILE_STATUS)) throw new Error("Cannot compile local 3D shader");
      return s;
    };
    this.program = gl.createProgram();
    const vertex = shader(gl.VERTEX_SHADER, `attribute vec3 position, normal, color;
      uniform vec3 center; uniform mat3 rotation; uniform float radius, zoom, aspect;
      varying mediump vec3 tint; varying mediump vec3 viewNormal;
      void main(){vec3 q=rotation*(position-center)*zoom*min(aspect,1.0)/radius;
        gl_Position=vec4(q.x/aspect,q.y,q.z*.35,1.0);tint=color;
        viewNormal=rotation*normal;}`);
    const fragment = shader(gl.FRAGMENT_SHADER, `precision mediump float;
      varying mediump vec3 tint;varying mediump vec3 viewNormal;uniform float alpha;
      void main(){float light=1.0;float shine=0.0;
        if(length(viewNormal)>.1){vec3 n=normalize(viewNormal);
          light=.28+.48*abs(dot(n,normalize(vec3(-.4,.6,-1.0))))
            +.18*abs(dot(n,normalize(vec3(.8,-.3,-.5))));
          shine=.20*pow(abs(dot(n,normalize(vec3(-.2,.3,-1.0)))),24.0);}
        gl_FragColor=vec4(clamp(tint*light+vec3(shine),0.0,1.0),alpha);}`);
    gl.attachShader(this.program, vertex); gl.attachShader(this.program, fragment); gl.linkProgram(this.program);
    if (!gl.getProgramParameter(this.program, gl.LINK_STATUS)) throw new Error("Cannot link local 3D shader");
    gl.deleteShader(vertex); gl.deleteShader(fragment);
    this.uniform = Object.fromEntries(["center", "rotation", "radius", "zoom", "aspect", "alpha"].map(n => [n, gl.getUniformLocation(this.program, n)]));
    this.attributes = Object.fromEntries(["position", "normal", "color"].map(n => [n, gl.getAttribLocation(this.program, n)]));
    this.reset();
    canvas.addEventListener("pointerdown", event => {this.drag = [event.clientX, event.clientY, this.yaw, this.pitch]; canvas.setPointerCapture(event.pointerId);});
    canvas.addEventListener("pointermove", event => {
      if (!this.drag) return;
      this.yaw = this.drag[2] + (event.clientX - this.drag[0]) * .01;
      this.pitch = this.drag[3] + (event.clientY - this.drag[1]) * .01; this.draw();
    });
    canvas.addEventListener("pointerup", () => {this.drag = null;});
    canvas.addEventListener("pointercancel", () => {this.drag = null;});
    canvas.addEventListener("wheel", event => {event.preventDefault(); this.zoom = Math.max(.25, Math.min(5, this.zoom * (event.deltaY < 0 ? 1.1 : 1 / 1.1))); this.draw();}, {passive: false});
    canvas.addEventListener("keydown", event => {
      if(event.ctrlKey||event.metaKey||event.altKey)return;
      if (!['ArrowLeft', 'ArrowRight', 'ArrowUp', 'ArrowDown', 'Home'].includes(event.key)) return;
      event.preventDefault();
      if (event.key === 'Home') return this.reset();
      this.yaw += event.key === 'ArrowRight' ? .1 : event.key === 'ArrowLeft' ? -.1 : 0;
      this.pitch += event.key === 'ArrowUp' ? .1 : event.key === 'ArrowDown' ? -.1 : 0; this.draw();
    });
    this.observer = new ResizeObserver(() => this.draw()); this.observer.observe(canvas);
  }
  clear() {
    for (const layer of this.layers) for (const buffer of Object.values(layer.buffers)) this.gl.deleteBuffer(buffer);
    this.layers = []; this.volumeBounds = null; this.maskBounds = null; this.draw();
  }
  load(scene) {
    if (scene.format !== 'cardiofat-scene3d-v1' || scene.coordinate_system !== 'LPS' || scene.units !== 'mm') throw new Error("Unsupported 3D coordinate system");
    this.clear();
    const [lower, upper] = scene.bounds_lps_mm;
    if (![...lower, ...upper].every(Number.isFinite)) throw new Error('Invalid 3D bounds');
    this.volumeBounds = [lower, upper];
    const sources = [...scene.reference_planes.map(p => [p, true]), [scene.mesh, false]];
    try {
      for (const [source, isCT] of sources) {
        if (!source.faces) continue;
        const layer = expand3DLayer(source, isCT); layer.buffers = {};
        if (!isCT) this.maskBounds = bounds3D(layer.position);
        for (const name of ['position', 'normal', 'color']) {
          const buffer = this.gl.createBuffer(); this.gl.bindBuffer(this.gl.ARRAY_BUFFER, buffer);
          this.gl.bufferData(this.gl.ARRAY_BUFFER, layer[name], this.gl.STATIC_DRAW); layer.buffers[name] = buffer;
        }
        this.layers.push(layer);
      }
      this.fit("mask"); this.reset();
    } catch (error) {this.clear(); throw error;}
  }
  fit(mode) {
    const bounds = mode === "mask" ? this.maskBounds || this.volumeBounds : this.volumeBounds;
    if (!bounds) return;
    const [lower, upper] = bounds;
    this.center = lower.map((value, axis) => (value + upper[axis]) / 2);
    this.radius = Math.max(1, Math.hypot(...upper.map((value, axis) => value - lower[axis])) / 2);
    this.zoom = .95; this.draw();
  }
  setView(name) {[this.yaw, this.pitch] = viewAngles3D(name); this.draw();}
  reset() {this.zoom = .95; this.setView("oblique");}
  draw() {
    const gl = this.gl;
    const width = Math.max(1, Math.round(this.canvas.clientWidth * Math.min(2, window.devicePixelRatio || 1)));
    const height = Math.max(1, Math.round(this.canvas.clientHeight * Math.min(2, window.devicePixelRatio || 1)));
    if (this.canvas.width !== width || this.canvas.height !== height) {this.canvas.width = width; this.canvas.height = height;}
    gl.viewport(0, 0, width, height); gl.clearColor(0, 0, 0, 0); gl.clear(gl.COLOR_BUFFER_BIT | gl.DEPTH_BUFFER_BIT);
    if (!this.layers.length) return;
    gl.useProgram(this.program); gl.enable(gl.DEPTH_TEST); gl.enable(gl.BLEND); gl.blendFunc(gl.SRC_ALPHA, gl.ONE_MINUS_SRC_ALPHA);
    gl.uniform3fv(this.uniform.center, this.center); gl.uniformMatrix3fv(this.uniform.rotation, false, rotation3D(this.yaw, this.pitch));
    gl.uniform1f(this.uniform.radius, this.radius); gl.uniform1f(this.uniform.zoom, this.zoom); gl.uniform1f(this.uniform.aspect, width / height);
    for (const layer of this.layers) {
      if (layer.isCT ? !this.showCT : !this.showFat) continue;
      gl.depthMask(!layer.isCT); gl.uniform1f(this.uniform.alpha, layer.isCT ? this.ctOpacity : this.opacity);
      for (const name of ['position', 'normal', 'color']) {
        gl.bindBuffer(gl.ARRAY_BUFFER, layer.buffers[name]); gl.enableVertexAttribArray(this.attributes[name]);
        gl.vertexAttribPointer(this.attributes[name], 3, gl.FLOAT, false, 0, 0);
      }
      gl.drawArrays(gl.TRIANGLES, 0, layer.count);
    }
    gl.depthMask(true);
  }
}
if (typeof window !== 'undefined') window.CardioFatScene3D = CardioFatScene3D;
if (typeof module !== 'undefined') module.exports = {decode3DBuffer, rotation3D, expand3DLayer, bounds3D, viewAngles3D, CardioFatScene3D};
