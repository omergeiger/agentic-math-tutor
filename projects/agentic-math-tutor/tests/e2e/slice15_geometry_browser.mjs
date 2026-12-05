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
      svgRect: (() => { const q = svg.getBoundingClientRect(); return [q.left, q.top, q.right, q.bottom]; })(),
      tags: [...svg.querySelectorAll('[data-testid^="gc-role-tag-"]')].map((t) => { const q = t.getBoundingClientRect(); return { id: t.getAttribute("data-testid"), text: t.textContent, l: q.left, t: q.top, r: q.right, b: q.bottom }; }),
      others: [...svg.querySelectorAll("text")].filter((t) => !t.closest("[data-testid^='gc-role-tag-']")).map((t) => { const q = t.getBoundingClientRect(); return { text: t.textContent, l: q.left, t: q.top, r: q.right, b: q.bottom }; }),
      mathDirs: [...document.querySelectorAll(".katex, [data-testid=gc-feedback] .katex")].map((e) => getComputedStyle(e).direction),
      nonLtrText: [...svg.querySelectorAll("text")].filter((t) => !/[\u0590-\u05ff]/.test(t.textContent) && getComputedStyle(t).direction !== "ltr").map((t) => t.textContent),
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
    check(T("no Hebrew letter inside the SVG except the role tags (ruling 7)"), !g.others.some((t) => /[֐-׿]/.test(t.text)), JSON.stringify(g.others.map((t) => t.text)));
    check(T("STRICT (ruling 10): no Hebrew <text> at all inside the SVG, no allowance for role tags"), !g.svgText.some((t) => /[\u0590-\u05ff]/.test(t)), JSON.stringify(g.svgText));
    check(T("SVG text set is only vertex letters, digits, ?, a, b, c, degree sign"), g.svgText.every((t) => /^[A-Za-z0-9?.\u00b0 ]+$/.test(t)), JSON.stringify(g.svgText));
    check(T("every non-Hebrew SVG text (labels, lengths, ?) is LTR"), g.nonLtrText.length === 0, g.nonLtrText.join(","));
    check(T("math rendered in the chat and the artifact is LTR"), g.mathDirs.every((d) => d === "ltr"), g.mathDirs.join(","));
    if (sc.kind === "solution" && sc.id.startsWith("prob-py")) {
      const [L, Tp, R, B] = g.svgRect;
      check(T("role tags exist for all three sides: exactly one Latin letter each, a, b and c (ruling 10)"), g.tags.length === 3 && JSON.stringify(g.tags.map((t) => t.text.trim()).sort()) === '["a","b","c"]', JSON.stringify(g.tags.map((t) => t.text)));
      check(T("role tags are at least 22 px across (ruling 10c)"), g.tags.every((t) => t.r - t.l >= 21.5 && t.b - t.t >= 21.5), JSON.stringify(g.tags.map((t) => [Math.round(t.r - t.l), Math.round(t.b - t.t)])));
      const lg = await page.evaluate(() => ({ rows: [...document.querySelectorAll('[data-testid^="gc-legend-"]')].map((e) => ({ id: e.getAttribute("data-testid"), inSvg: !!e.closest("svg"), text: e.textContent })), dir: getComputedStyle(document.querySelector('[data-testid="gc-legend"]')).direction }));
      check(T("HTML legend has three rows, outside the SVG, inherits page dir"), lg.rows.length === 3 && lg.rows.every((r) => !r.inSvg) && lg.dir === (lang === "he" ? "rtl" : "ltr"), JSON.stringify(lg));
      check(T("legend names the roles in the UI language"), lang === "he" ? lg.rows.some((r) => /יתר/.test(r.text)) && lg.rows.some((r) => /ניצב/.test(r.text)) : lg.rows.some((r) => /hypotenuse/i.test(r.text)) && lg.rows.some((r) => /leg/i.test(r.text)), JSON.stringify(lg.rows.map((r) => r.text)));
      check(T("role tags are not clipped by the SVG or the viewport"), g.tags.every((t) => t.l >= L - 0.5 && t.r <= R + 0.5 && t.t >= Tp - 0.5 && t.b <= B + 0.5 && t.l >= 0 && t.r <= g.vw), JSON.stringify(g.tags.map((t) => [t.id, Math.round(t.l), Math.round(t.r), Math.round(t.t), Math.round(t.b)])) + " svg " + g.svgRect.map(Math.round));
      const ov = (a, b) => a.l < b.r && b.l < a.r && a.t < b.b && b.t < a.b;
      const hits = g.tags.flatMap((t) => [...g.others, ...g.tags.filter((u) => u !== t)].filter((u) => ov(t, u)).map((u) => `${t.id}~${u.text}`));
      check(T("role tags do not overlap other labels or each other"), hits.length === 0, hits.join(","));
    }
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
      check(T("no legend and no role tag before any mark (ruling 10)"), (await page.locator('[data-testid^="gc-legend"]').count()) === 0 && (await page.locator('[data-testid^="gc-role-tag-"]').count()) === 0, "");
    } else {
      check(T("worked figure has no controls"), (await page.locator('[data-testid="gc-check"]').count()) === 0, "");
      check(T("worked figure states an answer"), (await page.locator('[data-testid="gc-solution"] li').count()) >= 1, "");
      check(T("worked figure states no length for the unknown"), !/\b(5|12|10)\b/.test(await page.locator('[data-testid="gc-solution"]').innerText()), "");
    }
    if (sc.kind === "label") {
      bag.all.length = 0;
      const mark = async (s, r) => { await page.locator(`[data-testid="gc-side-${s}"]`).focus(); await page.keyboard.press("Enter"); await page.locator(`[data-testid="gc-role-${r}"]`).focus(); await page.keyboard.press("Enter"); };
      await mark("AB", "leg");
      check(T("after marking one side as leg: one tag letter and one legend row (ruling 10)"), (await page.locator('[data-testid^="gc-role-tag-"]').count()) === 1 && (await page.locator('[data-testid^="gc-legend-"]').count()) === 1, "");
      await mark("AC", "hypotenuse"); await mark("BC", "leg");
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
    if (width === 1280 || sc.kind === "pair" || sc.kind === "solution") await page.screenshot({ path: `${SHOTS}/${lang}_${sc.id}_${sc.mode ?? "act"}_${width}.png` });
    await page.close();
  }
  // 40-interaction cap: 45 mark changes, then Check still grades and the answer is accepted (ruling 5)
  {
    await fetch(`${BASE}/__qa/set?item=prob-py-02`);
    const page = await open(ctx, lang, ITEMS[1], bag);
    bag.all.length = 0;
    const mark = async (sd, r) => { await page.locator(`[data-testid="gc-side-${sd}"]`).focus(); await page.keyboard.press("Enter"); await page.locator(`[data-testid="gc-role-${r}"]`).focus(); await page.keyboard.press("Enter"); };
    for (let i = 0; i < 22; i++) { await mark("AB", i % 2 ? "leg" : "hypotenuse"); await mark("AC", "leg"); }
    const inter = posts(bag).filter((b) => b.kind === "interaction").length;
    check(`cap ${tag}: the client sent more than 40 interaction events (${inter}); the server must ignore the rest`, inter > 40, String(inter));
    await mark("BC", "leg"); await mark("AC", "leg"); await mark("AB", "hypotenuse");
    await page.locator('[data-testid="gc-check"]').click();
    await page.waitForFunction(() => document.querySelector('[data-testid="gc-feedback"]').textContent.trim() !== "");
    check(`cap ${tag}: Check after 40+ interactions still grades, correct labelling is accepted and locks`, (await feedback(page)) === FEED[lang].correct && (await page.locator('[data-testid="gc-reset"]').isDisabled()), await feedback(page));
    await page.close();
  }
  // ruling 11 (D-S15-03): 40 interactions, then a 41st. The server answers {"result":"none"}; the client keeps the mark, shows no error.
  for (const variant of ["label", "pair"]) {
    const sc = variant === "label" ? ITEMS[1] : ITEMS[2];
    const page = await open(ctx, lang, sc, bag);
    bag.all.length = 0;
    const errBefore = bag.console.filter((c) => /^(error|pageerror)/.test(c)).length;
    const inter = () => posts(bag).filter((b) => b.kind === "interaction").length;
    const mark = async (sd, r) => { await page.locator(`[data-testid="gc-side-${sd}"]`).focus(); await page.keyboard.press("Enter"); await page.locator(`[data-testid="gc-role-${r}"]`).focus(); await page.keyboard.press("Enter"); };
    const pairUp = async (a, b) => { await page.locator(`[data-testid="gc-vertex-${a}"]`).focus(); await page.keyboard.press("Enter"); await page.locator(`[data-testid="gc-vertex-${b}"]`).focus(); await page.keyboard.press("Enter"); };
    const step = variant === "label" ? async (i) => { await mark("AB", i % 2 ? "leg" : "hypotenuse"); await mark("AC", "leg"); } : async (i) => { await pairUp("A", i % 2 ? "E" : "D"); await page.locator('[data-testid="gc-remove-1"]').click().catch(() => {}); };
    let guard = 0;
    while (inter() < 40 && guard++ < 200) await step(guard);
    check(`41st ${variant} ${tag}: reached 40 interaction events (${inter()})`, inter() >= 40, String(inter()));
    const before = inter();
    if (variant === "label") await mark("BC", "leg"); else await pairUp("B", "F");
    check(`41st ${variant} ${tag}: the client sent the 41st event (server answers none)`, inter() > before, `${before} -> ${inter()}`);
    if (variant === "label") {
      check(`41st ${variant} ${tag}: the mark stays visible (role tag on BC, legend row)`, (await page.locator('[data-testid="gc-role-tag-BC"]').count()) === 1 && (await page.locator('[data-testid^="gc-legend-"]').count()) >= 1, "");
    } else {
      check(`41st ${variant} ${tag}: the pair stays listed`, (await page.locator('[data-testid^="gc-pair-"]').count()) >= 1, "");
    }
    check(`41st ${variant} ${tag}: no error element, no alert, no console error`, (await page.locator('[role="alert"], .error, [data-testid*="error"]').count()) === 0 && bag.console.filter((c) => /^(error|pageerror)/.test(c)).length === errBefore, bag.console.slice(-2).join(" | "));
    if (variant === "label") { await mark("AB", "hypotenuse"); await mark("AC", "leg"); await mark("BC", "leg"); }
    else { await page.locator('[data-testid="gc-reset"]').click(); await pairUp("A", "D"); await pairUp("B", "E"); await pairUp("C", "F"); }
    const ans = posts(bag).length;
    await page.locator('[data-testid="gc-check"]').click();
    await page.waitForFunction(() => document.querySelector('[data-testid="gc-feedback"]').textContent.trim() !== "");
    const last = posts(bag).filter((b) => b.kind !== "interaction").pop();
    check(`41st ${variant} ${tag}: Check sends the full ${variant === "label" ? "role map" : "pair set"} and is graded correct`, !!last && (variant === "label" ? Object.keys(last.roles ?? {}).length === 3 : true) && (await feedback(page)) === FEED[lang].correct, JSON.stringify(last) + " " + (await feedback(page)));
    check(`41st ${variant} ${tag}: the figure locks after the correct answer`, await page.locator('[data-testid="gc-reset"]').isDisabled(), String(ans));
    await page.close();
  }
  // native P03 flow (no substitution): the shipped script attaches the figure at rung 2
  {
    await fetch(`${BASE}/__qa/set?item=prob-py-01`);
    const page = await ctx.newPage();
    const sse = [];
    page.on("response", async (r) => { if (r.url().includes("/turns")) sse.push(await r.text().catch(() => "")); });
    await page.goto(BASE + "/");
    await page.waitForSelector('[data-testid="persona-card"]');
    await page.locator('[data-testid="persona-card"]', { hasText: "P03" }).first().getByRole("button").click();
    await page.waitForSelector(".bubble");
    if (lang === "en") await page.getByRole("button", { name: "EN", exact: true }).click();
    else await page.getByRole("button", { name: "עב", exact: true }).click().catch(() => {});
    let seen = false;
    for (let i = 0; i < 4 && !seen; i++) {
      await page.locator(".composer input[type=text]").fill("x");
      await page.locator(".composer button[type=submit]").click();
      await page.waitForFunction(() => !document.querySelector('[data-testid="thinking"]'), null, { timeout: 8000 });
      seen = (await page.locator("figure.geometry-construction").count()) > 0;
    }
    check(`P03 ${tag}: the scripted figure appears`, seen, "");
    if (seen) {
      const wire = sse.join("");
      check(`P03 ${tag}: no solution, roles or correspondence on the wire`, !/"solution"|"roles"|correspondence|"pairs"/.test(wire), "");
      check(`P03 ${tag}: no role tags before rung 4`, (await page.locator('[data-testid^="gc-role-tag-"]').count()) === 0, "");
      const g = await layout(page);
      check(`P03 ${tag}: no overflow`, g.sw <= g.cw + 1, `${g.sw}/${g.cw}`);
      check(`P03 ${tag}: math is LTR`, g.mathDirs.every((d) => d === "ltr"), g.mathDirs.join(","));
      if (width === 1280) await page.screenshot({ path: `${SHOTS}/${lang}_P03_native_${width}.png` });
    }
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
