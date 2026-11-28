/* ---- scenes/slide.js ----
   冒頭。わざと退屈な会議用スライドを Canvas 2D で描き、テクスチャにして映す。
     拍: title（表紙）・sub（副題を打つ）・agenda（目次）・edit（スライドが自分を書き換える）
   edit では「このスライド」という名札のカーソルが右クリックメニューを開き、すべて選択して消し、
   「ここまでが、フリです。」と打つ。最後の「。」の位置を irisCenter で返し、次の世界はそこから円で開く。
   絵はすべて s.bt（拍の経過秒）だけで決まる。戻っても、飛んでも、静止画でも同じ絵になる。 */
(function () {
  'use strict';
  const BS = window.BS, M = BS.math, E = BS.ease, SK = () => BS.slidekit;
  let A, pass, keyA = '';

  // ---- スライドの中に描く文字 ----
  const TITLE = 'フリオチ入門', PH = 'クリックしてサブタイトルを入力', SUB = '〜話がおもしろくなる基本〜';
  const T2 = '本日の内容';
  const ITEMS = ['はじめに', 'フリとは何か', 'オチとは何か', '12の基本型', 'まとめと質疑応答'];
  const FOOT = '※ 本資料の内容は、予告なく変更される場合があります。';
  const L1 = 'ここまでが、', L2 = 'フリです。';
  const WHO = 'このスライド';
  const INK = '#000000', GREY = '#7f7f7f', ACC = '#c2410c';
  const ALL = TITLE + PH + SUB + T2 + ITEMS.join('') + FOOT + L1 + L2 + '0123456789';

  // ---- 編集の段取り（edit 拍の経過秒） ----
  const EV = { menu: 0.55, pick: 1.15, menuEnd: 1.45, del: 2.05, title: 2.45, titleDel: 2.75, l1: 3.0, l2: 3.75 };
  const CPS1 = 10, CPS2 = 8;
  const DOT_AT = EV.l2 + [...L2].length / CPS2;   // 「。」が打たれる時刻

  function layout(sf) {
    const W = sf.W, H = sf.H, p = sf.portrait, k = sf.k;
    return {
      W, H, p, k, cx: W / 2, mx: W * (p ? 0.08 : 0.085),
      titleY: H * (p ? 0.4 : 0.41), titleSize: p ? 112 : 104,
      subY: H * (p ? 0.4 : 0.41) + (p ? 150 : 140) * k, subSize: 42,
      t2Y: H * (p ? 0.1 : 0.15), t2Size: p ? 80 : 72,
      listY: H * (p ? 0.21 : 0.3), pitch: (p ? 100 : 76) * k, listSize: 40,
    };
  }
  const ruleY = (L) => L.t2Y + (L.p ? 80 : 70) * L.k;
  function pageNo(sf, L, n) { sf.text(String(n), L.W - L.mx * 0.55, L.H - 46 * L.k, { size: 22, align: 'right', color: '#9a9a9a' }); }

  // 1枚目: 題名と、点線の副題欄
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
  // 2枚目: 目次。st = { n: 見えている項目数, title, rule, l1, l2, pulse }
  function drawAgenda(sf, L, st) {
    sf.clear('#ffffff');
    const k = L.k, out = {};
    if (st.title) out.title = sf.text(T2, L.mx, L.t2Y, { size: L.t2Size, color: INK });
    if (st.rule > 0) sf.line(L.mx, ruleY(L), L.W - L.mx, ruleY(L), { stroke: '#bfbfbf', lw: 1.5, alpha: st.rule });
    let x1 = 0;
    for (let i = 0; i < st.n; i++) {
      const y = L.listY + i * L.pitch;
      sf.circle(L.mx + 14 * k, y + 2 * k, 6 * k, { fill: '#000' });
      const r = sf.text(ITEMS[i], L.mx + 52 * k, y, { size: L.listSize, color: '#262626' });
      x1 = Math.max(x1, r.x + r.w);
    }
    out.list = { x: L.mx, y: L.listY - L.pitch * 0.45, w: (x1 || L.mx + 400 * k) - L.mx, h: L.pitch * ITEMS.length };
    sf.text(FOOT, L.mx, L.H - (L.p ? 150 : 96) * k, { size: L.p ? 26 : 20, color: '#6b6b6b' });
    pageNo(sf, L, 2);
    if (st.l1 || st.l2 != null) drawBig(sf, L, st, out);
    return out;
  }
  // 書き換えた後の大きな2行。「。」だけ強調色にして、その中心を覚えておく
  function drawBig(sf, L, st, out) {
    const maxW = L.W - L.mx * 2;
    const w100 = sf.measure(L2, { font: 'heavy', size: 100 });
    const s2 = Math.min(210, (100 * maxW * 0.94) / w100), s1 = s2 * 0.5;
    const y1 = L.H * (L.p ? 0.36 : 0.36), y2 = y1 + (s1 * 0.85 + s2 * 0.62) * L.k;
    out.line1 = sf.text(st.l1 || '', L.mx, y1, { font: 'heavy', size: s1, color: INK });
    const l2 = st.l2 || '', body = l2.endsWith('。') ? l2.slice(0, -1) : l2;
    const r2 = sf.text(body, L.mx, y2, { font: 'heavy', size: s2, color: INK });
    out.line2 = r2; out.s1 = s1; out.s2 = s2; out.y1 = y1; out.y2 = y2;
    if (l2.endsWith('。')) {
      const px = s2 * L.k, x0 = r2.x + r2.w;
      // 「。」は字面の左下に寄っている。その中心
      const dot = { x: x0 + px * 0.27, y: y2 + px * 0.22 };
      const g = sf.g, sc = 1 + 0.35 * (1 - st.pulse) * st.pulse * 4;
      g.save(); g.translate(dot.x, dot.y); g.scale(sc, sc); g.translate(-dot.x, -dot.y);
      sf.text('。', x0, y2, { font: 'heavy', size: s2, color: ACC });
      g.restore();
      out.dot = dot; out.end = x0 + px;
    } else out.end = r2.x + r2.w;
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
      if (k === 2) for (let i = 0; i < ITEMS.length; i++) a.hit('tick', { delay: 0.3 + i * 0.26 });
      if (k === 3) {
        a.hit('click', { delay: EV.menu }); a.hit('click', { delay: EV.menuEnd - 0.1 });
        a.hit('erase', { delay: EV.del }); a.hit('erase', { delay: EV.titleDel, gain: 0.7 });
        a.typing([...L1].length, [...L1].length / CPS1, EV.l1); a.typing([...L2].length, [...L2].length / CPS2, EV.l2);
        a.hit('pop', { delay: DOT_AT, f: 660 }); a.note(0, { deg: 4, gain: 0.12, delay: DOT_AT + 0.05 });
      }
    },
    update(s) {
      const resized = A.sync(), L = layout(A), ed = BS.editor;
      const draw = (key, fn) => { if (key !== keyA || resized) { A._m = fn(); A.commit(); keyA = key; } return A._m; };
      const rest = { x: s.cssW * 0.84, y: s.cssH * 0.82 };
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
        const n = s.bt < 0.3 ? 0 : Math.min(ITEMS.length, Math.floor((s.bt - 0.3) / 0.26) + 1);
        draw('a:' + n, () => drawAgenda(A, L, { n, title: true, rule: 1 }));
      } else {
        const u = s.bt;
        const n = u < EV.del ? ITEMS.length : Math.max(0, ITEMS.length - 1 - Math.floor((u - EV.del) / 0.07));
        const st = {
          n, title: u < EV.titleDel, rule: 1 - M.sat((u - EV.titleDel) / 0.3),
          l1: SK().typed(L1, u - EV.l1, CPS1), l2: SK().typed(L2, u - EV.l2, CPS2),
          pulse: M.sat((u - DOT_AT) / 0.35),
        };
        const m = draw(['e', st.n, st.title, st.rule.toFixed(2), st.l1.length, st.l2.length, st.pulse.toFixed(2)].join(':'), () => drawAgenda(A, L, st));
        // ---- このスライドの手 ----
        const list = A.stage(drawAgendaRectCache(L)), menuAt = { x: list.x + Math.min(list.w * 0.75, 260), y: list.y + list.h * 0.32 };
        let cx = rest.x, cy = rest.y;
        if (u < EV.menu) { const q = E.inOutCubic(M.sat(u / EV.menu)); cx = M.lerp(s.cssW * 1.04, menuAt.x, q); cy = M.lerp(s.cssH * 0.62, menuAt.y, q); }
        else if (u < EV.menuEnd) {
          const pick = { x: menuAt.x + 70, y: menuAt.y + 160 }, q = E.inOutCubic(M.sat((u - 0.8) / 0.35));
          cx = M.lerp(menuAt.x, pick.x, q); cy = M.lerp(menuAt.y, pick.y, q);
          const a = M.sat((u - EV.menu) / 0.08) * (1 - M.sat((u - EV.menuEnd + 0.06) / 0.06));
          ed.menu('ctx', menuAt.x + 2, menuAt.y + 2, [
            { label: '元に戻す', key: 'Ctrl+Z' }, { label: '切り取り', key: 'Ctrl+X' }, { label: 'コピー', key: 'Ctrl+C' }, { label: '貼り付け', key: 'Ctrl+V' },
            { sep: true }, { label: 'すべて選択', key: 'Ctrl+A', hot: u > EV.pick },
          ], { a });
        } else if (u < EV.title) {
          cx = menuAt.x + 70; cy = menuAt.y + 160;
          const a = M.sat((u - EV.menuEnd) / 0.06) * (1 - M.sat((u - EV.del - 0.15) / 0.1));
          if (a > 0) ed.select('all', A.stage(m.list, 10), { a, label: n + ' 個のオブジェクト' });
        } else if (u < EV.l1 - 0.1) {
          const tr = m.title ? A.stage(m.title, 8) : null, q = E.inOutCubic(M.sat((u - EV.title) / 0.25));
          cx = M.lerp(menuAt.x + 70, tr ? tr.x + tr.w * 0.6 : rest.x, q); cy = M.lerp(menuAt.y + 160, tr ? tr.y + tr.h * 0.6 : rest.y, q);
          if (tr) ed.select('title', tr, { a: M.sat((u - EV.title - 0.15) / 0.06), label: 'タイトル' });
        } else {
          const q = E.inOutCubic(M.sat((u - EV.l1) / 0.8));
          cx = M.lerp(s.cssW * 0.5, rest.x, q); cy = M.lerp(s.cssH * 0.3, rest.y, q);
          const l1 = A.stage(m.line1), l2 = A.stage(m.line2);
          const typing2 = u >= EV.l2, h = (typing2 ? l2.h : l1.h) * 0.8;
          const x = typing2 ? A.stage({ x: m.end, y: 0, w: 0, h: 0 }).x + 3 : l1.x + l1.w + 3;
          const y = (typing2 ? l2.y : l1.y) + (typing2 ? l2.h : l1.h) * 0.1;
          ed.caret('k', x, y, h, { solid: u < DOT_AT + 0.3 });
        }
        ed.cursor('me', cx, cy, { label: WHO, color: '#2747ff' });
      }
    },
    // 次の世界は「。」から開く
    irisCenter() {
      const d = A && A._m && A._m.dot;
      return d ? [d.x / A.W, 1 - d.y / A.H] : [0.5, 0.5];
    },
    render(ctx, target) { pass.uniforms.tA.value = A.tex; pass.render(target); },
  });

  // 目次の箱の位置は、項目が消えても動かないように最初の配置で決めておく
  function drawAgendaRectCache(L) {
    const k = L.k;
    let w = 0; for (const it of ITEMS) w = Math.max(w, A.measure(it, { size: L.listSize }));
    return { x: L.mx, y: L.listY - L.pitch * 0.45, w: 52 * k + w, h: L.pitch * ITEMS.length };
  }
})();
