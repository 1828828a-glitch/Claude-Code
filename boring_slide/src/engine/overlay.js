/* ---- engine/overlay.js ----
   BS.overlay : 絵の上に重ねる文字の層。拍ごとの見出しと補足を、監督の時計で1字ずつ出す（時計で決まるので静止画も同じになる）。
                ask バー（一行を打って送ると、その点から次の世界が開く入力欄）もここ。見出しは BS.meta.askLabel で変える。
   BS.editor  : スライド編集ソフトの小道具。選択枠、キャレット、名前付きカーソル、右クリックメニュー、注記。
                毎フレーム呼んでいる間だけ見え、呼ぶのをやめたフレームで消える（即時モード）。
   位置はすべて舞台（#bs）左上からの CSS ピクセル。 */
(function () {
  'use strict';
  const BS = window.BS, M = BS.math, E = BS.ease;
  const O = (BS.overlay = {});
  const esc = (s) => String(s).replace(/[&<>"]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
  let root, live, cur = null, olds = [];

  /* 見出しの書き方
       \n       改行
       [[...]]  強調色
     英数字の並びは自動で欧文書体（.lat）に替える。1字ずつ <span class="ch"> にして時間差で出す */
  function buildHead(text) {
    let idx = 0;
    const html = String(text || '').split('\n').map((line) => {
      let out = '', em = false;
      for (const part of line.split(/(\[\[|\]\])/)) {
        if (part === '[[') { em = true; continue; }
        if (part === ']]') { em = false; continue; }
        const runs = part.match(/[A-Za-z0-9][A-Za-z0-9.,:%+\-' ]*[A-Za-z0-9.%]|[A-Za-z0-9]|[^A-Za-z0-9]+/g) || [];
        for (const run of runs) {
          const lat = /^[A-Za-z0-9]/.test(run);
          let s = '';
          for (const ch of run) s += ch === ' ' ? ' ' : `<span class="ch" style="--i:${idx++}">${esc(ch)}</span>`;
          const cls = [lat ? 'lat' : '', em ? 'em' : ''].filter(Boolean).join(' ');
          out += cls ? `<span class="${cls}">${s}</span>` : s;
        }
      }
      return `<span class="ln">${out || '&nbsp;'}</span>`;
    }).join('');
    return html;
  }

  O.init = function (stage) { root = stage.querySelector('#bs-text'); live = stage.querySelector('#bs-live'); };

  // beat: { head, cap, kicker, pos:'tl'|'bl'|'cl'|'c'|'br', tone:'light'|'dark', size:'xl'|'l'|'m', textDelay }
  O.show = function (beat) {
    if (!root) return;
    if (cur) { cur.dataset.out = String(O._now || 0); olds.push(cur); cur = null; }
    if (!beat || (!beat.head && !beat.cap && !beat.kicker)) return;
    const el = document.createElement('div');
    el.className = `bs-beat pos-${beat.pos || 'tl'} tone-${beat.tone || 'light'} size-${beat.size || 'l'}`;
    el.innerHTML = (beat.kicker ? `<div class="bs-kicker">${esc(beat.kicker)}</div>` : '') +
      (beat.head ? `<h2 class="bs-head">${buildHead(beat.head)}</h2>` : '') +
      (beat.cap ? `<p class="bs-cap">${esc(beat.cap).replace(/\n/g, '<br>')}</p>` : '');
    el._chars = [...el.querySelectorAll('.ch')];
    el._cap = el.querySelector('.bs-cap'); el._kick = el.querySelector('.bs-kicker');
    el._delay = beat.textDelay == null ? 0.25 : beat.textDelay;
    root.appendChild(el); cur = el;
    O.say([beat.kicker, String(beat.head || '').replace(/\[\[|\]\]/g, '').replace(/\n/g, ''), beat.cap].filter(Boolean).join('　'));
    O.update(0, O._now || 0);
  };
  // bt: 拍が始まってからの秒。now: 単調に増える時刻（古い見出しを消すのに使う）
  O.update = function (bt, now) {
    O._now = now;
    for (let i = olds.length - 1; i >= 0; i--) {
      const el = olds[i], p = M.sat((now - parseFloat(el.dataset.out)) / 0.3);
      el.style.opacity = String(1 - p);
      if (p >= 1 || now < parseFloat(el.dataset.out)) { el.remove(); olds.splice(i, 1); }
    }
    const el = cur; if (!el || el._done) return;
    const t = bt - el._delay, n = el._chars.length, stagger = n > 24 ? 0.016 : 0.028;
    let done = true;
    for (let i = 0; i < n; i++) {
      const p = E.outExpo(M.sat((t - i * stagger) / 0.9));
      if (p < 1) done = false;
      const s = el._chars[i].style;
      s.transform = p >= 1 ? '' : `translate3d(0,${((1 - p) * 100).toFixed(1)}%,0)`;
      s.opacity = p >= 1 ? '' : String(M.sat(p * 3));
    }
    if (el._kick) { const p = E.outCubic(M.sat((t + 0.1) / 0.6)); el._kick.style.opacity = String(p); if (p < 1) done = false; }
    if (el._cap) {
      const p = E.outCubic(M.sat((t - 0.35 - n * stagger * 0.5) / 0.8));
      el._cap.style.opacity = String(p); el._cap.style.transform = `translate3d(0,${((1 - p) * 8).toFixed(1)}px,0)`;
      if (p < 1) done = false;
    }
    if (done) el._done = true;
  };
  O.clear = function () { if (cur) cur.remove(); cur = null; olds.forEach((e) => e.remove()); olds = []; };
  // 絵の中に描いた文字を、読み上げ用の領域にも流す
  O.say = function (t) { if (live && live.textContent !== t) live.textContent = t; };

  /* ask バー。ask({ text, typed: 表示する字数（省略で全部）, mode: 'ask'（中央で入力中）|'dock'（左下に送信済みで残る）, tone, sent })
     ask(null) で隠す。askDot() は送信ボタンの点の位置。切り替えの円はここから開く */
  let bar = null, barKey = '';
  O.ask = function (p) {
    if (!root) return;
    if (!p || !p.text) {
      if (bar) { const old = bar; bar = null; barKey = ''; old.classList.remove('on'); if (BS.params.still) old.remove(); else setTimeout(() => old.remove(), 400); }   // 静止画では消える途中を写さない
      return;
    }
    if (!bar) {
      bar = document.createElement('div'); bar.className = 'bs-ask';
      bar.innerHTML = '<span class="pl"></span><span class="pt"></span><i class="pc"></i><b class="pd"></b>';
      bar.querySelector('.pl').textContent = (BS.meta && BS.meta.askLabel) || 'AIに頼む';   // 欄の見出し。台本の meta で変えられる
      root.appendChild(bar);
      const el = bar; requestAnimationFrame(() => requestAnimationFrame(() => el.classList.add('on')));
      if (BS.params.still) el.classList.add('on', 'now');
    }
    const chars = [...p.text], n = p.typed == null ? chars.length : M.clamp(p.typed | 0, 0, chars.length);
    const key = [p.mode, p.tone, p.sent, n, p.text].join('|');
    if (key === barKey) return; barKey = key;
    bar.className = `bs-ask on mode-${p.mode || 'dock'} tone-${p.tone || 'light'}${p.sent ? ' sent' : ''}${BS.params.still ? ' now' : ''}`;
    bar.querySelector('.pt').textContent = chars.slice(0, n).join('');
  };
  O.askDot = function () {
    const st = document.getElementById('bs');
    if (!bar || !st) return null;
    const d = bar.querySelector('.pd').getBoundingClientRect(), r = st.getBoundingClientRect();
    return { x: d.left + d.width / 2 - r.left, y: d.top + d.height / 2 - r.top };
  };

  // ---------- 編集画面の小道具 ----------
  const Ed = (BS.editor = { _frame: 0, _mul: 1 });
  let fx, items = new Map();
  Ed.init = function (stage) { fx = stage.querySelector('#bs-fx'); };
  function get(id, cls, html) {
    let it = items.get(id);
    if (!it) {
      const el = document.createElement('div'); el.className = cls; el.innerHTML = html || '';
      fx.appendChild(el); it = { el }; items.set(id, it);
    }
    it.seen = Ed._frame;
    return it;
  }
  const alpha = (o) => (o.a == null ? 1 : o.a) * Ed._mul;

  // 選択枠。8つのつまみと回転のつまみ付き。{ a, color, label, dashed }
  Ed.select = function (id, r, o = {}) {
    if (!fx || Ed._off) return;
    const it = get('s:' + id, 'bs-sel', '<i class="h nw"></i><i class="h n"></i><i class="h ne"></i><i class="h e"></i><i class="h se"></i><i class="h s"></i><i class="h sw"></i><i class="h w"></i><i class="rot"></i><b class="lbl"></b>');
    const s = it.el.style;
    s.transform = `translate3d(${r.x.toFixed(1)}px,${r.y.toFixed(1)}px,0) rotate(${o.rot || 0}deg)`;
    s.width = Math.max(0, r.w).toFixed(1) + 'px'; s.height = Math.max(0, r.h).toFixed(1) + 'px';
    s.opacity = String(alpha(o));
    if (o.color) s.setProperty('--sel', o.color); else s.removeProperty('--sel');
    it.el.classList.toggle('dashed', !!o.dashed);
    const lbl = it.el.querySelector('.lbl');
    if ((o.label || '') !== it.label) { it.label = o.label || ''; lbl.textContent = it.label; lbl.style.display = it.label ? '' : 'none'; }
  };
  // 点滅するキャレット。{ solid: 打っている間は点滅させない }
  Ed.caret = function (id, x, y, h, o = {}) {
    if (!fx || Ed._off) return;
    const it = get('c:' + id, 'bs-caret'), s = it.el.style;
    s.transform = `translate3d(${x.toFixed(1)}px,${y.toFixed(1)}px,0)`; s.height = h.toFixed(1) + 'px';
    const blink = o.solid ? 1 : Math.floor((Ed._time || 0) * 1.9) % 2 === 0 ? 1 : 0;
    s.opacity = String(alpha(o) * blink);
    if (o.color) s.background = o.color;
  };
  /* カーソル。{ kind: 'arrow'|'text', label: '発表者', color, a, scale, tight }
     指定された位置へ、わずかに行き過ぎるばねで追いかける。label を付けると共同編集のカーソルのように名札が付く */
  Ed.cursor = function (id, x, y, o = {}) {
    if (!fx || Ed._off) return;
    const kind = o.kind || 'arrow', col = o.color || (o.label ? '#2747ff' : '#111');
    const it = get('p:' + id, 'bs-cursor');
    const sig = kind + col + (o.label || '');
    if (it.sig !== sig) {
      it.sig = sig;
      const svg = kind === 'text'
        ? '<svg width="12" height="22" viewBox="0 0 12 22"><path d="M2 1.5h2.6c.8 0 1.4.5 1.4 1.4v16.2c0 .9-.6 1.4-1.4 1.4H2M10 1.5H7.4c-.8 0-1.4.5-1.4 1.4M10 20.5H7.4c-.8 0-1.4-.5-1.4-1.4" fill="none" stroke="#fff" stroke-width="3" stroke-linecap="round"/><path d="M2 1.5h2.6c.8 0 1.4.5 1.4 1.4v16.2c0 .9-.6 1.4-1.4 1.4H2M10 1.5H7.4c-.8 0-1.4.5-1.4 1.4M10 20.5H7.4c-.8 0-1.4-.5-1.4-1.4" fill="none" stroke="' + col + '" stroke-width="1.3" stroke-linecap="round"/></svg>'
        : '<svg width="20" height="26" viewBox="0 0 20 26"><path d="M2 2v19.5l5.2-4.9 3.5 8.1 3.2-1.4-3.5-7.9H17.5z" fill="' + col + '" stroke="#fff" stroke-width="1.5" stroke-linejoin="round"/></svg>';
      it.el.innerHTML = svg + (o.label ? `<b class="who" style="background:${col}">${esc(o.label)}</b>` : '');
    }
    it.cur = true; it.tx = x + (kind === 'text' ? -6 : -2); it.ty = y + (kind === 'text' ? -11 : -2);
    it.sc = o.scale || 1; it.al = alpha(o); it.tight = !!o.tight;
    if (it.px == null) { it.px = it.tx; it.py = it.ty; it.vx = it.vy = 0; }
  };
  const W0 = 26, ZETA = 0.78;   // ばねの固さと減衰（1未満で少しだけ行き過ぎる）
  function stepCursor(it, dt, snap) {
    if (snap || it.tight || BS.reducedMotion || !(dt > 0 && dt < 0.2)) { it.px = it.tx; it.py = it.ty; it.vx = it.vy = 0; }
    else {
      const n = Math.ceil(dt * 120), h = dt / n;
      for (let i = 0; i < n; i++) {
        it.vx += (W0 * W0 * (it.tx - it.px) - 2 * ZETA * W0 * it.vx) * h; it.px += it.vx * h;
        it.vy += (W0 * W0 * (it.ty - it.py) - 2 * ZETA * W0 * it.vy) * h; it.py += it.vy * h;
      }
    }
    it.el.style.transform = `translate3d(${it.px.toFixed(1)}px,${it.py.toFixed(1)}px,0) scale(${it.sc})`;
    it.el.style.opacity = String(it.al);
  }
  // 右クリックメニュー。list: [{ label, key, disabled, hot, sep }]
  Ed.menu = function (id, x, y, list, o = {}) {
    if (!fx || Ed._off) return;
    const it = get('m:' + id, 'bs-menu');
    const key = list.map((l) => (l.sep ? '-' : l.label + (l.disabled ? 0 : 1) + (l.hot ? 'h' : ''))).join('|');
    if (it.key !== key) {
      it.key = key;
      it.el.innerHTML = list.map((l) => (l.sep ? '<hr>' : `<div class="mi${l.disabled ? ' dis' : ''}${l.hot ? ' hot' : ''}"><span>${esc(l.label)}</span><kbd>${esc(l.key || '')}</kbd></div>`)).join('');
    }
    const a = alpha(o);
    it.el.style.transform = `translate3d(${x.toFixed(1)}px,${y.toFixed(1)}px,0) scale(${(0.96 + 0.04 * a).toFixed(3)})`;
    it.el.style.opacity = String(a);
  };
  // 小さな注記の札
  Ed.tag = function (id, x, y, text, o = {}) {
    if (!fx || Ed._off) return;
    const it = get('t:' + id, 'bs-tag');
    if (it.text !== text) { it.text = text; it.el.textContent = text; }
    it.el.className = 'bs-tag' + (o.tone ? ' tone-' + o.tone : '');
    it.el.style.transform = `translate3d(${x.toFixed(1)}px,${y.toFixed(1)}px,0) translate(-50%,-50%)`;
    it.el.style.opacity = String(alpha(o));
  };
  // ジャンプした直後は道のりが無いので、次のフレームはばねを使わず指定位置に置く
  Ed.snap = function () { Ed._snapUntil = Ed._frame + 1; };
  // 監督が毎フレーム最後に呼ぶ。このフレームで呼ばれなかった小道具を消す
  Ed.endFrame = function (time) {
    const dt = Ed._time == null ? 0 : time - Ed._time; Ed._time = time;
    const snap = Ed._frame <= (Ed._snapUntil == null ? -1 : Ed._snapUntil) || dt < 0;
    for (const [id, it] of items) {
      if (it.seen !== Ed._frame) { it.el.remove(); items.delete(id); }
      else if (it.cur) stepCursor(it, dt, snap);
    }
    Ed._frame++;
  };
  // 3D の点を画面の CSS ピクセルへ
  Ed.project = function (v3, camera) {
    const v = (Ed._v = Ed._v || new window.THREE.Vector3()).copy(v3).project(camera), s = BS.gl.size;
    return { x: (v.x * 0.5 + 0.5) * s.cssW, y: (0.5 - v.y * 0.5) * s.cssH, behind: v.z > 1 };
  };
})();
