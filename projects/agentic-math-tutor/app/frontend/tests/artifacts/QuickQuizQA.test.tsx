// QA adversarial rendering checks for quick-quiz (cycle 28 gate): hebrew-math-rtl checklist and markup injection.
import { render } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import { QuickQuiz } from "../../src/artifacts/QuickQuiz";
import type { QuizPayload } from "../../src/artifacts/QuickQuiz";

const base: QuizPayload = {
  artifact_id: "a_1",
  template_id: "quick-quiz",
  schema_version: "0.1",
  mode: "multiple_choice",
  stem: "$x$",
  options: [
    { option_id: "o_a", label: "x" },
    { option_id: "o_b", label: "y" },
  ],
};
const mk = (stem: string, labels: string[]): QuizPayload => ({
  ...base,
  stem,
  options: labels.map((label, i) => ({ option_id: `o_${i}`, label })),
});

describe("QuickQuiz hebrew-math-rtl checklist", () => {
  it("isolates fraction, exponent, inequality, parentheses and negatives at start, middle and end of Hebrew text", () => {
    const p = mk("$\\frac{1}{2}$ הוא חצי, ו-$x^2 \\ge -4$ נכון, וגם $(a-b)$", [
      "$-\\frac{3}{4}$ ו-$5-2$.",
      "תשובה: $x < -3$.",
    ]);
    const { container } = render(<QuickQuiz payload={p} lang="he" onSubmit={vi.fn()} />);
    const maths = container.querySelectorAll(".math");
    expect(maths.length).toBe(6);
    maths.forEach((m) => {
      expect(m.getAttribute("dir")).toBe("ltr");
      expect(m.getAttribute("style")).toMatch(/isolate/);
    });
    expect(container.querySelector("figure")!.getAttribute("dir")).toBe("rtl");
    // sentence-final punctuation stays outside the isolate (rule 5)
    const label = container.querySelectorAll(".quiz-option")[1]!;
    expect(label.textContent!.trim().endsWith(".")).toBe(true);
    expect(label.querySelector(".math")!.textContent).not.toMatch(/\.$/);
  });

  it("keeps mixed Hebrew and Latin words in one option without breaking the formula", () => {
    const { container } = render(
      <QuickQuiz
        payload={mk("משפט Pythagoras ב-$a^2+b^2=c^2$", ["Pythagoras $c=5$", "אחר"])}
        lang="he"
        onSubmit={vi.fn()}
      />,
    );
    expect(container.querySelector("legend bdi")!.getAttribute("dir")).toBe("ltr");
    expect(container.querySelectorAll(".math")).toHaveLength(2);
  });

  it("renders markup in stem and labels as inert text (no elements, no handlers)", () => {
    const evil = '<img src=x onerror="window.__pwn=1"><script>window.__pwn=1</script>';
    const { container } = render(<QuickQuiz payload={mk(evil, [evil, "ok"])} lang="en" onSubmit={vi.fn()} />);
    expect(container.querySelector("img, script")).toBeNull();
    expect((window as unknown as { __pwn?: number }).__pwn).toBeUndefined();
  });

  it("a hostile math segment does not inject elements", () => {
    const { container } = render(
      <QuickQuiz
        payload={mk("$\\href{javascript:alert(1)}{x}$ $\\includegraphics{x}$", ["$\\url{http://e.x}$", "b"])}
        lang="en"
        onSubmit={vi.fn()}
      />,
    );
    expect(container.querySelector("a[href^='javascript'], img")).toBeNull();
  });
});
