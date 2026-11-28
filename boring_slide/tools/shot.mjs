// 組み立てた HTML を Playwright で開き、拍ごとの静止画を撮る。
// 使い方: node boring_slide/tools/shot.mjs <組み立てた.html> <出力フォルダ> [scene[:beat[:秒]] ...] [--w=1600 --h=900 --settled --clean --q=high]
//   引数でシーンを指定しなければ、台本のすべての拍を、拍の終わり近く（自動再生の秒数の 85%）で撮る。
// ページは ?still=1 で開く。監督の BS.dev.renderStill が、その瞬間の絵を時計から作り直して描く。
import { createRequire } from 'node:module';
import fs from 'node:fs';
import path from 'node:path';
// Playwright は全体に入っているものを使う（require は NODE_PATH も探す）
const { chromium } = createRequire(import.meta.url)('playwright');

const args = process.argv.slice(2);
const opt = Object.fromEntries(args.filter((a) => a.startsWith('--')).map((a) => { const [k, v] = a.slice(2).split('='); return [k, v ?? true]; }));
const [file, outDir, ...picks] = args.filter((a) => !a.startsWith('--'));
if (!file || !outDir) { console.error('使い方: node shot.mjs <html> <出力フォルダ> [scene[:beat[:秒]]]'); process.exit(1); }
fs.mkdirSync(outDir, { recursive: true });

const W = +(opt.w || 1600), H = +(opt.h || 900);
// three.js と Google Fonts を取りに行くので、環境にプロキシがあればブラウザにも渡す
const proxy = process.env.HTTPS_PROXY || process.env.https_proxy;
const browser = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'], ...(proxy ? { proxy: { server: proxy } } : {}) });
const page = await browser.newPage({ viewport: { width: W, height: H }, deviceScaleFactor: 1 });
const errors = [];
page.on('console', (m) => { if (m.type() === 'error' || m.type() === 'warning') errors.push(m.text()); });
page.on('pageerror', (e) => errors.push(String(e)));
await page.goto('file://' + path.resolve(file) + '?still=1&q=' + (opt.q || 'mid'));
await page.waitForFunction(() => window.BS && window.BS.dev && window.BS.dev.ready, null, { timeout: 60000 });
await page.evaluate(() => document.fonts.ready);
// --clean: 見出し、編集画面の小道具、操作の帯を消して、3D の絵だけを撮る（スライドの背景に敷くとき）
if (opt.clean) await page.addStyleTag({ content: '#bs-text, #bs-fx, #bs-hud, #bs-input { display: none !important; }' });
const info = await page.evaluate(() => BS.dev.info());
console.log(await page.evaluate(() => BS.dev.glInfo()));

let shots = [];
if (picks.length) {
  for (const p of picks) {
    const [scene, beat, t] = p.split(':');
    const sc = info.scenes.find((x) => x.id === scene);
    if (!sc) { console.error('台本に無いシーン: ' + scene); continue; }
    const beats = beat == null ? sc.beats.map((_, i) => i) : [+beat];
    for (const b of beats) shots.push({ scene, beat: b, t: t == null ? sc.beats[b].dur * 0.85 : +t });
  }
} else {
  for (const sc of info.scenes) sc.beats.forEach((b, i) => shots.push({ scene: sc.id, beat: i, t: b.dur * 0.85 }));
}
for (const s of shots) {
  const t0 = Date.now();
  const r = await page.evaluate((f) => BS.dev.renderStill(f), { ...s, settled: !!opt.settled });
  const name = `${s.scene}-${s.beat}-${String(s.t).replace('.', '_')}.png`;
  await page.screenshot({ path: path.join(outDir, name) });
  console.log(name, r.error ? 'エラー: ' + r.error : 'ok', (Date.now() - t0) + 'ms');
}
if (errors.length) { console.log('--- コンソール ---'); for (const e of [...new Set(errors)]) console.log(e); }
await browser.close();
