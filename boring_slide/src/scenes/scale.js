/* ---- scenes/scale.js ----
   6つ目の世界。フリ「企業向け生成AI研修を実施」。型は数量逆転。
   白い空間。数を絵の中で本当に数える。円筒1本が1社、光の粒1つが受講者1名、波紋1枚が登壇1回。
   数は本人申告（約70社、2,000名超、50回超）を、それぞれ 70、2,000、50 として描き、超えた分は描かない。
     0 companies  ガラスの円筒が 70 本、1本ずつ灯る
     1 people     光の粒が 40列×50行 = 2,000 個、球の足元から外へ並んでいく
     2 talks      半透明の波紋が 50 枚、順に広がる
     3 hand       高く引く。光が球から外へ渡っていく
   札は数えている物のそばに付く。値は、その拍で出した物を数えた累計（波紋は広がって消えた分も数える）。 */
(function () {
  'use strict';
  const BS = window.BS, M = BS.math, E = BS.ease;
  let T, scene, camera, orb, cyl, cores, prisms, ripples, sun;
  const NC = 70, COLS = 40, ROWS = 50, NP = COLS * ROWS, NR = 50;
  const CC = [0, 0, -7], ORB = [0, 1.1, -1.2], GRID0 = 2.0, PITCH = 0.5;
  let cylPos = [], prismDist = [], prismMax = 0;

  BS.registerScene({
    id: 'scale',
    post: { exposure: 1.0, bloom: 0.09, vignette: 0.16, grain: 0.02, ca: 0.0008, contrast: 1.03 },
    init(ctx) {
      T = ctx.THREE; const K = BS.kit;
      const bg = new T.Color().setRGB(0.6, 0.61, 0.64);
      scene = new T.Scene(); scene.background = bg; scene.fog = new T.FogExp2(bg, 0.009);
      scene.environment = K.envMap((s) => { K.panel(s, [3, 3, 3], [0, 6, 0], [8, 8]); K.panel(s, [1.2, 1.2, 1.25], [6, 1, 0], [4, 4]); K.panel(s, [0.9, 0.9, 0.95], [-6, 1, 3], [4, 4]); });
      camera = K.camera(46, 0.05, 400);
      scene.add(new T.HemisphereLight(new T.Color().setRGB(1, 1, 1.02), new T.Color().setRGB(0.55, 0.55, 0.56), 1.3));
      sun = new T.DirectionalLight(new T.Color().setRGB(1, 0.98, 0.95), 1.5);
      sun.position.set(-8, 16, 10); sun.target.position.set(0, 0, 4); sun.castShadow = true;
      sun.shadow.mapSize.set(2048, 2048); Object.assign(sun.shadow.camera, { left: -18, right: 18, top: 22, bottom: -16, near: 1, far: 60 }); sun.shadow.bias = -0.0004; sun.shadow.radius = 4;
      scene.add(sun, sun.target);
      const floor = new T.Mesh(new T.PlaneGeometry(400, 400), new T.MeshStandardMaterial({ color: new T.Color().setRGB(0.58, 0.59, 0.61), roughness: 0.9 }));
      floor.rotation.x = -Math.PI / 2; floor.receiveShadow = true; scene.add(floor);
      // 70 本の円筒（ひまわりの種の並び）
      for (let i = 0; i < NC; i++) { const a = i * 2.39996, r = 1.0 + 0.78 * Math.sqrt(i + 0.5); cylPos.push([CC[0] + Math.cos(a) * r, CC[2] + Math.sin(a) * r * 0.8]); }
      cyl = new T.InstancedMesh(new T.CylinderGeometry(0.27, 0.27, 1.5, 32, 1, true), new T.MeshStandardMaterial({ color: new T.Color().setRGB(0.7, 0.78, 0.86), roughness: 0.04, metalness: 0, transparent: true, opacity: 0.42, envMapIntensity: 1.6, side: T.DoubleSide }), NC);
      cores = new T.InstancedMesh(new T.CylinderGeometry(0.07, 0.07, 1.2, 12), new T.MeshBasicMaterial({ color: 0xffffff }), NC);
      cyl.castShadow = true; cyl.frustumCulled = cores.frustumCulled = false;
      scene.add(cyl, cores);
      // 2,000 個の光の粒（六角柱）
      prisms = new T.InstancedMesh(new T.CylinderGeometry(0.09, 0.09, 0.22, 6), new T.MeshBasicMaterial({ color: 0xffffff }), NP);
      for (let r = 0; r < ROWS; r++) for (let c = 0; c < COLS; c++) {
        const x = (c - (COLS - 1) / 2) * PITCH, z = GRID0 + r * PITCH, d = Math.hypot(x - ORB[0], z - ORB[2]);
        prismDist.push(d); prismMax = Math.max(prismMax, d);
      }
      prisms.frustumCulled = false; scene.add(prisms);
      // 50 枚の波紋
      ripples = new T.InstancedMesh(new T.RingGeometry(0.97, 1.0, 128), new T.MeshBasicMaterial({ color: 0xffffff, transparent: true, blending: T.AdditiveBlending, depthWrite: false, fog: false }), NR);
      ripples.frustumCulled = false; scene.add(ripples);
      orb = K.orb({ radius: 0.17, intensity: 5, distance: 6 });
      orb.group.position.fromArray(ORB); scene.add(orb.group);
    },
    beat(k, s) {
      if (s.jumped) return;
      const a = BS.audio;
      if (k === 0) for (let i = 0; i < 14; i++) a.hit('tick', { delay: 0.4 + i * 0.3, gain: 0.5 });
      if (k === 1) a.hit('rise', { delay: 0.2, dur: 3.6, gain: 0.8 });
      if (k === 2) for (let i = 0; i < 10; i++) a.note(0, { deg: i % 5, oct: 0, gain: 0.05, dur: 2, delay: 0.3 + i * 0.45 });
    },
    update(s) {
      const K = BS.kit, ed = BS.editor, m = new T.Matrix4(), q = new T.Quaternion(), v = new T.Vector3(), sc = new T.Vector3(), col = new T.Color();
      // 円筒: 0.06 秒ごとに1本
      let nC = 0;
      for (let i = 0; i < NC; i++) {
        const k = E.outBack(M.sat((s.since(0) - 0.4 - i * 0.06) / 0.5)); if (k > 0.5) nC++;
        const [x, z] = cylPos[i], h = Math.max(0.001, k);
        m.compose(v.set(x, 0.75 * h, z), q, sc.set(1, h, 1)); cyl.setMatrixAt(i, m); cores.setMatrixAt(i, m);
        const L = 2.2 * M.sat(k) * (0.85 + 0.15 * Math.sin(s.time * 2 + i));
        cores.setColorAt(i, col.setRGB(L * 1.0, L * 0.78, L * 0.5));
      }
      cyl.instanceMatrix.needsUpdate = cores.instanceMatrix.needsUpdate = true; cores.instanceColor.needsUpdate = true;
      // 粒: 球からの距離の順に並ぶ。最後の拍では光が外へ渡っていく
      let nP = 0;
      const sp = s.since(1), wave = s.beat >= 3 ? s.since(3) : -1;
      for (let r = 0, i = 0; r < ROWS; r++) for (let c = 0; c < COLS; c++, i++) {
        const k = M.sat((sp - 0.3 - (prismDist[i] / prismMax) * 4.2) / 0.35); if (k > 0.5) nP++;
        const x = (c - (COLS - 1) / 2) * PITCH, z = GRID0 + r * PITCH, h = Math.max(0.001, E.outBack(k));
        m.compose(v.set(x, 0.11 * h, z), q, sc.set(h, h, h)); prisms.setMatrixAt(i, m);
        let L = 1.3 * M.sat(k);
        if (wave > 0) L *= 1 + 1.6 * Math.exp(-Math.pow(prismDist[i] - wave * 6, 2) * 0.4);
        prisms.setColorAt(i, col.setRGB(L * 0.18, L * 0.55, L * 1.5));
      }
      prisms.instanceMatrix.needsUpdate = true; prisms.instanceColor.needsUpdate = true;
      // 波紋: 0.09 秒ごとに1枚
      let nR = 0;
      const sr = s.since(2);
      for (let i = 0; i < NR; i++) {
        const t = (sr - 0.3 - i * 0.09) / 2.6, on = t > 0; if (on) nR++;
        const tt = M.sat(t), rr = 0.3 + 15 * E.outCubic(tt), a = on ? (1 - tt) * 0.9 : 0;
        q.setFromAxisAngle(new T.Vector3(1, 0, 0), -Math.PI / 2);
        m.compose(v.set(ORB[0], 0.03 + i * 0.0005, ORB[2]), q, sc.set(rr, rr, 1)); ripples.setMatrixAt(i, m);
        ripples.setColorAt(i, col.setRGB(a * 1.2, a * 0.95, a * 0.6));
      }
      ripples.instanceMatrix.needsUpdate = true; ripples.instanceColor.needsUpdate = true;
      orb.group.position.set(ORB[0], ORB[1] + Math.sin(s.time * 1.2) * 0.03, ORB[2]);
      // カメラ
      const p1 = s.p(1, 0, 4.5, E.inOutCubic), p2 = s.p(2, 0, 4, E.inOutCubic), p3 = s.p(3, 0, 6, E.inOutCubic);
      const p0 = s.p(0, 0, 7, E.inOutSine);
      const cp = K.path([[1.5, 7.5, 6.5], [3.2, 4.6, 3.6], [0.5, 6.5, 13], [0, 10, 17], [0, 25, 24]], [p0, p1, p2, p3]);
      const cl = K.path([[0, 0, -7], [0, 0.3, -7], [0, 0, 6], [0, 0, 1.5], [0, 0, 3]], [p0, p1, p2, p3]);
      K.aim(camera, [cp[0] + Math.sin(s.t * 0.1) * 0.3, cp[1], cp[2]], cl, s, 0.2);
      // 数えた値の札
      const tag = (id, wp, text, a) => { if (a <= 0) return; const p = ed.project(v.fromArray(wp), camera); if (!p.behind) ed.tag(id, p.x, p.y, text, { a }); };
      const fmt = (n) => n.toLocaleString('ja-JP');
      tag('c', [CC[0], 2.2, CC[2]], `円筒 ${fmt(nC)} 本`, M.sat(s.since(0) / 0.4));
      if (s.beat >= 1) tag('p', [0, 0.6, GRID0 + 6], `光の粒 ${fmt(nP)} 個`, M.sat(sp / 0.4));
      if (s.beat >= 2) tag('r', [ORB[0] + 3.2, 0.5, ORB[2] + 1.2], `波紋 ${fmt(nR)} 枚`, M.sat(sr / 0.4));
    },
    render(ctx, target) { ctx.gl.draw(scene, camera, target); },
  });
})();
