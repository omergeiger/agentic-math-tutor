// Hebrew screenshot run for the teachers' deck. Run: OUT=shots_he node capture_he.mjs [flow ...]
import { chromium } from "../../../projects/agentic-math-tutor/app/frontend/node_modules/playwright-core/index.mjs";
import { mkdirSync } from "node:fs";

const OUT = process.env.OUT ?? "./shots_he";
mkdirSync(OUT, { recursive: true });
const only = process.argv.slice(2);
const browser = await chromium.launch();
const log = (...a) => console.log(...a);

async function fresh(h = 720, port = 8000) {
  const ctx = await browser.newContext({ viewport: { width: 1280, height: h }, deviceScaleFactor: 2 });
  const page = await ctx.newPage();
  page.on("pageerror", (e) => log("PAGEERROR", String(e)));
  await page.goto(`http://127.0.0.1:${port}/`);
  await page.waitForSelector('[data-testid="persona-card"]');
  return { ctx, page };
}
const settle = async (page) => {
  await page.waitForTimeout(250);
  await page.waitForSelector('[data-testid="thinking"]', { state: "detached", timeout: 15000 }).catch(() => {});
  await page.waitForTimeout(700);
};
const shot = async (page, name) => { await page.screenshot({ path: `${OUT}/${name}.png` }); log("shot", name); };
const figShot = async (page, name) => {
  const fig = page.locator("figure").last();
  await fig.scrollIntoViewIfNeeded(); await page.waitForTimeout(500);
  await fig.screenshot({ path: `${OUT}/${name}.png` }); log("shot", name);
};
const send = async (page, text) => {
  await page.locator(".composer input[type=text]").fill(text);
  await page.locator(".composer button[type=submit]").click();
  await settle(page);
};
const pick = async (page, pid) => {
  await page.locator('[data-testid="persona-card"]', { hasText: pid }).first().getByRole("button").click();
  await settle(page);
  await page.getByRole("button", { name: "עב", exact: true }).click().catch(() => {});
  await settle(page);
};
const P05 = ["x > -3", "x > -3", "-2", "נשאר אותו דבר", "נשאר אותו דבר", "-1 < -3", "x > -3", "x > -3", "x >= 4"];

const flows = {
  async p05() {
    const { ctx, page } = await fresh();
    await pick(page, "P05");
    await shot(page, "20_p05_open");
    for (let i = 0; i < P05.length; i++) { await send(page, P05[i]); await shot(page, `2${i + 1}_p05_t${i + 1}`); }
    await ctx.close();
  },
  async tv() {
    const { ctx, page } = await fresh(2600);
    await pick(page, "P05");
    for (const t of P05) await send(page, t);
    await page.locator('[data-testid="teacher-toggle"]').click();
    await page.waitForSelector('[data-testid="teacher-view"]');
    await page.waitForTimeout(800);
    await page.locator('[data-testid="teacher-view"]').screenshot({ path: `${OUT}/37_tv_full.png` }); log("shot 37_tv_full");
    await ctx.close();
  },
  async tools() {
    let { ctx, page } = await fresh(2400);
    await pick(page, "P05");
    await send(page, "x > -3");
    await figShot(page, "90_tool_numberline");
    await ctx.close();
    for (const [port, name] of [[8763, "92_tool_grapher"], [8764, "93_tool_balancer"]]) {
      ({ ctx, page } = await fresh(2400, port));
      await pick(page, "P05");
      await send(page, "x > -3");
      await figShot(page, name);
      await ctx.close();
    }
  },
};
for (const [name, fn] of Object.entries(flows)) {
  if (only.length && !only.includes(name)) continue;
  try { await fn(); } catch (e) { log("FLOW FAIL", name, String(e).slice(0, 300)); }
}
await browser.close();
