import { describe, expect, it } from "vitest";
import { asciiToTex } from "../../src/rendering/asciiToTex";
import { renderMath } from "../../src/rendering/katexRender";

const cases: [string, string][] = [
  ["2x+3=7", "2x + 3 = 7"],
  ["x^2", "x^{2}"],
  ["x^-2", "x^{-2}"],
  ["sqrt(16)", "\\sqrt{16}"],
  ["3/5", "\\frac{3}{5}"],
  ["(x+1)/(x-2)", "\\frac{x + 1}{x - 2}"],
  ["x<=-3", "x \\le -3"],
  ["x>=3", "x \\ge 3"],
  ["x!=0", "x \\ne 0"],
  ["x > -3", "x > -3"],
  ["7-(-2)", "7 - \\left(-2\\right)"],
  ["2*3", "2 \\cdot 3"],
  ["3(x+1)=12", "3\\left(x + 1\\right) = 12"],
  ["25%", "25\\%"],
  ["pi", "\\pi"],
  ["30deg", "30^{\\circ}"],
  ["x=1,y=2", "x = 1,\\ y = 2"],
  ["−5", "-5"],
  ["xy", "x y"],
];

describe("asciiToTex", () => {
  it.each(cases)("%s", (src, tex) => expect(asciiToTex(src)).toBe(tex));
  it.each(cases)("output of %s is valid KaTeX", (src) => {
    expect(renderMath(asciiToTex(src)!, false).ok).toBe(true);
  });
  it.each(["", "   ", "2+", "(2", "sqrt 4", "x^", "2 $ 3", "*"])("rejects %j", (src) => {
    expect(asciiToTex(src)).toBeNull();
  });
});
