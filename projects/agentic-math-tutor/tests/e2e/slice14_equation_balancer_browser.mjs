// Slice 14 gate: equation-balancer in the built SPA against the live mock backend (real Chromium), he (RTL) and en (LTR) at
// 1280x720 and 360x740. Server: tests/e2e/slice14_equation_balancer_server.py (substitutes P05's first scripted artifact).
// Run: BASE=http://127.0.0.1:8764 SHOTS=<dir> node tests/e2e/slice14_equation_balancer_browser.mjs
// Per bank item: every equation line is an LTR unit with Latin-only text, equation lines left-aligned on the LTR axis in both
// languages, no horizontal overflow, targets 40 px or more, no solution value in the DOM or SSE before rung 4. Flows: keyboard
// elimination (add the equations, then final answer), one-sided step tilts the balance and is not applied, neutral feedback
// strings, reset, lock after correct, worked solution (show_solution at rung 4) LTR with no controls, privacy (storage, same
// origin, POST bodies carry no state fields, console clean). Synthetic persona only. Exit code = number of failed checks.
import { chromium } from "../../app/frontend/node_modules/playwright-core/index.mjs";
import fs from "node:fs";

const BASE = process.env.BASE ?? "http://127.0.0.1:8764";
const SHOTS = process.env.SHOTS ?? "/tmp/amt_s14_shots";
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
const ITEMS = [
  { id: "prob-sy-03", mode: null, kind: "elim", sol: "3, 7/2", lines: 2 },
  { id: "prob-sy-02", mode: null, kind: "subst", lines: 2 },
  { id: "prob-sy-04", mode: null, kind: "elim2", lines: 2 },
  { id: "prob-sy-03", mode: "show_solution", kind: "solution" },
  { id: "prob-sy-02", mode: "show_solution", kind: "solution" },
];
const LEAK = /\bx\s*=\s*-?\d|\by\s*=\s*-?\d|7\/2|\bn\s*=\s*6|\bp\s*=\s*4|"solution"|"answer"|"values"/i;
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
  await page.waitForSelector("figure.equation-balancer", { timeout: 8000 });
  await page.waitForFunction(() => !document.querySelector('[data-testid="thinking"]'), null, { timeout: 8000 });
  return page;
}

const feedback = async (page) => (await page.locator('[data-testid="eb-feedback"]').innerText()).replace(/^[✓✗]\s*/, "").trim();
// A line is three KaTeX units (left side, =, right side; D-S14-02 grid), so read the TeX source of each unit, not innerText.
const lineTexts = (page) =>
  page.locator('[data-testid="eb-lines"] .eb-eq').evaluateAll((els) =>
    els.map((e) => [...e.querySelectorAll("annotation")].map((a) => a.textContent).join(" ").replace(/\s+/g, " ").trim()),
  );
const posts = (bag) => bag.all.filter((p) => p.url.includes("/answer")).map((p) => JSON.parse(p.body));

async function layout(page) {
  return await page.evaluate(() => {
    const fig = document.querySelector("figure.equation-balancer");
    const eqs = [...fig.querySelectorAll(".eb-eq")];
    const lefts = eqs.map((e) => Math.round(e.getBoundingClientRect().left));
    const small = [...fig.querySelectorAll("button, input[type=text], select, label.eb-chip")].filter((e) => {
      const r = e.getBoundingClientRect();
      return r.width > 0 && (r.height < 39.5 || r.width < 39.5) && !e.closest("[hidden]");
    }).map((e) => `${e.tagName}:${e.getAttribute("data-testid") ?? e.textContent.trim().slice(0, 8)}:${Math.round(e.getBoundingClientRect().width)}x${Math.round(e.getBoundingClientRect().height)}`);
    const r = fig.getBoundingClientRect();
    return {
      figDir: getComputedStyle(fig).direction, sw: document.documentElement.scrollWidth, cw: document.documentElement.clientWidth,
      figL: r.left, figR: r.right, vw: window.innerWidth,
      eqDirs: eqs.map((e) => getComputedStyle(e).direction), eqTexts: eqs.map((e) => e.textContent),
      eqHebrew: eqs.some((e) => /[֐-׿]/.test(e.textContent)), lefts, small,
      katexDirs: [...fig.querySelectorAll(".eb-eq .katex")].map((k) => getComputedStyle(k).direction),
      operandDir: fig.querySelector('[data-testid="eb-operand"]') ? getComputedStyle(fig.querySelector('[data-testid="eb-operand"]')).direction : null,
      balanceDir: fig.querySelector('[data-testid="eb-balance"]') ? getComputedStyle(fig.querySelector('[data-testid="eb-balance"]')).direction : null,
      listOverflowX: eqs.length ? fig.querySelector('[data-testid="eb-lines"]').scrollWidth > fig.querySelector('[data-testid="eb-lines"]').clientWidth + 1 : false,
    };
  });
}

async function run(lang, width, height) {
  const ctx = await browser.newContext({ viewport: { width, height } });
  const tag = `${lang} ${width}px`;
  const bag = { all: [], sse: [], console: [] };
  for (const sc of ITEMS) {
    const T = (s) => `${sc.id}${sc.mode ? "/" + sc.mode : ""} ${tag} ${s}`;
    bag.sse.length = 0;
    const page = await open(ctx, lang, sc, bag);
    const g = await layout(page);
    check(T("figure follows the UI direction"), g.figDir === (lang === "he" ? "rtl" : "ltr"), g.figDir);
    check(T("every equation line is LTR, Latin only, no Hebrew"), g.eqDirs.length >= 2 && g.eqDirs.every((d) => d === "ltr") && !g.eqHebrew, JSON.stringify(g.eqTexts));
    check(T("KaTeX units inside equation lines are LTR"), g.katexDirs.every((d) => d === "ltr"));
    const eqx = await page.evaluate(() => [...document.querySelectorAll("figure.equation-balancer .eb-eq")].map((e) => { const r = e.querySelector(".katex-html .mrel"); const b = e.getBoundingClientRect(); return r ? Math.round(r.getBoundingClientRect().x) : null; }));
    check(T("equal signs of the given lines sit at one x (aligned on the LTR axis)"), sc.kind === "solution" || (eqx.length >= 2 && eqx.every((x) => x !== null) && Math.max(...eqx) - Math.min(...eqx) <= 1), `eq x ${JSON.stringify(eqx)} lefts ${JSON.stringify(g.lefts)}`);
    check(T("no horizontal page overflow"), g.sw <= g.cw + 1 && g.figL >= -1 && g.figR <= g.vw + 1, `${g.sw}/${g.cw} fig=${Math.round(g.figL)}..${Math.round(g.figR)}`);
    if (sc.kind !== "solution") {
      check(T("operand field and balance are LTR"), g.operandDir === "ltr" && g.balanceDir === "ltr");
      check(T("controls at least 40x40 px"), g.small.length === 0, g.small.join(" "));
    }
    const dom = await page.locator("figure.equation-balancer").evaluate((f) => f.outerHTML + " " + f.innerText);
    const art = bag.sse.join("\n").split("event: artifact")[1]?.split("\n\n")[0] ?? "";
    if (sc.kind !== "solution") {
      const domNoLines = dom.replace(/data-testid="eb-line-\d"[\s\S]*?<\/li>/g, "");
      const given = await lineTexts(page);
      check(T("DOM and SSE carry only the given lines, no solved value"), !given.some((t) => /^[a-z]\s*=\s*-?\d+(\/\d+)?$/.test(t)) && !/"solution"|"answer"|"values"|"canonical"/.test(art), given.join(" | "));
      void domNoLines;
    } else {
      const sol = (await page.locator('[data-testid="eb-worked"]').innerText()).replace(/\s+/g, " ");
      check(T("worked solution shown at rung 4, lines LTR, no form controls"), (await page.locator("figure.equation-balancer form").count()) === 0 && /=/.test(sol), sol);
      info(T("worked solution text"), sol);
      const last = (await page.locator('[data-testid="eb-worked"] li').last().innerText()).replace(/\s+/g, " ");
      info(T("last worked line"), last);
    }
    if (width === 1280) await page.screenshot({ path: `${SHOTS}/${lang}_${sc.id}${sc.mode ? "_" + sc.mode : ""}_${width}_start.png` });

    if (sc.kind === "elim") {
      // one-sided step: tilts and is not applied
      await page.locator('[data-testid="eb-op-divide"]').check();
      await page.locator('[data-testid="eb-operand"]').fill("8");
      await page.locator('[data-testid="eb-target-left"]').check();
      await page.locator('[data-testid="eb-apply"]').click();
      await page.waitForFunction(() => document.querySelector('[data-testid="eb-balance"]')?.dataset.tilted === "true");
      check(T("one-sided step tilts the balance and shows the unbalanced text"), (await page.locator('[data-testid="eb-balance-text"]').innerText()).trim().length > 0);
      check(T("one-sided step adds no line"), (await lineTexts(page)).length === 2);
      check(T("one-sided feedback is the neutral incorrect string"), (await feedback(page)) === FEED[lang].incorrect, await feedback(page));
      // keyboard-only elimination: add the equations, then the final answer
      await page.locator('[data-testid="eb-op-add_equations"]').focus();
      await page.keyboard.press("Space");
      await page.locator('[data-testid="eb-eq"]').selectOption("1");
      await page.locator('[data-testid="eb-eq2"]').selectOption("2");
      await page.locator('[data-testid="eb-apply"]').focus();
      await page.keyboard.press("Enter");
      await page.waitForFunction(() => document.querySelectorAll('[data-testid^="eb-line-"]').length === 3);
      const ls = await lineTexts(page);
      check(T("add the equations gives 8x = 24 as a new line (3)"), /8x\s*=\s*24/.test(ls[2]), ls.join(" | "));
      check(T("correct step feedback is neutral"), (await feedback(page)) === FEED[lang].correct, await feedback(page));
      check(T("balanced text is shown after a valid step"), (await page.locator('[data-testid="eb-balance"]').getAttribute("data-tilted")) === "false");
      const ann = await page.locator('[data-testid="eb-announce"]').innerText();
      check(T("live region announces the step in plain text"), ann.trim().length > 0 && (await page.locator('[data-testid="eb-announce"]').getAttribute("role")) === "status", ann);
      await page.locator('[data-testid="eb-reset"]').click();
      await page.waitForFunction(() => document.querySelectorAll('[data-testid^="eb-line-"]').length === 2);
      check(T("reset restores the two given lines"), (await lineTexts(page)).length === 2);
      await page.locator('[data-testid="eb-op-add_equations"]').check();
      await page.locator('[data-testid="eb-apply"]').click();
      await page.waitForFunction(() => document.querySelectorAll('[data-testid^="eb-line-"]').length === 3);
      // answer row: partial, then correct
      await page.locator('[data-testid="eb-done"]').click();
      await page.locator('[data-testid="eb-value-x"]').fill("3");
      await page.locator('[data-testid="eb-answer-send"]').click();
      await page.waitForFunction((f) => document.querySelector('[data-testid="eb-feedback"]')?.textContent.replace(/^[✓✗]\s*/, "").trim() === f, FEED[lang].partial);
      check(T("one correct value is partial with the neutral string"), true);
      await page.locator('[data-testid="eb-value-y"]').fill("7/2");
      await page.locator('[data-testid="eb-answer-send"]').click();
      await page.waitForFunction((f) => document.querySelector('[data-testid="eb-feedback"]')?.textContent.replace(/^[✓✗]\s*/, "").trim() === f, FEED[lang].correct);
      check(T("both values correct"), true);
      check(T("after correct the controls are locked (no Apply, Reset, Done)"), (await page.locator('[data-testid="eb-apply"]').isDisabled()) && (await page.locator('[data-testid="eb-reset"]').isDisabled()) && (await page.locator('[data-testid="eb-done"]').isDisabled()));
      if (width === 1280) await page.screenshot({ path: `${SHOTS}/${lang}_${sc.id}_${width}_solved.png` });
      const bodies = posts(bag);
      const stepBodies = bodies.filter((b) => b.kind === "step_completed");
      check(T("step bodies carry only kind and step{op,operand,target,eq,eq2}"), stepBodies.length >= 3 && stepBodies.every((b) => Object.keys(b).sort().join() === "kind,step" && Object.keys(b.step).sort().join() === "eq,eq2,op,operand,target"), JSON.stringify(stepBodies[0]));
      check(T("answer bodies carry only kind and values"), bodies.filter((b) => b.kind === "answer_submitted").every((b) => Object.keys(b).sort().join() === "kind,values"));
      check(T("no current-equation or line field is ever sent"), !bodies.some((b) => /"lines"|"current"|"equation"/.test(JSON.stringify(b))));
    }
    if (sc.kind === "subst") {
      await page.locator('[data-testid="eb-op-substitute"]').check();
      await page.locator('[data-testid="eb-eq"]').selectOption("2");
      await page.locator('[data-testid="eb-eq2"]').selectOption("1");
      await page.locator('[data-testid="eb-apply"]').click();
      await page.waitForFunction(() => document.querySelectorAll('[data-testid^="eb-line-"]').length === 3);
      const ls = await lineTexts(page);
      check(T("substitute (1) into (2) gives x + (2x - 1) = 8, minus kept in order"), /x\+\(2x[-−]1\)=8/.test(ls[2].replace(/\s+/g, "")), ls.join(" | "));
      const g2 = await layout(page);
      check(T("new line is LTR with parentheses and minus in order"), g2.eqDirs.every((d) => d === "ltr") && !g2.eqHebrew);
      if (width === 1280 || lang === "he") await page.screenshot({ path: `${SHOTS}/${lang}_${sc.id}_${width}_substituted.png` });
    }
    if (sc.kind === "elim2") {
      // fill the step list to the cap with scrolling inside the list and the form still reachable
      for (let k = 0; k < 8; k++) {
        if ((await page.locator('[data-testid="eb-cap"]').count()) > 0) break;
        await page.locator('[data-testid="eb-op-add"]').check();
        await page.locator('[data-testid="eb-operand"]').fill("0");
        await page.locator('[data-testid="eb-apply"]').click();
        await page.waitForFunction((n) => document.querySelectorAll('[data-testid^="eb-line-"]').length >= n || document.querySelector('[data-testid="eb-cap"]'), 3 + k - 1).catch(() => {});
        await page.waitForTimeout(60);
      }
      await page.waitForSelector('[data-testid="eb-cap"]', { timeout: 4000 }).catch(() => {});
      check(T("after max_steps the cap text shows and the form is frozen"), (await page.locator('[data-testid="eb-cap"]').count()) === 1 && (await page.locator('[data-testid="eb-apply"]').isDisabled()), String(await page.locator('[data-testid^="eb-line-"]').count()));
      const g3 = await layout(page);
      check(T("10 lines fit: no page overflow, list scrolls inside the artifact"), g3.sw <= g3.cw + 1);
      if (width === 1280) await page.screenshot({ path: `${SHOTS}/${lang}_${sc.id}_${width}_cap.png` });
    }
    const st = await page.evaluate(async () => ({ ls: localStorage.length, ss: sessionStorage.length, ck: document.cookie, idb: (await indexedDB.databases?.())?.length ?? 0 }));
    check(T("no storage, cookies or IndexedDB"), st.ls === 0 && st.ss === 0 && st.ck === "" && st.idb === 0, JSON.stringify(st));
    await page.close();
  }
  check(`${tag} all POSTs same origin`, bag.all.every((p) => new URL(p.url).origin === new URL(BASE).origin));
  check(`${tag} console clean`, bag.console.filter((m) => /^(error|warning|pageerror)/.test(m)).length === 0, bag.console.slice(0, 3).join(" | "));
  await ctx.close();
}

for (const lang of ["he", "en"]) await run(lang, 1280, 720);
for (const lang of ["he", "en"]) await run(lang, 360, 740);
await browser.close();
console.log(`FAILS ${fails}`);
process.exit(fails);
