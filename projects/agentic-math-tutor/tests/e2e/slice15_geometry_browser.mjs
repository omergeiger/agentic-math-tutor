// Geometry-construction in the built SPA against the live mock backend (real Chromium), he (RTL) and en (LTR) at 1280x720 and
// 360x740. Server: tests/e2e/slice15_geometry_server.py (substitutes P05's first scripted artifact with the app's own builder).
// Run: BASE=http://127.0.0.1:8765 SHOTS=<dir> node tests/e2e/slice15_geometry_browser.mjs
// Checks: figure direction follows the UI, the canvas is LTR and identical in he and en (never mirrored), no Hebrew inside the
// SVG, no page overflow, controls at least 40 px, no solution data in the DOM or SSE before rung 4, wrong then right labelling
// and pairing flows (neutral feedback, lock after correct), the worked figure at rung 4, privacy (storage, same origin, console).
// Exit code = number of failed checks.
import { chromium } from "../../app/frontend/node_modules/playwright-core/index.mjs";
import fs from "node:fs";

const BASE = process.env.BASE ?? "http://127.0.0.1:8765";
const SHOTS = process.env.SHOTS ?? "/tmp/amt_s15_shots";
fs.mkdirSync(SHOTS, { recursive: true });
let fails = 0;
const check = (id, ok, note = "") => {
  if (!ok) fails++;
  console.log(`${ok ? "PASS" : "FAIL"} ${id}${note ? " - " + note : ""}`);
};
const SENT = "SENTINEL-דנה-0521234567";
const FEED = {
  he: { partial: "יש כאן חלק נכון. נסו שוב.", incorrect: "עדיין לא. נסו שוב.", correct: "נכון" },
  en: { partial: "Part of this is right. Try again.", incorrect: "Not yet. Try again.", correct: "Correct" },
};
const ITEMS = [
  { id: "prob-py-01", mode: null, kind: "label" },
  { id: "prob-py-02", mode: null, kind: "label" },
  { id: "prob-tc-03", mode: null, kind: "pair" },
  { id: "prob-py-01", mode: "show_solution", kind: "solution" },
  { id: "prob-tc-03", mode: "show_solution", kind: "solution" },
];
const browser = await chromium.launch();

async function open(ctx, lang, sc, bag) {
  await fetch(`${BASE}/__qa/set?item=${sc.id}${sc.mode ? "&mode=" + sc.mode : ""}`);
  const page = await ctx.newPage();
  page.on("request", (r) => { if (r.method() === "POST") bag.all.push({ url: r.url(), body: r.postData() }); });
  page.on("response", async (r) => { if (r.url().includes("/turns")) bag.sse.push(await r.text().catch(() => "")); });
  page.on("console", (m) => bag.console.push(`${m.type()}: ${m.text()}`));
  page.on("pageerror", (e) => bag.console.push(`pageerror: ${e}`));
  await page.goto(BASE + "/");
  await page.waitForSelector('[data-testid="persona-card"]');
  await page.locator('[data-testid="persona-card"]', { hasText: "P05" }).first().getByRole("button").click();
  await page.waitForSelector(".bubble");
  if (lang === "en") await page.getByRole("button", { name: "EN", exact: true }).click();
  else await page.getByRole("button", { name: "עב", exact: true }).click().catch(() => {});
  await page.locator(".composer input[type=text]").fill(SENT);
  await page.locator(".composer button[type=submit]").click();
  await page.waitForSelector("figure.geometry-construction", { timeout: 8000 });
  await page.waitForFunction(() => !document.querySelector('[data-testid="thinking"]'), null, { timeout: 8000 });
  return page;
}

const layout = (page) =>
  page.evaluate(() => {
    const fig = document.querySelector("figure.geometry-construction");
    const svg = fig.querySelector("svg");
    const small = [...fig.querySelectorAll("button")].filter((e) => {
      const r = e.getBoundingClientRect();
      return r.width > 0 && (r.height < 39.5 || r.width < 39.5);
    }).map((e) => `${e.getAttribute("data-testid")}:${Math.round(e.getBoundingClientRect().width)}x${Math.round(e.getBoundingClientRect().height)}`);
    const r = fig.getBoundingClientRect();
    return {
      figDir: getComputedStyle(fig).direction,
      canvasDir: getComputedStyle(fig.querySelector('[data-testid="gc-canvas"]')).direction,
      svgText: [...svg.querySelectorAll("text")].map((t) => t.textContent),
      verts: [...svg.querySelectorAll("[data-vertex] circle")].map((c) => `${c.getAttribute("cx")},${c.getAttribute("cy")}`).join(" "),
      sw: document.documentElement.scrollWidth, cw: document.documentElement.clientWidth, figL: r.left, figR: r.right, vw: window.innerWidth,
      svgW: svg.getBoundingClientRect().width, small,
    };
  });
const html = (page) => page.evaluate(() => document.body.innerHTML);
const feedback = async (page) => (await page.locator('[data-testid="gc-feedback"]').innerText()).replace(/^[✓✗]\s*/, "").trim();
const posts = (bag) => bag.all.filter((p) => p.url.includes("/answer")).map((p) => JSON.parse(p.body));

const verts = {};
async function run(lang, width, height) {
  const ctx = await browser.newContext({ viewport: { width, height } });
  const tag = `${lang} ${width}px`;
  const bag = { all: [], sse: [], console: [] };
  for (const sc of ITEMS) {
    const T = (s) => `${sc.id}${sc.mode ? "/" + sc.mode : ""} ${tag} ${s}`;
    bag.sse.length = 0;
    const page = await open(ctx, lang, sc, bag);
    const g = await layout(page);
    check(T("figure follows the UI direction, canvas is LTR"), g.figDir === (lang === "he" ? "rtl" : "ltr") && g.canvasDir === "ltr", `${g.figDir} ${g.canvasDir}`);
    check(T("no Hebrew letter inside the SVG"), !g.svgText.some((t) => /[֐-׿]/.test(t)), JSON.stringify(g.svgText));
    check(T("no horizontal page overflow"), g.sw <= g.cw + 1 && g.figL >= -1 && g.figR <= g.vw + 1, `${g.sw}/${g.cw}`);
    check(T("figure is drawn at a readable size"), g.svgW >= Math.min(300, width - 60), String(g.svgW));
    const key = `${sc.id}/${sc.mode}/${width}`;
    verts[key] ??= {};
    verts[key][lang] = g.verts;
    if (sc.kind !== "solution") {
      check(T("controls at least 40x40 px"), g.small.length === 0, g.small.join(" "));
      const dom = await html(page);
      const wire = bag.sse.join("");
      check(T("no solution data in the DOM or the SSE before rung 4"), !/"solution"|"roles"|correspondence|"pairs"/.test(wire) && !/gc-solution|gc-hypotenuse|gc-link/.test(dom), "");
    } else {
      check(T("worked figure has no controls"), (await page.locator('[data-testid="gc-check"]').count()) === 0, "");
      check(T("worked figure states an answer"), (await page.locator('[data-testid="gc-solution"] li').count()) >= 1, "");
      check(T("worked figure states no length for the unknown"), !/\b(5|12|10)\b/.test(await page.locator('[data-testid="gc-solution"]').innerText()), "");
    }
    if (sc.kind === "label") {
      bag.all.length = 0;
      const mark = async (s, r) => { await page.locator(`[data-testid="gc-side-${s}"]`).focus(); await page.keyboard.press("Enter"); await page.locator(`[data-testid="gc-role-${r}"]`).focus(); await page.keyboard.press("Enter"); };
      await mark("AB", "leg"); await mark("AC", "hypotenuse"); await mark("BC", "leg");
      await page.locator('[data-testid="gc-check"]').click();
      await page.waitForFunction(() => document.querySelector('[data-testid="gc-feedback"]').textContent.trim() !== "");
      check(T("swapped labelling gets the neutral partial line"), (await feedback(page)) === FEED[lang].partial, await feedback(page));
      check(T("the partial line states no role, side or number"), !/\d|hypotenuse|AB|יתר/.test(await feedback(page)), "");
      await mark("AC", "leg"); await mark("AB", "hypotenuse");
      await page.locator('[data-testid="gc-check"]').click();
      await page.waitForFunction(() => document.querySelector('[data-testid="gc-feedback"]').textContent.includes("✓"));
      check(T("right labelling is correct and locks the figure"), (await feedback(page)) === FEED[lang].correct && (await page.locator('[data-testid="gc-reset"]').isDisabled()), "");
      const bodies = posts(bag);
      check(T("answer bodies are exactly {kind, roles} or {kind}"), bodies.every((b) => JSON.stringify(Object.keys(b).sort()) === JSON.stringify(b.roles ? ["kind", "roles"] : ["kind"])), JSON.stringify(bodies.slice(-2)));
    }
    if (sc.kind === "pair") {
      bag.all.length = 0;
      const pairUp = async (a, b) => { await page.locator(`[data-testid="gc-vertex-${a}"]`).focus(); await page.keyboard.press("Enter"); await page.locator(`[data-testid="gc-vertex-${b}"]`).focus(); await page.keyboard.press("Enter"); };
      await pairUp("A", "E"); await pairUp("B", "F"); await pairUp("C", "D");
      await page.locator('[data-testid="gc-check"]').click();
      await page.waitForFunction(() => document.querySelector('[data-testid="gc-feedback"]').textContent.trim() !== "");
      check(T("wrong pairing gets the neutral line"), (await feedback(page)) === FEED[lang].incorrect, await feedback(page));
      await page.locator('[data-testid="gc-remove-1"]').click();
      await pairUp("A", "D");
      await page.locator('[data-testid="gc-remove-1"]').click().catch(() => {});
      await page.locator('[data-testid="gc-reset"]').click();
      await pairUp("A", "D"); await pairUp("B", "E"); await pairUp("C", "F");
      await page.locator('[data-testid="gc-check"]').click();
      await page.waitForFunction(() => document.querySelector('[data-testid="gc-feedback"]').textContent.includes("✓"));
      check(T("right pairing is correct and locks"), (await feedback(page)) === FEED[lang].correct && (await page.locator('[data-testid="gc-reset"]').isDisabled()), "");
      check(T("pair tags are numbered text plus shapes (not colour alone)"), (await page.locator("svg [data-pair]").count()) === 6, "");
    }
    if (width === 1280 || sc.kind === "pair") await page.screenshot({ path: `${SHOTS}/${lang}_${sc.id}_${sc.mode ?? "act"}_${width}.png` });
    await page.close();
  }
  const html0 = await ctx.pages();
  void html0;
  const store = await ctx.newPage();
  await store.goto(BASE + "/");
  check(`storage empty ${tag}`, (await store.evaluate(() => localStorage.length + sessionStorage.length)) === 0, "");
  check(`all POSTs same origin ${tag}`, bag.all.every((p) => p.url.startsWith(BASE)), "");
  check(`console clean ${tag}`, bag.console.filter((c) => /^(error|pageerror)/.test(c)).length === 0, bag.console.slice(0, 3).join(" | "));
  await ctx.close();
}

for (const [w, h] of [[1280, 720], [360, 740]]) for (const lang of ["he", "en"]) await run(lang, w, h);
for (const [k, v] of Object.entries(verts)) check(`${k} vertex coordinates identical in he and en (not mirrored)`, v.he === v.en, `${v.he} | ${v.en}`);
await browser.close();
console.log(`FAILS ${fails}`);
process.exit(fails);
