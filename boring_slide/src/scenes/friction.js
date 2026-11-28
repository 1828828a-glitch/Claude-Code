/* ---- scenes/friction.js ----
   4つ目の世界。フリ「SNSディレクターとして勤務」。型は能力逆転。
   暗い工房。光の球が色ガラスの立体パズルを組み上げる。ところが完成品は、壁の小さな受け渡し口を通らない。
     0 work     作り手の側。ばらばらのガラスが集まり、3×3×3 のパズルになる
     1 blocked  壁を回り込んで受け手の側へ。口から届いているのは細い光だけ
     2 deliver  パズルを小さな部品に分け、1つずつ口を通して、向こうで組み直す。両側が同じ光で満たされる */
(function () {
  'use strict';
  const BS = window.BS, M = BS.math, E = BS.ease;
  let T, scene, camera, orb, cubes, beam, makerLight, recvLight, patch, pieces = [];
  const SLOT_Y = 1.3, SLOT = 0.36, WALL_W = 3.2;
  const PUZ = [0, 1.35, 2.0], RECV = [0, 1.12, -2.2];
  const PALETTE = [[0.9, 0.18, 0.24], [0.12, 0.45, 0.95], [0.98, 0.72, 0.1], [0.2, 0.78, 0.42], [0.68, 0.3, 0.92], [0.1, 0.82, 0.85]];
  const BEAM_F = /* glsl */ `uniform float uA; varying vec2 vUv; void main(){ float k = (1.0 - vUv.y) * 0.6 + 0.4; gl_FragColor = vec4(vec3(1.0, 0.85, 0.6) * uA * k, 1.0); }`;

  function wall() {
    const mat = new T.MeshStandardMaterial({ color: new T.Color().setRGB(0.06, 0.058, 0.055), roughness: 0.85 });
    const box = (x0, x1, y0, y1) => { const m = new T.Mesh(new T.BoxGeometry(x1 - x0, y1 - y0, 0.3), mat); m.position.set((x0 + x1) / 2, (y0 + y1) / 2, 0); m.castShadow = m.receiveShadow = true; scene.add(m); };
    const h = SLOT / 2;
    box(-WALL_W, -h, 0, 6); box(h, WALL_W, 0, 6); box(-h, h, SLOT_Y + h, 6); box(-h, h, 0, SLOT_Y - h);
  }

  BS.registerScene({
    id: 'friction',
    post: { exposure: 1.05, bloom: 0.13, vignette: 0.4, grain: 0.04, ca: 0.0015, contrast: 1.06, lift: [0.006, 0.005, 0.004] },
    init(ctx) {
      T = ctx.THREE; const K = BS.kit;
      scene = new T.Scene(); scene.background = new T.Color().setRGB(0.004, 0.004, 0.005);
      scene.fog = new T.FogExp2(new T.Color().setRGB(0.004, 0.004, 0.005), 0.07);
      scene.environment = K.envMap((s) => { K.panel(s, [3, 2.4, 1.8], [0, 6, 2], [6, 3]); K.panel(s, [0.6, 0.8, 1.2], [-6, 2, -1], [3, 4]); K.panel(s, [1.2, 1.0, 0.8], [5, 1, 4], [2, 3]); });
      camera = K.camera(46, 0.05, 200);
      const floor = new T.Mesh(new T.PlaneGeometry(40, 40), new T.MeshStandardMaterial({ color: new T.Color().setRGB(0.03, 0.03, 0.032), roughness: 0.45, envMapIntensity: 0.3 }));
      floor.rotation.x = -Math.PI / 2; floor.receiveShadow = true; scene.add(floor);
      wall();
      makerLight = new T.SpotLight(new T.Color().setRGB(1, 0.82, 0.62), 90, 14, 0.62, 0.7, 2);
      makerLight.position.set(0.6, 5.2, 3.4); makerLight.target.position.set(0, 1.0, 1.8); makerLight.castShadow = true; makerLight.shadow.mapSize.set(1024, 1024);
      scene.add(makerLight, makerLight.target);
      recvLight = new T.SpotLight(new T.Color().setRGB(1, 0.82, 0.62), 2, 14, 0.62, 0.7, 2);
      recvLight.position.set(-0.6, 5.2, -3.6); recvLight.target.position.set(0, 1.0, -2.2);
      scene.add(recvLight, recvLight.target);
      scene.add(new T.HemisphereLight(new T.Color().setRGB(0.2, 0.2, 0.25), new T.Color().setRGB(0.02, 0.02, 0.02), 0.25));
      // 受け手の台
      const metal = new T.MeshStandardMaterial({ color: new T.Color().setRGB(0.2, 0.2, 0.21), roughness: 0.35, metalness: 0.8 });
      const stand = new T.Mesh(new T.CylinderGeometry(0.06, 0.09, RECV[1] - 0.25, 16), metal); stand.position.set(RECV[0], (RECV[1] - 0.25) / 2, RECV[2]); scene.add(stand);
      const tray = new T.Mesh(new T.CylinderGeometry(0.55, 0.5, 0.05, 40), metal); tray.position.set(RECV[0], RECV[1] - 0.24, RECV[2]); tray.receiveShadow = true; scene.add(tray);
      // 口から差す細い光と、台に落ちる光だまり
      const bl = Math.hypot(RECV[2], SLOT_Y - RECV[1] + 0.2);
      beam = new T.Mesh(new T.CylinderGeometry(0.16, 0.05, bl, 16, 1, true), new T.ShaderMaterial({ vertexShader: BS.glsl.vertMesh, fragmentShader: BEAM_F, uniforms: { uA: { value: 0.18 } }, transparent: true, depthWrite: false, blending: T.AdditiveBlending, side: T.DoubleSide }));
      beam.position.set(0, (SLOT_Y + RECV[1] - 0.2) / 2, RECV[2] / 2);
      beam.quaternion.setFromUnitVectors(new T.Vector3(0, 1, 0), new T.Vector3(0, RECV[1] - 0.2 - SLOT_Y, RECV[2]).normalize()); scene.add(beam);   // 細い口の側から台の側へ広がる
      patch = K.halo([0.5, 0.42, 0.3], 0.5); patch.position.set(RECV[0], RECV[1] - 0.2, RECV[2]); scene.add(patch);
      // 色ガラスのパズル 27 個
      cubes = new T.InstancedMesh(new T.BoxGeometry(0.26, 0.26, 0.26), new T.MeshStandardMaterial({ color: 0xffffff, roughness: 0.06, metalness: 0.0, transparent: true, opacity: 0.78, envMapIntensity: 1.6 }), 27);
      cubes.castShadow = true; cubes.frustumCulled = false;
      const rng = BS.rng(41), col = new T.Color();
      for (let i = 0; i < 27; i++) {
        const gx = (i % 3) - 1, gy = (Math.floor(i / 3) % 3) - 1, gz = Math.floor(i / 9) - 1;
        const a = rng() * 6.28, r = 1.2 + rng() * 1.4;
        pieces.push({
          home: [PUZ[0] + gx * 0.29, PUZ[1] + gy * 0.29, PUZ[2] + gz * 0.29],
          from: [PUZ[0] + Math.cos(a) * r, 0.3 + rng() * 2.6, PUZ[2] + Math.sin(a) * r * 0.6 + 0.6],
          dest: [RECV[0] + gx * 0.125, RECV[1] - 0.06 + (gy + 1) * 0.125, RECV[2] + gz * 0.125],
          spin: rng() * 6,
        });
        const c = PALETTE[i % PALETTE.length]; cubes.setColorAt(i, col.setRGB(c[0], c[1], c[2]));
      }
      cubes.instanceColor.needsUpdate = true;
      scene.add(cubes);
      orb = K.orb({ radius: 0.15, intensity: 3, distance: 4 });
      scene.add(orb.group);
    },
    beat(k, s) {
      if (s.jumped) return;
      if (k === 0) for (let i = 0; i < 9; i++) BS.audio.hit('tick', { delay: 0.6 + i * 0.16, gain: 0.5 });
      if (k === 2) for (let i = 0; i < 27; i++) BS.audio.hit('click', { delay: 1.1 + i * 0.12, gain: 0.25 });
    },
    update(s) {
      const K = BS.kit, m = new T.Matrix4(), q = new T.Quaternion(), v = new T.Vector3(), sc = new T.Vector3(), up = new T.Vector3(0, 1, 0);
      const turn = s.t * 0.25;
      let arrived = 0;
      for (let i = 0; i < 27; i++) {
        const P = pieces[i];
        const g = E.inOutCubic(M.sat((s.since(0) - 0.5 - i * 0.05) / 1.2));
        // 組み上がったパズルはゆっくり回る
        const hx = P.home[0] - PUZ[0], hz = P.home[2] - PUZ[2], c = Math.cos(turn * g), sn = Math.sin(turn * g);
        let x = PUZ[0] + hx * c - hz * sn, y = P.home[1], z = PUZ[2] + hx * sn + hz * c, k = 1;
        x = M.lerp(P.from[0], x, g); y = M.lerp(P.from[1], y, g); z = M.lerp(P.from[2], z, g);
        // 小さく分けて、口を通して、向こうで組み直す
        const t = M.sat((s.since(2) - 1.0 - i * 0.12) / 1.3);
        if (t > 0) {
          const a = E.inOutCubic(M.sat(t * 2)), b = E.inOutCubic(M.sat(t * 2 - 1));
          const front = [0, SLOT_Y, 0.3], back = [0, SLOT_Y, -0.3];
          const p = t < 0.5 ? K.lerp3([x, y, z], front, a) : K.lerp3(back, P.dest, b);
          x = p[0]; y = p[1]; z = p[2]; k = M.lerp(1, 0.42, M.sat(t * 3));
          if (t >= 1) arrived++;
        }
        q.setFromAxisAngle(up, P.spin * (1 - g) + turn * g * (t > 0 ? 1 - M.sat(t * 2) : 1));
        m.compose(v.set(x, y, z), q, sc.set(k, k, k)); cubes.setMatrixAt(i, m);
      }
      cubes.instanceMatrix.needsUpdate = true;
      const fill = arrived / 27;
      recvLight.intensity = 2 + 88 * E.inOutSine(fill);
      beam.material.uniforms.uA.value = 0.18 + 0.2 * Math.sin(s.time * 3) * 0.1;
      patch.material.opacity = 0.6 - 0.4 * fill;
      // 球は作り手の側で手を動かし、最後は口のそばに来る
      const ob = [0.75 + Math.sin(s.t * 0.9) * 0.15, 1.75 + Math.sin(s.t * 1.3) * 0.08, 2.3];
      const op = K.lerp3(ob, [0.45, SLOT_Y + 0.25, 0.5], s.p(2, 0.2, 1.0, E.inOutCubic));
      orb.group.position.fromArray(op);
      const pa = s.p(1, 0, 4.5, E.inOutCubic), pb = s.p(2, 0, 3.5, E.inOutCubic);
      const pos = pa < 0.5 ? K.lerp3([2.6, 1.9, 5.6], [5.2, 2.0, 0.1], E.inOutSine(pa * 2)) : K.lerp3([5.2, 2.0, 0.1], [2.5, 1.6, -4.3], E.inOutSine(pa * 2 - 1));
      const look = K.lerp3([0, 1.35, 1.8], [0, 1.2, -0.6], pa);
      K.aim(camera, K.lerp3(pos, [6.8, 2.5, -0.1], pb), K.lerp3(look, [0, 1.25, -0.1], pb), s, 0.1);
    },
    render(ctx, target) { ctx.gl.draw(scene, camera, target); },
  });
})();
