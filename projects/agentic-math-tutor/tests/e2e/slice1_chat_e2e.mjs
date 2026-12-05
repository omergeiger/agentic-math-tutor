// Slice 1 QA e2e (real built SPA + real backend, mock provider). Synthetic sentinel text only.
// Updated in cycle 36 (D-S12-04): since slice 9 the app opens on the persona picker, so every session here starts with the free-try
// block ("free-start", grade 8 standard, Hebrew by default) instead of waiting for the old grade/track screen.
// Run: start `make demo`-equivalent server, then
//   BASE=http://127.0.0.1:8765 node tests/e2e/slice1_chat_e2e.mjs
// Uses playwright-core from app/frontend/node_modules (no new dependency). Exit code = number of failed checks.
import { chromium } from "../../app/frontend/node_modules/playwright-core/index.mjs";

const BASE = process.env.BASE ?? "http://127.0.0.1:8000";
const SENTINEL = "SENTINEL-דנה-כהן-0521234567-dana@example.test";
const results = [];
const check = (id, ok, note = "") => {
  results.push({ id, ok, note });
  console.log(`${ok ? "PASS" : "FAIL"} ${id}${note ? " - " + note : ""}`);
};

const startFree = async (pg) => {
  await pg.waitForSelector('[data-testid="free-start"]');
  await pg.locator('[data-testid="free-start"]').click();
  await pg.waitForSelector('[data-testid="grade-track"]');
  await pg.waitForSelector(".bubble");
};

const browser = await chromium.launch();
const ctx = await browser.newContext({ viewport: { width: 1280, height: 720 } });
const page = await ctx.newPage();
const requests = [];
const consoleMsgs = [];
const pageErrors = [];
let respHeaders = {};
page.on("request", (r) => requests.push({ url: r.url(), method: r.method(), headers: r.headers(), body: r.postData() }));
page.on("response", (r) => {
  if (r.url().includes("/turns") || r.url().endsWith("/api/sessions")) respHeaders[r.url().split("/api")[1]] = r.headers();
});
page.on("console", (m) => consoleMsgs.push(`${m.type()}: ${m.text()}`));
page.on("pageerror", (e) => pageErrors.push(String(e)));

await page.goto(BASE + "/");
await startFree(page);

// AC-16.1 / AC-17.1 initial Hebrew state
const root = await page.evaluate(() => ({ lang: document.documentElement.lang, dir: document.documentElement.dir }));
check("AC-17.1 root he/rtl", root.lang === "he" && root.dir === "rtl", JSON.stringify(root));
const vis = await page.evaluate(() => {
  const inView = (el) => {
    if (!el) return false;
    const r = el.getBoundingClientRect();
    return r.width > 0 && r.height > 0 && r.left >= 0 && r.top >= 0 && r.right <= innerWidth && r.bottom <= innerHeight;
  };
  const btns = [...document.querySelectorAll("button")];
  const byText = (t) => btns.find((b) => b.textContent.trim() === t);
  return {
    messages: inView(document.querySelector(".messages")),
    input: inView(document.querySelector('input[type="text"]')),
    send: inView(byText("שליחה")),
    end: inView(byText("סיום שיחה")),
    langSwitch: inView(document.querySelector(".lang-switch")),
    indicator: inView(document.querySelector('[data-testid="grade-track"]')),
    noPageScroll: document.documentElement.scrollHeight <= innerHeight,
    noVoiceControl: !document.body.textContent.includes("🎤") && !document.querySelector("[data-testid*=voice]"),
  };
});
check("AC-16.1 all controls visible at 1280x720 without scrolling", Object.values(vis).every(Boolean), JSON.stringify(vis));

const gt = await page.textContent('[data-testid="grade-track"]');
check("grade/track indicator Hebrew", /כיתה ח/.test(gt ?? "") && /רמה/.test(gt ?? ""), gt ?? "");
check("scripted badge visible (honest mock labeling)", (await page.locator('[data-testid="scripted-badge"]').count()) === 1);

// opening bubble DOM
const op = await page.evaluate(() => {
  const b = document.querySelector(".bubble");
  return { dir: b.getAttribute("dir"), lang: b.getAttribute("lang"), text: b.textContent, katexInIso: [...b.querySelectorAll(".katex")].every((k) => k.closest(".math, .math-display")?.getAttribute("dir") === "ltr") };
});
check("opening bubble dir=rtl lang=he, katex inside dir=ltr isolate", op.dir === "rtl" && op.lang === "he" && op.katexInIso, JSON.stringify({ dir: op.dir, lang: op.lang }));
// Updated for D-G44-01 (spec O-10): the free-try opening is the lobby welcome (freeTryWelcome), not the scripted persona opening.
check("opening bubble is the free-try lobby welcome (freeTryWelcome)", op.text.includes("כתבו נושא או תרגיל, או בחרו מהרשימה."));

// type student message with sentinel + math; preview
const input = page.locator('input[type="text"]');
await input.fill(`${SENTINEL} 3x+2>11, x>3`);
await page.waitForTimeout(100);
const prev = await page.evaluate(() => {
  const p = document.querySelector("[class*=preview]") ?? document.querySelector("[data-testid*=preview]");
  return p ? { has: true, katex: p.querySelectorAll(".katex").length, ltr: [...p.querySelectorAll(".katex")].every((k) => k.closest("[dir=ltr]")) } : { has: false };
});
check("AC-16.3 live preview renders KaTeX in LTR isolate", prev.has && prev.katex >= 1 && prev.ltr, JSON.stringify(prev));
await input.fill("x>3");
await page.getByRole("button", { name: "שליחה" }).click();
await page.waitForSelector('[data-testid="thinking"]', { timeout: 200 }).then(
  () => check("AC-16.4 thinking indicator within 200 ms", true),
  () => check("AC-16.4 thinking indicator within 200 ms", false, "not observed (mock delay may be too fast to see; see unit test)"),
);
await page.waitForFunction(() => document.querySelectorAll(".bubble").length >= 3 && !document.querySelector('[data-testid="thinking"]'));
// real-chat geometry: in any Hebrew tutor reply whose text ends with a formula followed by "?", the mark must sit left of the formula.
// (The reply text is the mock script's; since slice 2 not every reply has that shape, so this is applied where it occurs.)
const punct = await page.evaluate(() => {
  const res = [];
  for (const b of document.querySelectorAll(".bubble")) {
    const root = b.querySelector(".math-text");
    const last = root?.lastChild;
    const prev = last?.previousSibling;
    if (!last || last.nodeType !== 3 || !(prev instanceof HTMLElement) || !prev.classList.contains("math")) continue;
    if (!/^\s*\?\s*$/.test(last.textContent)) continue; // only the shape "...formula?" (the mark directly after the formula)
    const idx = last.textContent.lastIndexOf("?");
    const r = document.createRange(); r.setStart(last, idx); r.setEnd(last, idx + 1);
    const p = r.getBoundingClientRect(), f = prev.getBoundingClientRect();
    res.push({ left: p.right <= f.left + 1, sameLine: Math.abs(p.top - f.top) < 20 });
  }
  return res;
});
check("real chat: Hebrew sentence-final '?' after a formula lies left of it (every such reply)", punct.every((x) => x.left && x.sameLine), `${punct.length} replies of that shape`);
if (punct.length === 0) console.log("INFO no reply of the formula-then-? shape occurred in this mock sequence; geometry is covered by tests/spike (R1) and the slice 12/13 scripts");
// also exercise a sentinel-bearing turn
await input.fill(`${SENTINEL}`);
await page.getByRole("button", { name: "שליחה" }).click();
await page.waitForFunction(() => document.querySelectorAll(".bubble").length >= 5 && !document.querySelector('[data-testid="thinking"]'));

const bubbles = await page.evaluate(() =>
  [...document.querySelectorAll(".bubble")].map((b) => ({ dir: b.dir, lang: b.lang, katexOk: [...b.querySelectorAll(".katex")].every((k) => k.closest(".math,.math-display")?.dir === "ltr"), text: b.textContent })),
);
check("every bubble has dir+lang; all KaTeX isolated LTR", bubbles.every((b) => b.dir && b.lang && b.katexOk), `${bubbles.length} bubbles`);

// AC-16.5 no internals in DOM
const domText = await page.evaluate(() => document.body.innerText);
check("AC-16.5 no rung/signal/MC-/skill id in chat DOM", !/MC-|alg-8|rung|signal/i.test(domText));

// storage checks mid-session
const stor = await page.evaluate(async () => ({
  ls: localStorage.length, ss: sessionStorage.length, cookie: document.cookie,
  idb: indexedDB.databases ? (await indexedDB.databases()).length : -1,
  caches: (await caches.keys()).length,
  sw: (await navigator.serviceWorker.getRegistrations()).length,
  url: location.href, title: document.title,
}));
check("no local/session storage, cookie, IndexedDB, Cache API, service worker mid-session", stor.ls === 0 && stor.ss === 0 && stor.cookie === "" && stor.idb === 0 && stor.caches === 0 && stor.sw === 0, JSON.stringify(stor));
check("URL carries no session id or content", stor.url === BASE + "/");
check("no browser context cookies", (await ctx.cookies()).length === 0);

// Language switch AC-17.1/17.2
await page.getByRole("button", { name: "EN", exact: true }).click();
const r2 = await page.evaluate(() => ({ lang: document.documentElement.lang, dir: document.documentElement.dir, first: document.querySelector(".bubble").dir }));
check("AC-17.1 switch to EN: root en/ltr", r2.lang === "en" && r2.dir === "ltr", JSON.stringify(r2));
check("AC-17.2 existing Hebrew bubbles keep dir=rtl after switch", r2.first === "rtl");
await input.fill("x>3");
await page.getByRole("button", { name: "Send" }).click();
await page.waitForFunction(() => document.querySelectorAll(".bubble").length >= 7 && !document.querySelector('[data-testid="thinking"]'));
const last = await page.evaluate(() => { const b = [...document.querySelectorAll(".bubble")]; const l = b[b.length - 1]; return { dir: l.dir, lang: l.lang, txt: l.textContent }; });
check("new tutor bubble follows EN (ltr/en)", last.dir === "ltr" && last.lang === "en", JSON.stringify(last));
const disp = await page.evaluate(() => [...document.querySelectorAll(".math-display")].map((d) => d.dir));
check("every display-math block (if any) renders as dir=ltr", disp.every((d) => d === "ltr"), `math-display count ${disp.length}`);
await page.screenshot({ path: new URL("../reports/slice1-screenshots/chat-en-1280.png", import.meta.url).pathname });
await page.getByRole("button", { name: "עב" }).click();
await page.screenshot({ path: new URL("../reports/slice1-screenshots/chat-he-1280.png", import.meta.url).pathname });

// AC-16.8 AI disclosure notice in the free try, he and en, at 1280x720 (strings from the string table, never hardcoded here)
{
  const disc = () => page.evaluate(() => {
    const d = document.querySelector('[data-testid="ai-disclosure"]');
    const bar = document.querySelector("header, .top-bar, .topbar");
    const r = d?.getBoundingClientRect();
    const visible = !!r && r.width > 0 && r.height > 0 && r.top >= 0 && r.bottom <= innerHeight && r.right <= innerWidth;
    const below = !bar || !r || r.top >= bar.getBoundingClientRect().bottom - 1;
    return { visible, below, text: d?.textContent ?? "", dir: getComputedStyle(d ?? document.body).direction, scripted: !!document.querySelector('[data-testid="ai-disclosure-scripted"]') };
  });
  await page.getByRole("button", { name: "עב" }).click();
  const he = await disc();
  check("AC-16.8 he: AI disclosure visible under top bar, rtl, Hebrew, plus scripted note", he.visible && he.below && he.dir === "rtl" && /בינה מלאכותית/.test(he.text) && he.scripted, JSON.stringify(he));
  await page.getByRole("button", { name: "EN", exact: true }).click();
  const en = await disc();
  check("AC-16.8 en: AI disclosure visible under top bar, ltr, English, plus scripted note", en.visible && en.below && en.dir === "ltr" && /artificial intelligence/.test(en.text) && en.scripted, JSON.stringify(en));
  await page.getByRole("button", { name: "עב" }).click();
}

// responses: caching + headers
const th = Object.entries(respHeaders).find(([k]) => k.includes("/turns"))?.[1] ?? {};
check("turn response Cache-Control no-store", (th["cache-control"] ?? "").includes("no-store"), th["cache-control"] ?? "missing");
check("session create response Cache-Control no-store", (respHeaders["/sessions"]?.["cache-control"] ?? "").includes("no-store"), respHeaders["/sessions"]?.["cache-control"] ?? "missing");

// network: only origin, no cookies sent, no external hosts
const origin = new URL(BASE).origin;
const external = requests.filter((r) => !r.url.startsWith(origin) && !r.url.startsWith("data:") && !r.url.startsWith("blob:"));
check("no external network requests (no CDN, analytics, fonts)", external.length === 0, external.map((r) => r.url).join(","));
check("no cookie header on any request", requests.every((r) => !("cookie" in r.headers)));
const turnReqs = requests.filter((r) => r.url.includes("/turns"));
check("turn request bodies contain only {text,lang}", turnReqs.every((r) => Object.keys(JSON.parse(r.body)).sort().join() === "lang,text"));

// beforeunload (leave-page warning)
const bu = await page.evaluate(() => {
  const ev = new Event("beforeunload", { cancelable: true });
  window.dispatchEvent(ev);
  return { onbeforeunload: window.onbeforeunload === null, prevented: ev.defaultPrevented };
});
console.log(`INFO beforeunload handler: ${JSON.stringify(bu)} (no handler = no leave-page warning)`);
results.push({ id: "INFO leave-page warning", ok: true, note: bu.prevented ? "present" : "absent" });

// pagehide beacon: session ends server side
const sid = await page.evaluate(() => null);
const beaconReq = page.waitForRequest((r) => r.url().endsWith("/end"), { timeout: 2000 }).catch(() => null);
await page.evaluate(() => window.dispatchEvent(new Event("pagehide")));
const br = await beaconReq;
check("pagehide sends best-effort end request (ADR-0003)", !!br, br?.url().replace(/[0-9a-f]{32}/, "<sid>") ?? "none");
if (br) {
  await page.waitForTimeout(150);
  const gone = await page.request.post(br.url().replace(/\/end$/, "/turns"), { data: { text: "x", lang: "en" } });
  check("session unusable after pagehide end (410)", gone.status() === 410, String(gone.status()));
}

// end-session flow on a fresh load
await page.goto(BASE + "/");
await startFree(page);
await input.fill("x>3");
await page.getByRole("button", { name: "שליחה" }).click();
await page.waitForFunction(() => document.querySelectorAll(".bubble").length >= 3 && !document.querySelector('[data-testid="thinking"]'));
const sidReq = requests.filter((r) => r.url.includes("/turns")).pop();
await page.getByRole("button", { name: "סיום שיחה" }).click();
check("end confirm dialog shown", (await page.locator('[role="dialog"]').count()) === 1);
await page.locator('[role="dialog"]').getByRole("button", { name: "סיום" }).click();
await page.waitForSelector('[data-testid="ended"]');
const after = await page.evaluate(() => ({ bubbles: document.querySelectorAll(".bubble").length, text: document.body.innerText }));
check("AC-16.6 ended: no bubbles in DOM, confirmation says nothing kept", after.bubbles === 0 && after.text.includes("שום מידע לא נשמר"), after.text.replace(/\s+/g, " ").slice(0, 80));
const endedSid = requests.filter((r) => r.url.includes("/turns")).pop()?.url;
const r410 = await page.request.post(endedSid, { data: { text: "x", lang: "he" } });
check("ended session gone on server (410)", r410.status() === 410, String(r410.status()));
await page.getByRole("button", { name: "שיחה חדשה" }).click(); // "new conversation" restarts the free session directly (slice 9)
await page.waitForSelector(".bubble");
const sids = [...new Set(requests.map((r) => r.url.match(/sessions\/([0-9a-f]{32})/)?.[1]).filter(Boolean))];
check("new session gets a different random id", sids.length >= 2 && new Set(sids).size === sids.length, `${sids.length} distinct ids seen`);

// narrow viewport
await page.setViewportSize({ width: 360, height: 640 });
await page.waitForTimeout(100);
const nar = await page.evaluate(() => ({ over: document.documentElement.scrollWidth > innerWidth }));
check("360px: no horizontal page overflow in chat", !nar.over);
await page.screenshot({ path: new URL("../reports/slice1-screenshots/chat-he-360.png", import.meta.url).pathname });

// console / errors
const bad = consoleMsgs.filter((m) => /^(error|warning)/.test(m));
check("no console errors/warnings", bad.length === 0, bad.join(" | "));
check("no page errors", pageErrors.length === 0, pageErrors.join(" | "));
check("sentinel text never echoed in console", !consoleMsgs.some((m) => m.includes("SENTINEL")));

await browser.close();
const failed = results.filter((r) => !r.ok).length;
console.log(`\n${results.length - failed}/${results.length} passed`);
process.exit(failed);
