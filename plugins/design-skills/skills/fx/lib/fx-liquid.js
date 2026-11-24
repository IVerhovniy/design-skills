/* FX.liquid — liquid inside a shape (WebGL 2): a picture with transparency is the shape and its colours; the liquid is
   the shape's own colour, deeper, with a gently moving surface and a few bubbles that are gone at the surface.
   fill is a share of what the shape holds, not of its height: a shape wide at the top fills slowly at the bottom. */
(function () {
  const VERT = `#version 300 es
  in vec2 aPos; out vec2 vUv;
  void main() { vUv = vec2(aPos.x * 0.5 + 0.5, 0.5 - aPos.y * 0.5); gl_Position = vec4(aPos, 0.0, 1.0); }`;

  const FRAG = `#version 300 es
  precision highp float;
  in vec2 vUv; out vec4 outColor;
  uniform sampler2D uShape; uniform vec2 uSize; uniform vec4 uInk;   // uInk: the shape's ink box, left top right bottom, px
  uniform float uLevel, uTime, uPulse; uniform vec3 uTint;

  float hash(float n) { return fract(sin(n) * 43758.5453); }
  float surface(float x) {
    float base = uInk.w - uLevel * (uInk.w - uInk.y);
    return base + (1.8 + 2.5 * uPulse) * sin(x * 0.050 + uTime * 1.8) + 0.9 * sin(x * 0.115 - uTime * 2.6 + 1.3);
  }
  void main() {
    vec2 p = vUv * uSize;
    vec4 s = texture(uShape, vUv);
    float w = uInk.z - uInk.x, h = uInk.w - uInk.y, d = p.y - surface(p.x);   // d > 0: inside the liquid
    vec3 liquid = mix(s.rgb, s.rgb * uTint, 0.65) * (1.0 - 0.08 * clamp(d / (0.7 * h), 0.0, 1.0));   // darker towards the bottom
    for (int i = 0; i < 7; i++) {
      float f = float(i), speed = 8.0 + hash(f * 3.3) * 8.0;
      vec2 b = vec2(uInk.x + w * (0.2 + 0.6 * hash(f * 7.1)) + 1.5 * sin(uTime * 1.7 + f), uInk.w - mod(uTime * speed + hash(f * 1.7) * h, h));
      float r = 1.0 + hash(f * 5.9) * 1.3;
      float m = (1.0 - smoothstep(r - 0.6, r + 0.6, length(p - b))) * step(surface(b.x) + 4.0, b.y);
      liquid = mix(liquid, liquid + 0.25, 0.5 * m);
    }
    vec3 col = mix(s.rgb, liquid, smoothstep(-1.2, 1.2, d));          // a soft boundary, no line on the surface
    outColor = vec4(col * s.a, s.a);
  }`;

  /* rows — ink per pixel row of the shape, top to bottom → fill (0–1 of what it holds) → level (0–1 of its ink height,
     from the bottom). Empty rows above, below and inside the shape hold nothing. */
  function levelTable(rows) {
    const top = rows.findIndex(v => v > 0), bottom = rows.length - [...rows].reverse().findIndex(v => v > 0);
    const below = [0];                                                  // what the shape holds under each row, from the bottom
    for (let y = bottom - 1; y >= top; y--) below.push(below[below.length - 1] + rows[y]);
    const total = below[below.length - 1];
    return fill => {
      const want = Math.min(1, Math.max(0, fill)) * total; let k = 0;
      while (k < below.length - 1 && below[k + 1] < want) k++;
      const row = rows[bottom - 1 - k], part = k < below.length - 1 && row > 0 ? (want - below[k]) / row : 0;
      return (k + part) / (bottom - top);
    };
  }

  // The shape's ink, measured at 2 px per design px: rows for levelTable, and its box in design px.
  function inkOf(img, w, h) {
    const c = document.createElement('canvas'); c.width = w * 2; c.height = h * 2;
    const g = c.getContext('2d'); g.drawImage(img, 0, 0, c.width, c.height);
    const a = g.getImageData(0, 0, c.width, c.height).data, rows = [];
    let x0 = c.width, x1 = 0;
    for (let y = 0; y < c.height; y++) {
      let s = 0;
      for (let x = 0; x < c.width; x++) { const v = a[(y * c.width + x) * 4 + 3]; s += v; if (v) { x0 = Math.min(x0, x); x1 = Math.max(x1, x + 1); } }
      rows.push(s);
    }
    const top = rows.findIndex(v => v > 0), bottom = rows.length - [...rows].reverse().findIndex(v => v > 0);
    return {rows, box: [x0 / 2, top / 2, x1 / 2, bottom / 2]};
  }

  function program(gl) {
    const sh = (type, src) => {
      const s = gl.createShader(type); gl.shaderSource(s, src); gl.compileShader(s);
      if (!gl.getShaderParameter(s, gl.COMPILE_STATUS)) throw new Error('FX.liquid shader: ' + gl.getShaderInfoLog(s));
      return s;
    };
    const p = gl.createProgram();
    gl.attachShader(p, sh(gl.VERTEX_SHADER, VERT)); gl.attachShader(p, sh(gl.FRAGMENT_SHADER, FRAG)); gl.linkProgram(p);
    if (!gl.getProgramParameter(p, gl.LINK_STATUS)) throw new Error('FX.liquid link: ' + gl.getProgramInfoLog(p));
    return p;
  }

  /* canvas — laid out at the shape's size in CSS (its width and height are the design size); src — the shape picture.
     scale — canvas px per design px: match the size on screen, a larger canvas is shrunk without smoothing.
     tint — what the shape's colour is multiplied by in the liquid, e.g. [1, .72, 1.02] makes a pink deeper and pinker.
     → {state: {fill, pulse}, render(t)}: tween state.fill on M.tl; pulse 0–1 lifts the surface waves; render(t) in FX.onFrame. */
  async function liquid(canvas, {src, scale = devicePixelRatio, tint = [0.8, 0.8, 0.8]}) {
    const W = canvas.offsetWidth, H = canvas.offsetHeight;
    if (!W || !H) throw new Error('FX.liquid: give the canvas its size in CSS before mounting');
    canvas.width = Math.round(W * scale); canvas.height = Math.round(H * scale);
    // preserveDrawingBuffer: the wave reads this canvas (data-dw-live) after it is drawn
    const gl = canvas.getContext('webgl2', {premultipliedAlpha: true, preserveDrawingBuffer: true, antialias: false});
    if (!gl) throw new Error('FX.liquid: WebGL 2 is not available');
    const prog = program(gl); gl.useProgram(prog);

    gl.bindBuffer(gl.ARRAY_BUFFER, gl.createBuffer());
    gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1, -1, 1, -1, -1, 1, 1, 1]), gl.STATIC_DRAW);
    const loc = gl.getAttribLocation(prog, 'aPos'); gl.enableVertexAttribArray(loc); gl.vertexAttribPointer(loc, 2, gl.FLOAT, false, 0, 0);

    const img = new Image(); img.src = src; await img.decode();
    const ink = inkOf(img, W, H), levelOf = levelTable(ink.rows);
    gl.bindTexture(gl.TEXTURE_2D, gl.createTexture());
    gl.pixelStorei(gl.UNPACK_PREMULTIPLY_ALPHA_WEBGL, false);
    gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, gl.RGBA, gl.UNSIGNED_BYTE, img); gl.generateMipmap(gl.TEXTURE_2D);
    for (const [k, v] of [[gl.TEXTURE_MIN_FILTER, gl.LINEAR_MIPMAP_LINEAR], [gl.TEXTURE_MAG_FILTER, gl.LINEAR],
                          [gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE], [gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE]]) gl.texParameteri(gl.TEXTURE_2D, k, v);

    const U = n => gl.getUniformLocation(prog, n);
    gl.uniform2f(U('uSize'), W, H); gl.uniform4f(U('uInk'), ...ink.box); gl.uniform3f(U('uTint'), ...tint);
    gl.viewport(0, 0, canvas.width, canvas.height);

    const state = {fill: 0.5, pulse: 0};
    const render = (t = 0) => {
      gl.uniform1f(U('uLevel'), levelOf(state.fill)); gl.uniform1f(U('uTime'), t); gl.uniform1f(U('uPulse'), state.pulse);
      gl.clearColor(0, 0, 0, 0); gl.clear(gl.COLOR_BUFFER_BIT); gl.drawArrays(gl.TRIANGLE_STRIP, 0, 4);
    };
    render();
    return {state, render};
  }

  if (typeof window === 'object') (window.FX = window.FX || {}).liquid = liquid;
  if (typeof module === 'object') module.exports = {levelTable};
})();
