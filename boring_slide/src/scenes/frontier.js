/* ---- scenes/frontier.js ----
   5つ目の世界。フリ「2023年より生成AI事業に従事」。型は解釈転換。
   白く青い光の空間に、半透明の液体金属が浮かぶ。AI を頭脳やロボットとしては描かない。触れると用途が変わる素材として描く。
     0 meet     液体金属に光の球が近づく
     1 survive  触れた瞬間、金属は文章の帯、動く光の面、噛み合う歯車に形を変えて、球の周りに並ぶ
     2 more     カメラが引く。床に光の輪が走り、球の周りが新しい作業場になっている */
(function () {
  'use strict';
  const BS = window.BS, M = BS.math, E = BS.ease;
  let T, scene, camera, sky, floor, orb, blob, blobU, ribbons = [], panel, gears = [], ring, glass;
  const C = [0, 1.5, 0];

  const NOISE3 = /* glsl */ `
float bsH3(vec3 p){ p = fract(p * 0.3183099 + 0.1); p *= 17.0; return fract(p.x * p.y * p.z * (p.x + p.y + p.z)); }
float bsN3(vec3 x){ vec3 i = floor(x), f = fract(x); f = f * f * (3.0 - 2.0 * f);
  return mix(mix(mix(bsH3(i), bsH3(i + vec3(1, 0, 0)), f.x), mix(bsH3(i + vec3(0, 1, 0)), bsH3(i + vec3(1, 1, 0)), f.x), f.y),
             mix(mix(bsH3(i + vec3(0, 0, 1)), bsH3(i + vec3(1, 0, 1)), f.x), mix(bsH3(i + vec3(0, 1, 1)), bsH3(i + vec3(1, 1, 1)), f.x), f.y), f.z); }
uniform float uTime, uAmp;
float bsDisp(vec3 p){ return uAmp * ((bsN3(p * 1.7 + vec3(0.0, uTime * 0.6, 0.0)) - 0.5) + 0.5 * (bsN3(p * 3.4 - uTime * 0.35) - 0.5)); }
`;
  const PANEL_F = BS.glsl.common + /* glsl */ `uniform float uTime, uA; varying vec2 vUv;
void main(){
  vec2 p = vUv;
  float w = 0.5 + 0.18 * sin(p.x * 18.0 + uTime * 2.4) * sin(p.x * 5.0 - uTime * 1.1);
  float line = exp(-pow((p.y - w) * 60.0, 2.0));
  float bars = step(0.55, fract(p.x * 24.0)) * step(p.y, 0.12 + 0.1 * fract(sin(floor(p.x * 24.0) * 12.9 + floor(uTime * 4.0)) * 43758.5));
  vec3 col = vec3(0.03, 0.06, 0.1) + vec3(0.4, 1.4, 2.0) * line + vec3(0.3, 0.8, 1.2) * bars * 0.6;
  float edge = smoothstep(0.0, 0.02, min(min(p.x, 1.0 - p.x), min(p.y, 1.0 - p.y)));
  gl_FragColor = vec4(mix(vec3(0.5, 1.3, 1.8), col, edge) * uA, 1.0);
}`;

  // 文章を表す帯の模様（読める文字は使わず、行の長さだけを描く）
  function textTex() {
    const c = document.createElement('canvas'); c.width = 1024; c.height = 64;
    const g = c.getContext('2d'), rng = BS.rng(61);
    g.fillStyle = '#000'; g.fillRect(0, 0, 1024, 64); g.fillStyle = '#fff';
    let x = 20; while (x < 1000) { const w = 18 + rng() * 90; g.fillRect(x, 26, Math.min(w, 1004 - x), 12); x += w + 14 + rng() * 10; }
    const t = new T.CanvasTexture(c); t.colorSpace = T.NoColorSpace; return t;
  }
  function gearGeo(r, teeth) {
    const parts = [new T.CylinderGeometry(r, r, 0.08, 40)];
    const hub = new T.CylinderGeometry(r * 0.25, r * 0.25, 0.12, 20); parts.push(hub);
    for (let i = 0; i < teeth; i++) {
      const a = (i / teeth) * Math.PI * 2, b = new T.BoxGeometry(r * 0.22, 0.08, r * 0.2);
      b.rotateY(-a); b.translate(Math.cos(a) * (r + r * 0.08), 0, Math.sin(a) * (r + r * 0.08)); parts.push(b);
    }
    const g = BS.kit.mergeGeos(parts); g.rotateX(Math.PI / 2); return g;
  }

  BS.registerScene({
    id: 'frontier',
    post: { exposure: 1.0, bloom: 0.1, vignette: 0.22, grain: 0.025, ca: 0.0012, contrast: 1.04, gain: [0.97, 1.0, 1.05] },
    init(ctx) {
      T = ctx.THREE; const K = BS.kit;
      scene = new T.Scene();
      scene.fog = new T.FogExp2(new T.Color().setRGB(0.42, 0.47, 0.56), 0.03);
      camera = K.camera(44, 0.05, 2000);
      sky = K.sky({ zenith: [0.3, 0.36, 0.48], horizon: [0.62, 0.66, 0.76], ground: [0.42, 0.47, 0.56], sunDir: [0.3, 0.6, 0.4], sunCol: [0.4, 0.4, 0.4], glow: 0.3, haze: 0.4, sunSize: 0 });
      scene.add(sky.mesh);
      scene.environment = K.envMap((s) => { K.panel(s, [4, 4, 4.2], [0, 6, 0], [8, 8]); K.panel(s, [0.4, 1.6, 2.4], [-6, 1.5, 0], [2, 5]); K.panel(s, [2.2, 1.6, 1.1], [6, 2, 2], [2, 4]); K.panel(s, [0.6, 0.65, 0.75], [0, -4, 0], [10, 10]); });
      scene.add(new T.HemisphereLight(new T.Color().setRGB(0.8, 0.85, 1.0), new T.Color().setRGB(0.3, 0.32, 0.38), 0.8));
      const key = new T.DirectionalLight(new T.Color().setRGB(1, 0.97, 0.92), 1.4); key.position.set(3, 6, 4); scene.add(key);
      floor = K.water({ deep: [0.32, 0.36, 0.44], wave: 0.01, refl: 0.4, fog: 0.03, fogCol: [0.42, 0.47, 0.56], sunDir: [0.3, 0.6, 0.4], sunCol: [0, 0, 0], size: 300 });
      scene.add(floor.mesh);
      // 液体金属。頂点を雑音で揺らし、法線も揺らした面から計算し直す
      blobU = { uTime: { value: 0 }, uAmp: { value: 0.35 } };
      const mat = new T.MeshStandardMaterial({ color: new T.Color().setRGB(0.92, 0.94, 0.97), metalness: 1, roughness: 0.07, envMapIntensity: 1.3, transparent: true, opacity: 0.94 });
      mat.onBeforeCompile = (sh) => {
        Object.assign(sh.uniforms, blobU);
        sh.vertexShader = NOISE3 + sh.vertexShader
          .replace('#include <beginnormal_vertex>', `vec3 bsP = position; vec3 bsNn = normalize(normal);
            vec3 bsT = normalize(cross(bsNn, vec3(0.0, 1.0, 0.01))), bsB = cross(bsNn, bsT); float bsE = 0.02;
            vec3 bsP0 = bsP + bsNn * bsDisp(bsP), bsP1 = bsP + bsT * bsE + bsNn * bsDisp(bsP + bsT * bsE), bsP2 = bsP + bsB * bsE + bsNn * bsDisp(bsP + bsB * bsE);
            vec3 objectNormal = normalize(cross(bsP1 - bsP0, bsP2 - bsP0));
            #ifdef USE_TANGENT
              vec3 objectTangent = vec3(tangent.xyz);
            #endif`)
          .replace('#include <begin_vertex>', 'vec3 transformed = bsP0;');
      };
      blob = new T.Mesh(new T.IcosahedronGeometry(0.85, BS.quality.pick(48, 36, 24)), mat);
      blob.position.fromArray(C); scene.add(blob);
      // 文章の帯
      const tt = textTex();
      for (let i = 0; i < 5; i++) {
        const m = new T.Mesh(new T.PlaneGeometry(2.0, 0.12), new T.MeshBasicMaterial({ map: tt, color: new T.Color().setRGB(0.5, 1.3, 1.8), transparent: true, blending: T.AdditiveBlending, depthWrite: false, side: T.DoubleSide, fog: false }));
        m.userData.home = [-1.75, 2.05 - i * 0.19, -0.2]; m.userData.k = i; ribbons.push(m); scene.add(m);
      }
      // 動く光の面（映像）
      panel = new T.Mesh(new T.PlaneGeometry(1.5, 0.9), new T.ShaderMaterial({ vertexShader: BS.glsl.vertMesh, fragmentShader: PANEL_F, uniforms: { uTime: { value: 0 }, uA: { value: 1 } }, side: T.DoubleSide }));
      panel.userData.home = [1.75, 1.75, -0.3]; scene.add(panel);
      // 噛み合う歯車（業務の部品）
      const metal = new T.MeshStandardMaterial({ color: new T.Color().setRGB(0.8, 0.82, 0.86), metalness: 0.55, roughness: 0.3, envMapIntensity: 1.4 });
      [[-0.42, 0.68, 0.95, 0.3, 14, 1], [0.1, 0.58, 0.95, 0.2, 10, -1.4], [0.52, 0.74, 0.95, 0.26, 12, 1.15]].forEach(([x, y, z, r, n, w]) => {
        const g = new T.Mesh(gearGeo(r, n), metal); g.userData.home = [x, y, z]; g.userData.w = w; gears.push(g); scene.add(g);
      });
      // 床を走る光の輪と、ガラスの作業台
      ring = new T.Mesh(new T.RingGeometry(2.9, 2.96, 128), new T.MeshBasicMaterial({ color: new T.Color().setRGB(0.6, 2.2, 3.0), transparent: true, blending: T.AdditiveBlending, depthWrite: false, fog: false }));
      ring.rotation.x = -Math.PI / 2; ring.position.y = 0.02; scene.add(ring);
      glass = new T.Mesh(new T.BoxGeometry(5.2, 0.04, 2.4), new T.MeshStandardMaterial({ color: new T.Color().setRGB(0.8, 0.9, 1.0), metalness: 0, roughness: 0.05, transparent: true, opacity: 0.25, envMapIntensity: 1.5 }));
      glass.position.set(0, 0.32, 0.2); scene.add(glass);
      orb = K.orb({ radius: 0.15, intensity: 3, distance: 4 });
      scene.add(orb.group);
    },
    beat(k, s) {
      if (s.jumped) return;
      if (k === 1) { BS.audio.hit('boom', { delay: 0.5, gain: 0.25, f: 140 }); BS.audio.hit('chime', { delay: 0.7 }); }
      if (k === 2) BS.audio.hit('rise', { delay: 0.2, dur: 2.5, gain: 0.7 });
    },
    update(s) {
      const K = BS.kit;
      const touch = s.p(1, 0.5, 1.6, E.inOutCubic), out = (i) => E.outBack(M.sat((s.since(1) - 0.9 - i * 0.12) / 0.9)), wide = s.p(2, 0, 4, E.inOutCubic);
      blobU.uTime.value = s.time; blobU.uAmp.value = 0.3 + 0.25 * Math.sin(s.time * 0.7) * 0.5 + 0.25 * touch * (1 - touch) * 4;
      blob.scale.setScalar(M.lerp(1, 0.3, touch)); blob.position.set(C[0], C[1] + 0.05 * Math.sin(s.time), C[2] - 0.6 * touch);
      // 球: 左から近づき、触れて、真ん中に収まる
      const ap = s.p(0, 0.3, 6, E.inOutSine);
      const op = K.lerp3(K.lerp3([-3.4, 1.7, 1.2], [-1.05, 1.55, 0.45], ap), [0, 1.45, 0.55], touch);
      orb.group.position.set(op[0], op[1] + Math.sin(s.time * 1.2) * 0.03, op[2]);
      const emerge = (obj, i, extra) => {
        const k = s.beat >= 1 ? out(i) : 0, h = obj.userData.home;
        obj.position.set(M.lerp(C[0], h[0], k), M.lerp(C[1], h[1], k), M.lerp(C[2], h[2], k));
        obj.scale.setScalar(Math.max(0.001, k)); obj.visible = k > 0.002;
        if (extra) extra(k);
      };
      ribbons.forEach((r, i) => emerge(r, i, () => { r.rotation.set(0, 0.35, Math.sin(s.time * 0.8 + i) * 0.04); r.position.x += Math.sin(s.time * 0.6 + i * 0.9) * 0.08; }));
      emerge(panel, 5, () => { panel.rotation.y = -0.4; panel.material.uniforms.uTime.value = s.time; });
      gears.forEach((g, i) => emerge(g, 6 + i, () => { g.rotation.z = s.time * g.userData.w * 0.8; }));
      const rk = s.beat >= 2 ? E.outCubic(M.sat((s.since(2) - 0.6) / 1.8)) : 0;
      ring.scale.setScalar(Math.max(0.001, rk)); ring.material.opacity = rk;
      glass.material.opacity = 0.25 * M.sat(out(8)); glass.visible = s.beat >= 1;
      const cp = K.lerp3(K.lerp3([0.2, 1.7, 5.4], [1.4, 1.8, 4.8], s.p(1, 0, 5, E.inOutSine)), [0.4, 4.6, 10.5], wide);
      const cl = K.lerp3([0, 1.45, 0], [0, 0.9, 0], wide);
      K.aim(camera, cp, cl, s, 0.15);
      sky.follow(camera);
    },
    render(ctx, target, s) {
      floor.update(ctx.renderer, scene, camera, s.time);
      ctx.gl.draw(scene, camera, target);
    },
  });
})();
