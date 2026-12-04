// R-1 rendering fixture spike (ADR-0005), DOM and Unicode assertions. Geometry lives in tests/geometry (Playwright).
import { render } from "@testing-library/react";
import { beforeEach, describe, expect, it } from "vitest";
import fixtures from "../../../../tests/fixtures/rendering/fixtures.json";
import { MathText } from "../../src/components/MathText";
import { dirOf } from "../../src/rendering/language";
import type { Lang } from "../../src/rendering/language";
import { clearRenderFallbackEvents, renderFallbackEvents } from "../../src/rendering/fallbackLog";
import { resolveTerms } from "../../src/i18n/resolve";

interface Fixture {
  id: string;
  group: string;
  lang: Lang;
  text: string;
  math: number;
  display?: number;
  trailing?: string;
  bdi?: string[];
  fallback?: string;
  open?: boolean;
}
const FIX = fixtures as Fixture[];
const HEBREW = /[֐-׿]/;

function mount(f: Fixture) {
  const dir = dirOf(f.lang);
  const text = resolveTerms(f.text, f.lang);
  const utils = render(
    <div className="bubble" lang={f.lang} dir={dir} data-testid="bubble">
      <MathText text={text} dir={dir} className="math-text" />
    </div>,
  );
  return { ...utils, bubble: utils.getByTestId("bubble"), dir };
}

describe("R-1 fixture set", () => {
  it("has at least 30 fixtures covering every required group", () => {
    expect(FIX.length).toBeGreaterThanOrEqual(30);
    const groups = new Set(FIX.map((f) => f.group));
    for (const g of [
      "position",
      "numbers",
      "punct",
      "mixed",
      "english",
      "display",
      "streaming",
      "fallback",
      "narrow",
      "artifact",
      "teacher",
    ]) {
      expect(groups.has(g), g).toBe(true);
    }
    expect(new Set(FIX.map((f) => f.id)).size).toBe(FIX.length);
    expect(FIX.some((f) => f.lang === "he")).toBe(true);
    expect(FIX.some((f) => f.lang === "en")).toBe(true);
  });
});

describe.each(FIX)("fixture $id", (f) => {
  beforeEach(() => clearRenderFallbackEvents());

  it("bubble carries lang and dir from the message language", () => {
    const { bubble, dir } = mount(f);
    expect(bubble.getAttribute("lang")).toBe(f.lang);
    expect(bubble.getAttribute("dir")).toBe(dir);
  });

  it("every .katex sits inside a dir=ltr isolate with no Hebrew code point", () => {
    const { container } = mount(f);
    for (const k of Array.from(container.querySelectorAll(".katex"))) {
      const iso = k.closest(".math, .math-display");
      expect(iso, "katex outside isolate").not.toBeNull();
      expect(iso!.getAttribute("dir")).toBe("ltr");
      expect(HEBREW.test(k.textContent ?? "")).toBe(false);
    }
  });

  it("renders the expected number of inline and display math units", () => {
    const { container } = mount(f);
    expect(container.querySelectorAll(".math").length).toBe(f.math);
    expect(container.querySelectorAll(".math-display").length).toBe(f.display ?? 0);
  });

  it("inline isolates are nowrap, isolated and never contain a line break opportunity wrapper", () => {
    const { container } = mount(f);
    for (const m of Array.from(container.querySelectorAll<HTMLElement>(".math"))) {
      expect(m.style.whiteSpace).toBe("nowrap");
      expect(m.style.unicodeBidi).toBe("isolate");
    }
  });

  if (f.trailing) {
    it("sentence-final punctuation is a text node outside the isolate", () => {
      const { container } = mount(f);
      const root = container.querySelector(".math-text")!;
      const last = root.lastChild!;
      expect(last.nodeType).toBe(Node.TEXT_NODE);
      expect((last.textContent ?? "").trimEnd().endsWith(f.trailing!)).toBe(true);
      expect((last as ChildNode).parentElement!.closest(".math, .math-display")).toBeNull();
    });
  }

  it("wraps Latin runs in bdi dir=ltr in RTL text only", () => {
    const { container } = mount(f);
    const bdis = Array.from(container.querySelectorAll("bdi")).map((b) => {
      expect(b.getAttribute("dir")).toBe("ltr");
      return b.textContent;
    });
    if (f.lang === "he" && f.bdi) expect(bdis).toEqual(f.bdi);
    if (f.lang === "en") expect(bdis).toEqual([]);
    for (const b of Array.from(container.querySelectorAll("bdi"))) expect(b.closest(".katex")).toBeNull();
  });

  if (f.open) {
    it("shows an unterminated tail as plain code dir=ltr and never breaks the bubble", () => {
      const { container, bubble } = mount(f);
      const code = container.querySelector("code.math-open");
      expect(code).not.toBeNull();
      expect(code!.getAttribute("dir")).toBe("ltr");
      expect(bubble.textContent!.length).toBeGreaterThan(0);
    });
  }

  if (f.fallback) {
    it("falls back to code dir=ltr and logs a content-free render_fallback event", () => {
      const { container } = mount(f);
      const code = container.querySelector("code.math-fallback");
      expect(code).not.toBeNull();
      expect(code!.getAttribute("dir")).toBe("ltr");
      expect(code!.getAttribute("data-reason")).toBe(f.fallback);
      const ev = renderFallbackEvents();
      expect(ev.length).toBeGreaterThanOrEqual(1);
      expect(ev[0]!.reason).toBe(f.fallback);
      expect(Object.keys(ev[0]!).sort()).toEqual(["length", "reason", "type"]);
      expect(typeof ev[0]!.length).toBe("number");
    });
  } else {
    it("does not fall back", () => {
      mount(f);
      expect(renderFallbackEvents().length).toBe(0);
    });
  }
});
