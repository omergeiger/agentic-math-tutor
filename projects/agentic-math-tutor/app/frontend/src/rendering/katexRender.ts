// KaTeX wrapper (ADR-0005 rule 3): throwOnError, trust false, no macros, htmlAndMathml, memoized by source.
import katex from "katex";

export type FallbackReason = "hebrew_in_math" | "katex_error" | "open_segment";
export type MathResult = { ok: true; html: string } | { ok: false; reason: FallbackReason };

let strict: "error" | "ignore" = "ignore"; // "error" in tests, "ignore" in the demo (ADR-0005)
const cache = new Map<string, MathResult>();
const HEBREW = /[֐-׿]/;

export function setKatexStrict(mode: "error" | "ignore"): void {
  if (mode !== strict) cache.clear();
  strict = mode;
}

export function renderMath(tex: string, display: boolean): MathResult {
  const key = `${strict}|${display ? "D" : "I"}|${tex}`;
  const hit = cache.get(key);
  if (hit) return hit;
  let result: MathResult;
  if (HEBREW.test(tex)) {
    result = { ok: false, reason: "hebrew_in_math" };
  } else {
    try {
      const html = katex.renderToString(tex, {
        displayMode: display,
        throwOnError: true,
        trust: false,
        strict,
        output: "htmlAndMathml",
        macros: {},
      });
      result = { ok: true, html };
    } catch {
      result = { ok: false, reason: "katex_error" };
    }
  }
  cache.set(key, result);
  return result;
}

export function clearMathCache(): void {
  cache.clear();
}
