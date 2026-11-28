/* ---- engine/kit.js ----
   どの世界でも使う部品。同じ部品から組むと、世界が変わっても同じ写真家が撮ったように見える。
     kit.sky(o)          空のドーム。天頂・地平・太陽・星をシェーダーで描く
     kit.orb(o)          主役の光の球。芯と、にじむ光輪と、周りを照らす点光源
     kit.glowTex()       光輪用の放射状グラデーション
     kit.water(o)        水面。鏡映しの反射（シーンを上下反転して描き直す）と、太陽のきらめき
     kit.conifers(o)     低ポリゴンの針葉樹の林（InstancedMesh）
     kit.ridges(o)       遠くの山並み
     kit.envMap(fn)      金属やガラスに映り込ませる環境マップを、小さなシーンから作る
     kit.lerp3 / kit.path  カメラの道のり
   色はすべて線形 HDR。1 を超える値はブルームでにじむ。 */
(function () {
  'use strict';
  const BS = window.BS, T = window.THREE;
  if (!T) return;
  const K = (BS.kit = {});

  // ---------- 空 ----------
  const SKY_V = /* glsl */ `varying vec3 vDir; void main(){ vDir = position; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); gl_Position.z = gl_Position.w; }`;
  const SKY_F = BS.glsl.common + BS.glsl.noise + /* glsl */ `
uniform vec3 uZenith, uHorizon, uGround, uSunDir, uSunCol; uniform float uSunSize, uGlow, uStars, uHaze;
varying vec3 vDir;
void main(){
  vec3 d = normalize(vDir);
  float h = d.y;
  vec3 col = mix(uHorizon, uZenith, pow(smoothstep(-0.02, 0.75, h), 0.6));
  col = mix(col, uHorizon * 1.15, exp(-max(h, 0.0) * 14.0) * uHaze);          // 地平のかすみ
  float sd = max(dot(d, normalize(uSunDir)), 0.0);
  col += uSunCol * (pow(sd, 6.0) * 0.25 + pow(sd, 60.0) * 0.6) * uGlow;
  col += uSunCol * 14.0 * smoothstep(1.0 - uSunSize, 1.0 - uSunSize * 0.6, sd);
  if (uStars > 0.0 && h > 0.0){
    vec2 g = vec2(atan(d.z, d.x) * 180.0, h * 260.0);
    float s = step(0.996, bsHash(floor(g))) * smoothstep(0.0, 0.3, h);
    col += vec3(1.0, 0.95, 0.9) * s * uStars * (0.5 + 0.5 * bsHash(floor(g) + 3.1));
  }
  col = mix(col, uGround, smoothstep(0.0, -0.08, h));
  gl_FragColor = vec4(col, 1.0);
}`;
  K.sky = function (o = {}) {
    const v3 = (a) => new T.Vector3().fromArray(a);
    const u = {
      uZenith: { value: v3(o.zenith || [0.05, 0.1, 0.25]) }, uHorizon: { value: v3(o.horizon || [0.8, 0.6, 0.45]) }, uGround: { value: v3(o.ground || [0.05, 0.05, 0.06]) },
      uSunDir: { value: v3(o.sunDir || [0, 0.1, -1]).normalize() }, uSunCol: { value: v3(o.sunCol || [1, 0.8, 0.6]) },
      uSunSize: { value: o.sunSize == null ? 0.0006 : o.sunSize }, uGlow: { value: o.glow == null ? 1 : o.glow }, uStars: { value: o.stars || 0 }, uHaze: { value: o.haze == null ? 0.6 : o.haze },
    };
    const mesh = new T.Mesh(new T.SphereGeometry(1, 48, 24), new T.ShaderMaterial({ vertexShader: SKY_V, fragmentShader: SKY_F, uniforms: u, side: T.BackSide, depthWrite: false, fog: false }));
    mesh.scale.setScalar(o.radius || 3000); mesh.renderOrder = -10; mesh.frustumCulled = false;
    return { mesh, uniforms: u, follow(cam) { mesh.position.copy(cam.position); } };
  };

  // ---------- 光輪のテクスチャ ----------
  let glow = null;
  K.glowTex = function () {
    if (glow) return glow;
    const c = document.createElement('canvas'); c.width = c.height = 128;
    const g = c.getContext('2d'), gr = g.createRadialGradient(64, 64, 0, 64, 64, 64);
    gr.addColorStop(0, 'rgba(255,255,255,1)'); gr.addColorStop(0.18, 'rgba(255,255,255,0.55)'); gr.addColorStop(0.45, 'rgba(255,255,255,0.12)'); gr.addColorStop(1, 'rgba(255,255,255,0)');
    g.fillStyle = gr; g.fillRect(0, 0, 128, 128);
    glow = new T.CanvasTexture(c); glow.colorSpace = T.NoColorSpace;
    return glow;
  };
  K.halo = function (color, size) {
    const m = new T.SpriteMaterial({ map: K.glowTex(), color: new T.Color().fromArray(color), blending: T.AdditiveBlending, depthWrite: false, transparent: true, fog: false });
    const s = new T.Sprite(m); s.scale.setScalar(size); return s;
  };

  // ---------- 主役の光の球 ----------
  // 工藤さん自身。どの世界でも同じ大きさ、同じ色で出す（大きさが変わらないことが話の芯になる場面がある）
  K.ORB = [5.2, 4.2, 3.0];
  K.orb = function (o = {}) {
    const r = o.radius || 0.18, col = o.color || K.ORB;
    const group = new T.Group();
    const core = new T.Mesh(new T.SphereGeometry(r, 32, 16), new T.MeshBasicMaterial({ color: new T.Color().fromArray(col), fog: false }));
    const halo = K.halo([col[0] * 0.2, col[1] * 0.2, col[2] * 0.2], r * (o.halo || 6));
    group.add(core, halo);
    let light = null;
    if (o.light !== false) { light = new T.PointLight(new T.Color(1, 0.85, 0.65), o.intensity || 6, o.distance || 6, 2); group.add(light); }
    return {
      group, core, halo, light,
      set(k) { core.material.color.setRGB(col[0] * k, col[1] * k, col[2] * k); halo.material.opacity = Math.min(1, k); if (light) light.intensity = (o.intensity || 6) * k; },
    };
  };

  // ---------- 水面 ----------
  /* シーンを上下に反転させて同じカメラで描くと、それがそのまま水面に映る絵になる。
     three.js は反転した物の面の向きを自動で直す。光も一緒に反転するので、照らされ方の関係も保たれる。
     water.update(renderer, scene, camera) を render の直前に呼ぶ。影を使うシーンでは使わない。 */
  const WATER_V = /* glsl */ `varying vec3 vW; void main(){ vec4 w = modelMatrix * vec4(position, 1.0); vW = w.xyz; gl_Position = projectionMatrix * viewMatrix * w; }`;
  const WATER_F = BS.glsl.common + BS.glsl.noise + /* glsl */ `
uniform sampler2D tRefl; uniform vec2 uRes; uniform vec3 uCam, uDeep, uSunDir, uSunCol, uFogCol; uniform float uTime, uFog, uWave, uRefl;
varying vec3 vW;
void main(){
  vec2 p = vW.xz;
  float t = uTime * 0.35;
  float n1 = bsFbm(p * 0.35 + vec2(t, t * 0.6)), n2 = bsFbm(p * 1.3 - vec2(t * 0.8, -t));
  vec3 N = normalize(vec3((n1 - 0.5) * uWave + (n2 - 0.5) * uWave * 0.5, 1.0, (n2 - 0.5) * uWave + (n1 - 0.5) * uWave * 0.4));
  vec3 V = normalize(uCam - vW);
  float fres = 0.02 + 0.98 * pow(1.0 - max(dot(N, V), 0.0), 5.0);
  vec2 suv = gl_FragCoord.xy / uRes + N.xz * 0.06;
  vec3 refl = texture2D(tRefl, suv).rgb;
  vec3 col = mix(uDeep, refl, clamp(fres * uRefl + 0.25 * uRefl, 0.0, 1.0));
  vec3 H = normalize(normalize(uSunDir) + V);
  col += uSunCol * pow(max(dot(N, H), 0.0), 600.0) * 30.0;                        // 太陽のきらめき
  float d = length(uCam - vW);
  col = mix(col, uFogCol, 1.0 - exp(-pow(d * uFog, 2.0)));
  gl_FragColor = vec4(col, 1.0);
}`;
  K.water = function (o = {}) {
    const v3 = (a) => new T.Vector3().fromArray(a);
    const rt = BS.gl.makeTarget(2, 2, { depth: true });
    const u = {
      tRefl: { value: rt.texture }, uRes: { value: new T.Vector2(1, 1) }, uCam: { value: new T.Vector3() }, uTime: { value: 0 },
      uDeep: { value: v3(o.deep || [0.01, 0.025, 0.035]) }, uSunDir: { value: v3(o.sunDir || [0, 0.1, -1]).normalize() }, uSunCol: { value: v3(o.sunCol || [1, 0.8, 0.6]) },
      uFogCol: { value: v3(o.fogCol || [0.5, 0.5, 0.5]) }, uFog: { value: o.fog == null ? 0.004 : o.fog }, uWave: { value: o.wave == null ? 0.35 : o.wave }, uRefl: { value: o.refl == null ? 1 : o.refl },
    };
    const size = o.size || 4000;
    const mesh = new T.Mesh(new T.PlaneGeometry(size, size), new T.ShaderMaterial({ vertexShader: WATER_V, fragmentShader: WATER_F, uniforms: u }));
    mesh.rotation.x = -Math.PI / 2; mesh.position.y = o.y || 0;
    return {
      mesh, uniforms: u,
      update(renderer, scene, camera, time) {
        const s = BS.gl.size, w = Math.max(2, s.w >> 1), h = Math.max(2, s.h >> 1);
        if (rt.width !== w || rt.height !== h) rt.setSize(w, h);
        u.uRes.value.set(s.w, s.h); u.uCam.value.copy(camera.position); u.uTime.value = time;
        mesh.visible = false;
        scene.scale.y = -1; scene.position.y = 2 * mesh.position.y; scene.updateMatrixWorld();
        renderer.setRenderTarget(rt); renderer.clear(); renderer.render(scene, camera);
        scene.scale.y = 1; scene.position.y = 0; scene.updateMatrixWorld();
        mesh.visible = true;
      },
    };
  };

  // ---------- 針葉樹の林 ----------
  // 円錐を3段重ねた低ポリゴンの木。o.area(rng) が [x, z] を返す。o.y(x, z) で地面の高さ
  K.conifers = function (o = {}) {
    const rng = BS.rng(o.seed || 7), n = o.count || 300;
    const parts = [];
    for (let i = 0; i < 3; i++) { const g = new T.ConeGeometry(0.9 - i * 0.22, 1.5, 7, 1); g.translate(0, 1.2 + i * 0.85, 0); parts.push(g); }
    const trunk = new T.CylinderGeometry(0.1, 0.14, 1.0, 5); trunk.translate(0, 0.5, 0);
    const geo = mergeGeos([trunk, ...parts]);
    const mat = new T.MeshStandardMaterial({ color: new T.Color().fromArray(o.color || [0.03, 0.07, 0.05]), roughness: 0.9, flatShading: true });
    const mesh = new T.InstancedMesh(geo, mat, n);
    const m = new T.Matrix4(), q = new T.Quaternion(), sc = new T.Vector3(), pos = new T.Vector3();
    for (let i = 0; i < n; i++) {
      const [x, z] = o.area(rng);
      const s = (o.scale || 1) * (0.7 + rng() * 0.9);
      pos.set(x, o.y ? o.y(x, z) : 0, z); sc.set(s, s * (0.9 + rng() * 0.5), s);
      q.setFromAxisAngle(new T.Vector3(0, 1, 0), rng() * 6.28);
      m.compose(pos, q, sc); mesh.setMatrixAt(i, m);
    }
    mesh.instanceMatrix.needsUpdate = true;
    return mesh;
  };
  // いくつかの BufferGeometry を1つにまとめる（位置と法線だけ）
  function mergeGeos(list) {
    let n = 0; const flat = list.map((g) => g.toNonIndexed());
    flat.forEach((g) => { n += g.attributes.position.count; });
    const pos = new Float32Array(n * 3); let o = 0;
    flat.forEach((g) => { pos.set(g.attributes.position.array, o); o += g.attributes.position.array.length; });
    const geo = new T.BufferGeometry(); geo.setAttribute('position', new T.BufferAttribute(pos, 3)); geo.computeVertexNormals();
    return geo;
  }
  K.mergeGeos = mergeGeos;

  // ---------- JS 側の値ノイズ（地形の高さなど、CPU で形を決めるとき） ----------
  const hash2 = (x, y) => { let h = Math.imul(x | 0, 374761393) + Math.imul(y | 0, 668265263); h = Math.imul(h ^ (h >>> 13), 1274126177); return ((h ^ (h >>> 16)) >>> 0) / 4294967296; };
  K.noise2 = function (x, y) {
    const xi = Math.floor(x), yi = Math.floor(y), xf = x - xi, yf = y - yi, u = xf * xf * (3 - 2 * xf), v = yf * yf * (3 - 2 * yf);
    const a = hash2(xi, yi), b = hash2(xi + 1, yi), c = hash2(xi, yi + 1), d = hash2(xi + 1, yi + 1);
    return a + (b - a) * u + (c - a) * v + (a - b - c + d) * u * v;
  };
  K.fbm2 = (x, y) => K.noise2(x, y) * 0.5 + K.noise2(x * 2.1 + 5, y * 2.1 + 9) * 0.25 + K.noise2(x * 4.3 + 1, y * 4.3 + 3) * 0.125;

  // ---------- 湖と林のある土地 ----------
  /* 楕円の湖（中心 cx, cz、半径 rx, rz）の周りに土地が盛り上がり、岸に針葉樹が並ぶ。遠くに山並み。
     返り値: { ground, trees, ridges, h(x, z) }。水面は kit.water を別に置く */
  K.lakeland = function (scene, o) {
    const h = (x, z) => {
      const dx = (x - o.cx) / o.rx, dz = (z - o.cz) / o.rz, d = Math.sqrt(dx * dx + dz * dz);
      const n = K.fbm2(x * 0.02, z * 0.02);
      return Math.max(-1.5, (d - 1 + (n - 0.5) * 0.35) * (o.slope || 18) + K.fbm2(x * 0.08, z * 0.08) * 1.5 - 0.6);
    };
    const size = o.size || 700, seg = BS.quality.pick(180, 140, 100);
    const geo = new T.PlaneGeometry(size, size, seg, seg); geo.rotateX(-Math.PI / 2);
    const p = geo.attributes.position;
    for (let i = 0; i < p.count; i++) p.setY(i, h(p.getX(i) + (o.ox || 0), p.getZ(i) + (o.oz || 0)));
    geo.translate(o.ox || 0, 0, o.oz || 0); geo.computeVertexNormals();
    const ground = new T.Mesh(geo, new T.MeshStandardMaterial({ color: new T.Color().fromArray(o.groundCol || [0.035, 0.045, 0.03]), roughness: 1, flatShading: true }));
    scene.add(ground);
    const trees = K.conifers({
      seed: o.seed || 5, count: BS.quality.pick(900, 600, 320), scale: o.treeScale || 2.2, color: o.treeCol,
      area: (rng) => { for (let k = 0; k < 40; k++) { const x = (o.ox || 0) + (rng() - 0.5) * size * 0.8, z = (o.oz || 0) + (rng() - 0.5) * size * 0.8, y = h(x, z); if (y > 0.3 && y < 14) return [x, z]; } return [0, -9999]; },
      y: (x, z) => h(x, z) - 0.2,
    });
    scene.add(trees);
    const ridges = K.ridges({ layers: o.ridges || [{ r: 900, h: 170, col: [0.06, 0.07, 0.09], freq: 7 }, { r: 1300, h: 260, col: [0.12, 0.12, 0.15], freq: 5 }] });
    scene.add(ridges);
    return { ground, trees, ridges, h };
  };

  // ---------- 遠くの山並み ----------
  // 円筒の内側に、雑音で稜線を刻んだ帯を張る。近い列ほど濃く、遠い列ほど空の色に溶ける
  K.ridges = function (o = {}) {
    const group = new T.Group(), rng = BS.rng(o.seed || 3);
    (o.layers || [{ r: 900, h: 140, col: [0.05, 0.06, 0.08] }]).forEach((L, li) => {
      const seg = 256, geo = new T.BufferGeometry(), pos = [], idx = [];
      const ph = rng() * 100, a0 = o.from == null ? -Math.PI : o.from, a1 = o.to == null ? Math.PI : o.to;
      for (let i = 0; i <= seg; i++) {
        const a = a0 + (a1 - a0) * (i / seg), x = Math.cos(a) * L.r, z = Math.sin(a) * L.r;
        const nx = i / seg * (L.freq || 9) + ph;
        const hh = L.h * (0.35 + 0.65 * Math.abs(Math.sin(nx) * 0.6 + Math.sin(nx * 2.3 + 1.7) * 0.3 + Math.sin(nx * 5.1) * 0.1));
        pos.push(x, -20, z, x, hh, z);
        if (i < seg) { const b = i * 2; idx.push(b, b + 1, b + 2, b + 1, b + 3, b + 2); }
      }
      geo.setAttribute('position', new T.Float32BufferAttribute(pos, 3)); geo.setIndex(idx);
      const mat = new T.MeshBasicMaterial({ color: new T.Color().fromArray(L.col), side: T.DoubleSide, fog: o.fog !== false });
      const m = new T.Mesh(geo, mat); m.renderOrder = -5 + li; group.add(m);
    });
    return group;
  };

  // ---------- 環境マップ ----------
  // 小さなシーン（光る板を何枚か置いたもの）を PMREM で畳み込み、scene.environment に使う
  K.envMap = function (build) {
    const s = new T.Scene(); build(s, T);
    const pm = new T.PMREMGenerator(BS.gl.renderer);
    const rt = pm.fromScene(s, 0.02); pm.dispose();
    return rt.texture;
  };
  K.panel = function (scene, color, pos, scale) {
    const m = new T.Mesh(new T.PlaneGeometry(1, 1), new T.MeshBasicMaterial({ color: new T.Color().fromArray(color), side: T.DoubleSide }));
    m.position.fromArray(pos); m.scale.set(scale[0], scale[1], 1); m.lookAt(0, 0, 0); scene.add(m); return m;
  };

  // ---------- カメラの道のり ----------
  K.lerp3 = (a, b, t) => [a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, a[2] + (b[2] - a[2]) * t];
  // keys: [[位置], [位置], ...] と、それぞれの拍の進み具合 ps（0〜1）から、今の位置を出す
  K.path = function (keys, ps) {
    let p = keys[0];
    for (let i = 0; i < ps.length && i + 1 < keys.length; i++) p = K.lerp3(p, keys[i + 1], ps[i]);
    return p;
  };
  // カメラを置いて、注視点を見る。pointer で少しだけ視差をつける
  K.aim = function (camera, pos, look, s, parallax = 0.15) {
    camera.position.set(pos[0] + s.pointer.x * parallax, pos[1] + s.pointer.y * parallax * 0.5, pos[2]);
    camera.lookAt(look[0], look[1], look[2]);
    const f = BS.fitFov(camera.userData.fov || camera.fov, s.aspect);
    if (camera.fov !== f || camera.aspect !== s.aspect) { camera.fov = f; camera.aspect = s.aspect; camera.updateProjectionMatrix(); }
  };
  K.camera = function (fov, near, far) { const c = new T.PerspectiveCamera(fov, 16 / 9, near || 0.05, far || 6000); c.userData.fov = fov; return c; };
})();
