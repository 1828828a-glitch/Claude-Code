/* ---- scenes/outro.js ----
   最後。白いスライドに戻り、締めの決まり文句を出す。
     拍: thanks（ご清聴ありがとうございました）・turn（スライドがそれを消して問いに書き換える）・input（見た人が本当に入力できる欄）
   入力欄は #bs-input（本物の input）。保存も送信もしない。このページのメモリにあるだけ。 */
(function () {
  'use strict';
  const BS = window.BS, M = BS.math, E = BS.ease, SK = () => BS.slidekit;
  let A, pass, keyA = '', form = null;

  const STOCK = 'ご清聴ありがとうございました';
  const Q1 = 'できるとしたら、', Q2 = '何をしたい？';
  const LAST = 'できないと決めるには、まだ早い。';
  const NAME = '工藤大輝', ROLE = 'crack株式会社 AI研修講師', NOTE = '※ 実績の数値は2026年11月時点。';
  const WHO = 'このスライド', INK = '#000000';
  const ALL = STOCK + Q1 + Q2 + LAST + NAME + ROLE + NOTE + '0123456789';
  const EV = { sel: 0.45, del: 1.15, q1: 1.5, q2: 2.6 };
  const CPS = 9;

  function layout(sf) {
    const W = sf.W, H = sf.H, p = sf.portrait, k = sf.k;
    return { W, H, p, k, cx: W / 2, mx: W * (p ? 0.08 : 0.085) };
  }
  function draw(sf, L, st) {
    sf.clear('#ffffff');
    const k = L.k, out = {};
    if (st.stock) out.stock = sf.text(STOCK, L.cx, L.H * 0.45, { size: L.p ? 64 : 72, align: 'center', color: INK });
    if (st.q1 != null) {
      const maxW = (L.W - L.mx * 2) * 0.94, s = Math.min(150, (100 * maxW) / sf.measure(Q1, { font: 'heavy', size: 100 }));
      const y1 = L.H * (L.p ? 0.3 : 0.3), y2 = y1 + s * 1.15 * k;
      out.line1 = sf.text(st.q1, L.mx, y1, { font: 'heavy', size: s, color: INK });
      out.line2 = sf.text(st.q2, L.mx, y2, { font: 'heavy', size: s, color: INK });
      out.y2 = y2; out.s = s;
    }
    if (st.last) {
      sf.text(LAST, L.mx, L.H - (L.p ? 250 : 150) * k, { size: L.p ? 40 : 36, color: '#1f1f1f', weight: 700 });
      sf.text(NAME + '　' + ROLE, L.mx, L.H - (L.p ? 190 : 100) * k, { size: L.p ? 28 : 24, color: '#555555' });
      sf.text(NOTE, L.p ? L.mx : L.W - L.mx, L.H - (L.p ? 140 : 100) * k, { size: L.p ? 22 : 18, color: '#8a8a8a', align: L.p ? 'left' : 'right' });
    }
    sf.text('3', L.W - L.mx * 0.55, L.H - 46 * k, { size: 22, align: 'right', color: '#9a9a9a' });   // 退屈な資料としては3枚目
    return out;
  }
  function showInput(on, s, m) {
    if (!form) return;
    if (!on || BS.editor._off) { if (!form.hidden) form.hidden = true; return; }
    if (form.hidden) form.hidden = false;
    const L = layout(A), y = A.stage({ x: 0, y: m.y2 + m.s * 0.95 * L.k, w: 0, h: 0 }).y;
    form.style.left = (L.p ? s.cssW / 2 : A.stage({ x: L.mx, y: 0, w: 0, h: 0 }).x + Math.min(s.cssW * 0.42, 310)) + 'px';
    form.style.top = y + 'px';
    form.style.opacity = String(M.sat(s.bt / 0.4));
  }

  BS.registerScene({
    id: 'outro',
    post: { tonemap: 0, bloom: 0, grain: 0, vignette: 0, ca: 0 },
    async init(ctx) {
      A = SK().create(); A.sync();
      await A.loadFonts(ALL, [{ font: 'office' }, { font: 'office', weight: 700 }, { font: 'heavy' }]);
      pass = new ctx.Pass('uniform sampler2D tA; varying vec2 vUv; void main(){ gl_FragColor = vec4(texture2D(tA, vUv).rgb, 1.0); }', { tA: { value: A.tex } });
      form = document.getElementById('bs-input');
      if (form && !form._bound) {
        form._bound = true;
        form.addEventListener('submit', (e) => { e.preventDefault(); const i = form.querySelector('input'); if (i) i.blur(); });
      }
    },
    enter() { keyA = ''; },
    exit() { showInput(false); },
    beat(k, s) {
      BS.overlay.say([STOCK, Q1 + Q2, Q1 + Q2 + '　' + LAST + '　' + NAME + '　' + ROLE][k] || '');
      if (s.jumped) return;
      const a = BS.audio;
      if (k === 1) {
        a.hit('click', { delay: EV.sel }); a.hit('erase', { delay: EV.del });
        a.typing([...Q1].length, [...Q1].length / CPS, EV.q1); a.typing([...Q2].length, [...Q2].length / CPS, EV.q2);
      }
      if (k === 2) a.hit('chime', { delay: 0.3, gain: 0.8 });
    },
    update(s) {
      const resized = A.sync(), L = layout(A), ed = BS.editor;
      const rest = { x: Math.min(s.cssW * 0.86, s.cssW - 120), y: s.cssH * 0.84 };   // 名札が右端で切れないように
      const st = s.beat === 0 ? { stock: true }
        : s.beat === 1 ? { stock: s.bt < EV.del, q1: SK().typed(Q1, s.bt - EV.q1, CPS), q2: SK().typed(Q2, s.bt - EV.q2, CPS) }
        : { q1: Q1, q2: Q2, last: true };
      const key = [s.beat, st.stock ? 1 : 0, (st.q1 || '').length, (st.q2 || '').length].join(':');
      if (key !== keyA || resized) { A._m = draw(A, L, st); A.commit(); keyA = key; }
      const m = A._m;
      if (s.beat === 1) {
        const u = s.bt;
        let cx = rest.x, cy = rest.y;
        if (u < EV.del && m.stock) {
          const r = A.stage(m.stock, 10), q = E.inOutCubic(M.sat(u / EV.sel));
          cx = M.lerp(s.cssW * 1.04, r.x + r.w * 0.7, q); cy = M.lerp(s.cssH * 0.7, r.y + r.h * 0.7, q);
          if (u > EV.sel) ed.select('stock', r, { a: M.sat((u - EV.sel) / 0.06), label: 'テキスト' });
        } else if (m.line1) {
          const second = u >= EV.q2, r = A.stage(second ? m.line2 : m.line1);
          const q = E.inOutCubic(M.sat((u - EV.del) / 1.0));
          cx = M.lerp(s.cssW * 0.6, rest.x, q); cy = M.lerp(s.cssH * 0.5, rest.y, q);
          ed.caret('k', r.x + r.w + 4, r.y + r.h * 0.1, r.h * 0.8, { solid: u < EV.q2 + [...Q2].length / CPS + 0.3 });
        }
        ed.cursor('me', cx, cy, { label: WHO, color: '#2747ff' });
      }
      showInput(s.beat === 2 && s.exit < 0.5, s, m);
    },
    render(ctx, target) { pass.uniforms.tA.value = A.tex; pass.render(target); },
  });
})();
