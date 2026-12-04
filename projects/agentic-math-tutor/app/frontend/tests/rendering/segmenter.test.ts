import { describe, expect, it } from "vitest";
import { segment, textOutsideMath } from "../../src/rendering/segmenter";

describe("segment", () => {
  it("returns no segments for empty input", () => expect(segment("")).toEqual([]));
  it("plain text", () => expect(segment("שלום")).toEqual([{ kind: "text", text: "שלום" }]));
  it("inline math between text", () =>
    expect(segment("a $x+1$ b")).toEqual([
      { kind: "text", text: "a " },
      { kind: "math", tex: "x+1", display: false },
      { kind: "text", text: " b" },
    ]));
  it("display math", () => expect(segment("$$x=1$$")).toEqual([{ kind: "math", tex: "x=1", display: true }]));
  it("escaped dollar is text", () => expect(segment("\\$5")).toEqual([{ kind: "text", text: "$5" }]));
  it("escaped dollar inside math does not close it", () =>
    expect(segment("$a\\$b$")).toEqual([{ kind: "math", tex: "a\\$b", display: false }]));
  it("unterminated inline becomes an open tail", () =>
    expect(segment("x $y=")).toEqual([
      { kind: "text", text: "x " },
      { kind: "open", raw: "$y=" },
    ]));
  it("unterminated display becomes an open tail", () =>
    expect(segment("$$y=1$")).toEqual([{ kind: "open", raw: "$$y=1$" }]));
  it("lone dollar at the end is an open tail", () =>
    expect(segment("a $")).toEqual([
      { kind: "text", text: "a " },
      { kind: "open", raw: "$" },
    ]));
  it("empty math is text", () => expect(segment("a $ $ b")).toEqual([{ kind: "text", text: "a $ $ b" }]));
  it("two adjacent math units", () => expect(segment("$a$$b$").length).toBeGreaterThanOrEqual(1));
  it("is incremental safe: every prefix of a message segments without throwing", () => {
    const msg = "נתון $a=1$ ואז $$b=\\frac{1}{2}$$ וגם \\$5.";
    for (let i = 0; i <= msg.length; i++) expect(() => segment(msg.slice(0, i))).not.toThrow();
  });
  it("a growing message turns the open tail into math when it closes", () => {
    expect(segment("$x=").at(-1)!.kind).toBe("open");
    expect(segment("$x=3$").at(-1)!.kind).toBe("math");
  });
  it("textOutsideMath drops math", () => expect(textOutsideMath("ab $x$ cd")).toBe("ab  cd"));
});
