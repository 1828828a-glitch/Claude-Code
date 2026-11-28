/* ---- engine/slidekit.js ----
   退屈なスライドを Canvas 2D で描き、そのままテクスチャにする道具。
   画面のバッファと同じ解像度で描くので、文字がにじまない。シーン側では post の tonemap を 0 にして、白を真っ白に保つ。
     const sf = BS.slidekit.create();
     if (sf.sync()) ...大きさが変わったので描き直す
     sf.clear('#fff'); const r = sf.text('本日の内容', x, y, { size: 76 });   // r は Canvas 上の矩形
     sf.commit();      sf.stage(r) で同じ矩形を画面の CSS ピクセルに直す（選択枠やキャレットを重ねるため）
   大きさは「スライドの点」で指定する。1920×1080 のスライドでの 1px が 1。画面に合わせて拡大縮小する。 */
(function () {
  'use strict';
  const BS = window.BS, T = window.THREE;
  if (!T) return;

  BS.slidekit = {
    create() {
      const canvas = document.createElement('canvas');
      // alpha:true にしておくと、太い文字の縁に色がにじむ（サブピクセル描画）のを避けられる。clear() で必ず全面を塗る
      const g = canvas.getContext('2d');
      const tex = new T.CanvasTexture(canvas);
      tex.colorSpace = T.SRGBColorSpace; tex.generateMipmaps = false; tex.minFilter = T.LinearFilter; tex.magFilter = T.LinearFilter;
      const sf = { canvas, g, tex, W: 0, H: 0, k: 1, portrait: false };

      sf.sync = function () {
        const s = BS.gl.size, cap = BS.quality.pick(2880, 2200, 1600);
        const f = Math.min(1, cap / Math.max(s.bufW, s.bufH));
        const W = Math.max(2, Math.round(s.bufW * f)), H = Math.max(2, Math.round(s.bufH * f));
        if (W === sf.W && H === sf.H) return false;
        canvas.width = W; canvas.height = H; sf.W = W; sf.H = H;
        sf.portrait = W / H < 1.05;
        sf.k = sf.portrait ? W / 1080 : Math.min(W / 1920, H / 1080);
        sf.css = s.cssW / W;
        tex.dispose();
        return true;
      };
      sf.font = (o) => `${o.italic ? 'italic ' : ''}${o.weight || 400} ${(o.size || 40) * sf.k}px ${BS.fonts[o.font || 'office'] || o.font}`;
      sf.clear = (color) => { g.setTransform(1, 0, 0, 1, 0, 0); g.globalAlpha = 1; g.fillStyle = color || '#ffffff'; g.fillRect(0, 0, sf.W, sf.H); };
      sf.measure = (str, o = {}) => {
        g.font = sf.font(o);
        const ls = (o.ls || 0) * (o.size || 40) * sf.k;
        if (!ls) return g.measureText(str).width;
        let w = 0; for (const ch of str) w += g.measureText(ch).width + ls;
        return w - (str.length ? ls : 0);
      };
      // 1行の文字。x は align の基準、y は行の縦の中心。戻り値は文字の矩形（Canvas のピクセル）
      sf.text = (str, x, y, o = {}) => {
        const px = (o.size || 40) * sf.k, ls = (o.ls || 0) * px, w = sf.measure(str, o);
        const x0 = o.align === 'center' ? x - w / 2 : o.align === 'right' ? x - w : x;
        g.font = sf.font(o); g.textBaseline = 'middle'; g.textAlign = 'left';
        g.globalAlpha = o.alpha == null ? 1 : o.alpha; g.fillStyle = o.color || '#000';
        if (!ls) g.fillText(str, x0, y + px * 0.04);
        else { let xx = x0; for (const ch of str) { g.fillText(ch, xx, y + px * 0.04); xx += g.measureText(ch).width + ls; } }
        g.globalAlpha = 1;
        return { x: x0, y: y - px * 0.6, w, h: px * 1.2 };
      };
      sf.rect = (x, y, w, h, o = {}) => {
        g.globalAlpha = o.alpha == null ? 1 : o.alpha;
        g.beginPath(); g.rect(x, y, w, h);
        if (o.fill) { g.fillStyle = o.fill; g.fill(); }
        if (o.stroke) { g.lineWidth = (o.lw || 1) * sf.k; g.strokeStyle = o.stroke; g.setLineDash((o.dash || []).map((d) => d * sf.k)); g.stroke(); g.setLineDash([]); }
        g.globalAlpha = 1;
      };
      sf.circle = (x, y, r, o = {}) => { g.globalAlpha = o.alpha == null ? 1 : o.alpha; g.beginPath(); g.arc(x, y, r, 0, Math.PI * 2); g.fillStyle = o.fill || '#000'; g.fill(); g.globalAlpha = 1; };
      sf.line = (x0, y0, x1, y1, o = {}) => { g.globalAlpha = o.alpha == null ? 1 : o.alpha; g.beginPath(); g.moveTo(x0, y0); g.lineTo(x1, y1); g.lineWidth = (o.lw || 1) * sf.k; g.strokeStyle = o.stroke || '#000'; g.lineCap = o.cap || 'butt'; g.stroke(); g.globalAlpha = 1; };
      sf.commit = () => { tex.needsUpdate = true; };
      // Canvas の矩形 → 画面の CSS ピクセルの矩形
      sf.stage = (r, pad = 0) => { const s = BS.gl.size, fx = s.cssW / sf.W, fy = s.cssH / sf.H; return { x: r.x * fx - pad, y: r.y * fy - pad, w: r.w * fx + pad * 2, h: r.h * fy + pad * 2 }; };
      sf.loadFonts = (sample, specs) => Promise.all(specs.map((o) => BS.fonts.ready(sf.font({ ...o, size: 40 }), sample)));
      return sf;
    },
    // タイプライター。t 秒後に見えている文字列（cps は1秒あたりの文字数）
    typed(str, t, cps = 14) { const a = [...str]; return a.slice(0, Math.max(0, Math.min(a.length, Math.floor(t * cps)))).join(''); },
    typeDur(str, cps = 14) { return [...str].length / cps; },
  };
})();
