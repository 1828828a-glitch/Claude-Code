/* ---- engine/director.js ----
   監督。台本（BS.story）を読み、拍の時計を進め、シーンの出入りと切り替え、毎フレームの描画、HUD、操作、開発用の撮影 API を受け持つ。

   シーンの決まり（BS.registerScene）
     id              台本の scene と同じ名前
     init(ctx, seg)  1回だけ。async でよい。three.js の物、シェーダー、テクスチャをここで作る
     enter(s)        そのシーンに入るたび（任意）
     beat(k, s)      拍 k が始まったとき（任意）。効果音のような一度きりのきっかけだけを書く
     update(s)       毎フレーム。絵の状態は s の時計だけから決める（戻る・飛ぶ・静止画で同じ絵になる）
     render(ctx, target, s)  線形 HDR で target に描く。書かなければ def.scene3d を def.camera で描く
     post            仕上げの上書き。物か、s を受け取る関数
     irisCenter(s)   次のシーンへ円で切り替えるときの中心 [x, y]（0〜1、左下が原点）を返す（任意）
     resize(size) / exit()  任意
   s の中身: t, dt, time, beat, bt（今の拍の経過秒）, since(k), p(k, delay, dur, ease), enter, exit, jumped, calm,
            pointer{x,y}, w, h, aspect, cssW, cssH, beats */
(function () {
  'use strict';
  const BS = window.BS, M = BS.math, GL = BS.gl;
  const D = (BS.director = { auto: false, busy: false });
  const DEF_DUR = 5;
  let segs = [], total = 0, cur = null, tr = null, time = 0, lastTs = 0, started = false, lastNav = -10;
  let stage, hud = {};
  const pointer = { x: 0, y: 0, tx: 0, ty: 0 };

  function buildStory() {
    segs = []; let g = 0;
    for (const src of BS.story || []) {
      const def = BS.scenes.get(src.scene);
      if (!def) { console.warn('[BS] 台本にあるシーンが登録されていません: ' + src.scene); continue; }
      segs.push({ id: src.scene, def, src, beats: src.beats, enter: Object.assign({ type: 'fade', dur: 1.2 }, src.enter || {}), first: g, index: segs.length, ready: false, initP: null, error: null, warm: false });
      g += src.beats.length;
    }
    total = g;
  }
  function ensureInit(seg) {
    if (!seg.initP) {
      seg.initP = Promise.resolve()
        .then(() => (seg.def.init ? seg.def.init(BS.ctx, seg.src) : null))
        .then(() => { seg.ready = true; })
        .catch((e) => { seg.error = e; seg.ready = true; console.error('[BS] init で失敗: ' + seg.id, e); });
    }
    return seg.initP;
  }
  // 次と、その次のシーンを先に用意しておく。用意できたら空いているフレームで一度描いて、シェーダーを先に組み立てる
  function preloadAhead(i) {
    const a = segs[i + 1], b = segs[i + 2];
    if (a) ensureInit(a).then(() => { if (b) setTimeout(() => ensureInit(b), 300); });
  }

  // ---------- 拍の時計 ----------
  function makeRun(seg, beat, settled) {
    if (settled && BS.editor.snap) BS.editor.snap();
    const run = { seg, beat, t: 0, starts: [0], enterP: settled ? 1 : 0, exitP: 0, jumped: !!settled, textT0: 0, textShown: false };
    if (settled) { run.t = 1000; for (let k = 0; k <= beat; k++) run.starts[k] = k * 0.001; }   // 飛んできたときは、どの拍も十分に進んだ状態
    const st = (run.state = {
      since: (k) => (k <= run.beat && run.starts[k] !== undefined ? run.t - run.starts[k] : -1e9),
      p: (k, delay, dur, ease) => { const x = M.sat((st.since(k) - (delay || 0)) / (dur || 1)); return ease ? ease(x) : x; },
      pointer, beats: seg.beats, calm: BS.reducedMotion,
    });
    return run;
  }
  function fill(run, dt) {
    const st = run.state, s = GL.size;
    Object.assign(st, { t: run.t, dt, time, beat: run.beat, bt: run.t - run.starts[run.beat], enter: run.enterP, exit: run.exitP, jumped: run.jumped, w: s.w, h: s.h, aspect: s.aspect, cssW: s.cssW, cssH: s.cssH });
    return st;
  }
  function safe(seg, what, fn) {
    if (seg.error) return;
    try { return fn(); } catch (e) { seg.error = e; console.error('[BS] ' + what + ' で失敗: ' + seg.id, e); }
  }
  function callEnter(run) {
    const d = run.seg.def; if (!run.seg.ready) return;
    if (d.enter) safe(run.seg, 'enter', () => d.enter(fill(run, 0)));
    for (let k = 0; k <= run.beat; k++) if (d.beat) safe(run.seg, 'beat', () => d.beat(k, fill(run, 0)));
  }
  function advance(run, dt) {
    run.t += dt;
    const d = run.seg.def;
    if (run.seg.ready && d.update) safe(run.seg, 'update', () => d.update(fill(run, dt)));
    run.jumped = false;
  }
  function beatOpts(run, k) {
    const s = run.seg.src;
    return Object.assign({ tone: s.tone, pos: s.pos, size: s.size }, run.seg.beats[k] || {});
  }
  // 拍に ask（一行の依頼）があれば、入力欄に打ち終わって送ってから見出しを出す
  BS.askDur = (str) => 0.35 + [...String(str || '')].length / 15 + 0.45;
  function showText(run, k) {
    run.textT0 = run.t; run.textShown = true;
    const bo = beatOpts(run, k);
    if (bo.ask && bo.textDelay == null) bo.textDelay = BS.askDur(bo.ask) + 0.35;
    BS.overlay.show(bo);
    if (!bo.ask) BS.overlay.ask(run.seg.src.prompt ? { text: run.seg.src.prompt, mode: 'dock', tone: bo.tone, sent: true } : null);
    updateNotes();
  }
  function beatAsk(run) {
    const b = run.seg.beats[run.beat] || {}; if (!b.ask) return;
    const tt = run.t - run.starts[run.beat], pre = BS.askDur(b.ask), len = [...b.ask].length, n = Math.floor(Math.max(0, tt - 0.3) * 15);
    const tone = b.tone || run.seg.src.tone;
    if (tt < pre) {
      BS.overlay.ask({ text: b.ask, typed: n, mode: 'ask', tone, sent: n >= len && tt > pre - 0.3 });
      if (run.askBeat !== run.beat) { run.askBeat = run.beat; run.askKeys = 0; run.askPop = false; }
      if (!BS.params.still) {
        while (run.askKeys < Math.min(n, len)) { run.askKeys++; BS.audio.hit('key'); }
        if (!run.askPop && tt > pre - 0.3) { run.askPop = true; BS.audio.hit('pop', { f: 440 }); }
      }
    } else BS.overlay.ask({ text: b.ask, mode: 'dock', tone, sent: true });
  }
  function startBeat(run, k, quiet) {
    run.beat = k; run.starts[k] = run.t;
    const d = run.seg.def;
    if (run.seg.ready && d.beat) safe(run.seg, 'beat', () => d.beat(k, fill(run, 0)));
    showText(run, k);
    if (!quiet && !(run.seg.beats[k] || {}).silent) BS.audio.motif(run.seg.first + k);
    updateHud();
  }
  function postOf(run) {
    const d = run.seg.def; let p = d.post;
    if (typeof p === 'function') p = safe(run.seg, 'post', () => d.post(run.state));
    return p || {};
  }

  // ---------- 進む・戻る ----------
  function beginTransition(seg, beat, settled, trDef) {
    const to = makeRun(seg, beat, settled);
    const go = () => {
      D.busy = false; stage.classList.remove('bs-wait');
      BS.audio.mood(seg.src.mood || 'silence');
      if (!cur) { cur = to; to.enterP = 1; callEnter(to); showText(to, beat); finish(); return; }
      // 円の中心を、出ていくシーンが指定できる（「。」の点から開く、など）
      const def = Object.assign({}, trDef);
      if (def.type === 'iris' && def.from === 'scene' && cur.seg.def.irisCenter) def.center = safe(cur.seg, 'irisCenter', () => cur.seg.def.irisCenter(cur.state)) || def.center;
      const ask = !settled && seg.src.prompt ? seg.src.prompt : '';
      const pre = ask ? BS.askDur(ask) : 0;
      tr = { from: cur, to, t: -pre, pre, ask, keys: 0, dur: Math.max(0.01, def.dur), def, textAt: def.textAt == null ? 0.55 : def.textAt };
      callEnter(to);
      BS.overlay.show(null);
      if (!ask) BS.overlay.ask(null);
      if (def.sound !== false && !settled) BS.audio.hit(def.sound || 'whoosh', { dur: def.dur, delay: pre });
      finish();
    };
    const finish = () => { updateHud(); preloadAhead(seg.index); syncHash(seg); };
    if (seg.ready) go();
    else { D.busy = true; stage.classList.add('bs-wait'); ensureInit(seg).then(go); }
  }
  function finishTransition() {
    const { from, to } = tr;
    if (from.seg.def.exit) safe(from.seg, 'exit', () => from.seg.def.exit());
    to.enterP = 1; cur = to; tr = null;
    if (!to.textShown) showText(to, to.beat);
    updateHud();
  }
  D.next = function (fromAuto) {
    if (!started || D.busy) return;
    if (!fromAuto) { BS.audio.unlock(); if (time - lastNav < 0.2) return; }
    lastNav = time;
    if (tr) { tr.t = tr.t < 0 ? -0.001 : tr.dur; return; }          // 切り替え中に押されたら、切り替えを終わらせるだけ
    if (!cur) return;
    const b = cur.seg.beats[cur.beat] || {};
    if (b.ask && !fromAuto) {                                         // 依頼を打っている途中なら、すぐ送る
      const pre = BS.askDur(b.ask);
      if (cur.t - cur.starts[cur.beat] < pre - 0.05) { cur.starts[cur.beat] = cur.t - pre; return; }
    }
    if (cur.beat < cur.seg.beats.length - 1) { startBeat(cur, cur.beat + 1); return; }
    const nx = segs[cur.seg.index + 1];
    if (nx) beginTransition(nx, 0, false, nx.enter);
    else if (fromAuto) D.setAuto(false);
  };
  D.prev = function () {
    if (!started || D.busy || !cur) return;
    BS.audio.unlock(); lastNav = time;
    if (tr) {
      if (tr.t < 0) { tr = null; BS.overlay.show(null); showText(cur, cur.beat); cur.textT0 = cur.t - 30; BS.audio.mood(cur.seg.src.mood || 'silence'); updateHud(); syncHash(cur.seg); return; }
      finishTransition();
    }
    if (cur.beat > 0) { jumpWithin(cur, cur.beat - 1); return; }
    const pv = segs[cur.seg.index - 1];
    if (pv) beginTransition(pv, pv.beats.length - 1, true, { type: 'fade', dur: 0.45, sound: false, textAt: 0.4 });
  };
  function jumpWithin(run, k) {
    if (BS.editor.snap) BS.editor.snap();
    run.beat = k; run.starts.length = k + 1; run.jumped = true;
    for (let i = 0; i <= k; i++) run.starts[i] = Math.min(run.starts[i] == null ? Infinity : run.starts[i], run.t - 30 + i * 0.001);
    const d = run.seg.def; if (run.seg.ready && d.beat) safe(run.seg, 'beat', () => d.beat(k, fill(run, 0)));
    showText(run, k); run.textT0 = run.t - 30;
    updateHud();
  }
  D.go = function (g) {
    if (!started || D.busy) return;
    g = M.clamp(g | 0, 0, total - 1);
    const seg = segs.find((s) => g >= s.first && g < s.first + s.beats.length); if (!seg) return;
    if (tr) finishTransition();
    if (cur && cur.seg === seg) { jumpWithin(cur, g - seg.first); return; }
    beginTransition(seg, g - seg.first, true, { type: 'fade', dur: 0.45, sound: false, textAt: 0.4 });
  };
  D.setAuto = function (on) {
    D.auto = !!on; stage.classList.toggle('bs-auto', D.auto);
    if (hud.auto) hud.auto.setAttribute('aria-pressed', String(D.auto));
    if (on) BS.audio.unlock();
  };
  D.index = () => (cur ? cur.seg.first + cur.beat : 0);
  D.total = () => total;
  function syncHash(seg) {
    if (BS.params.still) return;
    try {
      if (seg.index === 0) { if (location.hash) history.replaceState(null, '', location.pathname + location.search); }
      else if (location.hash !== '#' + seg.id) history.replaceState(null, '', '#' + seg.id);
    } catch (e) {}
  }

  // ---------- 毎フレーム ----------
  function tick(dt) {
    time += dt;
    const k = 1 - Math.exp(-dt * 4); pointer.x += (pointer.tx - pointer.x) * k; pointer.y += (pointer.ty - pointer.y) * k;
    if (tr) {
      tr.t += dt;
      if (tr.ask) {                                                  // 依頼を1字ずつ打ち、送信し、その点から次の世界が開く
        const tt = tr.t + tr.pre, n = Math.floor(Math.max(0, tt - 0.3) * 15), len = [...tr.ask].length;
        if (tr.t < 0) {
          BS.overlay.ask({ text: tr.ask, typed: n, mode: 'ask', tone: tr.from.seg.src.tone, sent: n >= len && tr.t > -0.3 });
          while (tr.keys < Math.min(n, len)) { tr.keys++; BS.audio.hit('key'); }
          if (!tr.popped && tr.t > -0.3) { tr.popped = true; BS.audio.hit('pop', { f: 440 }); }
        } else if (!tr.docked) {
          tr.docked = true;
          const d = BS.overlay.askDot(), sz = GL.size;
          if (d && tr.def.type === 'iris') tr.def.center = [d.x / sz.cssW, 1 - d.y / sz.cssH];
          BS.overlay.ask({ text: tr.ask, mode: 'dock', tone: tr.to.seg.src.tone, sent: true });
        }
      }
      const p = M.sat(tr.t / tr.dur);
      tr.from.exitP = p; tr.to.enterP = p;
      BS.editor._mul = tr.t < 0 ? 1 : 1 - M.sat(tr.t / 0.25);      // 出ていくシーンの小道具は 0.25 秒で消える
      advance(tr.from, dt);
      BS.editor._mul = 1;
      if (tr.t >= 0) advance(tr.to, dt);
      if (!tr.to.textShown && p >= tr.textAt) showText(tr.to, tr.to.beat);
      if (p >= 1) finishTransition();
    } else if (cur) {
      advance(cur, dt);
      beatAsk(cur);
      if (D.auto && !D.busy) { const b = cur.seg.beats[cur.beat] || {}; if (cur.t - cur.starts[cur.beat] >= (b.dur || DEF_DUR)) D.next(true); }
    }
    const tx = tr ? tr.to : cur;
    if (tx) BS.overlay.update(tx.textShown ? tx.t - tx.textT0 : -1, time);
    BS.editor.endFrame(time);
    if (hud.fill && cur && D.auto && !tr) { const b = cur.seg.beats[cur.beat] || {}; hud.fill.style.transform = `scaleX(${M.sat((cur.t - cur.starts[cur.beat]) / (b.dur || DEF_DUR)).toFixed(4)})`; }
  }
  function renderRun(run, slot) {
    const seg = run.seg, def = seg.def, r = GL.renderer, target = GL.targets[slot];
    let ok = false;
    r.setClearColor(0x000000, 1);
    if (seg.ready && !seg.error) safe(seg, 'render', () => {
      if (def.render) def.render(BS.ctx, target, run.state);
      else if (def.scene3d && def.camera) GL.draw(def.scene3d, def.camera, target);
      ok = true;
    });
    if (!ok) { r.setRenderTarget(target); r.setClearColor(0x05060a, 1); r.clear(); }
    r.setRenderTarget(null);
    return target.texture;
  }
  function draw() {
    if (!GL.ok || GL.lost) return;
    if (GL.resize()) for (const s of segs) if (s.ready && s.def.resize) safe(s, 'resize', () => s.def.resize(GL.size));
    if (tr) {
      const a = renderRun(tr.from, 'a');
      if (tr.t < 0) { GL.post.render(a, BS.mixPost(postOf(tr.from), postOf(tr.from), 0), time); return; }
      const b = renderRun(tr.to, 'b'), p = M.sat(tr.t / tr.dur);
      GL.post.transition(a, b, p, tr.def, GL.targets.mix);
      GL.post.render(GL.targets.mix.texture, BS.mixPost(postOf(tr.from), postOf(tr.to), M.smooth(0.15, 0.85, p)), time);
    } else if (cur) {
      GL.post.render(renderRun(cur, 'a'), BS.mixPost(postOf(cur), postOf(cur), 0), time);
      warmOne();
    }
  }
  // 用意のできた先のシーンを、画面に出さずに1回描いておく。初めて映るときのシェーダー組み立ての引っかかりを先に済ませる
  function warmOne() {
    const seg = segs.find((s) => s.ready && !s.warm && !s.error && cur && s !== cur.seg);
    if (!seg) return;
    seg.warm = true;
    const run = makeRun(seg, 0, false);
    BS.editor._off = true;
    try { if (seg.def.enter) seg.def.enter(fill(run, 0)); advance(run, 1 / 60); renderRun(run, 'b'); } catch (e) {}
    BS.editor._off = false;
  }
  // 解像度の調整役。1フレームが 24ms を超え続けたら内部解像度を下げ、余裕があれば戻す
  let acc = 0, frames = 0, cool = 0;
  function govern(real) {
    if (real > 0.25) return;
    acc += real; frames++; cool -= real;
    if (acc < 1) return;
    const ms = (acc / frames) * 1000; acc = 0; frames = 0; D.frameMs = ms;
    if (cool > 0 || tr) return;
    const q = BS.quality;
    if (ms > 24 && q.scale > 0.5) { q.scale = Math.max(0.5, q.scale * (ms > 34 ? 0.75 : 0.87)); cool = 1.5; }
    else if (ms < 18.5 && q.scale < 1) { q.scale = Math.min(1, q.scale * 1.08); cool = 3; }
  }
  let shown = false, warmFrames = 0;
  function frame(ts) {
    requestAnimationFrame(frame);
    if (document.hidden) { lastTs = ts; return; }
    const real = lastTs ? (ts - lastTs) / 1000 : 1 / 60; lastTs = ts;
    tick(Math.min(real, 1 / 15)); draw(); govern(real);
    if (!shown && cur && cur.seg.ready && !D.busy && ++warmFrames >= 2) { shown = true; stage.classList.add('bs-ready'); }
  }

  // ---------- HUD と操作 ----------
  const pad2 = (n) => (n < 10 ? '0' + n : String(n));
  function updateHud() {
    if (!hud.n) return;
    const g = (tr ? tr.to.seg.first + tr.to.beat : D.index()) + 1;
    hud.n.textContent = pad2(g); hud.N.textContent = pad2(total);
    hud.bar.style.transform = `scaleX(${(g / total).toFixed(4)})`;
    if (!D.auto) hud.fill.style.transform = 'scaleX(0)';
    const run = tr ? tr.to : cur;
    if (run) { const b = run.seg.beats[run.beat] || {}; stage.dataset.scene = run.seg.id; stage.dataset.ui = b.ui || run.seg.src.ui || 'dark'; }
    updateNotes();
  }
  // 発表者メモ（N キー）。拍ごとの note を出す
  function updateNotes() {
    if (!hud.notes || hud.notes.hidden) return;
    const run = tr ? tr.to : cur; if (!run) return;
    const b = run.seg.beats[run.beat] || {};
    hud.notes.querySelector('p').textContent = b.note || '（この拍のメモはありません）';
    hud.notes.querySelector('small').textContent = `${run.seg.id} ・ 拍 ${run.beat + 1} / ${run.seg.beats.length}`;
  }
  function toggleFs() {
    try {
      if (document.fullscreenElement || document.webkitFullscreenElement) (document.exitFullscreen || document.webkitExitFullscreen).call(document);
      else { const p = (stage.requestFullscreen || stage.webkitRequestFullscreen).call(stage); if (p && p.catch) p.catch(() => {}); }
    } catch (e) {}
  }
  function setMuteUi(m) { if (hud.snd) hud.snd.setAttribute('aria-pressed', String(!m)); stage.classList.toggle('bs-muted', !!m); }
  function bind() {
    const $ = (s) => stage.querySelector(s);
    hud = { n: $('#bs-cur'), N: $('#bs-total'),   // id は大文字小文字だけで区別しない（互換モードでは同じ扱いになる）
             bar: $('#bs-bar-i'), fill: $('#bs-fill'), auto: $('#bs-auto'), snd: $('#bs-snd'), fs: $('#bs-fs'), prev: $('#bs-prev'), next: $('#bs-next'), notes: $('#bs-notes'), help: $('#bs-help') };
    const isUi = (e) => !!(e.target.closest && e.target.closest('a,button,input,textarea,select,[data-bs-ui]'));
    stage.addEventListener('pointerdown', (e) => {
      if (isUi(e) || e.button > 0) return;
      const r = stage.getBoundingClientRect();
      if (e.pointerType === 'touch' && (e.clientX - r.left) / r.width < 0.2) D.prev(); else D.next();
    });
    stage.addEventListener('contextmenu', (e) => { if (isUi(e)) return; e.preventDefault(); D.prev(); });
    stage.addEventListener('pointermove', (e) => {
      if (e.pointerType === 'touch') return;
      const r = stage.getBoundingClientRect();
      pointer.tx = ((e.clientX - r.left) / r.width) * 2 - 1; pointer.ty = -(((e.clientY - r.top) / r.height) * 2 - 1);
      stage.classList.add('bs-mouse'); clearTimeout(bind._t); bind._t = setTimeout(() => stage.classList.remove('bs-mouse'), 2200);
    });
    window.addEventListener('keydown', (e) => {
      if (e.metaKey || e.ctrlKey || e.altKey) return;
      if (e.target && /INPUT|TEXTAREA|SELECT/.test(e.target.tagName)) return;
      const k = e.key;
      if (k === 'ArrowRight' || k === 'PageDown' || k === ' ' || k === 'Enter') { if ((k === ' ' || k === 'Enter') && e.target.closest && e.target.closest('a,button')) return; e.preventDefault(); D.next(); }
      else if (k === 'ArrowLeft' || k === 'PageUp' || k === 'Backspace') { e.preventDefault(); D.prev(); }
      else if (k === 'a' || k === 'A') D.setAuto(!D.auto);
      else if (k === 'f' || k === 'F') toggleFs();
      else if (k === 'm' || k === 'M') setMuteUi(BS.audio.toggle());
      else if (k === 'n' || k === 'N') { hud.notes.hidden = !hud.notes.hidden; updateNotes(); }
      else if (k === '?' || k === 'h' || k === 'H') hud.help.hidden = !hud.help.hidden;
      else if (k === 'Escape') { hud.help.hidden = true; hud.notes.hidden = true; }
      else if (k === 'Home') D.go(0);
      else if (k === 'End') D.go(total - 1);
    });
    hud.auto.addEventListener('click', () => D.setAuto(!D.auto));
    hud.snd.addEventListener('click', () => setMuteUi(BS.audio.toggle()));
    hud.prev.addEventListener('click', () => D.prev());
    hud.next.addEventListener('click', () => D.next());
    // 埋め込み先が全画面を許していなければ、ボタンごと出さない
    const fsOk = !!(document.fullscreenEnabled || document.webkitFullscreenEnabled);
    if (fsOk) hud.fs.addEventListener('click', toggleFs); else { hud.fs.hidden = true; const h = $('.bs-hint-fs'); if (h) h.remove(); }
    setMuteUi(BS.audio.muted);
    window.addEventListener('hashchange', () => { const s = segs.find((x) => x.id === location.hash.slice(1)); if (s && (!cur || cur.seg !== s)) D.go(s.first); });
    ['pointerup', 'touchend', 'keydown'].forEach((ev) => stage.addEventListener(ev, () => BS.audio.unlock(), { passive: true }));
  }

  D.start = function () {
    stage = document.getElementById('bs');
    BS.overlay.init(stage); BS.editor.init(stage);
    buildStory();
    if (!GL.init || !GL.init(document.getElementById('bs-gl')) || !segs.length) {
      stage.classList.add('bs-nogl');
      if (BS.fallback) BS.fallback(stage, GL.error || 'シーンがありません');
      BS.dev.ready = true; BS.dev.failed = GL.error || 'no scenes';
      return;
    }
    GL.resize(true);
    BS.ctx = { THREE: window.THREE, renderer: GL.renderer, gl: GL, quality: BS.quality, fonts: BS.fonts, audio: BS.audio, overlay: BS.overlay, editor: BS.editor, math: M, ease: BS.ease, rng: BS.rng, glsl: BS.glsl, Pass: BS.Pass, slidekit: BS.slidekit, fitFov: BS.fitFov, size: () => GL.size };
    bind();
    started = true;
    if (BS.params.still) { stage.classList.add('bs-ready'); BS.dev.ready = true; return; }
    const h = segs.find((x) => x.id === location.hash.slice(1));
    const first = h || segs[0];
    beginTransition(first, 0, first !== segs[0], first.enter);
    requestAnimationFrame(frame);
    BS.dev.ready = true;
  };

  // ---------- 開発用（tools/shot.mjs が使う） ----------
  BS.dev = {
    ready: false,
    info: () => ({ total, scenes: segs.map((s) => ({ id: s.id, beats: s.beats.map((b) => ({ id: b.id || '', dur: b.dur || DEF_DUR })) })) }),
    glInfo: () => (GL.ok ? `${GL.rendererName} | ${GL.size.w}x${GL.size.h} ${GL.floatOK ? 'half-float' : '8-bit'} | tier ${BS.quality.tier}` : 'no gl: ' + GL.error),
    /* 指定した拍の、指定した秒の絵を1枚描く。{ scene, beat, t } は頭から再生した場合、{ scene, beat, settled:true } は飛んできた場合 */
    async renderStill(f) {
      const seg = segs.find((s) => s.id === f.scene); if (!seg) return { error: '台本に無いシーン: ' + f.scene };
      await ensureInit(seg);
      if (seg.error) return { error: String(seg.error.stack || seg.error) };
      if (GL.resize()) for (const s of segs) if (s.ready && s.def.resize) safe(s, 'resize', () => s.def.resize(GL.size));
      tr = null; BS.overlay.clear();
      let run;
      if (f.settled) {
        run = makeRun(seg, f.beat, true); cur = run; time = 1000;
        callEnter(run); showText(run, f.beat); run.textT0 = run.t - 30;
        for (let i = 0; i < 3; i++) { time += 1 / 30; advance(run, 1 / 30); BS.editor.endFrame(time); }
      } else {
        run = makeRun(seg, 0, false); run.enterP = 1; cur = run; time = 0;
        callEnter(run); showText(run, 0);
        const starts = [0]; for (let k = 1; k <= f.beat; k++) starts[k] = starts[k - 1] + (seg.beats[k - 1].dur || DEF_DUR);
        const T = starts[f.beat] + (f.t || 0), n = Math.max(1, Math.round(T * 30)); let k = 0;
        for (let i = 1; i <= n; i++) {
          const t = (T * i) / n;
          while (k < f.beat && t >= starts[k + 1]) { k++; const d0 = starts[k] - run.t; if (d0 > 0) { time = starts[k]; advance(run, d0); } startBeat(run, k, true); }
          time = t; advance(run, Math.max(t - run.t, 0)); BS.editor.endFrame(time);
        }
      }
      beatAsk(run); BS.overlay.update(run.t - run.textT0, time); updateHud();
      draw(); GL.renderer.getContext().finish();
      return seg.error ? { error: String(seg.error.stack || seg.error) } : { ok: true };
    },
  };
})();
