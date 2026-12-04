// Slice 10 G8 real-browser check: P08 quick-quiz steps in the built SPA against the live mock backend, he and en, 1280x720.
// Run: BASE=http://127.0.0.1:8731 SHOTS=<dir> node tests/e2e/slice10_g8_browser.mjs   (playwright-core from app/frontend/node_modules)
// Synthetic persona only. Exit code = number of failed checks.
import { chromium } from "../../app/frontend/node_modules/playwright-core/index.mjs";
import fs from "node:fs";

const BASE = process.env.BASE ?? "http://127.0.0.1:8731";
const SHOTS = process.env.SHOTS ?? "/tmp/amt_g8_shots";
fs.mkdirSync(SHOTS, { recursive: true });
let fails = 0;
const check = (id, ok, note = "") => {
  if (!ok) fails++;
  console.log(`${ok ? "PASS" : "FAIL"} ${id}${note ? " - " + note : ""}`);
};
const browser = await chromium.launch();

async function run(lang) {
  const ctx = await browser.newContext({ viewport: { width: 1280, height: 720 } });
  const page = await ctx.newPage();
  const reqs = [], consoleMsgs = [], errs = [];
  page.on("request", (r) => reqs.push({ url: r.url(), method: r.method(), body: r.postData() }));
  page.on("console", (m) => consoleMsgs.push(`${m.type()}: ${m.text()}`));
  page.on("pageerror", (e) => errs.push(String(e)));
  const T = (s) => `${lang} ${s}`;
  const SENT = "SENTINEL-דנה-0521234567";
  await page.goto(BASE + "/");
  await page.waitForSelector('[data-testid="persona-card"]');
  await page.getByRole("button", { name: /Yonatan/ }).click();
  await page.waitForSelector(".bubble");
  if (lang === "en") await page.getByRole("button", { name: "EN", exact: true }).click();
  const send = async (text) => {
    await page.locator(".composer input[type=text]").fill(text);
    await page.locator(".composer button[type=submit]").click();
    await page.waitForFunction(() => !document.querySelector('[data-testid="thinking"]'), null, { timeout: 8000 });
  };
  // step 1
  await send(SENT);
  await page.waitForSelector("figure");
  const fig = page.locator("figure").first();
  const info = await fig.evaluate((el) => ({
    dir: getComputedStyle(el).direction, lang: el.closest("[lang]")?.lang, radios: el.querySelectorAll('input[type=radio]').length,
    katex: el.querySelectorAll(".katex").length, box: JSON.parse(JSON.stringify(el.getBoundingClientRect())),
    text: el.innerText,
  }));
  check(T("step1 quiz mounted as MC with 3 radios"), info.radios === 3, `radios=${info.radios}`);
  check(T("step1 quiz direction"), info.dir === (lang === "he" ? "rtl" : "ltr"), info.dir);
  check(T("step1 math rendered by KaTeX"), info.katex >= 3, `katex=${info.katex}`);
  const tutorBubbles = await page.locator(".bubble").allInnerTexts();
  const dupStem = tutorBubbles.filter((t) => /9 \+ 16|9 \+ 16/.test(t) && !/36/.test(t)).length;
  check(T("step1 check question appears once (quiz replaced the text bubble)"), dupStem === 0, `bubbles with bare stem=${dupStem}`);
  const inView = await fig.evaluate((el) => { el.scrollIntoView(); const r = el.getBoundingClientRect(); return r.left >= 0 && r.right <= innerWidth && r.bottom <= innerHeight + 1; });
  check(T("step1 quiz fits in 1280x720 without horizontal overflow"), inView);
  const noHScroll = await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth);
  check(T("no horizontal page scroll"), noHScroll);
  await page.screenshot({ path: `${SHOTS}/${lang}-1-quiz-mc.png` });
  // pick the wrong distractor (7), check
  await fig.locator("label.quiz-option", { hasText: "7" }).locator("input").check();
  await fig.locator("button[type=submit]").click();
  await fig.locator('[data-testid="quiz-feedback"]:not(:empty)').waitFor();
  const fb1 = await fig.locator('[data-testid="quiz-feedback"]').innerText();
  check(T("step1 verdict shown"), /✗/.test(fb1), fb1);
  const locked = await fig.evaluate((el) => [...el.querySelectorAll("input")].every((i) => i.disabled) && el.querySelector("button[type=submit]").disabled);
  check(T("step1 quiz locked after first verdict (chat mode)"), locked);
  const noLeak = !/5\b.*(correct|נכון)/i.test(fb1) && !fb1.includes("15");
  check(T("step1 feedback does not reveal the answer"), noLeak, fb1);
  // teacher view
  await page.locator('[data-testid="teacher-toggle"]').click();
  await page.waitForSelector('[data-testid="teacher-row"]');
  const rows1 = await page.locator('[data-testid="teacher-row"]').allInnerTexts();
  check(T("teacher view shows 1 coded row"), rows1.length === 1 && rows1[0].includes(lang === "he" ? "שאלה קצרה" : "Quick question") && rows1[0].includes(lang === "he" ? "שגוי" : "Wrong"), JSON.stringify(rows1));
  const tdir = await page.locator('[data-testid="teacher-rows"]').evaluate((e) => [e.dir, e.lang]);
  check(T("teacher rows panel dir/lang"), tdir[0] === (lang === "he" ? "rtl" : "ltr") && tdir[1] === lang, tdir.join("/"));
  const tallText = await page.locator('[data-testid="teacher-rows"]').innerText();
  check(T("teacher rows carry no answer text or option"), !/\b7\b|\b5\b|21/.test(tallText), tallText.replace(/\n/g, " | "));
  await page.screenshot({ path: `${SHOTS}/${lang}-2-teacher-after-step1.png` });
  // step 2
  await send(SENT + " b");
  await page.waitForFunction(() => document.querySelectorAll("figure").length === 2);
  const fig2 = page.locator("figure").nth(1);
  const sa = await fig2.evaluate((el) => ({ txt: el.querySelectorAll('input[type=text]').length, dir: el.querySelector('input[type=text]')?.dir }));
  check(T("step2 short-answer input present, LTR"), sa.txt === 1 && sa.dir === "ltr", JSON.stringify(sa));
  await fig2.locator("input[type=text]").fill("21");
  await fig2.locator("button[type=submit]").click();
  await fig2.locator('[data-testid="quiz-feedback"]:not(:empty)').waitFor();
  const fb2 = await fig2.locator('[data-testid="quiz-feedback"]').innerText();
  check(T("step2 verdict shown, no answer revealed"), /✗/.test(fb2) && !fb2.includes("15"), fb2);
  await page.screenshot({ path: `${SHOTS}/${lang}-3-quiz-short-answer.png` });
  await page.waitForFunction(() => document.querySelectorAll('[data-testid="teacher-row"]').length === 2, null, { timeout: 5000 }).catch(() => {});
  const rows2 = await page.locator('[data-testid="teacher-row"]').allInnerTexts();
  check(T("teacher view refreshed to 2 rows after the answer"), rows2.length === 2, JSON.stringify(rows2));
  // steps 3 and 4
  await send("a"); await send("b");
  const finalBubbles = await page.locator(".bubble").allInnerTexts();
  check(T("no bubble states the 15 as a final answer before the student does"), !finalBubbles.some((t) => /=\s*15\b/.test(t) && !/Correct|נכון/.test(t)));
  await page.screenshot({ path: `${SHOTS}/${lang}-4-end-of-script.png` });
  // privacy in the browser
  const origin = new URL(BASE).origin;
  check(T("only same-origin requests (no third party)"), reqs.every((r) => r.url.startsWith(origin) || r.url.startsWith("data:") || r.url.startsWith("blob:")), reqs.filter((r) => !r.url.startsWith(origin)).map((r) => r.url).join(","));
  const ans = reqs.filter((r) => r.url.includes("/answer"));
  check(T("two answer calls, bodies are only kind plus option_id or answer"), ans.length === 2 && ans.every((r) => { const k = Object.keys(JSON.parse(r.body)); return k.every((x) => ["kind", "option_id", "answer"].includes(x)); }), ans.map((r) => r.body).join(" "));
  check(T("no content in URLs"), reqs.every((r) => !decodeURIComponent(r.url).includes("SENTINEL") && !/[?&]answer=/.test(r.url) && !/\/answers?\/21/.test(r.url)),
    reqs.filter((r) => decodeURIComponent(r.url).includes("SENTINEL")).map((r) => r.url).join(","));
  const store = await page.evaluate(() => ({ ls: localStorage.length, ss: sessionStorage.length, ck: document.cookie, idb: indexedDB.databases ? null : null }));
  check(T("no local/session storage or cookies"), store.ls === 0 && store.ss === 0 && store.ck === "", JSON.stringify(store));
  const idb = await page.evaluate(async () => (indexedDB.databases ? (await indexedDB.databases()).length : 0));
  check(T("no IndexedDB databases"), idb === 0, String(idb));
  check(T("console clean of student text and errors"), errs.length === 0 && !consoleMsgs.some((m) => m.includes("SENTINEL") || m.includes("21") || m.startsWith("error")), consoleMsgs.concat(errs).join(" | "));
  await ctx.close();
}
await run("he");
await run("en");
await browser.close();
console.log("failed:", fails);
process.exit(fails);
