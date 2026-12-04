import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { QuickQuiz, isQuizPayload } from "../../src/artifacts/QuickQuiz";
import type { QuizPayload } from "../../src/artifacts/QuickQuiz";

const mc: QuizPayload = {
  artifact_id: "a_1",
  template_id: "quick-quiz",
  schema_version: "0.1",
  mode: "multiple_choice",
  stem: "$3x + 2 > 11$",
  options: [
    { option_id: "o_a", label: "$x > 3$" },
    { option_id: "o_b", label: "$x < -3$" },
  ],
};
const sa: QuizPayload = { ...mc, mode: "short_answer", options: undefined, stem: "מה המחיר? $150$" };

beforeEach(() => {
  localStorage.clear();
  sessionStorage.clear();
});

describe("QuickQuiz rendering (he and en)", () => {
  it("renders Hebrew RTL and English LTR with a radio group and one Check button", () => {
    const { container, unmount } = render(<QuickQuiz payload={mc} lang="he" onSubmit={vi.fn()} />);
    const fig = container.querySelector("figure")!;
    expect(fig.getAttribute("dir")).toBe("rtl");
    expect(screen.getByRole("button", { name: "בדיקה" })).toBeTruthy();
    expect(screen.getAllByRole("radio")).toHaveLength(2);
    expect(container.querySelector("svg")).toBeNull(); // no canvas in a quiz
    unmount();
    const en = render(<QuickQuiz payload={mc} lang="en" onSubmit={vi.fn()} />);
    expect(en.container.querySelector("figure")!.getAttribute("dir")).toBe("ltr");
    expect(screen.getByRole("button", { name: "Check" })).toBeTruthy();
  });

  it("keeps formulas in isolated LTR units inside a Hebrew option (minus sign intact)", () => {
    const { container } = render(<QuickQuiz payload={mc} lang="he" onSubmit={vi.fn()} />);
    const maths = container.querySelectorAll(".quiz-option .math");
    expect(maths).toHaveLength(2);
    maths.forEach((m) => expect(m.getAttribute("dir")).toBe("ltr"));
    expect(maths[1]!.textContent).toMatch(/[-−]\s*3/);
    expect(maths[1]!.getAttribute("style")).toMatch(/isolate/);
  });

  it("uses logical CSS only in the quick-quiz stylesheet rules", async () => {
    const css = (await import("node:fs")).readFileSync("src/styles/app.css", "utf8");
    const rules = css.slice(css.indexOf("/* quick-quiz"));
    expect(rules).not.toMatch(
      /(margin|padding|border)-(left|right)|text-align:\s*(left|right)|\b(left|right):/,
    );
  });
});

describe("QuickQuiz interaction", () => {
  it("selecting alone emits nothing; Check emits one answer_submitted with the opaque option token", async () => {
    const onSubmit = vi.fn().mockResolvedValue("incorrect");
    render(<QuickQuiz payload={mc} lang="en" onSubmit={onSubmit} />);
    const user = userEvent.setup();
    expect((screen.getByRole("button", { name: "Check" }) as HTMLButtonElement).disabled).toBe(true);
    await user.click(screen.getAllByRole("radio")[1]!);
    expect(onSubmit).not.toHaveBeenCalled();
    await user.click(screen.getByRole("button", { name: "Check" }));
    expect(onSubmit).toHaveBeenCalledOnce();
    expect(onSubmit).toHaveBeenCalledWith({ artifact_id: "a_1", kind: "answer_submitted", option_id: "o_b" });
    expect((await screen.findByTestId("quiz-feedback")).textContent).toBe("✗ Not quite");
  });

  it("feedback says only correct or not quite; a correct answer locks the group", async () => {
    render(<QuickQuiz payload={mc} lang="en" onSubmit={vi.fn().mockResolvedValue("correct")} />);
    const user = userEvent.setup();
    await user.click(screen.getAllByRole("radio")[0]!);
    await user.keyboard("{Tab}"); // keyboard path reaches the Check button
    await user.click(screen.getByRole("button", { name: "Check" }));
    expect((await screen.findByTestId("quiz-feedback")).textContent).toBe("✓ Correct");
    screen.getAllByRole("radio").forEach((r) => expect((r as HTMLInputElement).disabled).toBe(true));
  });

  it("Enter submits a short answer, LTR input, answer sent once", async () => {
    const onSubmit = vi.fn().mockResolvedValue("correct");
    render(<QuickQuiz payload={sa} lang="he" onSubmit={onSubmit} />);
    const user = userEvent.setup();
    const input = screen.getByLabelText("התשובה שלכם");
    expect(input.getAttribute("dir")).toBe("ltr");
    expect(input.getAttribute("aria-describedby")).toBeTruthy();
    await user.type(input, "150{Enter}");
    expect(onSubmit).toHaveBeenCalledWith({ artifact_id: "a_1", kind: "answer_submitted", answer: "150" });
    expect(onSubmit).toHaveBeenCalledOnce();
  });

  it("a failed send keeps the selection and offers a retry message", async () => {
    render(<QuickQuiz payload={mc} lang="en" onSubmit={vi.fn().mockRejectedValue(new Error("x"))} />);
    const user = userEvent.setup();
    await user.click(screen.getAllByRole("radio")[0]!);
    await user.click(screen.getByRole("button", { name: "Check" }));
    expect(await screen.findByRole("alert")).toBeTruthy();
    expect((screen.getAllByRole("radio")[0] as HTMLInputElement).checked).toBe(true);
  });

  it("reveal_answer shows the worked answer and no input or Check", () => {
    const p: QuizPayload = { ...mc, mode: "reveal_answer", options: undefined, reveal: "$x > 3$" };
    render(<QuickQuiz payload={p} lang="en" onSubmit={vi.fn()} />);
    expect(screen.getByText(/Worked answer/)).toBeTruthy();
    expect(screen.queryByRole("button")).toBeNull();
    expect(screen.queryByRole("radio")).toBeNull();
  });
});

describe("QuickQuiz privacy and payload guard", () => {
  it("writes nothing to localStorage, sessionStorage or cookies and never leaves key fields in the DOM", async () => {
    const set = vi.spyOn(Storage.prototype, "setItem");
    const { container } = render(
      <QuickQuiz payload={mc} lang="en" onSubmit={vi.fn().mockResolvedValue("correct")} />,
    );
    await userEvent.setup().click(screen.getAllByRole("radio")[0]!);
    await userEvent.setup().click(screen.getByRole("button", { name: "Check" }));
    expect(set).not.toHaveBeenCalled();
    expect(localStorage.length + sessionStorage.length).toBe(0);
    expect(document.cookie).toBe("");
    expect(container.innerHTML).not.toMatch(/mc_id|correct_index|"correct"/);
  });

  it("isQuizPayload accepts valid payloads and rejects malformed ones", () => {
    expect(isQuizPayload(mc)).toBe(true);
    expect(isQuizPayload(sa)).toBe(true);
    expect(isQuizPayload({ ...mc, options: [mc.options![0]] })).toBe(false); // one option
    expect(isQuizPayload({ ...mc, schema_version: "9" })).toBe(false);
    expect(isQuizPayload({ ...mc, mode: "essay" })).toBe(false);
    expect(isQuizPayload({ ...mc, mode: "reveal_answer", options: undefined })).toBe(false);
    expect(isQuizPayload(null)).toBe(false);
  });
});
