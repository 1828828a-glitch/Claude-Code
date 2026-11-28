/* ---- scenes/latitude.js ----
   2つ目の世界。フリ「玉川大学卒業・カナダ留学経験」。型は重要度逆転。
   廊下のアクリルが左右に開き（切り替えの doors）、針葉樹の森と山の湖が現れる。朝日が稜線から差す。
   同じ光の球が湖面を進む。球の大きさは変わらないのに、照らす範囲だけが広がっていく。
     0 canada      地面すれすれ。岸から湖へ出ていく球
     1 confidence  カメラが上がる。球の光の輪が湖面に広がる
     2 place       高く上がり、広い景色を見渡す */
(function () {
  'use strict';
  const BS = window.BS, M = BS.math, E = BS.ease;
  let T, scene, camera, sky, water, land, orb, ring, sun;
  const SUN = [0.18, 0.05, -1];
  const HAZE = [0.62, 0.48, 0.4];

  const RING_F = /* glsl */ `uniform float uR, uA; varying vec2 vUv;
void main(){ float d = length(vUv - 0.5) * 2.0; float k = exp(-pow((d - 0.72) * 9.0, 2.0)) * 0.7 + exp(-d * 3.0) * 0.5;
  gl_FragColor = vec4(vec3(1.0, 0.8, 0.55) * k * uA, 1.0); }`;

  BS.registerScene({
    id: 'latitude',
    post: { exposure: 1.0, bloom: 0.12, vignette: 0.28, grain: 0.03, ca: 0.0012, contrast: 1.04, lift: [0.005, 0.006, 0.012] },
    init(ctx) {
      T = ctx.THREE; const K = BS.kit;
      scene = new T.Scene();
      scene.fog = new T.FogExp2(new T.Color().setRGB(HAZE[0] * 0.5, HAZE[1] * 0.5, HAZE[2] * 0.5), 0.0011);
      camera = K.camera(50, 0.1, 6000);
      sky = K.sky({ zenith: [0.06, 0.12, 0.3], horizon: [0.95, 0.62, 0.42], ground: [0.05, 0.05, 0.06], sunDir: SUN, sunCol: [1.0, 0.72, 0.45], sunSize: 0.0009, glow: 1.3 });
      scene.add(sky.mesh);
      sun = new T.DirectionalLight(new T.Color().setRGB(1.0, 0.7, 0.45), 2.2); sun.position.set(SUN[0] * 100, SUN[1] * 100 + 8, SUN[2] * 100); scene.add(sun);
      scene.add(new T.HemisphereLight(new T.Color().setRGB(0.35, 0.45, 0.65), new T.Color().setRGB(0.05, 0.04, 0.03), 0.7));
      land = K.lakeland(scene, { cx: 0, cz: -110, rx: 70, rz: 150, slope: 14, oz: -150, seed: 11, treeScale: 2.4, treeCol: [0.02, 0.05, 0.035],
        ridges: [{ r: 700, h: 120, col: [0.08, 0.08, 0.11], freq: 8 }, { r: 1100, h: 230, col: [0.2, 0.17, 0.2], freq: 5 }] });
      water = K.water({ deep: [0.006, 0.018, 0.026], sunDir: SUN, sunCol: [1.0, 0.72, 0.45], fogCol: [HAZE[0] * 0.5, HAZE[1] * 0.5, HAZE[2] * 0.5], fog: 0.0011, wave: 0.18, size: 3000 });
      scene.add(water.mesh);
      orb = K.orb({ radius: 0.17, intensity: 4, distance: 6 });
      scene.add(orb.group);
      // 球が照らす範囲。湖面に置いた光の輪
      ring = new T.Mesh(new T.PlaneGeometry(1, 1), new T.ShaderMaterial({ vertexShader: BS.glsl.vertMesh, fragmentShader: RING_F, uniforms: { uR: { value: 1 }, uA: { value: 0 } }, transparent: true, depthWrite: false, blending: T.AdditiveBlending }));
      ring.rotation.x = -Math.PI / 2; scene.add(ring);
    },
    update(s) {
      const K = BS.kit;
      const p0 = s.p(0, 0, 7, E.inOutSine), p1 = s.p(1, 0, 11, E.inOutSine), p2 = s.p(2, 0, 8, E.inOutCubic);
      const oz = M.lerp(M.lerp(8, -20, p0), -70, p1) - 12 * p2;
      orb.group.position.set(0, 0.55 + Math.sin(s.time * 1.1) * 0.03, oz);
      // 照らす範囲だけが広がる（球の芯の大きさはそのまま）
      const reach = M.lerp(M.lerp(1.2, 3, p0), 26, p1) + 14 * p2;
      ring.position.set(0, 0.03, oz); ring.scale.setScalar(reach * 2); ring.material.uniforms.uA.value = 0.35 + 0.4 * p1;
      orb.light.distance = reach * 1.6; orb.light.intensity = 4 + 30 * p1;
      const pos = K.path([[1.6, 0.55, 16], [-2.5, 6, oz + 22], [-6, 30, oz + 58]], [s.p(1, 0, 6, E.inOutCubic), p2]);
      const look = K.path([[0, 0.6, oz - 4], [0, 1.5, oz - 30], [0, 0, oz - 90]], [s.p(1, 0, 6, E.inOutCubic), p2]);
      K.aim(camera, pos, look, s, 0.25);
      sky.follow(camera);
    },
    render(ctx, target, s) {
      water.update(ctx.renderer, scene, camera, s.time);
      ctx.gl.draw(scene, camera, target);
    },
  });
})();
