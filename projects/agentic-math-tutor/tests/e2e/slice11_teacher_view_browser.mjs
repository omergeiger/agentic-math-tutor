// Slice 11 gate: full teacher view in the built SPA against the live mock backend. P05, P07, P08 in he (RTL) and en (LTR), 1280x720.
// Run: BASE=http://127.0.0.1:8741 SHOTS=<dir> node tests/e2e/slice11_teacher_view_browser.mjs
// Synthetic personas only; sentinel text stands in for student content. Exit code = number of failed checks.
import { chromium } from "../../app/frontend/node_modules/playwright-core/index.mjs";
import fs from "node:fs";

const BASE = process.env.BASE ?? "http://127.0.0.1:8741";
const SHOTS = process.env.SHOTS ?? "/tmp/amt_s11_shots";
fs.mkdirSync(SHOTS, { recursive: true });
let fails = 0;
const check = (id, ok, note = "") => {
  if (!ok) fails++;
  console.log(`${ok ? "PASS" : "FAIL"} ${id}${note ? " - " + note : ""}`);
};
const info = (id, note) => console.log(`INFO ${id} - ${note}`);
const SENT = "SENTINEL-דנה-0521234567";
const EXPECT = {
  P05: { turns: 9, types: ["problem_start", "misconception", "escalation", "escalation", "stepping_stone", "escalation", "de_escalation", "problem_closed", "de_escalation", "check_question"], mc: 1, badge: false },
  P07: { turns: 3, types: ["problem_start", "preference", "mode_switch", "example_shown", "followup", "example_shown", "followup"], mc: 0, badge: true },
  P08: { turns: 4, types: ["problem_start", "preference", "mode_switch", "example_shown", "misconception", "followup", "example_shown", "escalation", "followup", "mode_return", "problem_closed", "problem_start"], mc: 1, badge: false },
};
// things that must never be on screen in the teacher view (spec section 0: no rung numbers, signal ids, event names, feelings, scores)
const FORBIDDEN_ON_SCREEN = /wrong_streak|long_pause|negative_reply|help_request|followup_fail|unaided_correct_step|full_solution_shown|check_wrong_first_answer|rung_transition|problem_started|artifact_event|frustrat|gave up|lazy|\bweak\b|%|\brung\b|undefined|\[object|\{[a-z]+\}|reason_|supportLevel_|outcome[A-Z]/i;
const browser = await chromium.launch();

async function run(pid, lang) {
  const ex = EXPECT[pid];
  const T = (s) => `${pid} ${lang} ${s}`;
  const ctx = await browser.newContext({ viewport: { width: 1280, height: 720 } });
  const page = await ctx.newPage();
  const reqs = [], consoleMsgs = [], errs = [], resps = [];
  page.on("request", (r) => reqs.push({ url: r.url(), method: r.method(), body: r.postData() }));
  page.on("response", async (r) => { if (r.url().includes("/teacher-view")) resps.push({ status: r.status(), cc: r.headers()["cache-control"], body: await r.text().catch(() => "") }); });
  page.on("console", (m) => consoleMsgs.push(`${m.type()}: ${m.text()}`));
  page.on("pageerror", (e) => errs.push(String(e)));
  await page.goto(BASE + "/");
  await page.waitForSelector('[data-testid="persona-card"]');
  await page.locator('[data-testid="persona-card"]', { hasText: pid }).first().getByRole("button").click();
  await page.waitForSelector(".bubble");
  if (lang === "en") await page.getByRole("button", { name: "EN", exact: true }).click();
  else await page.getByRole("button", { name: "עב", exact: true }).click().catch(() => {});
  const send = async (text) => {
    await page.locator(".composer input[type=text]").fill(text);
    await page.locator(".composer button[type=submit]").click();
    await page.waitForFunction(() => !document.querySelector('[data-testid="thinking"]'), null, { timeout: 8000 });
  };
  await page.locator('[data-testid="teacher-toggle"]').click();
  await page.waitForSelector('[data-testid="teacher-view"]');
  const viewText = () => page.locator('[data-testid="teacher-view"]').innerText();
  for (let i = 1; i <= ex.turns; i++) {
    await send(i === 1 ? SENT : "x");
    if (i === 2 && pid === "P05") {
      await page.waitForSelector('[data-testid="teacher-notice"]');
      check(T("mid-session (turn 2) shows the in-progress notice only"), (await page.locator('[data-testid="path-row"]').count()) === 0);
    }
  }
  await page.waitForSelector('[data-testid="path-row"]', { timeout: 8000 });
  await page.waitForTimeout(300);
  const dir = lang === "he" ? "rtl" : "ltr";
  const pv = await page.locator('[data-testid="teacher-view"]').evaluate((e) => ({ dir: e.dir, lang: e.lang, sw: e.scrollWidth, cw: e.clientWidth, w: e.getBoundingClientRect().width }));
  check(T("panel dir/lang"), pv.dir === dir && pv.lang === lang, `${pv.dir}/${pv.lang}`);
  check(T("panel has no horizontal overflow"), pv.sw <= pv.cw + 1, `${pv.sw}/${pv.cw}`);
  const comp = await page.locator(".composer").evaluate((e) => e.getBoundingClientRect().width);
  check(T("chat not squeezed: composer >= 600px and panel <= 40% of the viewport"), comp >= 600 && pv.w <= 512 + 1, `composer=${Math.round(comp)} panel=${Math.round(pv.w)}`);
  check(T("page has no horizontal scroll"), await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth));
  const lastBubbleVisible = await page.locator(".bubble").last().evaluate((b) => { const r = b.getBoundingClientRect(); return r.bottom <= innerHeight + 1 && r.width > 100; });
  check(T("last chat bubble readable beside the panel"), lastBubbleVisible);
  // header
  const head = await page.locator(".tv-head").innerText();
  check(T("header shows persona code and the synthetic mark"), head.includes(pid) && (lang === "he" ? /דוגמה|מדומ/.test(head) : /demo|synthetic/i.test(head)), head.replace(/\n/g, " | "));
  check(T("status completed after the script"), (await page.locator('[data-testid="tv-status"]').innerText()).length > 0 && (await page.locator('[data-testid="in-progress-header"]').count()) === 0);
  check(T("worked-example badge matches persona"), (await page.locator('[data-testid="worked-example-badge"]').count()) === (ex.badge ? 1 : 0));
  // regions
  check(T("region S summary row present with a source badge and footnote"), (await page.locator('[data-testid="summary-row"]').count()) === 1 && (await page.locator('[data-testid="source-badge"]').count()) === 1 && (await page.locator('[data-testid="source-footnote"]').count()) === 1);
  check(T("region M misconception entries"), (await page.locator('[data-testid="mc-entry"]').count()) === ex.mc, String(await page.locator('[data-testid="mc-entry"]').count()));
  const types = await page.locator('[data-testid="path-row"]').evaluateAll((rs) => rs.map((r) => r.getAttribute("data-row-type")));
  check(T("teaching path row types in order"), JSON.stringify(types) === JSON.stringify(ex.types), types.join(","));
  const rows = await page.locator('[data-testid="path-row"]').allInnerTexts();
  const nums = await page.locator('[data-testid="path-row"] td:first-child').allInnerTexts();
  check(T("row numbers are 1..n"), nums.every((n, i) => n.trim() === String(i + 1)));
  // text hygiene
  const txt = await viewText();
  check(T("no rung numbers, signal ids, event names, feelings, scores or unresolved keys on screen"), !FORBIDDEN_ON_SCREEN.test(txt), (txt.match(FORBIDDEN_ON_SCREEN) ?? [""])[0]);
  check(T("no partial label"), !txt.includes(lang === "he" ? "חלקי" : "Partial"));
  check(T("no sentinel or student text in the panel"), !txt.includes("SENTINEL") && !txt.includes("0521234567"));
  const bdis = await page.locator('[data-testid="teacher-view"] bdi').evaluateAll((els) => els.map((e) => ({ dir: e.dir, t: e.textContent })));
  if (lang === "he") {
    const idText = bdis.map((b) => b.t ?? "").join(" ");
    const latinWords = (txt.replace(idText, "").match(/[A-Za-z]{3,}/g) ?? []).filter((w) => !idText.includes(w) && w !== "English");
    check(T("Hebrew panel has no stray English words (IDs excluded)"), latinWords.length === 0, latinWords.join(","));
  }
  // IDs isolated LTR
  check(T("every ID/number in a bdi dir=ltr"), bdis.length > 0 && bdis.every((b) => b.dir === "ltr"), bdis.length + " bdi");
  if (ex.mc) {
    const mcBdi = bdis.filter((b) => /^MC-/.test(b.t ?? ""));
    check(T("misconception ID isolated LTR"), mcBdi.length >= 1);
  }
  // known gaps (reported, not counted)
  if (pid === "P05") {
    const stone = rows[types.indexOf("stepping_stone")];
    info(T("stepping-stone row text (gap: no outcome shown for 'unresolved')"), stone.replace(/\s+/g, " "));
  }
  info(T("rows"), rows.map((r) => r.replace(/\s+/g, " ")).join(" || "));
  await page.screenshot({ path: `${SHOTS}/${pid}-${lang}-teacher.png` });
  // privacy on the wire
  const origin = new URL(BASE).origin;
  check(T("only same-origin requests"), reqs.every((r) => r.url.startsWith(origin) || /^(data|blob):/.test(r.url)));
  const tv = reqs.filter((r) => r.url.includes("/teacher-view"));
  check(T("teacher-view requests are GET with only ?lang, no body, no content"), tv.length >= 1 && tv.every((r) => r.method === "GET" && !r.body && /^[^?]*(\?lang=(he|en))?$/.test(r.url) && !decodeURIComponent(r.url).includes("SENTINEL")), tv.map((r) => r.url.replace(BASE, "")).slice(0, 2).join(","));
  check(T("teacher-view responses 200, no-store, no content/ids/clock"), resps.length >= 1 && resps.every((r) => r.status === 200 && r.cc === "no-store" && !r.body.includes("SENTINEL") && !/session_id|timestamp|"ts"|\d{4}-\d{2}-\d{2}T|"text"|answer|"value"|option/i.test(r.body)), resps.map((r) => `${r.status}/${r.cc}`).slice(0, 2).join(","));
  const store = await page.evaluate(async () => ({ ls: localStorage.length, ss: sessionStorage.length, ck: document.cookie, idb: indexedDB.databases ? (await indexedDB.databases()).length : 0 }));
  check(T("no local/session storage, cookies or IndexedDB"), store.ls === 0 && store.ss === 0 && store.ck === "" && store.idb === 0, JSON.stringify(store));
  check(T("console clean of student text and errors"), errs.length === 0 && !consoleMsgs.some((m) => m.includes("SENTINEL") || m.startsWith("error")), consoleMsgs.concat(errs).join(" | "));
  // end of session: confirm dialog, then the view is gone and the endpoint answers 410 (AC-19.6)
  const sid = tv[0].url.match(/sessions\/([0-9a-f]+)\//)[1];
  await page.getByRole("button", { name: lang === "he" ? "סיום שיחה" : "End conversation" }).click();
  await page.locator('[role="dialog"] button.primary').click();
  await page.waitForTimeout(500);
  check(T("after End no teacher view and no session data in the DOM"), (await page.locator('[data-testid="teacher-view"]').count()) === 0 && (await page.locator('[data-testid="path-row"]').count()) === 0 && !(await page.locator("body").innerText()).includes("MC-"));
  const gone = await page.evaluate(async (id) => (await fetch(`/api/sessions/${id}/teacher-view`)).status, sid);
  check(T("ended session: /teacher-view returns 410"), gone === 410, String(gone));
  await ctx.close();
}
for (const pid of ["P05", "P07", "P08"]) for (const lang of ["he", "en"]) await run(pid, lang);
await browser.close();
console.log("failed:", fails);
process.exit(fails);
