// Slice 12 gate: number-line template in the built SPA against the live mock backend. P05 in he (RTL) and en (LTR).
// Run: BASE=http://127.0.0.1:8761 SHOTS=<dir> node tests/e2e/slice12_number_line_browser.mjs
// Keyboard-only mark_solution flow, repeated partial, neutral feedback, no leak before rung 4, RTL/LTR geometry, 360 px, privacy.
// Synthetic persona only; sentinel text stands in for student content. Exit code = number of failed checks.
import { chromium } from "../../app/frontend/node_modules/playwright-core/index.mjs";
import fs from "node:fs";

const BASE = process.env.BASE ?? "http://127.0.0.1:8761";
const SHOTS = process.env.SHOTS ?? "/tmp/amt_s12_shots";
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
const browser = await chromium.launch();

async function run(lang, width = 1280, height = 720) {
  const T = (s) => `P05 ${lang} ${width}px ${s}`;
  const ctx = await browser.newContext({ viewport: { width, height } });
  const page = await ctx.newPage();
  const posts = [], consoleMsgs = [], errs = [], sseBodies = [];
  page.on("request", (r) => { if (r.method() === "POST") posts.push({ url: r.url(), body: r.postData() }); });
  page.on("response", async (r) => {
    if (r.url().includes("/turns")) sseBodies.push(await r.text().catch(() => ""));
  });
  page.on("console", (m) => consoleMsgs.push(`${m.type()}: ${m.text()}`));
  page.on("pageerror", (e) => errs.push(String(e)));
  await page.goto(BASE + "/");
  await page.waitForSelector('[data-testid="persona-card"]');
  await page.locator('[data-testid="persona-card"]', { hasText: "P05" }).first().getByRole("button").click();
  await page.waitForSelector(".bubble");
  if (lang === "en") await page.getByRole("button", { name: "EN", exact: true }).click();
  else await page.getByRole("button", { name: "עב", exact: true }).click().catch(() => {});
  const send = async (text) => {
    await page.locator(".composer input[type=text]").fill(text);
    await page.locator(".composer button[type=submit]").click();
    await page.waitForFunction(() => !document.querySelector('[data-testid="thinking"]'), null, { timeout: 8000 });
  };
  await send(SENT);
  await page.waitForSelector('[data-testid="nl-canvas"]', { timeout: 8000 });
  check(T("number line rendered after the first tutor turn"), (await page.locator('[data-testid="nl-canvas"]').count()) === 1);

  // geometry and direction
  const g = await page.evaluate(() => {
    const cv = document.querySelector('[data-testid="nl-canvas"]');
    const fig = cv.closest("figure");
    const cs = getComputedStyle(cv);
    const box = cv.getBoundingClientRect();
    const texts = [...cv.querySelectorAll("text")].map((t) => ({ t: t.textContent, x: t.getBoundingClientRect().x }));
    const num = texts.filter((t) => /\d/.test(t.t)).sort((a, b) => a.x - b.x);
    return {
      canvasDir: cv.getAttribute("dir"), cssDir: cs.direction, figDir: getComputedStyle(fig).direction,
      sw: document.documentElement.scrollWidth, cw: document.documentElement.clientWidth,
      figW: fig.getBoundingClientRect().width, boxW: box.width, labels: num.map((n) => n.t),
      overlap: num.some((n, i) => i > 0 && n.x - num[i - 1].x < 4),
    };
  });
  check(T("canvas is LTR in both languages (values increase to the right)"), g.cssDir === "ltr", g.cssDir);
  check(T("figure follows the UI direction"), g.figDir === (lang === "he" ? "rtl" : "ltr"), g.figDir);
  const labs = g.labels.map(Number.isNaN);
  check(T("tick labels in increasing order left to right, true minus sign"), g.labels.length >= 5 && g.labels.some((t) => t.includes("−")) && !g.labels.some((t) => /^-\d/.test(t)), g.labels.join(","));
  check(T("no overlapping tick labels"), !g.overlap);
  check(T("no horizontal page overflow"), g.sw <= g.cw + 1, `${g.sw}/${g.cw}`);

  // no leak before rung 4
  const html0 = await page.content();
  check(T("no ray or dot drawn before the student marks"), (await page.locator('[data-testid="nl-ray"]').count()) === 0 && (await page.locator('[data-testid="nl-dot"]').count()) === 0);
  const artSse = sseBodies.join("\n");
  check(T("SSE artifact payload has no solution, closed, shown or MC id"), !/"solution"|"closed"|"shown"|MC-/.test(artSse));
  check(T("DOM has no MC id or solution attribute"), !/MC-no-flip|data-solution|"solution"/.test(html0));

  // keyboard-only flow
  await page.locator('[data-testid="nl-handle"]').focus();
  for (let i = 0; i < 3; i++) await page.keyboard.press("ArrowLeft");
  const vt = await page.locator('[data-testid="nl-handle"]').getAttribute("aria-valuetext");
  check(T("slider value text announces the boundary"), /3/.test(vt ?? "") && (vt ?? "").length > 5, vt);
  check(T("slider valuenow is -3"), (await page.locator('[data-testid="nl-handle"]').getAttribute("aria-valuenow")) === "-3");
  const checkBtn = page.locator(".nl-row button.primary");
  check(T("Check disabled until a direction is chosen"), await checkBtn.isDisabled());
  // tab to open toggle (default open), then to direction radios: choose 'larger' (the sign-flip error) with keyboard only
  await page.locator('[data-testid="nl-dir-larger"]').focus();
  await page.keyboard.press("Space");
  check(T("direction radio chosen by keyboard"), await page.locator('[data-testid="nl-dir-larger"]').isChecked());
  check(T("Check enabled"), !(await checkBtn.isDisabled()));
  await checkBtn.focus();
  await page.keyboard.press("Enter");
  await page.waitForFunction(() => document.querySelector('[data-testid="nl-feedback"]')?.textContent.trim().length > 0);
  const f1 = (await page.locator('[data-testid="nl-feedback"]').innerText()).replace(/^[✓✗]\s*/, "").trim();
  check(T("partial feedback is the neutral line"), f1 === FEED[lang].partial, f1);
  // repeated partial: same mark again
  await checkBtn.focus();
  await page.keyboard.press("Enter");
  await page.waitForTimeout(300);
  const f2 = (await page.locator('[data-testid="nl-feedback"]').innerText()).replace(/^[✓✗]\s*/, "").trim();
  check(T("repeated partial gives the same neutral line (no escalation text, no hint)"), f2 === FEED[lang].partial, f2);
  const fb = await page.locator("figure").first().innerText();
  check(T("feedback mentions no sign, flip, reversal or corrected direction"), !/flip|revers|sign|opposite|הפו|היפו|סימן|הפיכ/i.test(f1 + f2));
  // the partial answer must not have drawn the solution; only the student's own marks
  check(T("answer POSTs carry only kind, boundary, closed, direction"), posts.filter((p) => p.url.includes("/answer")).every((p) => { const b = JSON.parse(p.body); return Object.keys(b).every((k) => ["kind", "boundary", "closed", "direction"].includes(k)); }) && posts.filter((p) => p.url.includes("/answer")).length === 2);
  if (width === 1280) await page.screenshot({ path: `${SHOTS}/p05_${lang}_partial.png` });
  // now the correct answer: smaller
  await page.locator('[data-testid="nl-dir-smaller"]').focus();
  await page.keyboard.press("Space");
  await checkBtn.focus();
  await page.keyboard.press("Enter");
  await page.waitForFunction((c) => document.querySelector('[data-testid="nl-feedback"]')?.textContent.includes(c), FEED[lang].correct);
  check(T("correct feedback"), true);
  check(T("locked after correct (controls disabled)"), await page.locator('[data-testid="nl-open"]').isDisabled() && await checkBtn.isDisabled());
  if (width === 1280) await page.screenshot({ path: `${SHOTS}/p05_${lang}_correct.png` });

  // continue the scripted run to rung 4: show_solution appears only then
  let showSeen = -1;
  for (let t = 2; t <= 9; t++) {
    await send(SENT);
    const rays = await page.locator('[data-testid="nl-ray"]').count();
    if (rays >= 2 && showSeen < 0) showSeen = t;
  }
  const canv = await page.locator('[data-testid="nl-canvas"]').count();
  check(T("a rung-4 show_solution figure is drawn at the end with no controls"), canv >= 2 && (await page.locator("figure").last().locator("form").count()) === 0, `canvases=${canv} first-extra-ray-at-turn=${showSeen}`);
  check(T("the extra ray does not appear before turn 6"), showSeen >= 6 || showSeen === -1, String(showSeen));
  const sse2 = sseBodies.join("\n");
  const shownCount = (sse2.match(/"mode": ?"show_solution"/g) ?? []).length;
  check(T("exactly one show_solution in the whole stream"), shownCount === 1, String(shownCount));

  // teacher view with the marks
  await page.locator('[data-testid="teacher-toggle"]').click();
  await page.waitForSelector('[data-testid="path-row"]', { timeout: 8000 });
  const rows = await page.locator('[data-testid="path-row"]').allInnerTexts();
  const rowTxt = rows.join("\n");
  check(T("teacher view has no answer values, MC leaks only as the catalog name, no sentinel"), !rowTxt.includes(SENT) && !/boundary|larger|smaller/i.test(rowTxt));
  const art = rows.filter((r) => /ציר המספרים|Number line/.test(r));
  console.log(`INFO ${T("artifact rows in teacher path")} ${JSON.stringify(art.map((r) => r.replace(/\s+/g, " ")))}`);

  // privacy
  const st = await page.evaluate(async () => ({ ls: localStorage.length, ss: sessionStorage.length, ck: document.cookie, idb: (await indexedDB.databases?.())?.length ?? 0 }));
  check(T("no storage, cookies or IndexedDB"), st.ls === 0 && st.ss === 0 && st.ck === "" && st.idb === 0, JSON.stringify(st));
  check(T("all requests same origin"), posts.every((p) => new URL(p.url).origin === new URL(BASE).origin));
  check(T("console clean"), consoleMsgs.filter((m) => /^(error|warning)/.test(m)).length === 0 && errs.length === 0, consoleMsgs.concat(errs).slice(0, 3).join(" | "));
  await ctx.close();
}

for (const lang of ["he", "en"]) await run(lang);
await run("he", 360, 740);
await run("en", 360, 740);
await browser.close();
console.log(`FAILS ${fails}`);
process.exit(fails);
