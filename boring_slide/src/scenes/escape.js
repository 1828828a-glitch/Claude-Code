/* ---- scenes/escape.js ----
   3つ目の世界。フリ「学生時代からSNSを活用」。型は価値逆転。
   夜の街。閉じたコンクリートの扉が並ぶ通路の先は行き止まり。光の球は脇道へ逸れ、発光タイルの散らばる広場に出る。
   タイルは投稿や反応の抽象。球が近づくと灯り、前に灯ったタイルと線でつながる。つながったタイルが並び直して新しい通路になる。
     0 closed    行き止まりへ向かう通路。扉に会社名やロゴは描かない
     1 sns       広場へ逸れる。タイルが1枚ずつ灯ってつながる
     2 entrance  灯ったタイルが一列の通路に並び、その先の建物の入口へ一気に抜ける
   濡れた路面は kit.water（弱い反射）。 */
(function () {
  'use strict';
  const BS = window.BS, M = BS.math, E = BS.ease;
  let T, scene, camera, sky, street, orb, tiles, lines, curve, N, tileData = [];
  const GAP0 = -36, GAP1 = -44, END = -63, DOOR_X = -78;

  const BLD_V = /* glsl */ `
varying vec3 vW; varying vec3 vN; flat varying float vId;
void main(){
  vec4 p = instanceMatrix * vec4(position, 1.0);
  vec4 w = modelMatrix * p; vW = w.xyz; vN = normalize(mat3(modelMatrix) * mat3(instanceMatrix) * normal); vId = float(gl_InstanceID);
  gl_Position = projectionMatrix * viewMatrix * w;
}`;
  const BLD_F = BS.glsl.common + /* glsl */ `
uniform vec3 uFog; uniform float uDensity; varying vec3 vW; varying vec3 vN; flat varying float vId;
void main(){
  vec3 col = vec3(0.012, 0.013, 0.018);
  if (abs(vN.y) < 0.5){
    float along = abs(vN.x) > 0.5 ? vW.z : vW.x;
    vec2 g = vec2(along / 2.4, vW.y / 3.2), c = floor(g), f = fract(g);
    float win = step(0.22, f.x) * step(f.x, 0.78) * step(0.3, f.y) * step(f.y, 0.8);
    float lit = step(0.7, bsHash(c + vId * 7.31));
    vec3 wc = mix(vec3(1.4, 0.95, 0.55), vec3(0.7, 0.9, 1.3), step(0.6, bsHash(c * 1.7 + vId)));
    col += win * lit * wc * (0.5 + 0.5 * bsHash(c + 3.3));
  }
  float d = length(cameraPosition - vW);
  col = mix(col, uFog, 1.0 - exp(-pow(d * uDensity, 2.0)));
  gl_FragColor = vec4(col, 1.0);
}`;

  function buildCorridor(K) {
    const conc = new T.MeshStandardMaterial({ color: new T.Color().setRGB(0.11, 0.11, 0.115), roughness: 0.95 });
    const door = new T.MeshStandardMaterial({ color: new T.Color().setRGB(0.05, 0.055, 0.065), roughness: 0.6, metalness: 0.3 });
    const wall = (x, z0, z1) => { const m = new T.Mesh(new T.BoxGeometry(0.4, 4.6, Math.abs(z1 - z0)), conc); m.position.set(x, 2.3, (z0 + z1) / 2); scene.add(m); };
    wall(3.4, 8, END); wall(-3.4, 8, GAP0); wall(-3.4, GAP1, END);
    const end = new T.Mesh(new T.BoxGeometry(7.2, 4.6, 0.5), conc); end.position.set(0, 2.3, END); scene.add(end);
    const doorGeo = new T.BoxGeometry(0.1, 2.3, 1.15), lampGeo = new T.BoxGeometry(0.12, 0.06, 0.5);
    const lampMat = new T.MeshBasicMaterial({ color: new T.Color().setRGB(1.6, 1.75, 2.0) });
    for (let i = 0; i < 15; i++) {
      const z = -2 - i * 4;
      for (const side of [-1, 1]) {
        if (side < 0 && z < GAP0 + 2 && z > GAP1 - 2) continue;
        const d = new T.Mesh(doorGeo, door); d.position.set(side * 3.17, 1.15, z); scene.add(d);
        const l = new T.Mesh(lampGeo, lampMat); l.position.set(side * 3.12, 2.65, z); scene.add(l);
        if (i % 3 === 0) { const pl = new T.PointLight(new T.Color().setRGB(0.75, 0.85, 1.0), 3, 7, 2); pl.position.set(side * 2.7, 2.6, z); scene.add(pl); }   // 扉の上の灯りが壁を照らす
      }
    }
  }
  function buildCity() {
    const rng = BS.rng(21), n = BS.quality.pick(260, 180, 110);
    const mesh = new T.InstancedMesh(new T.BoxGeometry(1, 1, 1), new T.ShaderMaterial({ vertexShader: BLD_V, fragmentShader: BLD_F, uniforms: { uFog: { value: new T.Vector3(0.05, 0.035, 0.06) }, uDensity: { value: 0.0042 } } }), n);
    const m = new T.Matrix4(), q = new T.Quaternion();
    for (let i = 0; i < n; i++) {
      const a = rng() * Math.PI * 2, r = 70 + rng() * 260, w = 8 + rng() * 18, h = 12 + Math.pow(rng(), 2) * 70, d = 8 + rng() * 18;
      const x = Math.cos(a) * r, z = Math.sin(a) * r - 30;
      if (Math.abs(x) < 20 && z > -80) continue;
      m.compose(new T.Vector3(x, h / 2, z), q, new T.Vector3(w, h, d)); mesh.setMatrixAt(i, m);
    }
    mesh.frustumCulled = false; scene.add(mesh);
    // 通路の先の建物と、灯った入口
    const b = new T.Mesh(new T.BoxGeometry(10, 34, 16), new T.MeshStandardMaterial({ color: new T.Color().setRGB(0.04, 0.04, 0.05), roughness: 0.9 }));
    b.position.set(DOOR_X - 5.2, 17, -40); scene.add(b);
    const door = new T.Mesh(new T.PlaneGeometry(2.2, 3.2), new T.MeshBasicMaterial({ color: new T.Color().setRGB(4, 3.2, 2.2) }));
    door.position.set(DOOR_X - 0.15, 1.6, -40); door.rotation.y = Math.PI / 2; scene.add(door);
    const glow = BS.kit.halo([1.2, 0.9, 0.6], 9); glow.position.set(DOOR_X + 0.5, 1.8, -40); scene.add(glow);
  }
  // 球が広場をさまよう道のりと、その近くに散らばるタイル
  function buildPlaza() {
    curve = new T.CatmullRomCurve3([[0, -50], [0, -43], [-4, -40], [-11, -37], [-17, -47], [-25, -33], [-32, -50], [-38, -41], [-30, -35], [-19, -41], [-12, -40]].map(([x, z]) => new T.Vector3(x, 1.05, z)));
    const rng = BS.rng(33); N = BS.quality.pick(140, 120, 90);
    tiles = new T.InstancedMesh(new T.BoxGeometry(0.6, 0.05, 0.6), new T.MeshBasicMaterial({ color: 0xffffff }), N);
    tileData = [];
    for (let i = 0; i < N; i++) {
      const t = 0.12 + 0.88 * (i / N), p = curve.getPointAt(t), a = rng() * 6.28, r = 0.8 + rng() * 3.2;
      const x = p.x + Math.cos(a) * r, z = p.z + Math.sin(a) * r;
      const cl = Math.min(-5, x);                                   // 通路の壁の内側には置かない
      tileData.push({ sx: cl, sz: z, rot: rng() * 3, litAt: t, tx: -11 - (i >> 1) * 0.92, tz: -40 + (i & 1 ? 0.5 : -0.5), parent: i > 0 ? i - 1 - (rng() < 0.4 && i > 2 ? 1 : 0) : -1 });
    }
    tiles.frustumCulled = false; scene.add(tiles);
    const geo = new T.BufferGeometry(); geo.setAttribute('position', new T.BufferAttribute(new Float32Array(N * 6), 3));
    lines = new T.LineSegments(geo, new T.LineBasicMaterial({ color: new T.Color().setRGB(0.45, 1.2, 1.7), transparent: true, blending: T.AdditiveBlending, depthWrite: false, fog: false }));
    lines.frustumCulled = false; scene.add(lines);
  }

  BS.registerScene({
    id: 'escape',
    post: { exposure: 1.05, bloom: 0.15, vignette: 0.36, grain: 0.04, ca: 0.0016, contrast: 1.06, lift: [0.004, 0.004, 0.01] },
    init(ctx) {
      T = ctx.THREE; const K = BS.kit;
      scene = new T.Scene();
      scene.fog = new T.FogExp2(new T.Color().setRGB(0.05, 0.035, 0.06), 0.012);
      camera = K.camera(52, 0.05, 4000);
      sky = K.sky({ zenith: [0.006, 0.009, 0.025], horizon: [0.16, 0.08, 0.12], ground: [0.02, 0.02, 0.03], sunDir: [0, -1, 0], sunCol: [0, 0, 0], stars: 0.5, haze: 0.9 });
      scene.add(sky.mesh);
      scene.add(new T.HemisphereLight(new T.Color().setRGB(0.3, 0.28, 0.45), new T.Color().setRGB(0.03, 0.03, 0.04), 0.7));
      buildCorridor(K); buildCity(); buildPlaza();
      street = K.water({ deep: [0.008, 0.009, 0.012], wave: 0.08, refl: 0.45, fog: 0.012, fogCol: [0.05, 0.035, 0.06], sunDir: [0, 1, 0], sunCol: [0, 0, 0], size: 900 });
      scene.add(street.mesh);
      orb = K.orb({ radius: 0.17, intensity: 7, distance: 9 });
      scene.add(orb.group);
    },
    beat(k, s) {
      if (s.jumped) return;
      if (k === 1) for (let i = 0; i < 8; i++) BS.audio.hit('tick', { delay: 1 + i * 0.7, gain: 0.6 });
      if (k === 2) BS.audio.hit('rise', { delay: 1.5, dur: 4 });
    },
    update(s) {
      const K = BS.kit;
      const p0 = s.p(0, 0, 7, E.inOutSine), p1 = s.p(1, 0.4, 8, E.inOutSine), p2 = s.p(2, 0, 3.2, E.inOutCubic), run = s.p(2, 3, 8, E.inCubic);
      // 球の位置: 通路 → 広場 → できた通路
      let op;
      if (s.beat === 0) op = [0, 1.15, M.lerp(4, -50, p0)];
      else if (s.beat === 1) { const c = curve.getPointAt(p1); op = [c.x, c.y, c.z]; }
      else op = [M.lerp(-12, DOOR_X + 2, run), 1.05, -40];
      orb.group.position.set(op[0], op[1] + Math.sin(s.time * 1.4) * 0.03, op[2]);
      // タイル: 灯り、つながり、並び直す
      const m = new T.Matrix4(), q = new T.Quaternion(), v = new T.Vector3(), one = new T.Vector3(1, 1, 1), col = new T.Color(), pos = lines.geometry.attributes.position;
      const cur = s.beat === 0 ? 0 : s.beat === 1 ? p1 : 1;
      for (let i = 0; i < N; i++) {
        const d = tileData[i], lit = M.sat((cur - d.litAt) / 0.03);
        const g = s.beat === 2 ? E.inOutCubic(M.sat((s.since(2) - 0.2 - (i / N) * 1.6) / 1.4)) : 0;
        v.set(M.lerp(d.sx, d.tx, g), 0.03, M.lerp(d.sz, d.tz, g));
        q.setFromAxisAngle(new T.Vector3(0, 1, 0), d.rot * (1 - g));
        m.compose(v, q, one); tiles.setMatrixAt(i, m);
        const L = M.lerp(0.03, 1, lit);
        tiles.setColorAt(i, col.setRGB(L * 0.55 + 0.01, L * 1.5 + 0.015, L * 2.0 + 0.02));
        // 前に灯ったタイルとの線。並び直したあとは消える
        const pi = d.parent, show = pi >= 0 && lit > 0.5 && g < 0.5;
        if (show) {
          const pd = tileData[pi];
          pos.setXYZ(i * 2, M.lerp(pd.sx, pd.tx, g), 0.06, M.lerp(pd.sz, pd.tz, g)); pos.setXYZ(i * 2 + 1, v.x, 0.06, v.z);
        } else { pos.setXYZ(i * 2, 0, -50, 0); pos.setXYZ(i * 2 + 1, 0, -50, 0); }
      }
      tiles.instanceMatrix.needsUpdate = true; tiles.instanceColor.needsUpdate = true; pos.needsUpdate = true;
      // カメラ
      let cp, cl;
      if (s.beat === 0) { cp = [0.8, 1.75, op[2] + 6]; cl = [0, 1.3, op[2] - 8]; }
      else if (s.beat === 1) { const k = s.p(1, 0, 4.5, E.inOutCubic); cp = K.lerp3([0.8, 1.75, -44], [-4, 10, -24], k); cl = K.lerp3([0, 1.3, -58], [-22, 0, -42], k); }
      else { const k = p2; cp = K.lerp3([-4, 10, -24], [op[0] + 5, 1.5, -40.6], k); cl = K.lerp3([-22, 0, -42], [op[0] - 14, 1.4, -40], k); }
      K.aim(camera, cp, cl, s, 0.12);
      sky.follow(camera);
    },
    render(ctx, target, s) {
      street.update(ctx.renderer, scene, camera, s.time);
      ctx.gl.draw(scene, camera, target);
    },
  });
})();
