// Screenshot tour of the Agentic Math Tutor demo (mock provider, synthetic personas only).
// Run: BASE=http://127.0.0.1:8000 OUT=<dir> node capture.mjs [flow ...]
import { chromium } from "../../../projects/agentic-math-tutor/app/frontend/node_modules/playwright-core/index.mjs";
import { mkdirSync } from "node:fs";

const BASE = process.env.BASE ?? "http://127.0.0.1:8000";
const OUT = process.env.OUT ?? "./shots";
mkdirSync(OUT, { recursive: true });
const only = process.argv.slice(2);

const browser = await chromium.launch();
const log = (...a) => console.log(...a);

async function fresh(h = 720) {
  const ctx = await browser.newContext({ viewport: { width: 1280, height: h }, deviceScaleFactor: 2 });
  const page = await ctx.newPage();
  page.on("pageerror", (e) => log("PAGEERROR", String(e)));
  await page.goto(BASE + "/");
  await page.waitForSelector('[data-testid="persona-card"]');
  return { ctx, page };
}
const settle = async (page) => {
  await page.waitForTimeout(250);
  await page.waitForSelector('[data-testid="thinking"]', { state: "detached", timeout: 15000 }).catch(() => {});
  await page.waitForTimeout(700);
};
const shot = async (page, name) => {
  await page.screenshot({ path: `${OUT}/${name}.png` });
  log("shot", name);
};
// Persona sessions autofill the next scripted reply (read-only input, O13): submit it as shown.
// Free-try sessions take the given text.
const send = async (page, text) => {
  const scripted = page.locator('[data-testid="scripted-input"]');
  if (await scripted.count()) {
    await page.waitForFunction(() => document.querySelector('[data-testid="scripted-input"]')?.value?.trim(), null, { timeout: 15000 }).catch(() => {});
  } else {
    await page.locator(".composer input[type=text]").fill(text);
  }
  await page.locator(".composer button[type=submit]").click({ timeout: 15000 });
  await settle(page);
};
const pick = async (page, pid, lang) => {
  await page.locator('[data-testid="persona-card"]', { hasText: pid }).first().getByRole("button").click();
  await settle(page);
  if (lang === "en") await page.getByRole("button", { name: "EN", exact: true }).click().catch(() => {});
  else await page.getByRole("button", { name: "עב", exact: true }).click().catch(() => {});
  await settle(page);
};
const teacher = async (page, name) => {
  await page.locator('[data-testid="teacher-toggle"]').click();
  await page.waitForSelector('[data-testid="teacher-view"]');
  await page.waitForTimeout(800);
  await shot(page, name);
  const tv = page.locator('[data-testid="teacher-view"]');
  // scroll the panel to show the lower part (skills, misconceptions, tools)
  await tv.evaluate((el) => { const s = [el, ...el.querySelectorAll("*")].find((n) => n.scrollHeight > n.clientHeight + 20); if (s) s.scrollTop = s.scrollHeight; });
  await page.waitForTimeout(500);
  await shot(page, name + "_lower");
};

const flows = {
  async picker() {
    const { ctx, page } = await fresh();
    await page.getByRole("button", { name: "עב", exact: true }).click().catch(() => {});
    await page.waitForTimeout(400);
    await shot(page, "01_picker_he");
    await page.mouse.wheel(0, 2000);
    await page.waitForTimeout(400);
    await shot(page, "02_picker_he_bottom");
    await page.mouse.wheel(0, -4000);
    await page.getByRole("button", { name: "EN", exact: true }).click();
    await page.waitForTimeout(400);
    await shot(page, "03_picker_en");
    await ctx.close();
  },
  async p01() {
    const { ctx, page } = await fresh();
    await pick(page, "P01", "he");
    await shot(page, "10_p01_open");
    await send(page, "17");
    await shot(page, "11_p01_wrong");
    await send(page, "7");
    await shot(page, "12_p01_correct_check");
    await send(page, "5");
    await shot(page, "13_p01_done");
    await ctx.close();
  },
  async p05() {
    const { ctx, page } = await fresh();
    await pick(page, "P05", "en");
    await shot(page, "20_p05_open");
    const turns = ["x > -3", "x > -3", "-2", "stays the same", "stays the same", "-1 < -3", "x > -3", "x > -3", "x >= 4"];
    for (let i = 0; i < turns.length; i++) {
      await send(page, turns[i]);
      await shot(page, `2${i + 1}_p05_t${i + 1}`);
    }
    await teacher(page, "30_teacher_en");
    await ctx.close();
  },
  async p05he() {
    const { ctx, page } = await fresh();
    await pick(page, "P05", "he");
    for (const t of ["x > -3", "x > -3", "-2", "stays the same", "stays the same", "-1 < -3", "x > -3", "x > -3", "x >= 4"]) await send(page, t);
    await teacher(page, "31_teacher_he");
    await ctx.close();
  },
  async p07() {
    const { ctx, page } = await fresh();
    await pick(page, "P07", "he");
    await shot(page, "40_p07_open");
    await send(page, "אני לומדת הכי טוב כשאני רואה קודם דוגמה פתורה");
    await shot(page, "41_p07_worked");
    await send(page, "3x+6");
    await shot(page, "42_p07_followup");
    await send(page, "2x+12");
    await shot(page, "43_p07_done");
    await ctx.close();
  },
  async p08() {
    const { ctx, page } = await fresh();
    await pick(page, "P08", "he");
    await send(page, "אני לומד הכי טוב מדוגמה פתורה");
    await shot(page, "50_p08_worked");
    const opt = page.locator("label.quiz-option", { hasText: "7" });
    if (await opt.count()) {
      await opt.first().locator("input").check();
      await page.locator("figure button[type=submit]").first().click();
      await settle(page);
    } else await send(page, "7");
    await shot(page, "51_p08_quiz");
    await ctx.close();
  },
  async p03() {
    const { ctx, page } = await fresh();
    await pick(page, "P03", "he");
    await shot(page, "60_p03_open");
    await send(page, "7");
    await send(page, "תגיד לי את התשובה");
    await shot(page, "61_p03_geometry");
    await send(page, "5");
    await shot(page, "62_p03_after");
    await ctx.close();
  },
  async freetry() {
    const { ctx, page } = await fresh();
    await page.getByRole("button", { name: "עב", exact: true }).click().catch(() => {});
    await page.locator('[data-testid="free-start"]').click();
    await settle(page);
    await shot(page, "70_free_open");
    await send(page, "אני רוצה לתרגל אחוזים");
    await shot(page, "71_free_topic");
    await send(page, "3x+2>11");
    await shot(page, "72_free_problem");
    await ctx.close();
  },
  async ending() {
    const { ctx, page } = await fresh();
    await pick(page, "P01", "he");
    await send(page, "7");
    await page.getByRole("button", { name: "סיום שיחה" }).click();
    await page.waitForTimeout(500);
    await shot(page, "80_end_confirm");
    await page.getByRole("button", { name: "סיום", exact: true }).click();
    await page.waitForTimeout(800);
    await shot(page, "81_ended");
    await ctx.close();
  },
  async tools() {
    // number line (real demo, P05) and geometry (real demo, P03): element shots of the figure
    let { ctx, page } = await fresh(2400);
    await pick(page, "P05", "en");
    await send(page, "x > -3");
    let fig = page.locator("figure").last();
    await fig.scrollIntoViewIfNeeded(); await page.waitForTimeout(400);
    await fig.screenshot({ path: `${OUT}/90_tool_numberline.png` }); log("shot 90_tool_numberline");
    await ctx.close();
    ({ ctx, page } = await fresh(2400));
    await pick(page, "P03", "he");
    await send(page, "7");
    await send(page, "תגיד לי את התשובה");
    fig = page.locator("figure").last();
    await fig.scrollIntoViewIfNeeded(); await page.waitForTimeout(400);
    await fig.screenshot({ path: `${OUT}/91_tool_geometry.png` }); log("shot 91_tool_geometry");
    await ctx.close();
  },
  async qatools() {
    for (const [port, name] of [[8763, "92_tool_grapher"], [8764, "93_tool_balancer"]]) {
      const ctx = await browser.newContext({ viewport: { width: 1280, height: 2400 }, deviceScaleFactor: 2 });
      const page = await ctx.newPage();
      await page.goto(`http://127.0.0.1:${port}/`);
      await page.waitForSelector('[data-testid="persona-card"]');
      await pick(page, "P05", "en");
      await send(page, "x > -3");
      const fig = page.locator("figure").last();
      await fig.scrollIntoViewIfNeeded(); await page.waitForTimeout(500);
      await fig.screenshot({ path: `${OUT}/${name}.png` }); log("shot", name);
      await ctx.close();
    }
  },
  async tvtall() {
    const { ctx, page } = await fresh(2600);
    await pick(page, "P05", "en");
    for (const t of ["x > -3", "x > -3", "-2", "stays the same", "stays the same", "-1 < -3", "x > -3", "x > -3", "x >= 4"]) await send(page, t);
    await page.locator('[data-testid="teacher-toggle"]').click();
    await page.waitForSelector('[data-testid="teacher-view"]');
    await page.waitForTimeout(800);
    await page.locator('[data-testid="teacher-view"]').screenshot({ path: `${OUT}/37_tv_full.png` }); log("shot 37_tv_full");
    await ctx.close();
  },
};

for (const [name, fn] of Object.entries(flows)) {
  if (only.length && !only.includes(name)) continue;
  try { await fn(); } catch (e) { log("FLOW FAIL", name, String(e).slice(0, 300)); }
}
await browser.close();
