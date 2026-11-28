/* ---- engine/boot.js ----
   全部の部品が読み込まれたら監督を起動する。WebGL2 が使えない端末では、台本の文字だけで読める文章版を出す。 */
(function () {
  'use strict';
  const BS = window.BS;
  BS.dev = BS.dev || { ready: false };
  BS.fallback = function (stage) {
    const doc = stage.querySelector('#bs-doc'); if (!doc) return;
    const strip = (s) => String(s || '').replace(/\[\[|\]\]/g, '').replace(/\n/g, '');
    const add = (tag, text) => { const el = document.createElement(tag); el.textContent = text; doc.appendChild(el); };
    doc.textContent = '';
    add('h1', (BS.meta && BS.meta.title) || document.title);
    add('p', 'この端末では3D表示（WebGL2）が使えないため、文章だけの版を出しています。');
    for (const seg of BS.story || []) {
      for (const pair of (BS.docExtra && BS.docExtra[seg.scene]) || []) { add('h2', pair[0]); if (pair[1]) add('p', pair[1]); }
      if (seg.prompt) add('h3', ((BS.meta && BS.meta.askLabel) || '') + '　' + seg.prompt);   // 世界の入口になった1行
      for (const b of seg.beats) { if (b.head) add('h2', strip(b.head)); if (b.cap) add('p', strip(b.cap)); }
    }
  };
  function go() {
    const stage = document.getElementById('bs');
    try { BS.director.start(); }
    catch (e) { console.error('[BS] 起動に失敗', e); stage.classList.add('bs-nogl'); BS.fallback(stage); BS.dev.ready = true; BS.dev.failed = String(e); }
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', go); else go();
})();
