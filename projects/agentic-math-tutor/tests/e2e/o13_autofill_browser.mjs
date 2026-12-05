// O13 demo autofill e2e: P01, P05 and P08 walked to the scripted end in EN and HE by pressing send (and the quiz check) only.
// Checks the deliberate-mistake cue (P05 turns 1-2 yes, correct turns no), that the cue never reaches the transcript or the
// server, that the text box and artifacts are locked in persona sessions and that free practice stays editable.
// Run: BASE=http://127.0.0.1:8780 node tests/e2e/o13_autofill_browser.mjs   (server: tests/e2e/o13_autofill_server.py)
// Synthetic personas only. Exit code = number of failed checks.
import { chromium } from "../../app/frontend/node_modules/playwright-core/index.mjs";

const BASE = process.env.BASE ?? "http://127.0.0.1:8780";
let fails = 0;
const check = (id, ok, note = "") => {
  if (!ok) fails++;
  console.log(`${ok ? "PASS" : "FAIL"} ${id}${note ? " - " + note : ""}`);
};
const CUE = { en: "deliberate mistake", he: "טעות מכוונת" };
const SEND = { en: "Send", he: "שליחה" };
// per persona: number of scripted turns and which of them are deliberate mistakes (personas.yaml)
const PLAN = {
  P01: { name: "Maya", turns: 3, mistakes: [true, false, false], first: { en: "17", he: "17" } },
  P05: { name: "Omar", turns: 9, mistakes: [true, true, false, true, true, true, true, true, false], first: { en: "x > -3", he: "x > -3" } },
  P08: { name: "Yonatan", turns: 4, mistakes: [false, true, true, false], first: { en: "I learn best when I first see a solved example", he: "אני לומד הכי טוב כשאני רואה קודם דוגמה פתורה" } },
};
const browser = await chromium.launch();
const composer = (page) => page.locator('[data-testid="scripted-input"]');

async function waitReady(page) {
  await page.waitForFunction(() => !document.querySelector('[data-testid="thinking"]'), null, { timeout: 8000 });
  await page.waitForFunction(() => { const i = document.querySelector('[data-testid="scripted-input"]'); return i && i.value !== ""; }, null, { timeout: 8000 });
}

async function walk(pid, lang) {
  const plan = PLAN[pid];
  const T = (s) => `${pid} ${lang} ${s}`;
  const ctx = await browser.newContext({ viewport: { width: 1280, height: 800 } });
  const page = await ctx.newPage();
  const posts = [], gets = [], errs = [];
  page.on("request", (r) => { if (r.method() === "POST") posts.push({ url: r.url(), body: r.postData() }); else gets.push(r.url()); });
  page.on("pageerror", (e) => errs.push(String(e)));
  await page.goto(BASE + "/");
  await page.waitForSelector('[data-testid="persona-card"]');
  await page.locator('[data-testid="persona-card"]', { hasText: plan.name }).first().getByRole("button").click();
  await page.waitForSelector(".bubble");
  await page.getByRole("button", { name: lang === "en" ? "EN" : "עב", exact: true }).click();
  await page.waitForFunction((v) => document.querySelector('[data-testid="scripted-input"]')?.value === v, plan.first[lang], { timeout: 8000 }); // the reply follows the language switch
  const cueSeen = [], values = [];
  let lockedArtifacts = 0, quizPre = [];
  for (let n = 1; n <= plan.turns; n++) {
    await waitReady(page);
    const info = await composer(page).evaluate((i) => ({ v: i.value, ro: i.readOnly, dis: i.disabled }));
    values.push(info.v);
    if (n === 1) check(T("turn 1 reply pre-filled in the UI language"), info.v === plan.first[lang], info.v);
    check(T(`turn ${n} text box read-only`), info.ro && !info.dis);
    await composer(page).focus();
    await page.keyboard.type("zzz");
    check(T(`turn ${n} typing changes nothing`), (await composer(page).inputValue()) === info.v);
    const cue = page.locator('[data-testid="mistake-cue"]');
    const shown = (await cue.count()) === 1;
    cueSeen.push(shown);
    if (shown) {
      check(T(`turn ${n} cue label`), (await cue.innerText()).includes(CUE[lang]), await cue.innerText());
      check(T(`turn ${n} cue tooltip names the misconception`), ((await cue.getAttribute("title")) ?? "").length > 10, await cue.getAttribute("title"));
    }
    lockedArtifacts = Math.max(lockedArtifacts, await page.locator('[data-testid="artifact-locked"]').count());
    // a quiz answered by this reply: pre-selected, locked, only Check is pressed; Send waits for it
    const fig = page.locator("figure.quick-quiz").last();
    const pending = (await fig.count()) > 0 && (await fig.locator('[data-testid="quiz-feedback"]').innerText()).trim() === "";
    if (pending) {
      const st = await fig.evaluate((el) => ({
        radios: [...el.querySelectorAll("input[type=radio]")].map((r) => ({ c: r.checked, d: r.disabled })),
        text: [...el.querySelectorAll("input[type=text]")].map((t) => ({ v: t.value, ro: t.readOnly })),
        check: !el.querySelector("button[type=submit]").disabled,
      }));
      const okMc = st.radios.length > 0 && st.radios.filter((r) => r.c).length === 1 && st.radios.every((r) => r.d);
      const okTx = st.text.length > 0 && st.text.every((t) => t.ro && t.v === info.v);
      check(T(`turn ${n} quiz answer pre-selected and locked`), (okMc || okTx) && st.check, JSON.stringify(st));
      check(T(`turn ${n} send waits for the quiz check`), await page.getByRole("button", { name: SEND[lang], exact: true }).isDisabled());
      quizPre.push(n);
      await fig.locator("button[type=submit]").click();
      await fig.locator('[data-testid="quiz-feedback"]:not(:empty)').waitFor();
    }
    await page.getByRole("button", { name: SEND[lang], exact: true }).click();
    await page.waitForFunction((k) => document.querySelectorAll(".bubble").length > k, 0);
    if (n < plan.turns) await page.waitForFunction(() => !document.querySelector('[data-testid="thinking"]'));
  }
  await page.waitForFunction(() => !document.querySelector('[data-testid="thinking"]'));
  await page.waitForTimeout(600);
  const end = await composer(page).evaluate((i) => ({ v: i.value, dis: i.disabled }));
  check(T("script end: text box empty and disabled"), end.v === "" && end.dis, JSON.stringify(end));
  check(T("script end: send disabled"), await page.getByRole("button", { name: SEND[lang], exact: true }).isDisabled());
  check(T("mistake cue pattern per turn"), JSON.stringify(cueSeen) === JSON.stringify(plan.mistakes), JSON.stringify(cueSeen));
  if (pid === "P05") {
    check(T("cue on turns 1-2, not on correct turns 3 and 9"), cueSeen[0] && cueSeen[1] && !cueSeen[2] && !cueSeen[8]);
    check(T("word answer in the UI language (turn 4)"), values[3] === (lang === "he" ? "נשאר אותו דבר" : "stays the same"), values[3]);
    check(T("math-only answers unchanged (turn 1, 9)"), values[0] === "x > -3" && values[8] === "x >= 4", values.join("|"));
    check(T("artifact locked (inert) in the persona session"), lockedArtifacts > 0, String(lockedArtifacts));
  }
  if (pid === "P08") check(T("quiz turns 2 and 3 were pre-selected"), JSON.stringify(quizPre) === "[2,3]", JSON.stringify(quizPre));
  // the cue never enters the transcript, the tutor input or any request
  const body = (await page.locator(".messages").innerText()).toString();
  check(T("transcript has no cue or misconception name"), !body.includes(CUE.en) && !body.includes(CUE.he) && !/Not reversing|אי היפוך/.test(body));
  const turnPosts = posts.filter((p) => p.url.includes("/turns"));
  check(T("turn bodies hold only text and lang"), turnPosts.length === plan.turns && turnPosts.every((p) => Object.keys(JSON.parse(p.body)).sort().join() === "lang,text"));
  check(T("no cue or misconception text in any request"), posts.every((p) => !/mistake|Not reversing|מכוונת|misconception/i.test((p.body ?? "") + p.url)) && gets.every((u) => !/mistake|misconception/i.test(u)));
  check(T("only the allowed navigation stays active"), !(await page.locator('[data-testid="teacher-toggle"]').isDisabled()) && !(await page.getByRole("button", { name: /End conversation|סיום/ }).isDisabled()));
  check(T("no page errors"), errs.length === 0, errs.join("|"));
  await ctx.close();
}

async function free(lang) {
  const T = (s) => `free ${lang} ${s}`;
  const ctx = await browser.newContext({ viewport: { width: 1280, height: 800 } });
  const page = await ctx.newPage();
  await page.goto(BASE + "/");
  await page.waitForSelector('[data-testid="free-start"]');
  await page.locator('input[name="free-lang"]').nth(lang === "he" ? 0 : 1).check();
  await page.locator('[data-testid="free-start"]').click();
  await page.waitForSelector(".bubble");
  const box = page.getByRole("textbox");
  check(T("text box editable, not read-only"), await box.isEditable());
  await box.fill("abc");
  check(T("typing works"), (await box.inputValue()) === "abc");
  check(T("no cue, no locked artifacts"), (await page.locator('[data-testid="mistake-cue"]').count()) === 0 && (await page.locator('[data-testid="artifact-locked"]').count()) === 0);
  check(T("send enabled"), await page.getByRole("button", { name: SEND[lang], exact: true }).isEnabled());
  await ctx.close();
}

for (const lang of ["en", "he"]) {
  for (const pid of ["P01", "P05", "P08"]) await walk(pid, lang);
  await free(lang);
}
await browser.close();
console.log("failed:", fails);
process.exit(fails);
