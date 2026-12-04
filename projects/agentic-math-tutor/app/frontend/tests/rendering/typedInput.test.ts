import { describe, expect, it } from "vitest";
import { analyzeTyped, typedToMessage } from "../../src/rendering/typedInput";
import { detectStudentLang } from "../../src/rendering/language";

describe("typedToMessage", () => {
  it("pure math", () => expect(typedToMessage("x > -3")).toBe("$x > -3$"));
  it("hebrew with a math run keeps the prefix hyphen outside the math", () =>
    expect(typedToMessage("חילקתי ב-2 וקיבלתי x > -3")).toBe("חילקתי ב-$2$ וקיבלתי $x > -3$"));
  it("english sentence: words stay text, math runs are converted", () =>
    expect(typedToMessage("I divided by -2 and got x > -3")).toBe("I divided by $-2$ and got $x > -3$"));
  it("sentence-final punctuation stays outside the math", () =>
    expect(typedToMessage("התשובה x=3.")).toBe("התשובה $x = 3$."));
  it("a lone letter is not math", () => expect(typedToMessage("I think so")).toBe("I think so"));
  it("a literal dollar is escaped so it cannot open math", () =>
    expect(typedToMessage("אני $ חושב")).toBe("אני \\$ חושב"));
  it("unparseable math-looking input stays plain text in the message and raw in the analysis", () => {
    expect(typedToMessage("2+")).toBe("2+");
    expect(analyzeTyped("2+")).toEqual([{ kind: "raw", raw: "2+" }]);
  });
  it("empty input", () => expect(typedToMessage("")).toBe(""));
  it("fraction and root", () => expect(typedToMessage("3/5 sqrt(16)")).toBe("$\\frac{3}{5}\\sqrt{16}$"));
});

describe("detectStudentLang", () => {
  it("falls back to the session language with no letters", () =>
    expect(detectStudentLang("$x$ 3", "he")).toBe("he"));
  it("mostly Latin letters outside math is en", () =>
    expect(detectStudentLang("I got $x$", "he")).toBe("en"));
  it("mostly Hebrew letters is he", () => expect(detectStudentLang("קיבלתי x", "en")).toBe("he"));
  it("an even mix keeps the session language", () => expect(detectStudentLang("אב ab", "en")).toBe("en"));
  it("ignores letters inside math", () => expect(detectStudentLang("שלום $abcdefgh$", "he")).toBe("he"));
});
