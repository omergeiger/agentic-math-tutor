import { describe, expect, it } from "vitest";
import { stringKeys, t, term } from "../src/i18n";
import { GLOSSARY_VERSION, TERMS } from "../src/i18n/terms.generated";
import { resolveTerms } from "../src/i18n/resolve";
import he from "../src/i18n/he.json";
import en from "../src/i18n/en.json";

describe("string tables", () => {
  it("he and en have the same keys", () => expect(stringKeys("he").sort()).toEqual(stringKeys("en").sort()));
  it("no empty strings", () => {
    for (const k of stringKeys("he")) {
      expect(t(k as never, "he", { grade: "x", track: "y" }).length).toBeGreaterThan(0);
      expect(t(k as never, "en", { grade: "x", track: "y" }).length).toBeGreaterThan(0);
    }
  });
  it("interpolates params", () =>
    expect(t("gradeTrack", "en", { grade: "8", track: "Standard" })).toBe("Grade 8 · Standard"));
  it("throws on a missing key", () => expect(() => t("nope" as never, "he")).toThrow());
  it("marks itself as a draft table, not teacher-verified", () => {
    expect(he._status).toMatch(/^DRAFT string table/);
    expect(en._status).toMatch(/^DRAFT string table/);
    expect(he._status).toMatch(/verified: false/);
  });
  it("carries the human-confirmed AI disclosure strings in both languages", () => {
    for (const k of ["aiDisclosure", "aiDisclosureScripted"] as const) {
      expect(he[k].length).toBeGreaterThan(20);
      expect(en[k].length).toBeGreaterThan(20);
    }
  });
  it("chrome strings contain no glossary Hebrew math term typed by hand", () => {
    const hebrewTerms = Object.values(TERMS)
      .map((x) => x.he)
      .filter((s) => s.length >= 4);
    const all = Object.entries(he)
      .filter(([k]) => k !== "_status")
      .map(([, v]) => v)
      .join(" | ");
    for (const w of hebrewTerms) {
      const whole = new RegExp(`(?<![\\u05D0-\\u05EA])${w}(?![\\u05D0-\\u05EA])`);
      expect(whole.test(all), `hand-typed term ${w}`).toBe(false);
    }
  });
});

describe("glossary terms", () => {
  it("are generated from the curriculum glossary", () => {
    expect(GLOSSARY_VERSION).toMatch(/^\d+\.\d+$/);
    expect(Object.keys(TERMS).length).toBeGreaterThan(100);
  });
  it("resolve by language", () => {
    expect(term("inequality", "he")).toBe(TERMS["inequality"]!.he);
    expect(term("inequality", "en")).toBe("inequality");
    expect(term("equation", "he", true)).toBe(TERMS["equation"]!.hePlural);
  });
  it("unknown id throws instead of inventing a term", () => expect(() => term("made-up", "he")).toThrow());
  it("{term:id} placeholders resolve in text and strings", () => {
    expect(resolveTerms("a {term:equation} b", "en")).toBe("a equation b");
  });
});
