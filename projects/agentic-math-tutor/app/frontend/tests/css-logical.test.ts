// Stand-in for the stylelint rule of ADR-0005 rule 1: no physical left/right properties outside artifact internals.
import { readFileSync, readdirSync } from "node:fs";
import { join } from "node:path";
import { describe, expect, it } from "vitest";

const dir = join(__dirname, "..", "src", "styles");
const files = readdirSync(dir).filter((f) => f.endsWith(".css"));

describe("CSS uses logical properties only", () => {
  it("has stylesheets to check", () => expect(files.length).toBeGreaterThan(0));
  for (const f of files) {
    const css = readFileSync(join(dir, f), "utf8").replace(/\/\*[\s\S]*?\*\//g, "");
    it(`${f} has no physical direction properties`, () => {
      const banned = [
        /(^|[\s;{])(left|right)\s*:/,
        /(margin|padding|border)-(left|right)/,
        /border-(top|bottom)-(left|right)-radius/,
        /text-align\s*:\s*(left|right)/,
        /float\s*:\s*(left|right)/,
        /(^|[\s;{])(width|height|min-width|max-width|min-height|max-height)\s*:/, // use inline-size / block-size
      ];
      for (const re of banned) expect(css.match(re), String(re)).toBeNull();
    });
    it(`${f} sets body text at 18px and formulas not smaller than the body`, () => {
      expect(css).toMatch(/font-size:\s*18px/);
      expect(css).toMatch(/\.math \.katex\s*\{\s*font-size:\s*1\.1em/);
    });
    it(`${f} loads nothing from a CDN or third party`, () => {
      expect(css).not.toMatch(/https?:\/\//);
      expect(css).not.toMatch(/@import/);
    });
  }
});
