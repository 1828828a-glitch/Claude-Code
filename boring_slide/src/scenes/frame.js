/* ---- scenes/frame.js ----
   1つ目の世界。フリ「鎌倉学園中学・高校出身」。型は印象逆転。
   青白い光の学校の廊下。透明なアクリルの枠が奥へ連続し、奥ほど狭く、灯りが弱い。中央を光の球が進む。
     0 route    廊下を正面から。球が奥へ進み始める
     1 nothing  カメラが球と同じ高さまで降り、後ろについて進む。枠が迫り、灯りが落ちていく
     2 measure  真横へ回り込む。球の大きさは最初から変わっていない。狭くなったのは周りの枠だった
   床は磨いた床として kit.water（波なし）で枠と球を映す。 */
(function () {
  'use strict';
  const BS = window.BS, M = BS.math, E = BS.ease;
  let T, scene, camera, orb, floor, frames, lamps, N = 26;
  const GAP = 2.6, W0 = 5.2, W1 = 0.78, H0 = 3.4, H1 = 1.5, ORB_Y = 1.0;
  const fz = (i) => -i * GAP - 1;
  const narrow = (z) => M.smooth(-4, -50, z);
  const orbZ = (s) => M.lerp(M.lerp(-1, -13, s.p(0, 0.6, 6, E.inOutSine)), -44, s.p(1, 0, 9.5, E.inOutSine)) - 1.2 * s.p(2, 0, 8, E.outQuad);

  const ACRYL_V = /* glsl */ `
varying vec2 vUv; varying vec3 vN; varying vec3 vW; varying vec3 vCol;
void main(){
  vec4 p = vec4(position, 1.0); vec3 n = normal;
  #ifdef USE_INSTANCING
    p = instanceMatrix * p; n = mat3(instanceMatrix) * n;
  #endif
  #ifdef USE_INSTANCING_COLOR
    vCol = instanceColor;
  #else
    vCol = vec3(1.0);
  #endif
  vec4 w = modelMatrix * p; vW = w.xyz; vN = normalize(mat3(modelMatrix) * n); vUv = uv;
  gl_Position = projectionMatrix * viewMatrix * w;
}`;
  const ACRYL_F = /* glsl */ `
uniform vec3 uTint; varying vec2 vUv; varying vec3 vN; varying vec3 vW; varying vec3 vCol;
void main(){
  vec3 V = normalize(cameraPosition - vW);
  float e = min(min(vUv.x, 1.0 - vUv.x), min(vUv.y, 1.0 - vUv.y));
  float edge = smoothstep(0.08, 0.0, e);
  float fres = pow(1.0 - abs(dot(normalize(vN), V)), 3.0);
  float fade = exp(-length(cameraPosition - vW) * 0.03);
  gl_FragColor = vec4(uTint * (0.05 + fres * 0.45 + edge * 1.1) * vCol.r * fade, 1.0);
}`;

  BS.registerScene({
    id: 'frame',
    post: { exposure: 1.0, bloom: 0.17, vignette: 0.38, grain: 0.035, ca: 0.0016, contrast: 1.05, gain: [0.94, 1.0, 1.08] },
    init(ctx) {
      T = ctx.THREE; const K = BS.kit;
      scene = new T.Scene(); scene.background = new T.Color(0x010204);
      scene.fog = new T.FogExp2(new T.Color().setRGB(0.004, 0.006, 0.012), 0.022);
      camera = K.camera(52, 0.05, 400);
      scene.add(new T.HemisphereLight(new T.Color().setRGB(0.25, 0.32, 0.45), new T.Color().setRGB(0.02, 0.02, 0.03), 0.6));
      // アクリルの枠: 左の板・右の板・上の板を1つの InstancedMesh で
      frames = new T.InstancedMesh(new T.BoxGeometry(1, 1, 1), new T.ShaderMaterial({
        vertexShader: ACRYL_V, fragmentShader: ACRYL_F, uniforms: { uTint: { value: new T.Vector3(0.55, 0.75, 1.15) } },
        transparent: true, depthWrite: false, blending: T.AdditiveBlending,
      }), N * 3);
      // 枠の上に乗る蛍光灯
      lamps = new T.InstancedMesh(new T.BoxGeometry(1, 0.05, 0.16), new T.MeshBasicMaterial({ color: 0xffffff }), N);
      const m = new T.Matrix4(), q = new T.Quaternion(), col = new T.Color();
      for (let i = 0; i < N; i++) {
        const z = fz(i), f = narrow(z), w = M.lerp(W0, W1, f), h = M.lerp(H0, H1, f), d = 1.0, t = 0.05;
        m.compose(new T.Vector3(-w / 2, h / 2, z), q, new T.Vector3(t, h, d)); frames.setMatrixAt(i * 3, m);
        m.compose(new T.Vector3(w / 2, h / 2, z), q, new T.Vector3(t, h, d)); frames.setMatrixAt(i * 3 + 1, m);
        m.compose(new T.Vector3(0, h, z), q, new T.Vector3(w + t, t, d)); frames.setMatrixAt(i * 3 + 2, m);
        const k = M.lerp(1, 0.25, f);
        for (let j = 0; j < 3; j++) frames.setColorAt(i * 3 + j, col.setRGB(k, k, k));
        m.compose(new T.Vector3(0, h + 0.12, z), q, new T.Vector3(Math.max(0.4, w * 0.55), 1, 1)); lamps.setMatrixAt(i, m);
        const L = M.lerp(2.6, 0.18, f); lamps.setColorAt(i, col.setRGB(L * 0.85, L * 0.95, L * 1.15));
      }
      frames.instanceMatrix.needsUpdate = true; frames.instanceColor.needsUpdate = true;
      lamps.instanceMatrix.needsUpdate = true; lamps.instanceColor.needsUpdate = true;
      frames.frustumCulled = false; lamps.frustumCulled = false;
      scene.add(frames, lamps);
      orb = K.orb({ radius: 0.17, intensity: 4, distance: 5 });
      scene.add(orb.group);
      floor = K.water({ deep: [0.004, 0.006, 0.01], wave: 0.015, refl: 0.55, fog: 0.02, fogCol: [0.004, 0.006, 0.012], sunDir: [0, 1, 0], sunCol: [0, 0, 0], size: 400 });
      scene.add(floor.mesh);
    },
    beat(k, s) {
      if (s.jumped) return;
      if (k === 2) BS.audio.hit('whoosh', { delay: 0.3, dur: 1.6, gain: 0.6 });
    },
    update(s) {
      const K = BS.kit, z = orbZ(s);
      orb.group.position.set(0, ORB_Y + Math.sin(s.time * 1.3) * 0.02, z);
      const p0 = s.p(0, 0, 5, E.inOutSine), p1 = s.p(1, 0, 3.5, E.inOutCubic), p2 = s.p(2, 0, 3.2, E.inOutCubic);
      // 正面 → 球の後ろ → 真横
      const front = [0, 1.75 - 0.25 * p0, 7 - 3 * p0], behind = [0, ORB_Y + 0.12, z + 2.6], side = [8.5, 1.35, z + 5.5];
      const pos = K.lerp3(K.lerp3(front, behind, p1), side, p2);
      const look = K.lerp3(K.lerp3([0, 1.25, -30], [0, ORB_Y, z - 10], p1), [0, 1.1, z + 3], p2);
      K.aim(camera, pos, look, s, 0.12 * (1 - p1 * 0.7));
      // 横から見たら、自分と周りの枠に札を付ける
      if (s.beat === 2) {
        const a = s.p(2, 3.0, 0.5), ed = BS.editor, V = T.Vector3;
        if (a > 0) {
          const o = ed.project(new V(0, ORB_Y + 0.55, z), camera), f = ed.project(new V(0, H1 + 0.45, z - 6), camera), g = ed.project(new V(0, H0 + 0.3, -3), camera);
          ed.tag('me', o.x, o.y, '自分', { a, tone: 'dark' });
          ed.tag('env', f.x, f.y, '環境', { a, tone: 'dark' });
          ed.tag('env0', g.x, g.y, '入口の広さ', { a: a * 0.8, tone: 'dark' });
        }
      }
    },
    render(ctx, target, s) {
      floor.update(ctx.renderer, scene, camera, s.time);
      ctx.gl.draw(scene, camera, target);
    },
  });
})();
