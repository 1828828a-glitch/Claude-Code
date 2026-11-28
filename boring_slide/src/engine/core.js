/* ---- engine/core.js ----
   名前空間 BS と、全体で使う道具。数学、イージング、決まった乱数、画質の段階、フォント待ち。
   シーンは BS.registerScene({ id, ... }) で登録し、台本 story.js の scene 名と結びつく。 */
(function () {
  'use strict';
  const BS = (window.BS = window.BS || {});
  BS.scenes = new Map();
  BS.registerScene = function (def) {
    if (!def || !def.id) throw new Error('registerScene: id が要ります');
    BS.scenes.set(def.id, def);
    return def;
  };

  // 開発用のクエリ。公開した Artifact では使わない
  //   ?still=1 静止画撮影モード  ?q=low|mid|high 画質を固定  ?mute=1  ?debug=1  ?only=シーンid
  const q = new URLSearchParams(location.search);
  BS.params = {
    still: q.get('still') === '1',
    quality: q.get('q'),
    mute: q.get('mute') === '1',
    debug: q.get('debug') === '1',
    only: q.get('only'),
  };

  // ---------- 数学 ----------
  const M = (BS.math = {});
  M.clamp = (x, a, b) => (x < a ? a : x > b ? b : x);
  M.sat = (x) => (x < 0 ? 0 : x > 1 ? 1 : x);
  M.lerp = (a, b, t) => a + (b - a) * t;
  M.smooth = (a, b, x) => { const t = M.sat((x - a) / (b - a)); return t * t * (3 - 2 * t); };
  // start 秒から dur 秒かけて 0→1 になる進み具合
  M.prog = (x, start, dur) => M.sat((x - start) / Math.max(dur, 1e-6));
  M.damp = (cur, target, lambda, dt) => M.lerp(cur, target, 1 - Math.exp(-lambda * dt));

  const E = (BS.ease = {});
  E.linear = (t) => t;
  E.inQuad = (t) => t * t;
  E.outQuad = (t) => 1 - (1 - t) * (1 - t);
  E.inCubic = (t) => t * t * t;
  E.outCubic = (t) => 1 - Math.pow(1 - t, 3);
  E.inOutCubic = (t) => (t < 0.5 ? 4 * t * t * t : 1 - Math.pow(-2 * t + 2, 3) / 2);
  E.outQuart = (t) => 1 - Math.pow(1 - t, 4);
  E.outExpo = (t) => (t >= 1 ? 1 : 1 - Math.pow(2, -10 * t));
  E.inOutSine = (t) => -(Math.cos(Math.PI * t) - 1) / 2;
  E.outBack = (t, s = 1.70158) => 1 + (s + 1) * Math.pow(t - 1, 3) + s * Math.pow(t - 1, 2);

  // 同じ種からは毎回同じ列が出る乱数（splitmix32）。静止画と再生で絵がずれないように Math.random は使わない
  BS.rng = function (seed) {
    let s = (seed >>> 0) || 1;
    const f = function () {
      s = (s + 0x9e3779b9) | 0;
      let z = s;
      z = Math.imul(z ^ (z >>> 16), 0x85ebca6b);
      z = Math.imul(z ^ (z >>> 13), 0xc2b2ae35);
      return ((z ^ (z >>> 16)) >>> 0) / 4294967296;
    };
    f.range = (lo, hi) => lo + (hi - lo) * f();
    f.int = (lo, hi) => Math.floor(f.range(lo, hi + 1));
    return f;
  };

  // ---------- 画質の段階 ----------
  // tier は粒の数や解像度の上限を決める。scale は重いときに実行中に下げる内部解像度（0.5〜1）
  const ua = navigator.userAgent || '';
  const mobile = /Android|iPhone|iPad|iPod|Mobile/i.test(ua) || (navigator.maxTouchPoints > 1 && /Macintosh/.test(ua));
  const cores = navigator.hardwareConcurrency || 4;
  let tier = mobile ? 'low' : cores >= 8 ? 'high' : 'mid';
  if (BS.params.quality) tier = BS.params.quality;
  BS.quality = {
    tier, mobile,
    pick: (hi, mid, lo) => (BS.quality.tier === 'high' ? hi : BS.quality.tier === 'mid' ? mid : lo),
    dprCap: tier === 'high' ? 2 : 1.5,
    maxPixels: tier === 'high' ? 2560 * 1440 : tier === 'mid' ? 1920 * 1080 : 1280 * 720,
    scale: 1,
  };
  BS.reducedMotion = !!(window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches);

  // ---------- フォント ----------
  // Canvas に描く文字は後から差し替わらないので、描く前に必ず ready() で読み込みを待つ
  BS.fonts = {
    jp: '"Zen Kaku Gothic New","Hiragino Kaku Gothic ProN","Hiragino Sans","Yu Gothic",sans-serif',
    office: '"BIZ UDPGothic","Hiragino Kaku Gothic ProN","Yu Gothic","MS PGothic",sans-serif',
    mincho: '"Shippori Mincho","Hiragino Mincho ProN","Yu Mincho",serif',
    heavy: '"Dela Gothic One","Zen Kaku Gothic New","Hiragino Sans",sans-serif',
    mono: '"JetBrains Mono",ui-monospace,Menlo,monospace',
    ready(font, sample) {
      if (!document.fonts || !document.fonts.load) return Promise.resolve();
      const p = document.fonts.load(font, sample || 'あ漢A1').catch(() => {});
      return Promise.race([p, new Promise((r) => setTimeout(r, 4000))]);
    },
  };

  // 縦長の画面でも横方向の画角を保つ（スマホ縦持ちで被写体が切れないように）
  BS.fitFov = function (fovY, aspect, base = 16 / 9) {
    if (aspect >= base) return fovY;
    const h = 2 * Math.atan(Math.tan((fovY * Math.PI) / 360) * base);
    return (2 * Math.atan(Math.tan(h / 2) / aspect) * 180) / Math.PI;
  };

  BS.log = function () { if (BS.params.debug) console.log.apply(console, ['[BS]'].concat([].slice.call(arguments))); };
})();
