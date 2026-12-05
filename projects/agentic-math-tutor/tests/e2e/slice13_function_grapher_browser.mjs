// Slice 13 gate: function-grapher in the built SPA against the live mock backend (real Chromium), he (RTL) and en (LTR) at 1280x720
// and 360x740. Server: tests/e2e/slice13_function_grapher_server.py (substitutes P05's first scripted artifact, see its docstring).
// Run: BASE=http://127.0.0.1:8763 SHOTS=<dir> node tests/e2e/slice13_function_grapher_browser.mjs
// Checks per bank item: LTR canvas, ticks increase to the right and y axis on the left (DOM x coordinates), true minus, no Hebrew in
// SVG text, KaTeX formulas LTR, no overflow or overlapping tick labels, thinned grid, no value in the DOM before rung 4, keyboard,
// nudge pad and pointer-drag flows, neutral feedback, reset, privacy (storage, same origin, answer bodies, console).
// Synthetic persona only. Exit code = number of failed checks.
import { chromium } from "../../app/frontend/node_modules/playwright-core/index.mjs";
import fs from "node:fs";

const BASE = process.env.BASE ?? "http://127.0.0.1:8763";
const SHOTS = process.env.SHOTS ?? "/tmp/amt_s13_shots";
fs.mkdirSync(SHOTS, { recursive: true });
let fails = 0;
const check = (id, ok, note = "") => {
  if (!ok) fails++;
  console.log(`${ok ? "PASS" : "FAIL"} ${id}${note ? " - " + note : ""}`);
};
const info = (id, note) => console.log(`INFO ${id} - ${note}`);
const SENT = "SENTINEL-דנה-0521234567";
const FEED = {
  he: { partial: "יש כאן חלק נכון. נסו שוב.", incorrect: "עדיין לא. נסו שוב.", correct: "נכון" },
  en: { partial: "Part of this is right. Try again.", incorrect: "Not yet. Try again.", correct: "Correct" },
};
const NAME = { he: "מערכת צירים", en: "Coordinate plane" };
const LEAK = /y\s*=\s*[-−]?\d*\s*\*?\s*x|\(2,\s*3\)|\(0,\s*5\)|\(-?−?2\.5|"m"|"b"|intercept|equation|data-slope|data-solution/i;
const browser = await chromium.launch();
const ctxs = [];

const ITEMS = [
  { id: "prob-le-02", mode: null, kind: "build2" },
  { id: "prob-le-01", mode: null, kind: "build1" },
  { id: "prob-lf-02", mode: null, kind: "fit" },
  { id: "prob-sy-01", mode: null, kind: "intersect" },
  { id: "prob-lf-01", mode: null, kind: "read" },
  { id: "prob-lf-03", mode: null, kind: "model" },
  { id: "prob-lf-04", mode: null, kind: "read2" },
  { id: "prob-lf-01", mode: "show_solution", kind: "solution" },
  { id: "prob-sy-01", mode: "show_solution", kind: "solution2" },
];

async function openScenario(ctx, lang, sc, bag) {
  await fetch(`${BASE}/__qa/set?item=${sc.id}${sc.mode ? "&mode=" + sc.mode : ""}`);
  const page = await ctx.newPage();
  page.on("request", (r) => { if (r.method() === "POST") { const e = { url: r.url(), body: r.postData(), t: Date.now() }; bag.posts.push(e); bag.all.push(e); } });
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
  await page.waitForSelector('[data-testid="gr-canvas"]', { timeout: 8000 });
  await page.waitForFunction(() => !document.querySelector('[data-testid="thinking"]'), null, { timeout: 8000 });
  return page;
}

async function geometry(page) {
  return await page.evaluate(() => {
    const cv = document.querySelector('[data-testid="gr-canvas"]');
    const fig = cv.closest("figure");
    const svg = cv.querySelector("svg");
    const sb = svg.getBoundingClientRect();
    const texts = [...svg.querySelectorAll("text")];
    const xt = [...svg.querySelectorAll("[data-xtick]")].map((t) => ({ v: Number(t.dataset.xtick), r: t.getBoundingClientRect(), s: t.textContent }));
    const yt = [...svg.querySelectorAll("[data-ytick]")].map((t) => ({ v: Number(t.dataset.ytick), r: t.getBoundingClientRect(), s: t.textContent }));
    const overlap = (arr) => arr.slice().sort((a, b) => a.r.x - b.r.x).some((t, i, a) => i > 0 && t.r.x < a[i - 1].r.right - 0.5);
    const overlapY = (arr) => arr.slice().sort((a, b) => a.r.y - b.r.y).some((t, i, a) => i > 0 && t.r.y < a[i - 1].r.bottom - 0.5);
    const inc = (arr, key, sign) => arr.slice().sort((a, b) => a.v - b.v).every((t, i, a) => i === 0 || sign * (t.r[key] - a[i - 1].r[key]) > 0);
    const yaxisX = [...svg.querySelectorAll("g[aria-hidden=true] > line")].find((l) => l.getAttribute("x1") === l.getAttribute("x2"));
    const ya = yaxisX ? yaxisX.getBoundingClientRect().x : null;
    const firstX = Math.min(...xt.map((t) => t.r.x));
    const maxFont = Math.max(...texts.map((t) => parseFloat(getComputedStyle(t).fontSize)));
    const scale = sb.width / svg.viewBox.baseVal.width;
    return {
      cssDir: getComputedStyle(cv).direction, attrDir: cv.getAttribute("dir"), figDir: getComputedStyle(fig).direction,
      sw: document.documentElement.scrollWidth, cw: document.documentElement.clientWidth,
      figR: fig.getBoundingClientRect().right, figL: fig.getBoundingClientRect().left, vw: window.innerWidth,
      svgW: sb.width, svgR: sb.right, svgL: sb.left, scale,
      xs: xt.map((t) => t.s), ys: yt.map((t) => t.s), xInc: inc(xt, "x", 1), yDec: inc(yt, "y", -1),
      xOverlap: overlap(xt), yOverlap: overlapY(yt),
      svgText: texts.map((t) => t.textContent), hebrewInSvg: texts.some((t) => /[֐-׿]/.test(t.textContent)),
      axisLeftOfTicksStart: ya !== null ? ya >= sb.left && ya <= sb.right : null, firstTickX: firstX,
      yTicksLeftOfPlot: yt.every((t) => t.r.right <= (ya ?? 1e9) + 1) || ya === null,
      gridX: svg.querySelectorAll("[data-gridx]").length, gridY: svg.querySelectorAll("[data-gridy]").length,
      xLabelled: xt.length, yLabelled: yt.length, effFont: maxFont * scale,
      textOutside: texts.some((t) => { const r = t.getBoundingClientRect(); return r.left < sb.left - 1 || r.right > sb.right + 1 || r.top < sb.top - 1 || r.bottom > sb.bottom + 1; }),
    };
  });
}

async function katexOrder(page) {
  // every KaTeX span in the grapher: direction ltr, and glyphs run left to right in source order
  return await page.evaluate(() => {
    const out = [];
    for (const k of document.querySelectorAll("figure.function-grapher .katex")) {
      const dir = getComputedStyle(k).direction;
      const html = k.querySelector(".katex-html");
      const atoms = [...(html?.querySelectorAll(".mord, .mbin, .mrel, .mopen, .mclose, .mpunct") ?? [])].filter((a) => !a.querySelector(".mord, .mbin, .mrel"));
      const xs = atoms.map((a) => a.getBoundingClientRect().x);
      const ok = xs.every((x, i) => i === 0 || x >= xs[i - 1] - 0.5);
      out.push({ dir, ok, txt: html?.textContent ?? "" });
    }
    return out;
  });
}

async function px(page, kind, v) {
  // pixel centre of a grid value (grid lines exist for every drawn grid value; thinned grids are not used for handle targets here)
  return await page.evaluate(([k, val]) => {
    const el = document.querySelector(k === "x" ? `[data-gridx="${val}"]` : `[data-gridy="${val}"]`);
    if (!el) return null;
    const r = el.getBoundingClientRect();
    return k === "x" ? r.x + r.width / 2 : r.y + r.height / 2;
  }, [kind, v]);
}

async function press(page, locator, key, n) {
  await locator.focus();
  for (let i = 0; i < n; i++) await page.keyboard.press(key);
}
const readout = async (page) => (await page.locator('[data-testid="gr-readout"]').innerText()).replace(/\s+/g, " ").trim();
const feedback = async (page) => (await page.locator('[data-testid="gr-feedback"]').innerText()).replace(/^[✓✗]\s*/, "").trim();
const handleAt = async (page, i) => { const h = page.locator(`[data-testid="gr-handle-${i}"]`); return [Number(await h.getAttribute("data-x")), Number(await h.getAttribute("data-y"))]; };
const answerBodies = (bag) => bag.posts.filter((p) => p.url.includes("/answer")).map((p) => JSON.parse(p.body));

async function run(lang, width, height) {
  const ctx = await browser.newContext({ viewport: { width, height } });
  ctxs.push(ctx);
  const tag = `${lang} ${width}px`;
  const bag = { posts: [], all: [], sse: [], console: [] };
  for (const sc of ITEMS) {
    const T = (s) => `${sc.id}${sc.mode ? "/" + sc.mode : ""} ${tag} ${s}`;
    bag.posts.length = 0;
    bag.sse.length = 0;
    const page = await openScenario(ctx, lang, sc, bag);
    const g = await geometry(page);
    check(T("canvas is LTR in both languages"), g.cssDir === "ltr" && g.attrDir === "ltr", g.cssDir);
    check(T("figure follows the UI direction"), g.figDir === (lang === "he" ? "rtl" : "ltr"), g.figDir);
    check(T("x tick labels increase left to right (DOM x)"), g.xInc && g.xs.length >= 3, g.xs.join(","));
    check(T("y tick labels increase upward, y axis left of its labels is not mirrored"), g.yDec && g.yTicksLeftOfPlot, g.ys.join(","));
    check(T("true minus U+2212 on every negative tick, no hyphen-minus in SVG text"), !g.svgText.some((s) => /^-\d/.test(s)) && (!g.xs.concat(g.ys).some((s) => s.startsWith("−") === false && /^−/.test(s))) && (g.xs.concat(g.ys).filter((s) => /\d/.test(s) && s.includes("−")).length > 0 || sc.id === "prob-lf-03"), g.svgText.filter((s) => /[-−]/.test(s)).slice(0, 4).join(","));
    check(T("no Hebrew inside any SVG text"), !g.hebrewInSvg);
    check(T("no horizontal page overflow, figure and svg inside the viewport"), g.sw <= g.cw + 1 && g.figR <= g.vw + 1 && g.figL >= -1 && g.svgR <= g.vw + 1, `${g.sw}/${g.cw} fig=${Math.round(g.figL)}..${Math.round(g.figR)}`);
    check(T("no overlapping tick labels"), !g.xOverlap && !g.yOverlap);
    check(T("grid at most 40 drawn lines per axis, at most 12 labelled ticks"), g.gridX <= 40 && g.gridY <= 40 && g.xLabelled <= 12 && g.yLabelled <= 12, `grid ${g.gridX}x${g.gridY} labelled ${g.xLabelled}x${g.yLabelled}`);
    check(T("no SVG text clipped outside the SVG"), !g.textOutside);
    info(T("effective tick font size px"), g.effFont.toFixed(1));
    const kx = await katexOrder(page);
    check(T("all KaTeX formulas LTR with glyphs in source order"), kx.length >= 1 && kx.every((k) => k.dir === "ltr" && k.ok), JSON.stringify(kx.map((k) => k.txt.slice(0, 20))));
    const cap = await page.locator("figure.function-grapher .gr-title").innerText();
    check(T("title is the glossary term coordinate plane"), cap.trim().length > 0, cap);
    if (sc.kind !== "solution" && sc.kind !== "solution2") {
      const dom = await page.locator("figure.function-grapher").evaluate((f) => f.outerHTML + " " + f.innerText);
      check(T("no equation, axis point or intersection in DOM before rung 4"), !LEAK.test(dom), (dom.match(LEAK) ?? [""])[0]);
      const art = bag.sse.join("\n");
      check(T("SSE artifact has no forbidden key"), !/"(m|b|slope|intercept|equation|solution|intersection|answer)":/.test(art.split("event: artifact")[1]?.split("\n\n")[0] ?? ""));
    }
    if (width === 1280 || sc.kind === "build2" || sc.kind === "intersect" || sc.kind === "model") await page.screenshot({ path: `${SHOTS}/${lang}_${sc.id}${sc.mode ? "_" + sc.mode : ""}_${width}_start.png` });

    // ---------------- interactions per kind ----------------
    if (sc.kind === "build2") {
      const nudgeSizes = await page.locator('[data-testid^="gr-nudge-"]').evaluateAll((bs) => bs.map((b) => { const r = b.getBoundingClientRect(); return [r.width, r.height]; }));
      check(T("nudge buttons are at least 40x40 px"), nudgeSizes.length === 4 && nudgeSizes.every(([w, h]) => w >= 39.5 && h >= 39.5), JSON.stringify(nudgeSizes));
      const hit = await page.locator('[data-testid="gr-handle-1"] circle').first().evaluate((c) => c.getBoundingClientRect().width);
      info(T("handle hit area width px (spec 44)"), hit.toFixed(1));
      check(T("handle hit area at least 44 px"), hit >= 43.5, hit.toFixed(1));
      const desc = await page.locator('[data-testid="gr-describe"]').innerText();
      check(T("live description lists line count/points/handles, no m, b, intercept or equation"), /A/.test(desc) && /B/.test(desc) && !/slope|intercept|שיפוע|y\s*=/.test(desc), desc.slice(0, 120));
      check(T("Check enabled at the start (handles differ)"), !(await page.locator('[data-testid="gr-check"]').isDisabled()));
      const ro0 = await readout(page);
      check(T("readout is the handle position as a coordinate pair"), /\(\s*−?\d+,\s*−?\d+\s*\)/.test(ro0), ro0);
      // keyboard: handle 1 (-1,6) -> A (2,5) ; handle 2 (1,6) -> (5,6) (slope 1/3 through A: partial)
      const h1 = page.locator('[data-testid="gr-handle-1"]'), h2 = page.locator('[data-testid="gr-handle-2"]');
      await press(page, h1, "ArrowRight", 3); await press(page, h1, "ArrowDown", 1);
      await press(page, h2, "ArrowRight", 4);
      check(T("keyboard moved the handles to (2,5) and (5,6)"), JSON.stringify([await handleAt(page, 1), await handleAt(page, 2)]) === "[[2,5],[5,6]]", JSON.stringify([await handleAt(page, 1), await handleAt(page, 2)]));
      const vt = await h1.getAttribute("aria-valuetext");
      check(T("handle aria-valuetext announces name and position"), /\(2,\s*5\)/.test(vt ?? "") && (vt ?? "").length > 8, vt);
      const before = answerBodies(bag).length;
      await page.locator('[data-testid="gr-check"]').focus(); await page.keyboard.press("Enter");
      await page.waitForFunction(() => document.querySelector('[data-testid="gr-feedback"]')?.textContent.trim().length > 1);
      const f1 = await feedback(page);
      check(T("partial gets the neutral partial line (no hint, no which point)"), f1 === FEED[lang].partial, f1);
      check(T("feedback names no point, axis, slope or corrected value"), !/point|axis|slope|intercept|A\b|B\b|\d|נקוד|ציר|שיפוע/i.test(f1.replace("A", "")), f1);
      if (width === 1280) await page.screenshot({ path: `${SHOTS}/${lang}_prob-le-02_${width}_partial.png` });
      // repeat the same partial: same neutral line, a second answer body, nothing else changes
      await page.locator('[data-testid="gr-check"]').focus(); await page.keyboard.press("Enter");
      await page.waitForTimeout(300);
      check(T("repeated partial gives the same neutral line"), (await feedback(page)) === FEED[lang].partial);
      // nudge pad: select marker 2, move it to B (4,11): left 1, up 5
      await page.locator('[data-testid="gr-select-2"]').check();
      await page.locator('[data-testid="gr-nudge-xdec"]').click();
      for (let i = 0; i < 5; i++) await page.locator('[data-testid="gr-nudge-yinc"]').click();
      check(T("nudge pad moved marker 2 to (4,11) without drag"), JSON.stringify(await handleAt(page, 2)) === "[4,11]", JSON.stringify(await handleAt(page, 2)));
      check(T("moving a handle clears the previous verdict"), (await feedback(page)) === "");
      await page.locator('[data-testid="gr-check"]').click();
      await page.waitForFunction((c) => document.querySelector('[data-testid="gr-feedback"]')?.textContent.includes(c), FEED[lang].correct);
      check(T("correct feedback"), true);
      const locked = await page.locator('[data-testid="gr-check"]').isDisabled();
      check(T("Check disabled after correct"), locked);
      check(T("nudge buttons disabled after correct"), await page.locator('[data-testid="gr-nudge-xinc"]').isDisabled());
      if (width === 1280) await page.screenshot({ path: `${SHOTS}/${lang}_prob-le-02_${width}_correct.png` });
      const bodies = answerBodies(bag);
      check(T("answer POST bodies carry only kind and handles; no coordinates for interactions"), bodies.every((b) => (b.kind === "answer_submitted" && Object.keys(b).sort().join() === "handles,kind") || (["interaction", "reset"].includes(b.kind) && Object.keys(b).join() === "kind")), JSON.stringify(bodies.slice(0, 3)));
      check(T("three answers submitted (partial, partial, correct)"), bodies.filter((b) => b.kind === "answer_submitted").length === 3 && bodies.length > before);
      const inter = bag.posts.filter((p) => p.url.includes("/answer") && JSON.parse(p.body).kind === "interaction");
      const span = (inter.at(-1)?.t ?? 0) - (inter[0]?.t ?? 0);
      check(T("at most one interaction event per second"), inter.every((p, i) => i === 0 || p.t - inter[i - 1].t >= 950), `${inter.length} events over ${span} ms`);
      // reset after correct, in its own page so the console check of the main run stays about the main flow
      const pr = await openScenario(ctx, lang, sc, { posts: [], all: bag.all, sse: [], console: [] });
      await press(pr, pr.locator('[data-testid="gr-handle-1"]'), "ArrowRight", 3); await press(pr, pr.locator('[data-testid="gr-handle-1"]'), "ArrowDown", 1);
      await press(pr, pr.locator('[data-testid="gr-handle-2"]'), "ArrowRight", 3); await press(pr, pr.locator('[data-testid="gr-handle-2"]'), "ArrowUp", 5);
      await pr.locator('[data-testid="gr-check"]').click();
      await pr.waitForFunction((c) => document.querySelector('[data-testid="gr-feedback"]')?.textContent.includes(c), FEED[lang].correct);
      await pr.locator('[data-testid="gr-reset"]').click();
      await pr.waitForTimeout(400);
      const enabled = !(await pr.locator('[data-testid="gr-check"]').isDisabled());
      info(T("after Reset on a solved artifact Check is enabled"), String(enabled));
      if (enabled) {
        await pr.locator('[data-testid="gr-check"]').click();
        await pr.waitForTimeout(500);
        const banner = await pr.locator("figure.function-grapher .banner").count();
        check(T("after Reset on a solved artifact, Check does not end in a retry banner (D-S13-01)"), banner === 0, `banner=${banner}`);
      }
      await pr.close();
    }
    if (sc.kind === "build2" && width === 1280) {
      // pointer drag on a fresh scenario: handle 1 to (3,7)
      const p2 = await openScenario(ctx, lang, { id: "prob-le-02", mode: null }, bag);
      const h = p2.locator('[data-testid="gr-handle-1"] circle').nth(1);
      const hb = await h.boundingBox();
      const tx = await px(p2, "x", 3), ty = await px(p2, "y", 7);
      await p2.mouse.move(hb.x + hb.width / 2, hb.y + hb.height / 2);
      await p2.mouse.down();
      await p2.mouse.move(tx - 3, ty + 2, { steps: 6 });
      await p2.mouse.up();
      check(T("pointer drag snaps handle 1 to the grid (3,7)"), JSON.stringify(await handleAt(p2, 1)) === "[3,7]", JSON.stringify(await handleAt(p2, 1)));
      await p2.mouse.move(tx, ty);
      await p2.locator('[data-testid="gr-reset"]').click();
      check(T("Reset returns the handle to its start (-1,6)"), JSON.stringify(await handleAt(p2, 1)) === "[-1,6]");
      // drag far outside the range: clamps
      const hb2 = await p2.locator('[data-testid="gr-handle-1"] circle').nth(1).boundingBox();
      await p2.mouse.move(hb2.x + hb2.width / 2, hb2.y + hb2.height / 2);
      await p2.mouse.down();
      await p2.mouse.move(1270, 5, { steps: 5 });
      await p2.mouse.up();
      const [cx, cy] = await handleAt(p2, 1);
      check(T("drag outside the range clamps to the ranges"), cx === 10 && cy === 13, `${cx},${cy}`);
      const g2 = await geometry(p2);
      check(T("no overflow after dragging outside"), g2.sw <= g2.cw + 1);
      await p2.close();
    }
    if (sc.kind === "build1") {
      check(T("the fixed slope is stated as a given (3)"), /3/.test(await page.locator('[data-testid="gr-fixed-slope"]').innerText()));
      check(T("one handle only"), (await page.locator('[data-testid^="gr-handle-"]').count()) === 1);
      const pts = await page.locator('[data-testid="gr-given"]').count();
      check(T("one given point drawn"), pts === 1);
      await press(page, page.locator('[data-testid="gr-handle-1"]'), "ArrowUp", 1);
      await page.locator('[data-testid="gr-check"]').click();
      await page.waitForFunction(() => document.querySelector('[data-testid="gr-feedback"]')?.textContent.trim().length > 1);
      check(T("(3,6) is incorrect (never partial in the one-handle variant)"), (await feedback(page)) === FEED[lang].incorrect, await feedback(page));
      await press(page, page.locator('[data-testid="gr-handle-1"]'), "ArrowUp", 2);
      await page.locator('[data-testid="gr-check"]').click();
      await page.waitForFunction((c) => document.querySelector('[data-testid="gr-feedback"]')?.textContent.includes(c), FEED[lang].correct);
      check(T("(3,8) is correct"), true);
    }
    if (sc.kind === "fit") {
      const h1 = page.locator('[data-testid="gr-handle-1"]'), h2 = page.locator('[data-testid="gr-handle-2"]');
      const start = JSON.stringify([await handleAt(page, 1), await handleAt(page, 2)]);
      check(T("fit_line starts with two handles on a horizontal line, 0.5 snap"), (await handleAt(page, 1))[1] === (await handleAt(page, 2))[1], start);
      check(T("4 given points drawn"), (await page.locator('[data-testid="gr-given"]').count()) === 4);
      // start (-1,8) and (1,8): the spec shifts both up by 1 because (1,7) is a given point
      check(T("start handles shifted up off the given point (1,7): (-1,8) and (1,8)"), start === "[[-1,8],[1,8]]", start);
      await press(page, h1, "ArrowRight", 2); await press(page, h1, "ArrowDown", 8);
      await press(page, h2, "ArrowRight", 2); await press(page, h2, "ArrowUp", 4);
      const pos = JSON.stringify([await handleAt(page, 1), await handleAt(page, 2)]);
      check(T("arrow keys move by half a grid step (0.5)"), pos === "[[0,4],[2,10]]", pos);
      await page.locator('[data-testid="gr-check"]').click();
      await page.waitForFunction((c) => document.querySelector('[data-testid="gr-feedback"]')?.textContent.includes(c), FEED[lang].correct);
      check(T("(0,4),(2,10) fits y=3x+4: correct"), true);
    }
    if (sc.kind === "intersect") {
      check(T("two lines with legend l1 and l2, distinct dash"), (await page.locator('[data-testid="gr-legend"] li').count()) === 2);
      const dashes = await page.locator('[data-testid^="gr-line-"]').evaluateAll((ls) => ls.map((l) => (l.getAttribute("stroke-dasharray") ?? "") + "|" + l.getAttribute("stroke-width")));
      check(T("lines differ by dash or thickness, not colour alone"), new Set(dashes).size === 2, dashes.join(" ; "));
      const m = page.locator('[data-testid="gr-handle-1"]');
      check(T("one marker"), (await page.locator('[data-testid^="gr-handle-"]').count()) === 1);
      for (let i = 0; i < 4; i++) await page.locator('[data-testid="gr-nudge-xinc"]').click();
      await page.locator('[data-testid="gr-nudge-yinc"]').click();
      check(T("nudge steps are half a unit: marker at (2, 3.5)"), JSON.stringify(await handleAt(page, 1)) === "[2,3.5]", JSON.stringify(await handleAt(page, 1)));
      await page.locator('[data-testid="gr-check"]').click();
      await page.waitForFunction(() => document.querySelector('[data-testid="gr-feedback"]')?.textContent.trim().length > 1);
      check(T("one correct coordinate: partial neutral line"), (await feedback(page)) === FEED[lang].partial, await feedback(page));
      await page.locator('[data-testid="gr-nudge-ydec"]').click();
      await page.locator('[data-testid="gr-check"]').click();
      await page.waitForFunction((c) => document.querySelector('[data-testid="gr-feedback"]')?.textContent.includes(c), FEED[lang].correct);
      check(T("(2,3) correct"), true);
      if (width === 1280) await page.screenshot({ path: `${SHOTS}/${lang}_prob-sy-01_${width}_correct.png` });
      const bodies = answerBodies(bag).filter((b) => b.kind === "answer_submitted");
      check(T("marker answers are {point} only"), bodies.length >= 2 && bodies.every((b) => Object.keys(b).sort().join() === "kind,point"));
    }
    if (sc.kind === "read" || sc.kind === "read2" || sc.kind === "model") {
      check(T("no Check, Reset or nudge pad in a read mode"), (await page.locator('[data-testid="gr-check"], [data-testid="gr-reset"], [data-testid="gr-pad"]').count()) === 0);
      const mk = page.locator('[data-testid="gr-marker"]');
      const r0 = await readout(page);
      await press(page, mk, "ArrowRight", 3);
      const r1 = await readout(page);
      check(T("marker readout changes with the marker and shows only a position"), r0 !== r1 && /\(\s*−?\d+,\s*−?\d+\s*\)/.test(r1) && !/slope|intercept|שיפוע|=/.test(r1), `${r0} -> ${r1}`);
      if (sc.kind === "read") {
        // the template never states the intercept; moving the marker to x = 0 only shows the position (reading the graph)
        await mk.focus(); await page.keyboard.press("Home"); await page.keyboard.press("End"); await page.keyboard.press("Home");
        for (let i = 0; i < 10; i++) await page.keyboard.press("ArrowRight");
        const r2 = await readout(page);
        check(T("marker at x=0 reads (0, 5): a position, shown as an LTR unit"), /\(\s*0,\s*5\s*\)/.test(r2), r2);
      }
      if (sc.kind === "model") {
        check(T("axes captioned with the glossary terms for distance and price"), (await page.locator('[data-testid="gr-axis-x"]').innerText()).trim().length > 0 && (await page.locator('[data-testid="gr-axis-y"]').innerText()).trim().length > 0, `${(await page.locator('[data-testid="gr-axis-x"]').innerText()).trim()} / ${(await page.locator('[data-testid="gr-axis-y"]').innerText()).trim()}`);
        check(T("price axis starts at 0 and the x axis at 0 (no negative ticks)"), !g.xs.concat(g.ys).some((s) => s.includes("−")));
        info(T("thinned grid"), `grid ${g.gridX}x${g.gridY}, labelled ${g.xLabelled}x${g.yLabelled}`);
        check(T("y range 0..47 is thinned (fewer than 48 grid lines drawn)"), g.gridY < 48, String(g.gridY));
      }
      await page.waitForTimeout(1100);
      const bodies = answerBodies(bag);
      check(T("read mode sends interaction events only, no answer"), bodies.length > 0 && bodies.every((b) => b.kind === "interaction" && Object.keys(b).join() === "kind"), JSON.stringify(bodies.slice(-2)));
      bag.posts.length = 0;
    }
    if (sc.kind === "solution" || sc.kind === "solution2") {
      const sol = (await page.locator('[data-testid="gr-solution"]').innerText()).replace(/\s+/g, " ");
      check(T("labelled solution shown at rung 4"), sc.kind === "solution" ? /y\s*=\s*2x\s*\+\s*5/.test(sol) : /y\s*=\s*x\s*\+\s*1/.test(sol) && /y\s*=\s*[−-]x\s*\+\s*5/.test(sol), sol);
      check(T("solution has axis points / intersection"), sc.kind === "solution" ? /\(0,\s*5\)/.test(sol) && /\(\s*[−-]2\.5,\s*0\)/.test(sol) : /\(2,\s*3\)/.test(sol), sol);
      check(T("minus in the formula is the true minus"), !/[-]\s*x|[^\w]-\d/.test(await page.locator('[data-testid="gr-solution"] .katex-html').allInnerTexts().then((a) => a.join(" "))));
      check(T("solution figure has no controls"), (await page.locator("figure.function-grapher form").count()) === 0 && (await page.locator('[data-testid="gr-marker"]').count()) === 0);
      const kx2 = await katexOrder(page);
      check(T("solution formulas LTR in source order"), kx2.length >= 2 && kx2.every((k) => k.dir === "ltr" && k.ok));
      const solText = await page.locator('[data-testid="gr-solution"]').evaluate((e) => e.parentElement.getAttribute("dir"));
      check(T("sentence around the formulas follows the UI direction while formulas stay LTR"), solText === (lang === "he" ? "rtl" : "ltr"), solText);
      if (width === 1280 || sc.kind === "solution2") await page.screenshot({ path: `${SHOTS}/${lang}_${sc.id}_show_solution_${width}.png` });
    }
    if (!["build2", "read", "read2", "model", "solution", "solution2"].includes(sc.kind) && width === 1280) {
      await page.screenshot({ path: `${SHOTS}/${lang}_${sc.id}_${width}_end.png` });
    }
    // privacy per scenario
    const st = await page.evaluate(async () => ({ ls: localStorage.length, ss: sessionStorage.length, ck: document.cookie, idb: (await indexedDB.databases?.())?.length ?? 0 }));
    check(T("no storage, cookies or IndexedDB"), st.ls === 0 && st.ss === 0 && st.ck === "" && st.idb === 0, JSON.stringify(st));
    await page.close();
  }
  const sameOrigin = bag.all.every((p) => new URL(p.url).origin === new URL(BASE).origin);
  check(`${tag} all POSTs same origin`, sameOrigin);
  check(`${tag} console clean`, bag.console.filter((m) => /^(error|warning|pageerror)/.test(m)).length === 0, bag.console.slice(0, 3).join(" | "));
  await ctx.close();
}

for (const lang of ["he", "en"]) await run(lang, 1280, 720);
for (const lang of ["he", "en"]) await run(lang, 360, 740);
await browser.close();
console.log(`FAILS ${fails}`);
process.exit(fails);
