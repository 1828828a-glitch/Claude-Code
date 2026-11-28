/* ---- engine/gl.js ----
   描画の土台。レンダラー、全画面パス、HDR のレンダーターゲット、仕上げ（ブルーム・トーンマップ・粒子）、シーン間の切り替え。
   シーンは「線形 HDR の色」を渡されたターゲットに描くだけ。トーンマップや粒子は最後に1回だけここでかける。
   こうしておくと、どのシーンも同じフィルムで撮ったような見た目にそろう。 */
(function () {
  'use strict';
  const BS = window.BS;
  const T = window.THREE;
  const GL = (BS.gl = { ok: false });
  if (!T) { GL.error = 'three.js を読み込めませんでした'; return; }

  // ---------- GLSL の共通部品（名前はすべて bs で始める） ----------
  BS.glsl = {};
  BS.glsl.vert = /* glsl */ `varying vec2 vUv; void main(){ vUv = uv; gl_Position = vec4(position.xy, 0.0, 1.0); }`;
  // 3D の板に貼るシェーダー用の頂点シェーダー（uv を渡すだけ）
  BS.glsl.vertMesh = /* glsl */ `varying vec2 vUv; void main(){ vUv = uv; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }`;
  BS.glsl.common = /* glsl */ `
#define BS_PI 3.14159265359
float bsLuma(vec3 c){ return dot(c, vec3(0.2126, 0.7152, 0.0722)); }
float bsHash(vec2 p){ vec3 q = fract(vec3(p.xyx) * 0.1031); q += dot(q, q.yzx + 33.33); return fract((q.x + q.y) * q.z); }
float bsIGN(vec2 p){ return fract(52.9829189 * fract(dot(p, vec2(0.06711056, 0.00583715)))); }
vec3 bsAces(vec3 x){ return clamp((x * (2.51 * x + 0.03)) / (x * (2.43 * x + 0.59) + 0.14), 0.0, 1.0); }
vec3 bsToSrgb(vec3 c){ c = max(c, 0.0); return mix(c * 12.92, 1.055 * pow(c, vec3(1.0 / 2.4)) - 0.055, step(0.0031308, c)); }
`;
  BS.glsl.noise = /* glsl */ `
float bsNoise(vec2 p){ vec2 i = floor(p), f = fract(p); vec2 u = f * f * (3.0 - 2.0 * f);
  return mix(mix(bsHash(i), bsHash(i + vec2(1, 0)), u.x), mix(bsHash(i + vec2(0, 1)), bsHash(i + vec2(1, 1)), u.x), u.y); }
float bsFbm(vec2 p){ float a = 0.5, s = 0.0; for (int i = 0; i < 5; i++){ s += a * bsNoise(p); p = p * 2.03 + 17.1; a *= 0.5; } return s; }
`;

  // ---------- 全画面パス ----------
  // 画面いっぱいの三角形1枚にシェーダーを貼る。new BS.Pass(frag, uniforms).render(target)（target が null なら画面）
  const triGeo = new T.BufferGeometry();
  triGeo.setAttribute('position', new T.BufferAttribute(new Float32Array([-1, -1, 0, 3, -1, 0, -1, 3, 0]), 3));
  triGeo.setAttribute('uv', new T.BufferAttribute(new Float32Array([0, 0, 2, 0, 0, 2]), 2));
  const triMesh = new T.Mesh(triGeo);
  triMesh.frustumCulled = false;
  const triScene = new T.Scene(); triScene.add(triMesh);
  const triCam = new T.OrthographicCamera(-1, 1, 1, -1, 0, 1);

  class Pass {
    constructor(frag, uniforms = {}, opts = {}) {
      this.material = new T.ShaderMaterial({ vertexShader: BS.glsl.vert, fragmentShader: frag, uniforms, depthTest: false, depthWrite: false, toneMapped: false, ...opts });
      this.uniforms = this.material.uniforms;
    }
    render(target) {
      const r = GL.renderer;
      triMesh.material = this.material;
      r.setRenderTarget(target || null);
      r.render(triScene, triCam);
    }
  }
  BS.Pass = Pass;

  // ---------- レンダラー ----------
  GL.init = function (canvas) {
    let r;
    try {
      r = new T.WebGLRenderer({ canvas, antialias: false, alpha: false, stencil: false, powerPreference: 'high-performance' });
    } catch (e) { GL.error = 'WebGL が使えません'; return false; }
    if (!r.capabilities.isWebGL2) { GL.error = 'WebGL2 が要ります'; return false; }
    GL.renderer = r;
    r.toneMapping = T.NoToneMapping;               // トーンマップは仕上げパスでかける
    r.outputColorSpace = T.LinearSRGBColorSpace;   // sRGB への変換も仕上げパスで
    r.shadowMap.enabled = true;
    r.shadowMap.type = T.PCFSoftShadowMap;
    const gl = r.getContext();
    GL.floatOK = !!gl.getExtension('EXT_color_buffer_float');
    gl.getExtension('OES_texture_float_linear');
    GL.hdrType = GL.floatOK ? T.HalfFloatType : T.UnsignedByteType;
    const dbg = gl.getExtension('WEBGL_debug_renderer_info');
    GL.rendererName = dbg ? gl.getParameter(dbg.UNMASKED_RENDERER_WEBGL) : 'unknown';
    // ソフトウェア描画（仮想マシンや古い端末）なら最初から一番軽い段階に落とす
    if (/SwiftShader|llvmpipe|Software/i.test(GL.rendererName) && !BS.params.quality) {
      BS.quality.tier = 'low'; BS.quality.maxPixels = 960 * 540;
    }
    GL.size = { w: 2, h: 2, cssW: 1, cssH: 1, bufW: 2, bufH: 2, aspect: 1, scale: 0 };
    GL.targets = {};
    GL.post = new Post();
    GL.ok = true;
    canvas.addEventListener('webglcontextlost', (e) => { e.preventDefault(); GL.lost = true; });
    canvas.addEventListener('webglcontextrestored', () => { GL.lost = false; GL.resize(true); });
    return true;
  };

  // HDR のレンダーターゲット。シーンが反射やぼかしの下書きに使うときもこれを呼ぶ
  GL.makeTarget = function (w, h, o = {}) {
    const rt = new T.WebGLRenderTarget(Math.max(1, w | 0), Math.max(1, h | 0), {
      type: o.type || GL.hdrType, minFilter: T.LinearFilter, magFilter: T.LinearFilter,
      depthBuffer: o.depth !== false, stencilBuffer: false, samples: o.samples || 0,
    });
    rt.texture.colorSpace = T.NoColorSpace;
    return rt;
  };

  // 画面の大きさと画素の予算から内部解像度を決める。変わったときだけ true
  GL.resize = function (force) {
    const r = GL.renderer; if (!r) return false;
    const c = r.domElement, cssW = Math.max(1, c.clientWidth), cssH = Math.max(1, c.clientHeight);
    let dpr = Math.min(window.devicePixelRatio || 1, BS.quality.dprCap);
    const budget = Math.sqrt(BS.quality.maxPixels / (cssW * cssH * dpr * dpr));
    if (budget < 1) dpr *= budget;
    const bufW = Math.max(2, Math.round(cssW * dpr)), bufH = Math.max(2, Math.round(cssH * dpr));
    const s = GL.size;
    if (!force && s.bufW === bufW && s.bufH === bufH && s.scale === BS.quality.scale && s.cssW === cssW && s.cssH === cssH) return false;
    Object.assign(s, { cssW, cssH, bufW, bufH, dpr, scale: BS.quality.scale });
    r.setPixelRatio(1);
    r.setSize(bufW, bufH, false);
    s.w = Math.max(2, Math.round(bufW * BS.quality.scale)); s.h = Math.max(2, Math.round(bufH * BS.quality.scale));
    s.aspect = s.w / s.h;
    for (const k of ['a', 'b', 'mix']) {
      if (GL.targets[k]) GL.targets[k].dispose();
      GL.targets[k] = GL.makeTarget(s.w, s.h, { depth: k !== 'mix', samples: k !== 'mix' && BS.quality.tier === 'high' ? 4 : 0 });
    }
    GL.post.resize(s.w, s.h);
    return true;
  };

  GL.draw = function (scene, camera, target) {
    const r = GL.renderer;
    r.setRenderTarget(target || null);
    r.clear();
    r.render(scene, camera);
  };

  // ---------- 仕上げ ----------
  // シーンごとに post で上書きできる。切り替え中は2つのシーンの値を混ぜる
  const POST = {
    exposure: 1.0,     // トーンマップ前の明るさ
    tonemap: 1.0,      // 1 = フィルム調、0 = そのまま（白いスライドを真っ白に保つときは 0）
    bloom: 0.07,       // にじみの量
    vignette: 0.2,     // 周辺減光
    grain: 0.025,      // フィルムの粒
    ca: 0.001,         // 色収差
    saturation: 1.0,
    contrast: 1.0,
    lift: [0, 0, 0],   // 暗部に足す色
    gain: [1, 1, 1],   // 全体に掛ける色
    fade: 0.0,         // fadeColor へのフェード
    fadeColor: [0, 0, 0],
  };
  BS.POST = POST;
  BS.mixPost = function (a, b, t) {
    const o = {};
    for (const k in POST) {
      const va = a[k] === undefined ? POST[k] : a[k], vb = b[k] === undefined ? POST[k] : b[k];
      o[k] = Array.isArray(va) ? va.map((v, i) => v + (vb[i] - v) * t) : va + (vb - va) * t;
    }
    return o;
  };

  // 縮小（13点）と拡大（テント9点）を段ごとに往復するブルーム
  const DOWN = BS.glsl.common + /* glsl */ `
uniform sampler2D tSrc; uniform vec2 uTexel; uniform float uFirst; varying vec2 vUv;
vec3 tap(vec2 o){ vec3 c = texture2D(tSrc, vUv + o * uTexel).rgb;
  if (uFirst > 0.5){ c = min(c, vec3(50.0)); c /= 1.0 + bsLuma(c) * 0.3; }   // 一番上の段だけ、強すぎる点を丸める
  return c; }
void main(){
  vec3 c = tap(vec2(0)) * 0.125;
  c += (tap(vec2(-1, -1)) + tap(vec2(1, -1)) + tap(vec2(-1, 1)) + tap(vec2(1, 1))) * 0.125;
  c += (tap(vec2(-2, 0)) + tap(vec2(2, 0)) + tap(vec2(0, -2)) + tap(vec2(0, 2))) * 0.0625;
  c += (tap(vec2(-2, -2)) + tap(vec2(2, -2)) + tap(vec2(-2, 2)) + tap(vec2(2, 2))) * 0.03125;
  gl_FragColor = vec4(c, 1.0);
}`;
  const UP = /* glsl */ `
uniform sampler2D tSrc; uniform sampler2D tBase; uniform vec2 uTexel; uniform float uW; varying vec2 vUv;
void main(){
  vec2 t = uTexel;
  vec3 s = texture2D(tSrc, vUv).rgb * 4.0;
  s += (texture2D(tSrc, vUv + vec2(t.x, 0)).rgb + texture2D(tSrc, vUv - vec2(t.x, 0)).rgb + texture2D(tSrc, vUv + vec2(0, t.y)).rgb + texture2D(tSrc, vUv - vec2(0, t.y)).rgb) * 2.0;
  s += texture2D(tSrc, vUv + t).rgb + texture2D(tSrc, vUv - t).rgb + texture2D(tSrc, vUv + vec2(t.x, -t.y)).rgb + texture2D(tSrc, vUv + vec2(-t.x, t.y)).rgb;
  gl_FragColor = vec4(texture2D(tBase, vUv).rgb + s / 16.0 * uW, 1.0);
}`;
  const FINAL = BS.glsl.common + /* glsl */ `
uniform sampler2D tScene; uniform sampler2D tBloom; uniform vec2 uRes; uniform float uTime;
uniform float uExposure, uTonemap, uBloom, uBloomK, uVignette, uGrain, uCA, uSat, uCon, uFade;
uniform vec3 uLift, uGain, uFadeColor;
varying vec2 vUv;
vec3 fetch(vec2 uv){ return mix(texture2D(tScene, uv).rgb, texture2D(tBloom, uv).rgb * uBloomK, uBloom); }
void main(){
  vec2 c = vUv - 0.5;
  vec3 col;
  if (uCA > 0.00005){ vec2 o = c * dot(c, c) * uCA * 8.0; col = vec3(fetch(vUv - o).r, fetch(vUv).g, fetch(vUv + o).b); }
  else col = fetch(vUv);
  col *= uExposure;
  vec2 vc = c * vec2(mix(1.0, uRes.x / uRes.y, 0.35), 1.0);
  col *= mix(1.0, smoothstep(0.95, 0.25, length(vc)), uVignette);
  col = mix(clamp(col, 0.0, 1.0), bsAces(col), uTonemap);
  float l = bsLuma(col);
  col = mix(vec3(l), col, uSat);
  col = (col - 0.18) * uCon + 0.18;
  col = col * uGain + uLift * (1.0 - col);
  col = mix(col, uFadeColor, uFade);
  col = bsToSrgb(clamp(col, 0.0, 1.0));
  float n = bsHash(gl_FragCoord.xy + fract(uTime * 7.13) * 911.0) - 0.5;
  col += n * uGrain * (0.6 + 0.4 * (1.0 - l));
  col += (bsIGN(gl_FragCoord.xy) - 0.5) / 255.0;      // ディザ。空のグラデーションに段が出ないように
  gl_FragColor = vec4(col, 1.0);
}`;
  // A から B への切り替え。uType: 0 fade / 1 iris（円が開く）/ 2 wipe（ゆらぐ境目）/ 3 flash（白を通る）/ 4 cut / 5 slide（横に送る）/ 6 doors（中央から左右に開く）
  const TRANS = BS.glsl.common + BS.glsl.noise + /* glsl */ `
uniform sampler2D tA; uniform sampler2D tB; uniform float uP; uniform int uType; uniform vec2 uCenter; uniform vec2 uDir;
uniform float uAspect; uniform vec3 uColor; uniform float uR0; varying vec2 vUv;
void main(){
  vec3 a = texture2D(tA, vUv).rgb, b = texture2D(tB, vUv).rgb, col;
  if (uType == 1){
    vec2 d = (vUv - uCenter) * vec2(uAspect, 1.0);
    float maxR = length(max(abs(uCenter), abs(uCenter - 1.0)) * vec2(uAspect, 1.0)) + 0.02;
    float e = uP < 0.5 ? 4.0 * uP * uP * uP : 1.0 - pow(-2.0 * uP + 2.0, 3.0) / 2.0;
    float r = mix(uR0, maxR, e), dist = length(d) - r;
    float inside = 1.0 - smoothstep(-0.002, 0.002, dist);
    float ring = exp(-abs(dist) * 90.0) * (1.0 - smoothstep(0.6, 1.0, uP));
    vec2 dir = normalize(d + 1e-5) / vec2(uAspect, 1.0);
    vec3 aPushed = texture2D(tA, vUv + dir * ring * 0.02).rgb;          // 縁のすぐ外側の絵をわずかに押し出す
    col = mix(aPushed, b, inside) + uColor * ring * 1.6;
  } else if (uType == 2){
    float n = bsFbm(vUv * vec2(uAspect, 1.0) * 4.0);
    float x = dot(vUv - 0.5, normalize(uDir)) + 0.5;
    float m = smoothstep(-0.05, 0.05, uP * 1.3 - 0.15 - x + (n - 0.5) * 0.18);
    col = mix(a, b, m);
  } else if (uType == 3){
    col = mix(mix(a, uColor * 3.0, smoothstep(0.0, 0.45, uP)), b, smoothstep(0.45, 1.0, uP));
  } else if (uType == 4){
    col = uP < 0.5 ? a : b;
  } else if (uType == 5){
    float e = uP < 0.5 ? 4.0 * uP * uP * uP : 1.0 - pow(-2.0 * uP + 2.0, 3.0) / 2.0;
    vec2 o = normalize(uDir) * e;
    vec2 ua = vUv + o, ub = vUv + o - normalize(uDir);
    bool inA = all(greaterThanEqual(ua, vec2(0.0))) && all(lessThanEqual(ua, vec2(1.0)));
    col = inA ? texture2D(tA, ua).rgb : texture2D(tB, ub).rgb;
  } else if (uType == 6){
    float e = uP < 0.5 ? 4.0 * uP * uP * uP : 1.0 - pow(-2.0 * uP + 2.0, 3.0) / 2.0;
    float x = abs(vUv.x - 0.5) * 2.0, edge = x - e;
    float open = 1.0 - smoothstep(-0.003, 0.003, edge);
    float rim = exp(-abs(edge) * 80.0) * (1.0 - smoothstep(0.7, 1.0, uP));
    vec2 o = vec2(sign(vUv.x - 0.5) * e * 0.5, 0.0);                     // 古い絵は扉のように左右へ押し開かれる
    col = mix(texture2D(tA, clamp(vUv - o, 0.0, 1.0)).rgb, b, open) + uColor * rim * 1.4;
  } else {
    col = mix(a, b, smoothstep(0.0, 1.0, uP));
  }
  gl_FragColor = vec4(col, 1.0);
}`;
  const TYPES = { fade: 0, iris: 1, wipe: 2, flash: 3, cut: 4, slide: 5, doors: 6 };

  class Post {
    constructor() {
      this.levels = [];
      this.down = new Pass(DOWN, { tSrc: { value: null }, uTexel: { value: new T.Vector2() }, uFirst: { value: 0 } });
      this.up = new Pass(UP, { tSrc: { value: null }, tBase: { value: null }, uTexel: { value: new T.Vector2() }, uW: { value: 1 } });
      this.final = new Pass(FINAL, {
        tScene: { value: null }, tBloom: { value: null }, uRes: { value: new T.Vector2() }, uTime: { value: 0 },
        uExposure: { value: 1 }, uTonemap: { value: 1 }, uBloom: { value: 0 }, uBloomK: { value: 1 }, uVignette: { value: 0 }, uGrain: { value: 0 }, uCA: { value: 0 },
        uSat: { value: 1 }, uCon: { value: 1 }, uFade: { value: 0 },
        uLift: { value: new T.Vector3() }, uGain: { value: new T.Vector3(1, 1, 1) }, uFadeColor: { value: new T.Vector3() },
      });
      this.trans = new Pass(TRANS, {
        tA: { value: null }, tB: { value: null }, uP: { value: 0 }, uType: { value: 0 }, uCenter: { value: new T.Vector2(0.5, 0.5) },
        uDir: { value: new T.Vector2(1, 0) }, uAspect: { value: 1 }, uColor: { value: new T.Vector3(1, 1, 1) }, uR0: { value: 0.01 },
      });
    }
    resize(w, h) {
      for (const l of this.levels) { l.d.dispose(); l.u.dispose(); }
      this.levels = [];
      let lw = w, lh = h;
      for (let i = 0; i < BS.quality.pick(6, 6, 5); i++) {
        lw = Math.max(2, lw >> 1); lh = Math.max(2, lh >> 1);
        this.levels.push({ w: lw, h: lh, d: GL.makeTarget(lw, lh, { depth: false }), u: GL.makeTarget(lw, lh, { depth: false }) });
      }
      this.w = w; this.h = h;
    }
    transition(texA, texB, p, tr, target) {
      const u = this.trans.uniforms;
      u.tA.value = texA; u.tB.value = texB; u.uP.value = p;
      u.uType.value = TYPES[tr.type] == null ? 0 : TYPES[tr.type];
      const c = tr.center || [0.5, 0.5]; u.uCenter.value.set(c[0], c[1]);
      const d = tr.dir || [1, 0]; u.uDir.value.set(d[0], d[1]);
      const k = tr.color || [1, 1, 1]; u.uColor.value.set(k[0], k[1], k[2]);
      u.uAspect.value = this.w / this.h; u.uR0.value = tr.r0 == null ? 0.01 : tr.r0;
      this.trans.render(target);
    }
    render(src, p, time) {
      let bloomTex = src;
      if (p.bloom > 0.002) {
        const L = this.levels, du = this.down.uniforms, uu = this.up.uniforms;
        let s = src, sw = this.w, sh = this.h;
        for (let i = 0; i < L.length; i++) {
          du.tSrc.value = s; du.uTexel.value.set(1 / sw, 1 / sh); du.uFirst.value = i === 0 ? 1 : 0;
          this.down.render(L[i].d); s = L[i].d.texture; sw = L[i].w; sh = L[i].h;
        }
        let acc = L[L.length - 1].d.texture;
        for (let i = L.length - 2; i >= 0; i--) {
          uu.tSrc.value = acc; uu.tBase.value = L[i].d.texture; uu.uTexel.value.set(1 / L[i + 1].w, 1 / L[i + 1].h); uu.uW.value = 0.85;
          this.up.render(L[i].u); acc = L[i].u.texture;
        }
        bloomTex = acc;
        let norm = 0; for (let i = 0; i < L.length; i++) norm += Math.pow(0.85, i);   // 段を足した明るさを1に戻す
        this.final.uniforms.uBloomK.value = 1 / norm;
      }
      const f = this.final.uniforms;
      f.tScene.value = src; f.tBloom.value = bloomTex; f.uRes.value.set(this.w, this.h); f.uTime.value = time;
      f.uExposure.value = p.exposure; f.uTonemap.value = p.tonemap; f.uBloom.value = bloomTex === src ? 0 : p.bloom;
      f.uVignette.value = p.vignette; f.uGrain.value = p.grain; f.uCA.value = p.ca; f.uSat.value = p.saturation; f.uCon.value = p.contrast;
      f.uFade.value = p.fade; f.uLift.value.fromArray(p.lift); f.uGain.value.fromArray(p.gain); f.uFadeColor.value.fromArray(p.fadeColor);
      this.final.render(null);
    }
  }
})();
