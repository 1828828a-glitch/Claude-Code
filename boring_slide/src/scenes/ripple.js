/* ---- scenes/ripple.js ----
   7つ目の世界。フリ「受講者の学習と業務改善を支援」。型は重要度逆転。
   夕暮れの静かな水辺。水面の上に透明な多面体が浮かび、どれも内側に小さな光を持っている。
   光の球が触れると、外から光を足すのではなく、多面体自身の内側の光が強くなる。閉じていた面が開き、それぞれ違う形に展開する。
     0 teach    球が多面体の列のあいだを進む
     1 feeling  触れたものから、内側の光が強くなり、面が開いていく
     2 named    カメラは球から離れ、光り始めた多面体を主役として追う */
(function () {
  'use strict';
  const BS = window.BS, M = BS.math, E = BS.ease;
  let T, scene, camera, sky, water, orb, polys = [];
  const SUN = [-0.55, 0.035, -1];
  const FOG = [0.32, 0.2, 0.22];

  // 面ごとに、重心から法線の向きへ押し出して少し回す。uOpen=0 で閉じた多面体、1 で開いた形
  const POLY_V = /* glsl */ `
attribute vec3 aCenter; attribute vec3 aFaceN; uniform float uOpen; uniform float uTime;
varying vec3 vN; varying vec3 vW; varying vec3 vBary; attribute vec3 aBary;
vec3 rot(vec3 v, vec3 ax, float a){ return v * cos(a) + cross(ax, v) * sin(a) + ax * dot(ax, v) * (1.0 - cos(a)); }
void main(){
  vec3 p = position - aCenter;
  vec3 ax = normalize(cross(aFaceN, vec3(0.0, 1.0, 0.0)) + 1e-4);
  p = rot(p, ax, uOpen * 1.1);
  p = aCenter + p + aFaceN * uOpen * 0.55;
  vec4 w = modelMatrix * vec4(p, 1.0); vW = w.xyz; vN = normalize(mat3(modelMatrix) * rot(aFaceN, ax, uOpen * 1.1));
  vBary = aBary;   // 縁までの距離は面の中で補間してから測る
  gl_Position = projectionMatrix * viewMatrix * w;
}`;
  const POLY_F = /* glsl */ `
uniform vec3 uTint; uniform float uGlow; varying vec3 vN; varying vec3 vW; varying vec3 vBary;
void main(){
  vec3 V = normalize(cameraPosition - vW);
  float fres = pow(1.0 - abs(dot(normalize(vN), V)), 2.5);
  float edge = smoothstep(0.04, 0.0, min(vBary.x, min(vBary.y, vBary.z)));
  vec3 col = uTint * (0.6 + edge * (0.8 + uGlow * 2.0)) + vec3(1.0, 0.7, 0.4) * uGlow * 0.6;
  float a = clamp(0.05 + fres * 0.35 + edge * 0.75, 0.0, 1.0);
  gl_FragColor = vec4(col, a);
}`;
  function polyGeo(base) {
    const g = base.toNonIndexed(), p = g.attributes.position, n = p.count;
    const cen = new Float32Array(n * 3), fn = new Float32Array(n * 3), bary = new Float32Array(n * 3);
    const a = new T.Vector3(), b = new T.Vector3(), c = new T.Vector3(), ce = new T.Vector3(), nn = new T.Vector3();
    for (let i = 0; i < n; i += 3) {
      a.fromBufferAttribute(p, i); b.fromBufferAttribute(p, i + 1); c.fromBufferAttribute(p, i + 2);
      ce.copy(a).add(b).add(c).multiplyScalar(1 / 3); nn.copy(b).sub(a).cross(c.clone().sub(a)).normalize();
      for (let j = 0; j < 3; j++) { cen.set([ce.x, ce.y, ce.z], (i + j) * 3); fn.set([nn.x, nn.y, nn.z], (i + j) * 3); bary.set(j === 0 ? [1, 0, 0] : j === 1 ? [0, 1, 0] : [0, 0, 1], (i + j) * 3); }
    }
    g.setAttribute('aCenter', new T.BufferAttribute(cen, 3)); g.setAttribute('aFaceN', new T.BufferAttribute(fn, 3)); g.setAttribute('aBary', new T.BufferAttribute(bary, 3));
    return g;
  }

  BS.registerScene({
    id: 'ripple',
    post: { exposure: 1.0, bloom: 0.15, vignette: 0.34, grain: 0.035, ca: 0.0014, contrast: 1.04, lift: [0.01, 0.006, 0.012] },
    init(ctx) {
      T = ctx.THREE; const K = BS.kit;
      scene = new T.Scene();
      scene.fog = new T.FogExp2(new T.Color().fromArray(FOG), 0.006);
      camera = K.camera(48, 0.05, 6000);
      sky = K.sky({ zenith: [0.04, 0.05, 0.14], horizon: [0.9, 0.42, 0.3], ground: [0.05, 0.04, 0.06], sunDir: SUN, sunCol: [1.0, 0.5, 0.28], sunSize: 0.0012, glow: 1.4, haze: 0.8 });
      scene.add(sky.mesh);
      scene.add(K.ridges({ layers: [{ r: 900, h: 50, col: [0.06, 0.04, 0.07], freq: 6 }, { r: 1400, h: 110, col: [0.16, 0.09, 0.12], freq: 4 }] }));
      water = K.water({ deep: [0.01, 0.012, 0.025], sunDir: SUN, sunCol: [1.0, 0.5, 0.28], fogCol: FOG, fog: 0.006, wave: 0.14, size: 4000 });
      scene.add(water.mesh);
      const bases = [new T.IcosahedronGeometry(0.55, 0), new T.OctahedronGeometry(0.6, 0), new T.DodecahedronGeometry(0.52, 0), new T.TetrahedronGeometry(0.65, 0), new T.IcosahedronGeometry(0.45, 0), new T.OctahedronGeometry(0.5, 0), new T.DodecahedronGeometry(0.6, 0), new T.TetrahedronGeometry(0.55, 0), new T.IcosahedronGeometry(0.6, 0)];
      const rng = BS.rng(71);
      bases.forEach((bg, i) => {
        const u = { uOpen: { value: 0 }, uTime: { value: 0 }, uGlow: { value: 0 }, uTint: { value: new T.Vector3(0.75, 0.82, 1.0) } };
        const mesh = new T.Mesh(polyGeo(bg), new T.ShaderMaterial({ vertexShader: POLY_V, fragmentShader: POLY_F, uniforms: u, transparent: true, depthWrite: false, side: T.DoubleSide }));
        const side = i % 2 ? 1 : -1, z = -4 - i * 4.2, x = side * (1.6 + rng() * 1.6);
        mesh.position.set(x, 1.0 + rng() * 0.8, z); mesh.userData = { u, at: i / bases.length, spin: (rng() - 0.5) * 0.6, y0: mesh.position.y };
        const core = K.halo([1.2, 0.85, 0.5], 0.5); mesh.userData.core = core; core.position.copy(mesh.position);
        scene.add(mesh, core); polys.push(mesh);
      });
      orb = K.orb({ radius: 0.16, intensity: 3, distance: 5 });
      scene.add(orb.group);
    },
    beat(k, s) {
      if (s.jumped) return;
      if (k === 1) for (let i = 0; i < 9; i++) BS.audio.note(0, { deg: i, gain: 0.07, dur: 2.6, delay: 0.5 + i * 0.85 });
    },
    update(s) {
      const K = BS.kit;
      const run = M.sat(s.p(0, 0, 7, E.inOutSine) * 0.18 + s.p(1, 0, 9, E.inOutSine) * 0.82);
      const oz = M.lerp(2, -40, run), ox = Math.sin(oz * 0.25) * 0.6;
      orb.group.position.set(ox, 1.3 + Math.sin(s.time * 1.2) * 0.04, oz);
      polys.forEach((p, i) => {
        const d = p.userData, touched = M.sat((oz - p.position.z) * -1 / 2.5 + 0.2);
        const k = s.beat === 0 ? 0 : E.inOutCubic(Math.min(M.sat(touched), M.sat(s.since(1) / 1.2)));
        d.u.uOpen.value = E.outCubic(M.sat((k - 0.25) / 0.75)) * (0.8 + 0.4 * ((i * 37) % 10) / 10);
        d.u.uGlow.value = k; d.u.uTime.value = s.time;
        p.position.y = d.y0 + Math.sin(s.time * 0.8 + i) * 0.08; p.rotation.y = s.time * d.spin + i; p.rotation.x = 0.3 * Math.sin(s.time * 0.3 + i);
        d.core.position.copy(p.position); d.core.material.color.setRGB(0.25 + 1.6 * k, 0.18 + 1.15 * k, 0.1 + 0.7 * k); d.core.scale.setScalar(0.5 + 1.1 * k);
      });
      // カメラ: 球の後ろ → 球を離れて、灯った多面体の列を横から追う
      const away = s.p(2, 0, 5, E.inOutCubic);
      const behind = [ox + 0.8, 1.9, oz + 5.5], aside = [7.5, 2.6, -14 - 10 * s.p(2, 0, 10, E.inOutSine)];
      const lookB = [ox, 1.2, oz - 8], lookA = [0, 1.2, -18 - 8 * s.p(2, 0, 10, E.inOutSine)];
      K.aim(camera, K.lerp3(behind, aside, away), K.lerp3(lookB, lookA, away), s, 0.2);
      sky.follow(camera);
    },
    render(ctx, target, s) {
      water.update(ctx.renderer, scene, camera, s.time);
      ctx.gl.draw(scene, camera, target);
    },
  });
})();
