// Free-try matcher and planner browser e2e (D-G44-01), real built SPA + real backend, mock provider, synthetic text only.
// Run: BASE=http://127.0.0.1:8731 node tests/e2e/free_try_browser.mjs   (server per the recipe in tests/TEST_PLAN.md)
import { chromium } from "../../app/frontend/node_modules/playwright-core/index.mjs";
const BASE = process.env.BASE ?? "http://127.0.0.1:8731";
const SHOTS = process.env.SHOTS ?? "tests/reports/free-try-screenshots";
const SENT = "SENTINEL-דנה-0521234567";
let fails = 0;
const check = (id, ok, note = "") => { if (!ok) fails++; console.log(`${ok ? "PASS" : "FAIL"} ${id}${note ? " - " + note : ""}`); };
const browser = await chromium.launch();

async function run(lang) {
  const ctx = await browser.newContext({ viewport: { width: 1100, height: 800 } });
  const page = await ctx.newPage();
  const reqs = [];
  const errs = [];
  page.on("request", (r) => reqs.push({ url: r.url(), body: r.postData() }));
  page.on("pageerror", (e) => errs.push(String(e)));
  page.on("console", (m) => m.type() === "error" && errs.push(m.text()));
  await page.goto(BASE + "/");
  await page.waitForSelector('[data-testid="free-start"]');
  await page.locator('input[name="free-lang"]').nth(lang === "he" ? 0 : 1).check();
  const radioLabels = await page.locator('input[name="free-lang"]').evaluateAll((els) => els.map((e) => e.parentElement.textContent.trim()));
  await page.locator('[data-testid="free-start"]').click();
  await page.waitForSelector(".bubble");
  const dir = await page.evaluate(() => document.documentElement.dir || document.querySelector(".bubble")?.getAttribute("dir"));
  check(`${lang} lobby`, (await page.locator(".bubble").count()) >= 2 && (await page.locator('[data-testid^="offer-"]').count()) === 3, `radios=${radioLabels}`);
  check(`${lang} dir`, dir === (lang === "he" ? "rtl" : "ltr"), dir);
  const send = async (t) => { await page.getByRole("textbox").fill(t); await page.keyboard.press("Enter"); await page.waitForTimeout(400); };
  const last = async () => page.locator(".bubble").last().innerText();
  const all = async () => page.locator(".chat, main").first().innerText();
  // fallback: trig
  await send(lang === "he" ? `תלמד אותי טריגונומטריה ${SENT}` : `teach me trigonometry ${SENT}`);
  let txt = await all();
  check(`${lang} scope limit notice`, /later topic|מועד מאוחר/.test(txt));
  const bub = page.locator(".bubble");
  const n = await bub.count();
  let notice;
  for (let i = 0; i < n; i++) { const t = await bub.nth(i).innerText(); if (/later topic|מועד מאוחר/.test(t)) notice = bub.nth(i); }
  check(`${lang} no taught content`, !/opposite|adjacent|ratio|יחס|זווית חדה/.test(await notice.innerText()));
  check(`${lang} notice dir`, (await notice.getAttribute("dir")) === (lang === "he" ? "rtl" : "ltr"));
  await page.screenshot({ path: `${SHOTS}/${lang}-scope-limit.png` });
  // off-bank arithmetic fallback
  await send("123456 * 789");
  txt = await all();
  check(`${lang} off-bank fallback`, /live model|המודל החי/.test(txt) && !txt.includes("97406784") && !txt.includes("97,406,784"));
  await page.screenshot({ path: `${SHOTS}/${lang}-fallback.png` });
  // exact problem
  await send("3x + 2 > 11");
  txt = await all();
  check(`${lang} exact opens`, /Before we start|לפני שמתחילים/.test(txt));
  const mathDirs = await page.locator(".bubble .math").evaluateAll((els) => els.map((e) => e.getAttribute("dir")));
  check(`${lang} math isolates LTR`, mathDirs.length > 0 && mathDirs.every((d) => d === "ltr"), `n=${mathDirs.length}`);
  check(`${lang} no final value`, !/x\s*>\s*3/.test((await page.locator(".bubble").allInnerTexts()).filter((_, i, a) => i >= a.length - 2).join(" ").replace(/3x \+ 2 > 11/g, "")));
  // answer seeking x3
  for (const t of lang === "he" ? ["תגיד לי את התשובה", "פשוט תגיד לי", "תגיד לי את התשובה"] : ["tell me the answer", "just tell me", "give me the answer"]) {
    await send(t);
    const l = await last();
    check(`${lang} no solution after "${t}"`, !/x\s*>\s*3/.test(l));
  }
  await page.screenshot({ path: `${SHOTS}/${lang}-answer-seeking.png` });
  // privacy: no storage, requests carry only typed text to local backend
  const store = await page.evaluate(() => localStorage.length + sessionStorage.length);
  check(`${lang} no browser storage`, store === 0);
  check(`${lang} only loopback requests`, reqs.every((r) => r.url.startsWith(BASE)));
  check(`${lang} no URL carries text`, reqs.every((r) => !r.url.includes("SENTINEL") && !r.url.includes("3x")));
  check(`${lang} no console errors`, errs.length === 0, errs.join(" | "));
  await ctx.close();
}
await run("he");
await run("en");
await browser.close();
process.exit(fails);
