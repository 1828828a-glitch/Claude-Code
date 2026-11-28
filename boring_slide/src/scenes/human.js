/* ---- scenes/human.js ----
   8つ目の世界。フリ「新しい技術と可能性を探求」。型は価値逆転。
   明るい空の下、寸分違わない白い陶器が整列して浮かぶ。その中央に1つだけ、形がわずかに不揃いで、手の跡の残る陶器がある。
   温かい光が凹凸をなぞって動き、均一な器には出ない陰影をつくる。
     0 evolve     整列した器を正面から
     1 humanity   中央の器に寄る。光が表面の凹凸をなぞる
     2 next       ゆっくり引くと、山の湖と広い空。2つ目の世界と同じ土地を、今度は昼の光で
     3 you        光の球が地平線へ進んでいく */
(function () {
  'use strict';
  const BS = window.BS, M = BS.math, E = BS.ease;
  let T, scene, camera, sky, water, orb, uniform, hand, warm;
  const SUN = [0.45, 0.5, -1];
  const HAZE = [0.55, 0.66, 0.8];
  const COLS = 7, ROWS = 3, GX = 2.1, GY = 1.75, CY = 3.7, CZ = -12;

  // 器の断面（回転させて形にする）
  const PROFILE = [[0.001, 0], [0.26, 0], [0.33, 0.07], [0.38, 0.28], [0.36, 0.48], [0.27, 0.68], [0.17, 0.8], [0.15, 0.88], [0.19, 0.97], [0.2, 1.0], [0.17, 1.0]];
  function vaseGeo(seg) { return new T.LatheGeometry(PROFILE.map(([r, y]) => new T.Vector2(r, y - 0.5)), seg); }

  BS.registerScene({
    id: 'human',
    post: { exposure: 1.0, bloom: 0.08, vignette: 0.2, grain: 0.025, ca: 0.001, contrast: 1.03 },
    init(ctx) {
      T = ctx.THREE; const K = BS.kit;
      scene = new T.Scene();
      scene.fog = new T.FogExp2(new T.Color().fromArray(HAZE), 0.0012);
      camera = K.camera(46, 0.05, 6000);
      sky = K.sky({ zenith: [0.1, 0.26, 0.62], horizon: HAZE, ground: [0.2, 0.22, 0.2], sunDir: SUN, sunCol: [1.0, 0.95, 0.85], sunSize: 0.0006, glow: 0.6, haze: 0.5 });
      scene.add(sky.mesh);
      scene.environment = K.envMap((s) => { K.panel(s, [2.2, 2.6, 3.4], [0, 6, 0], [10, 10]); K.panel(s, [4, 3.8, 3.4], [3, 3, -5], [2, 2]); K.panel(s, [0.5, 0.55, 0.5], [0, -5, 0], [10, 10]); });
      const sun = new T.DirectionalLight(new T.Color().setRGB(1.0, 0.96, 0.9), 2.4); sun.position.set(SUN[0] * 50, SUN[1] * 50, SUN[2] * 50); scene.add(sun);
      scene.add(new T.HemisphereLight(new T.Color().setRGB(0.6, 0.72, 0.95), new T.Color().setRGB(0.12, 0.13, 0.1), 0.9));
      K.lakeland(scene, { cx: 0, cz: -110, rx: 75, rz: 150, slope: 14, oz: -150, seed: 11, treeScale: 2.4, groundCol: [0.06, 0.08, 0.04], treeCol: [0.025, 0.06, 0.035],
        ridges: [{ r: 700, h: 120, col: [0.16, 0.2, 0.26], freq: 8 }, { r: 1100, h: 230, col: [0.34, 0.42, 0.55], freq: 5 }] });
      water = K.water({ deep: [0.01, 0.03, 0.045], sunDir: SUN, sunCol: [1.0, 0.95, 0.85], fogCol: HAZE, fog: 0.0012, wave: 0.14, size: 3000 });
      scene.add(water.mesh);
      // 均一な器（真ん中の1つは空けておく）
      uniform = new T.InstancedMesh(vaseGeo(64), new T.MeshStandardMaterial({ color: new T.Color().setRGB(0.9, 0.9, 0.88), roughness: 0.16, metalness: 0, envMapIntensity: 1.1 }), COLS * ROWS);
      const m = new T.Matrix4(), q = new T.Quaternion(), one = new T.Vector3(1, 1, 1);
      for (let r = 0, i = 0; r < ROWS; r++) for (let c = 0; c < COLS; c++, i++) {
        const isCenter = c === 3 && r === 1;   // 真ん中だけ空ける
        m.compose(new T.Vector3((c - 3) * GX, CY + (r - 1) * GY, CZ), q, isCenter ? new T.Vector3(0.0001, 0.0001, 0.0001) : one);
        uniform.setMatrixAt(i, m);
      }
      uniform.instanceMatrix.needsUpdate = true; scene.add(uniform);
      // 手の跡の残る器。形を少し崩し、表面に指の凹凸をつける
      const g = vaseGeo(128), p = g.attributes.position;
      for (let i = 0; i < p.count; i++) {
        const x = p.getX(i), y = p.getY(i), z = p.getZ(i), a = Math.atan2(z, x), r = Math.hypot(x, z);
        if (r < 0.01) continue;
        const lean = 0.035 * Math.sin(a + 0.6) * (y + 0.5);
        const ridge = 0.012 * Math.sin(y * 38 + Math.sin(a * 3) * 1.5) + 0.016 * (K.fbm2(a * 2.2 + 4, y * 5) - 0.5);
        const k = (r + ridge) / r;
        p.setXYZ(i, x * k + lean * Math.cos(a) * 0.5, y + 0.02 * Math.sin(a * 2), z * k + lean);
      }
      g.computeVertexNormals();
      hand = new T.Mesh(g, new T.MeshStandardMaterial({ color: new T.Color().setRGB(0.78, 0.68, 0.56), roughness: 0.62, metalness: 0, envMapIntensity: 0.7 }));
      hand.position.set(0, CY, CZ); hand.rotation.z = 0.04; scene.add(hand);
      warm = new T.PointLight(new T.Color().setRGB(1.0, 0.72, 0.42), 0, 4, 2); scene.add(warm);
      orb = K.orb({ radius: 0.12, intensity: 2, distance: 3 });
      scene.add(orb.group);
    },
    beat(k, s) {
      if (s.jumped) return;
      if (k === 3) BS.audio.hit('chime', { delay: 0.5, deg: 2 });
    },
    update(s) {
      const K = BS.kit;
      const p1 = s.p(1, 0, 4.5, E.inOutCubic), p2 = s.p(2, 0, 9, E.inOutSine), p3 = s.p(3, 0.3, 7, E.inOutSine);
      // 温かい光が器の表面をなぞる
      const a = s.t * 0.55;
      warm.position.set(Math.cos(a) * 0.75, CY + 0.25 * Math.sin(s.t * 0.4), CZ + Math.sin(a) * 0.75 + 0.2);
      warm.intensity = 6 * M.sat(s.since(1) / 1.5 + (s.beat >= 2 ? 1 : 0));
      hand.rotation.y = s.t * 0.06;
      // 球: 器のそばに寄り添い、最後に地平線へ
      const near = [1.05 + 0.05 * Math.sin(s.time), CY + 0.55, CZ + 0.3];
      const far = [0, 2.0, -420];
      const op = K.lerp3(near, far, p3);
      orb.group.position.fromArray(op);
      orb.halo.scale.setScalar(0.9 + 6 * p3);       // 遠ざかっても点として見えるように、光輪だけ少し大きくする
      // カメラ
      const cp = K.path([[0, CY + 0.1, 3.5], [0.6, CY + 0.2, CZ + 2.5], [0, 6.5, 24]], [p1, p2]);
      const cl = K.path([[0, CY, CZ], [0, CY, CZ], [0, 3, -70]], [p1, p2]);
      K.aim(camera, cp, cl, s, 0.15);
      sky.follow(camera);
    },
    render(ctx, target, s) {
      water.update(ctx.renderer, scene, camera, s.time);
      ctx.gl.draw(scene, camera, target);
    },
  });
})();
