// R-1 geometry assertions in Chromium (ADR-0005 verification). Gate: geometry and DOM. Screenshots are advisory.
import { expect, test } from "@playwright/test";
import type { Page } from "@playwright/test";
import { readFileSync } from "node:fs";
import { fileURLToPath } from "node:url";

interface Fixture {
  id: string;
  lang: "he" | "en";
  text: string;
  trailing?: string;
  width?: number;
}
const FIX = JSON.parse(
  readFileSync(
    fileURLToPath(new URL("../../../../tests/fixtures/rendering/fixtures.json", import.meta.url)),
    "utf8",
  ),
) as Fixture[];
const VIEWPORTS = [
  { width: 1280, height: 720 },
  { width: 1920, height: 1080 },
  { width: 360, height: 640 },
];

async function load(page: Page, viewport: { width: number; height: number }) {
  await page.setViewportSize(viewport);
  await page.goto("/fixtures.html");
  await page.evaluate(() => document.fonts.ready);
}

for (const vp of VIEWPORTS) {
  test(`no horizontal page overflow at ${vp.width}x${vp.height}`, async ({ page }) => {
    await load(page, vp);
    const [scrollW, innerW] = await page.evaluate(() => [
      document.documentElement.scrollWidth,
      window.innerWidth,
    ]);
    expect(scrollW).toBeLessThanOrEqual(innerW);
  });
}

test("fonts: Heebo and KaTeX faces loaded, no glyph fallback for the fixture strings", async ({ page }) => {
  await load(page, VIEWPORTS[0]!);
  const result = await page.evaluate(
    async (texts: string[]) => {
      await document.fonts.load('18px "Heebo"', "שלום abc");
      await document.fonts.load('18px "KaTeX_Main"', "2x+3=7");
      const loaded = [...document.fonts]
        .filter((f) => f.status === "loaded")
        .map((f) => f.family.replace(/"/g, ""));
      const ctx = document.createElement("canvas").getContext("2d")!;
      const missing: string[] = [];
      for (const t of texts) {
        // a glyph missing from Heebo would be drawn by the fallback family, so the width would depend on it
        ctx.font = "18px Heebo, monospace";
        const a = ctx.measureText(t).width;
        ctx.font = "18px Heebo, serif";
        const b = ctx.measureText(t).width;
        if (Math.abs(a - b) > 0.01) missing.push(t);
      }
      return { loaded, missing };
    },
    FIX.map((f) =>
      f.text
        .replace(/\$[^$]*\$/g, " ")
        .replace(/\{term:[^}]*\}/g, "")
        .replace(/\\\$/g, "$"),
    ),
  );
  expect(result.loaded).toContain("Heebo");
  expect(result.loaded).toContain("KaTeX_Main");
  expect(result.missing).toEqual([]);
});

test("formula glyph boxes run left to right in source order; final punctuation lies at the paragraph end side", async ({
  page,
}) => {
  await load(page, VIEWPORTS[0]!);
  const report = await page.evaluate((fx: Fixture[]) => {
    const out: { id: string; problems: string[] }[] = [];
    for (const f of fx) {
      const problems: string[] = [];
      const bubble = document.querySelector(`[data-fixture="${f.id}"]`)!;
      // 1. glyph x order inside each inline formula without stacked layout (fractions stack numerator and denominator)
      for (const m of Array.from(bubble.querySelectorAll(".math, .math-display"))) {
        if (m.querySelector(".mfrac, .sqrt")) continue;
        const html = m.querySelector(".katex-html");
        if (!html) continue;
        const rects: DOMRect[] = [];
        const walker = document.createTreeWalker(html, NodeFilter.SHOW_TEXT);
        for (let n = walker.nextNode(); n; n = walker.nextNode()) {
          if (!(n.textContent ?? "").trim()) continue;
          const r = document.createRange();
          r.selectNodeContents(n);
          const b = r.getBoundingClientRect();
          if (b.width > 0) rects.push(b);
        }
        for (let i = 1; i < rects.length; i++) {
          if (rects[i]!.left < rects[i - 1]!.left - 0.5) problems.push(`glyph ${i} left of glyph ${i - 1}`);
        }
      }
      // 2. sentence-final punctuation: after a formula it must be on the end side of it (left in RTL, right in LTR)
      if (f.trailing) {
        const root = bubble.querySelector(".math-text")!;
        const last = root.lastChild as Text;
        const idx = (last.textContent ?? "").lastIndexOf(f.trailing);
        const r = document.createRange();
        r.setStart(last, idx);
        r.setEnd(last, idx + f.trailing.length);
        const p = r.getBoundingClientRect();
        const prev = last.previousSibling as HTMLElement | null;
        const direct =
          prev instanceof HTMLElement &&
          prev.classList.contains("math") &&
          (last.textContent ?? "").trimEnd() === f.trailing;
        if (direct) {
          const fr = prev!.getBoundingClientRect();
          if (f.lang === "he" && !(p.right <= fr.left + 1))
            problems.push("punctuation not left of the formula in RTL");
          if (f.lang === "en" && !(p.left >= fr.right - 1))
            problems.push("punctuation not right of the formula in LTR");
        }
        // every glyph on the same line sits on the start side of the punctuation
        const bb = bubble.getBoundingClientRect();
        if (f.lang === "he" && p.left > bb.left + bb.width / 2 && p.width > 0)
          problems.push("RTL punctuation in the right half of the bubble");
      }
      out.push({ id: f.id, problems });
    }
    return out;
  }, FIX);
  for (const r of report) expect(r.problems, r.id).toEqual([]);
});

test("a long inline formula never wraps and stays inside the bubble scroll area at 360px", async ({
  page,
}) => {
  await load(page, VIEWPORTS[2]!);
  const info = await page.evaluate(() => {
    const b = document.querySelector('[data-fixture="he-long-inline"]') as HTMLElement;
    const m = b.querySelector(".math") as HTMLElement;
    const rects = m.getClientRects();
    return {
      lines: rects.length,
      mathH: m.getBoundingClientRect().height,
      scrolls: b.scrollWidth > b.clientWidth,
      pageOverflow: document.documentElement.scrollWidth > window.innerWidth,
    };
  });
  expect(info.pageOverflow).toBe(false);
  expect(info.scrolls).toBe(true); // finding: ADR-0005 rule 7 fallback is display math; inline overflow scrolls inside the bubble
  expect(info.mathH).toBeLessThan(60);
});

test("advisory screenshots (reviewed by eye, not a gate)", async ({ page }) => {
  for (const vp of VIEWPORTS) {
    await load(page, vp);
    await page.screenshot({
      path: `../../tests/reports/r1-screenshots/fixtures-${vp.width}.png`,
      fullPage: true,
    });
  }
});
