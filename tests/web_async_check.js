// フリオチLAB Web版で、AIの返事を待つ間に画面を動かしても回答が壊れないことを確かめる。
// 使い方: node web_async_check.js <組み立てたHTML>（test_furiochi_web.py から呼ぶ）
const assert = require("node:assert/strict");
const { pathToFileURL } = require("node:url");
const { chromium } = require("playwright");

const EVAL = {
  detected_expectation: "期待", deviation: "ズレ", deviation_axis: "軸", relevance: "strong", scores: {}, reasons: {},
  tags: [], good_point: "良い点", improvements: [], one_revision: "", safety_status: "ok", confidence: "high",
};
const GEN = { prompt: "新しいお題", expectation: "期待", axis: "軸", pattern: "大小逆転", examples: [{ text: "例", pattern: "大小逆転" }] };

const scenarios = {
  async "講評待ちで次へ移っても、元の問題に元の回答で残る"(t) {
    await t.answer("回答1");
    await t.open("F02");
    await t.answer("回答2");
    await t.resolve(0, { ...EVAL, good_point: "1への講評" });
    assert.deepEqual(await t.history(), [["F01", "回答1", "1への講評"]]);
    assert.match(await t.text("#notice"), /前の問題の講評が届きました/);
    await t.resolve(1, { ...EVAL, good_point: "2への講評" });
    assert.deepEqual(await t.history(), [["F01", "回答1", "1への講評"], ["F02", "回答2", "2への講評"]]);
  },
  async "書きかけの欄は、前の問題の講評が届いても消えない"(t) {
    await t.answer("回答1");
    await t.open("F02");
    await t.fill("書きかけ");
    await t.resolve(0, EVAL);
    assert.equal(await t.value(), "書きかけ");
    assert.equal(await t.focused(), true);
  },
  async "移ったあとに講評が失敗したら、回答の文を知らせる"(t) {
    await t.answer("回答1");
    await t.open("F02");
    await t.reject(0, "rate_limited");
    assert.match(await t.text("#notice"), /回答1/);
    assert.deepEqual(await t.history(), []);
  },
  async "講評し直しの間に移っても、次の問題は回答画面のまま"(t) {
    await t.answer("回答1");
    await t.resolve(0, { ...EVAL, confidence: "low", clarifying_question: "狙いは？" });
    await t.page.fill("#clarifyForm textarea", "狙い");
    await t.page.locator("#clarifyForm button[type=submit]").click();
    await t.open("F02");
    await t.resolve(1, { ...EVAL, good_point: "し直した講評" });
    assert.equal(await t.page.locator("#answerForm").count(), 1);
    assert.deepEqual(await t.history(), [["F01", "回答1", "し直した講評"]]);
  },
  async "出題を待つ間に書いた回答は消えず、あとから開ける"(t) {
    const before = await t.problem();
    await t.generate();
    await t.fill("書きかけ");
    await t.resolve(0, GEN);
    assert.equal(await t.value(), "書きかけ");
    assert.equal(await t.problem(), before);
    await t.page.locator("#notice [data-act=pick]").click();
    assert.match(await t.text("#app"), /新しいお題/);
  },
  async "何も書いていなければ、できた問題をすぐ開く"(t) {
    await t.generate();
    await t.resolve(0, GEN);
    assert.match(await t.text("#app"), /新しいお題/);
    assert.equal(await t.page.locator("#notice [data-act=pick]").count(), 0);
  },
  async "出題と講評を同時に待っても、互いを止めない"(t) {
    await t.generate();
    await t.answer("回答1");
    await t.resolve(0, GEN);
    await t.resolve(1, EVAL);
    assert.deepEqual(await t.history(), [["F01", "回答1", "良い点"]]);
    assert.equal(await t.page.locator("#notice [data-act=pick]").count(), 1);
  },
  async "移らずに待てば、これまでどおり結果が出る"(t) {
    await t.answer("回答1");
    await t.resolve(0, EVAL);
    assert.match(await t.text("#app"), /次の問題へ/);
    assert.deepEqual(await t.history(), [["F01", "回答1", "良い点"]]);
  },
};

function fakeClaude() {
  window.calls = [];
  const sample = { json: () => new Promise((resolve, reject) => window.calls.push({ resolve, reject })) };
  window.claude = { use: async name => (name === "sample" ? sample : null) };
}

async function open(browser, url) {
  const page = await (await browser.newContext()).newPage();
  const errors = [];
  page.on("pageerror", e => errors.push(String(e)));
  await page.addInitScript(fakeClaude);
  await page.goto(url);
  const input = page.locator("#answerForm .answer-input").first();
  const settle = () => page.evaluate(() => new Promise(r => setTimeout(r, 30)));
  const t = {
    page, errors,
    open: id => page.evaluate(i => document.querySelector(`.plist [data-id=${i}]`).click(), id),
    fill: text => input.fill(text),
    value: () => input.inputValue(),
    focused: () => input.evaluate(el => el === document.activeElement),
    text: sel => page.locator(sel).innerText(),
    problem: () => page.locator(".mekuri").innerText(),
    history: () => page.evaluate(() => JSON.parse(localStorage.getItem("furiochi.attempts.v1") || "[]")
      .map(a => [a.problemId, a.answer, a.evaluation.goodPoint])),
    async answer(text) {
      await t.fill(text);
      await page.locator("#answerForm button[type=submit]").click();
    },
    async generate() {
      await page.getByText("AIで新しい問題を作る").click();
      await page.locator("#genForm button[type=submit]").click();
    },
    async resolve(i, data) { await page.evaluate(([i, d]) => window.calls[i].resolve(d), [i, data]); await settle(); },
    async reject(i, code) { await page.evaluate(([i, c]) => window.calls[i].reject({ code: c }), [i, code]); await settle(); },
  };
  await page.locator('[data-act=mode][data-mode=M01]').first().click();
  return t;
}

(async () => {
  const browser = await chromium.launch();
  const failed = [];
  await Promise.all(Object.entries(scenarios).map(async ([name, run]) => {
    try {
      const t = await open(browser, pathToFileURL(process.argv[2]).href);
      t.page.setDefaultTimeout(8000);
      await run(t);
      assert.deepEqual(t.errors, []);
    } catch (e) { failed.push(name + "\n" + e.message); }
  }));
  await browser.close();
  console.log(failed.length ? failed.join("\n\n") : Object.keys(scenarios).length + "件すべて通過");
  process.exitCode = failed.length ? 1 : 0;
})();
