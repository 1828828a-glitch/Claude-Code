/* ---- scenes/slide.js ----
   冒頭。わざと退屈な自己紹介スライドを Canvas 2D で描き、テクスチャにして映す。
     拍: title（表紙）・sub（副題を打つ）・list（経歴の箇条書き）・edit（スライドが自分を書き換える）
   edit では「このスライド」という名札のカーソルが右クリックメニューを開き、箇条書きをすべて選んで薄くし、
   右側に「経歴だけでは 伝わらない」と打つ。薄くなった1行1行が、このあと順にフリとして打ち込まれる。
   絵はすべて s.bt（拍の経過秒）だけで決まる。戻っても、飛んでも、静止画でも同じ絵になる。 */
(function () {
  'use strict';
  const BS = window.BS, M = BS.math, E = BS.ease, SK = () => BS.slidekit;
  let A, pass, keyA = '';

  const TITLE = '自己紹介', PH = 'クリックしてサブタイトルを入力', SUB = 'crack株式会社　工藤大輝';
  const T2 = '経歴';
  const ITEMS = ['鎌倉学園中学・高校出身', '玉川大学卒業・カナダ留学経験', '学生時代からSNSを活用', 'SNSディレクターとして勤務', '2023年より生成AI事業に従事', '企業向け生成AI研修を実施', '受講者の学習と業務改善を支援', '新しい技術と可能性を探求'];
  const FOOT = '※ 本資料の内容は、予告なく変更される場合があります。';
  const L1 = '経歴だけでは', L2 = '伝わらない';
  const WHO = 'このスライド';
  const INK = '#000000', GREY = '#7f7f7f';
  const ALL = TITLE + PH + SUB + T2 + ITEMS.join('') + FOOT + L1 + L2 + '0123456789';

  // edit 拍の段取り（経過秒）
  const EV = { menu: 0.55, pick: 1.15, menuEnd: 1.45, dim: 2.0, l1: 2.7, l2: 3.5 };
  const CPS = 9;
  const DONE = EV.l2 + [...L2].length / CPS;

  function layout(sf) {
    const W = sf.W, H = sf.H, p = sf.portrait, k = sf.k;
    return {
      W, H, p, k, cx: W / 2, mx: W * (p ? 0.08 : 0.085),
      titleY: H * (p ? 0.4 : 0.41), titleSize: p ? 112 : 104,
      subY: H * (p ? 0.4 : 0.41) + (p ? 150 : 140) * k, subSize: 42,
      t2Y: H * (p ? 0.09 : 0.14), t2Size: p ? 80 : 72,
      listY: H * (p ? 0.17 : 0.27), pitch: (p ? 82 : 71) * k, listSize: p ? 38 : 36,
    };
  }
  const ruleY = (L) => L.t2Y + (L.p ? 78 : 68) * L.k;
  function pageNo(sf, L, n) { sf.text(String(n), L.W - L.mx * 0.55, L.H - 46 * L.k, { size: 22, align: 'right', color: '#9a9a9a' }); }

  function drawTitle(sf, L, sub) {
    sf.clear('#ffffff');
    sf.text(TITLE, L.cx, L.titleY, { size: L.titleSize, align: 'center', color: INK });
    const w = Math.max(sf.measure(PH, { size: L.subSize }), sf.measure(SUB, { size: L.subSize })) + 90 * L.k;
    const box = { x: L.cx - w / 2, y: L.subY - 50 * L.k, w, h: 100 * L.k };
    sf.rect(box.x, box.y, box.w, box.h, { stroke: '#a6a6a6', lw: 1.5, dash: [5, 5] });
    const r = sub ? sf.text(sub, L.cx, L.subY, { size: L.subSize, align: 'center', color: '#595959' }) : sf.text(PH, L.cx, L.subY, { size: L.subSize, align: 'center', color: GREY });
    pageNo(sf, L, 1);
    return { box, sub: r };
  }
  // 経歴の箇条書き。st = { n: 見えている行数, dim: 0〜1 薄くする度合い, l1, l2 }
  function drawList(sf, L, st) {
    sf.clear('#ffffff');
    const k = L.k, out = {};
    out.title = sf.text(T2, L.mx, L.t2Y, { size: L.t2Size, color: INK });
    sf.line(L.mx, ruleY(L), L.W - L.mx, ruleY(L), { stroke: '#bfbfbf', lw: 1.5 });
    const ink = mixHex('#262626', '#c2c2c2', st.dim || 0), dot = mixHex('#000000', '#c2c2c2', st.dim || 0);
    for (let i = 0; i < st.n; i++) {
      const y = L.listY + i * L.pitch;
      sf.circle(L.mx + 14 * k, y + 2 * k, 6 * k, { fill: dot });
      sf.text(ITEMS[i], L.mx + 48 * k, y, { size: L.listSize, color: ink });
    }
    sf.text(FOOT, L.mx, L.H - (L.p ? 120 : 80) * k, { size: L.p ? 24 : 19, color: '#6b6b6b' });
    pageNo(sf, L, 2);
    if (st.l1 != null) {
      // 書き換えた一言。横長の画面では右半分、縦長では箇条書きの下
      const x0 = L.p ? L.mx : L.W * 0.47, maxW = (L.p ? L.W - L.mx * 2 : L.W - L.mx - x0) * 0.96;
      const s = Math.min(150, (100 * maxW) / sf.measure(L1, { font: 'heavy', size: 100 }));
      const y1 = L.p ? L.listY + ITEMS.length * L.pitch + s * 0.7 * k : L.H * 0.43, y2 = y1 + s * 1.18 * k;
      out.line1 = sf.text(st.l1, x0, y1, { font: 'heavy', size: s, color: INK });
      out.line2 = sf.text(st.l2, x0, y2, { font: 'heavy', size: s, color: INK });
    }
    return out;
  }
  function mixHex(a, b, t) {
    const pa = [1, 3, 5].map((i) => parseInt(a.substr(i, 2), 16)), pb = [1, 3, 5].map((i) => parseInt(b.substr(i, 2), 16));
    return '#' + pa.map((v, i) => Math.round(v + (pb[i] - v) * t).toString(16).padStart(2, '0')).join('');
  }
  // 箇条書き全体の枠（行が薄くなっても位置は変わらない）
  function listRect(L) {
    let w = 0; for (const it of ITEMS) w = Math.max(w, A.measure(it, { size: L.listSize }));
    return { x: L.mx, y: L.listY - L.pitch * 0.5, w: 48 * L.k + w, h: L.pitch * ITEMS.length };
  }

  BS.registerScene({
    id: 'slide',
    post: { tonemap: 0, bloom: 0, grain: 0, vignette: 0, ca: 0 },   // 白は白のまま、文字はにじませない
    async init(ctx) {
      A = SK().create(); A.sync();
      await A.loadFonts(ALL, [{ font: 'office' }, { font: 'heavy' }]);
      pass = new ctx.Pass('uniform sampler2D tA; varying vec2 vUv; void main(){ gl_FragColor = vec4(texture2D(tA, vUv).rgb, 1.0); }', { tA: { value: A.tex } });
    },
    enter() { keyA = ''; },
    beat(k, s) {
      BS.overlay.say([TITLE, TITLE + '　' + SUB, T2 + '　' + ITEMS.join('　'), L1 + L2][k] || '');
      if (s.jumped) return;
      const a = BS.audio;
      if (k === 1) { a.hit('click', { delay: 0.2 }); a.typing([...SUB].length, SK().typeDur(SUB, 12), 0.35); }
      if (k === 2) for (let i = 0; i < ITEMS.length; i++) a.hit('tick', { delay: 0.3 + i * 0.22 });
      if (k === 3) {
        a.hit('click', { delay: EV.menu }); a.hit('click', { delay: EV.menuEnd - 0.1 });
        a.hit('erase', { delay: EV.dim, gain: 0.6 });
        a.typing([...L1].length, [...L1].length / CPS, EV.l1); a.typing([...L2].length, [...L2].length / CPS, EV.l2);
        a.hit('boom', { delay: DONE + 0.05, gain: 0.35 }); a.note(0, { deg: 2, gain: 0.12, delay: DONE + 0.1 });
      }
    },
    update(s) {
      const resized = A.sync(), L = layout(A), ed = BS.editor;
      const draw = (key, fn) => { if (key !== keyA || resized) { A._m = fn(); A.commit(); keyA = key; } return A._m; };
      const rest = { x: Math.min(s.cssW * 0.86, s.cssW - 120), y: s.cssH * 0.84 };   // 名札が右端で切れないように
      if (s.beat === 0) {
        const m = draw('t0', () => drawTitle(A, L, ''));
        const box = A.stage(m.box), q = E.inOutCubic(M.sat((s.bt - 1.4) / 1.3));
        if (q > 0) ed.cursor('me', M.lerp(s.cssW * 0.9, box.x + box.w * 0.92, q), M.lerp(s.cssH * 0.95, box.y + box.h * 0.5, q), { kind: q > 0.9 ? 'text' : 'arrow', a: M.sat(q * 4) });
      } else if (s.beat === 1) {
        const t = s.bt - 0.35, str = SK().typed(SUB, t, 12);
        const m = draw('t1:' + str.length, () => drawTitle(A, L, str));
        const box = A.stage(m.box), sub = A.stage(m.sub);
        ed.select('box', box, { dashed: true });
        ed.caret('k', str.length ? sub.x + sub.w + 2 : box.x + box.w / 2, box.y + box.h * 0.24, box.h * 0.52, { solid: t > 0 && t < SK().typeDur(SUB, 12) + 0.2 });
      } else if (s.beat === 2) {
        const n = s.bt < 0.3 ? 0 : Math.min(ITEMS.length, Math.floor((s.bt - 0.3) / 0.22) + 1);
        draw('l:' + n, () => drawList(A, L, { n }));
      } else {
        const u = s.bt;
        const st = { n: ITEMS.length, dim: E.inOutCubic(M.sat((u - EV.dim) / 0.45)), l1: SK().typed(L1, u - EV.l1, CPS), l2: SK().typed(L2, u - EV.l2, CPS) };
        const m = draw(['e', st.dim.toFixed(2), st.l1.length, st.l2.length].join(':'), () => drawList(A, L, st));
        const list = A.stage(listRect(L)), menuAt = { x: list.x + Math.min(list.w * 0.7, 300), y: list.y + list.h * 0.28 };
        const pick = { x: menuAt.x + 70, y: menuAt.y + 160 };
        let cx = rest.x, cy = rest.y;
        if (u < EV.menu) { const q = E.inOutCubic(M.sat(u / EV.menu)); cx = M.lerp(s.cssW * 1.04, menuAt.x, q); cy = M.lerp(s.cssH * 0.62, menuAt.y, q); }
        else if (u < EV.menuEnd) {
          const q = E.inOutCubic(M.sat((u - 0.8) / 0.35));
          cx = M.lerp(menuAt.x, pick.x, q); cy = M.lerp(menuAt.y, pick.y, q);
          const a = M.sat((u - EV.menu) / 0.08) * (1 - M.sat((u - EV.menuEnd + 0.06) / 0.06));
          ed.menu('ctx', menuAt.x + 2, menuAt.y + 2, [
            { label: '元に戻す', key: 'Ctrl+Z' }, { label: '切り取り', key: 'Ctrl+X' }, { label: 'コピー', key: 'Ctrl+C' }, { label: '貼り付け', key: 'Ctrl+V' },
            { sep: true }, { label: 'すべて選択', key: 'Ctrl+A', hot: u > EV.pick },
          ], { a });
        } else if (u < EV.l1) {
          const q = E.inOutCubic(M.sat((u - EV.dim - 0.2) / 0.5));
          cx = M.lerp(pick.x, s.cssW * 0.6, q); cy = M.lerp(pick.y, s.cssH * 0.5, q);
          const a = M.sat((u - EV.menuEnd) / 0.06) * (1 - M.sat((u - EV.dim - 0.4) / 0.2));
          if (a > 0) ed.select('all', A.stage(listRect(L), 10), { a, label: ITEMS.length + ' 個のオブジェクト' });
        } else {
          const q = E.inOutCubic(M.sat((u - EV.l1) / 0.9));
          cx = M.lerp(s.cssW * 0.6, rest.x, q); cy = M.lerp(s.cssH * 0.5, rest.y, q);
          const second = u >= EV.l2, r = A.stage(second ? m.line2 : m.line1);
          ed.caret('k', r.x + r.w + 4, r.y + r.h * 0.1, r.h * 0.8, { solid: u < DONE + 0.3 });
        }
        ed.cursor('me', cx, cy, { label: WHO, color: '#2747ff' });
      }
    },
    render(ctx, target) { pass.uniforms.tA.value = A.tex; pass.render(target); },
  });
})();
