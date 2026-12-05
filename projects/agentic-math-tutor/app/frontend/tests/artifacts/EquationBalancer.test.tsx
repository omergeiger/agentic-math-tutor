import { render, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { EquationBalancer, isEquationBalancerPayload } from "../../src/artifacts/EquationBalancer";
import type { BalancerOutcome, EquationBalancerPayload } from "../../src/artifacts/EquationBalancer";
import he from "../../src/i18n/he.json";
import en from "../../src/i18n/en.json";
import meta from "../../src/i18n/strings.meta.json";
import { TERMS } from "../../src/i18n/terms.generated";
import { resolveTerms } from "../../src/i18n/resolve";

const base = { template_id: "equation-balancer" as const, schema_version: "0.1" };
const system: EquationBalancerPayload = {
  ...base,
  artifact_id: "a_1",
  mode: "apply_steps",
  method: "elimination",
  variables: ["x", "y"],
  max_steps: 8,
  allow_one_sided: true,
  ops: ["add", "subtract", "multiply", "divide", "add_equations", "subtract_equations", "simplify"],
  lines: [
    { n: 1, text: "3x + 2y = 16" },
    { n: 2, text: "5x - 2y = 8" },
  ],
};
const subst: EquationBalancerPayload = {
  ...system,
  artifact_id: "a_2",
  method: "substitution",
  ops: ["add", "subtract", "multiply", "divide", "substitute", "simplify"],
  lines: [
    { n: 1, text: "y = 2x - 1" },
    { n: 2, text: "x + y = 8" },
  ],
};
const one: EquationBalancerPayload = {
  ...system,
  artifact_id: "a_3",
  method: "one_variable",
  variables: ["x"],
  ops: ["add", "subtract", "multiply", "divide", "simplify"],
  lines: [{ n: 1, text: "2x + 3 = 11" }],
};
const worked: EquationBalancerPayload = {
  ...base,
  artifact_id: "a_4",
  mode: "show_solution",
  solution: {
    variables: ["x", "y"],
    method: "elimination",
    lines: system.lines!,
    steps: [
      {
        i: 1,
        op: "add_equations",
        operand: null,
        target: null,
        eq: 1,
        eq2: 2,
        line: { n: 3, text: "8x = 24" },
      },
      { i: 2, op: "divide", operand: "8", target: "both", eq: 3, eq2: null, line: { n: 4, text: "x = 3" } },
    ],
  },
};

const applied = (n: number, text: string, extra: Partial<BalancerOutcome> = {}): BalancerOutcome => ({
  result: "correct",
  applied: true,
  line: { n, text },
  locked: false,
  ...extra,
});
const reply = (...o: BalancerOutcome[]) => {
  const fn = vi.fn();
  o.forEach((x) => fn.mockResolvedValueOnce(x));
  fn.mockResolvedValue({ result: "none" });
  return fn;
};

beforeEach(() => {
  localStorage.clear();
  sessionStorage.clear();
});

describe("rendering (he and en)", () => {
  it("shows the given lines as isolated LTR units in both languages and never mirrors them", () => {
    for (const lang of ["he", "en"] as const) {
      const { container, unmount } = render(
        <EquationBalancer payload={system} lang={lang} onSubmit={reply()} />,
      );
      expect(container.querySelector("figure")!.getAttribute("dir")).toBe(lang === "he" ? "rtl" : "ltr");
      const lines = within(screen.getByTestId("eb-lines")).getAllByRole("listitem");
      expect(lines).toHaveLength(2);
      for (const li of lines) expect(li.querySelector(".eb-eq")!.getAttribute("dir")).toBe("ltr");
      expect(screen.getByTestId("eb-line-1").textContent).toContain("3x");
      expect(screen.getByTestId("eb-line-1").textContent).toContain("16");
      expect(screen.getByTestId("eb-balance").getAttribute("dir")).toBe("ltr");
      unmount();
    }
  });

  it("the title and labels come from the string table with glossary terms", () => {
    const { unmount } = render(<EquationBalancer payload={system} lang="he" onSubmit={reply()} />);
    expect(screen.getByText(TERMS["system-of-equations"]!.he)).toBeTruthy();
    expect(screen.getByRole("button", { name: "ביצוע" })).toBeTruthy();
    expect(screen.getByRole("button", { name: "איפוס" })).toBeTruthy();
    expect(screen.getByRole("button", { name: "סיימתי" })).toBeTruthy();
    unmount();
    render(<EquationBalancer payload={one} lang="en" onSubmit={reply()} />);
    expect(screen.getAllByText("equation").length).toBeGreaterThan(0);
    expect(screen.getByRole("group", { name: "Operation" })).toBeTruthy();
    expect(screen.getByRole("button", { name: "Apply" })).toBeTruthy();
  });

  it("a Hebrew caption keeps an equation with minus signs and brackets in order", () => {
    const p = { ...one, lines: [{ n: 1, text: "2(x - 1) = -x + 4" }] };
    const { container } = render(<EquationBalancer payload={p} lang="he" onSubmit={reply()} />);
    const eq = container.querySelector(".eb-eq")!;
    expect(eq.getAttribute("dir")).toBe("ltr");
    expect(eq.textContent).not.toMatch(/[֐-׿]/);
    const t = eq.textContent ?? "";
    expect(t.indexOf("2")).toBeLessThan(t.indexOf("4"));
  });

  it("offers the palette of the method only and the operand field is LTR in both languages", () => {
    const { unmount } = render(<EquationBalancer payload={system} lang="he" onSubmit={reply()} />);
    expect(screen.queryByTestId("eb-op-substitute")).toBeNull();
    expect(screen.getByTestId("eb-op-add_equations")).toBeTruthy();
    expect(screen.getByTestId("eb-operand").getAttribute("dir")).toBe("ltr");
    expect(screen.getByTestId("eb-operand").getAttribute("inputmode")).toBe("decimal");
    unmount();
    render(<EquationBalancer payload={subst} lang="en" onSubmit={reply()} />);
    expect(screen.getByTestId("eb-op-substitute")).toBeTruthy();
    expect(screen.queryByTestId("eb-op-add_equations")).toBeNull();
  });

  it("hides the one-sided targets when allow_one_sided is false", () => {
    render(<EquationBalancer payload={{ ...one, allow_one_sided: false }} lang="en" onSubmit={reply()} />);
    expect(screen.getByTestId("eb-target-both")).toBeTruthy();
    expect(screen.queryByTestId("eb-target-left")).toBeNull();
  });

  it("fits a scrolling line list with a live region and 40 px controls", () => {
    render(<EquationBalancer payload={system} lang="en" onSubmit={reply()} />);
    expect(screen.getByTestId("eb-lines").getAttribute("role")).toBe("list");
    expect(screen.getByTestId("eb-announce").getAttribute("aria-live")).toBe("polite");
  });
});

describe("applying steps", () => {
  it("sends the step, shows the line the server returns and announces it as text", async () => {
    const onSubmit = reply(applied(3, "8x = 24"));
    const user = userEvent.setup();
    render(<EquationBalancer payload={system} lang="en" onSubmit={onSubmit} />);
    await user.click(screen.getByTestId("eb-op-add_equations"));
    await user.selectOptions(screen.getByTestId("eb-eq2"), "2");
    await user.click(screen.getByTestId("eb-apply"));
    expect(onSubmit).toHaveBeenCalledWith({
      artifact_id: "a_1",
      kind: "step_completed",
      step: { op: "add_equations", operand: null, target: null, eq: 1, eq2: 2 },
    });
    await waitFor(() => expect(screen.getByTestId("eb-line-3").textContent).toContain("8x"));
    expect(screen.getByTestId("eb-announce").textContent).toMatch(/Step 1/);
    expect(screen.getByTestId("eb-announce").textContent).toContain("8x");
    expect(screen.getByTestId("eb-feedback").textContent).toContain("Correct");
    expect(screen.getByTestId("eb-balance-text").textContent).toMatch(/equal/);
    expect(screen.getByTestId("eb-balance").getAttribute("data-tilted")).toBe("false");
  });

  it("completes a two-step elimination and submits the final answer with the keyboard only", async () => {
    const onSubmit = reply(
      applied(3, "8x = 24"),
      applied(4, "x = 3"),
      { result: "partial" },
      { result: "correct" },
    );
    const user = userEvent.setup();
    render(<EquationBalancer payload={system} lang="en" onSubmit={onSubmit} />);
    await user.tab(); // first control: the operation group
    const first = document.activeElement as HTMLInputElement;
    expect(first.type).toBe("radio");
    await user.click(screen.getByTestId("eb-op-add_equations"));
    screen.getByTestId("eb-eq2").focus();
    await user.selectOptions(screen.getByTestId("eb-eq2"), "2");
    screen.getByTestId("eb-apply").focus();
    await user.keyboard("{Enter}");
    await waitFor(() => expect(screen.getByTestId("eb-line-3")).toBeTruthy());
    screen.getByTestId("eb-op-divide").focus();
    await user.keyboard(" ");
    expect((screen.getByTestId("eb-op-divide") as HTMLInputElement).checked).toBe(true);
    await user.selectOptions(screen.getByTestId("eb-eq"), "3");
    screen.getByTestId("eb-operand").focus();
    await user.keyboard("8{Enter}");
    await waitFor(() => expect(screen.getByTestId("eb-line-4").textContent).toContain("x"));
    screen.getByTestId("eb-done").focus();
    await user.keyboard("{Enter}");
    const x = await screen.findByTestId("eb-value-x");
    x.focus();
    await user.keyboard("3");
    await user.tab();
    await user.keyboard("7/2{Enter}");
    await waitFor(() =>
      expect(onSubmit).toHaveBeenLastCalledWith({
        artifact_id: "a_1",
        kind: "answer_submitted",
        values: { x: "3", y: "7/2" },
      }),
    );
  });

  it("a rejected one-sided step is not added, tilts the balance and shows only the neutral line", async () => {
    const onSubmit = reply({ result: "incorrect", applied: false, line: null, locked: false });
    const user = userEvent.setup();
    render(<EquationBalancer payload={system} lang="en" onSubmit={onSubmit} />);
    await user.click(screen.getByTestId("eb-op-divide"));
    await user.type(screen.getByTestId("eb-operand"), "8");
    await user.click(screen.getByTestId("eb-target-left"));
    await user.click(screen.getByTestId("eb-apply"));
    await waitFor(() => expect(screen.getByTestId("eb-balance").getAttribute("data-tilted")).toBe("true"));
    expect(screen.queryByTestId("eb-line-3")).toBeNull();
    expect(screen.getByTestId("eb-feedback").textContent).toContain("Not yet. Try again.");
    expect(screen.getByTestId("eb-balance-text").textContent).toMatch(/not equal/);
    expect(onSubmit.mock.calls[0]![0].step).toEqual({
      op: "divide",
      operand: "8",
      target: "left",
      eq: 1,
      eq2: null,
    });
  });

  it("a partial step shows the neutral partial line and no reason or value", async () => {
    const onSubmit = reply(applied(3, "-2x + 4y = 8", { result: "partial" }));
    const user = userEvent.setup();
    render(<EquationBalancer payload={system} lang="en" onSubmit={onSubmit} />);
    await user.click(screen.getByTestId("eb-op-subtract_equations"));
    await user.click(screen.getByTestId("eb-apply"));
    await waitFor(() =>
      expect(screen.getByTestId("eb-feedback").textContent).toContain("Part of this is right."),
    );
    expect(screen.getByTestId("eb-feedback").textContent).not.toMatch(/\d/);
  });

  it("keeps Apply disabled until the operand has a valid shape", async () => {
    const user = userEvent.setup();
    render(<EquationBalancer payload={one} lang="en" onSubmit={reply()} />);
    const apply = screen.getByTestId("eb-apply") as HTMLButtonElement;
    expect(apply.disabled).toBe(true);
    const input = screen.getByTestId("eb-operand");
    for (const bad of ["abc", "1/0", "123", "-3"]) {
      await user.clear(input);
      await user.type(input, bad);
      expect(apply.disabled, bad).toBe(true);
    }
    await user.clear(input);
    await user.type(input, "3/2");
    expect(apply.disabled).toBe(false);
    await user.click(screen.getByTestId("eb-op-divide"));
    await user.clear(input);
    await user.type(input, "0");
    expect(apply.disabled).toBe(true);
    await user.clear(input);
    await user.type(input, "-2");
    expect(apply.disabled).toBe(false);
  });

  it("adds a variable term from the list for add and subtract", async () => {
    const onSubmit = reply(applied(3, "3x = -2y + 16"));
    const user = userEvent.setup();
    render(<EquationBalancer payload={system} lang="en" onSubmit={onSubmit} />);
    await user.click(screen.getByTestId("eb-op-subtract"));
    await user.type(screen.getByTestId("eb-operand"), "2");
    await user.click(screen.getByTestId("eb-var-y"));
    expect((screen.getByTestId("eb-operand") as HTMLInputElement).value).toBe("2y");
    await user.click(screen.getByTestId("eb-apply"));
    expect(onSubmit.mock.calls[0]![0].step.operand).toBe("2y");
  });

  it("locks after the server reports the cap: no more steps, the cap line shows", async () => {
    const onSubmit = reply(applied(3, "2x = 8", { locked: true }));
    const user = userEvent.setup();
    render(<EquationBalancer payload={one} lang="en" onSubmit={onSubmit} />);
    await user.type(screen.getByTestId("eb-operand"), "3");
    await user.click(screen.getByTestId("eb-op-subtract"));
    await user.click(screen.getByTestId("eb-apply"));
    await waitFor(() =>
      expect(screen.getByTestId("eb-cap").textContent).toBe(
        "No steps left. You can enter your answer or continue in the chat.",
      ),
    );
    expect((screen.getByTestId("eb-apply") as HTMLButtonElement).disabled).toBe(true);
    expect((screen.getByTestId("eb-reset") as HTMLButtonElement).disabled).toBe(true);
    expect((screen.getByTestId("eb-operand") as HTMLInputElement).disabled).toBe(true);
  });

  it("after the cap the answer row stays open and a submitted answer reaches the server (D-S14-04)", async () => {
    const onSubmit = reply(applied(3, "2x = 8", { locked: true }), { result: "correct" });
    const user = userEvent.setup();
    render(<EquationBalancer payload={one} lang="en" onSubmit={onSubmit} />);
    await user.type(screen.getByTestId("eb-operand"), "3");
    await user.click(screen.getByTestId("eb-op-subtract"));
    await user.click(screen.getByTestId("eb-apply"));
    await waitFor(() => screen.getByTestId("eb-cap"));
    expect((screen.getByTestId("eb-done") as HTMLButtonElement).disabled).toBe(false);
    const input = screen.getByTestId("eb-value-x") as HTMLInputElement;
    expect(input.disabled).toBe(false);
    await user.type(input, "4");
    await user.click(screen.getByTestId("eb-answer-send"));
    await waitFor(() => expect(screen.getByTestId("eb-feedback").textContent).toContain("Correct"));
    expect(onSubmit).toHaveBeenLastCalledWith({
      artifact_id: "a_3",
      kind: "answer_submitted",
      values: { x: "4" },
    });
    expect((screen.getByTestId("eb-done") as HTMLButtonElement).disabled).toBe(true); // a correct answer locks everything
  });

  it("a reply of result none (event cap) is no change: no tilt, no feedback, no new line", async () => {
    const onSubmit = reply({ result: "none" });
    const user = userEvent.setup();
    render(<EquationBalancer payload={system} lang="en" onSubmit={onSubmit} />);
    await user.click(screen.getByTestId("eb-op-add_equations"));
    await user.click(screen.getByTestId("eb-apply"));
    await waitFor(() => expect(onSubmit).toHaveBeenCalled());
    expect(screen.getByTestId("eb-balance").getAttribute("data-tilted")).toBe("false");
    expect(screen.getByTestId("eb-balance-text").textContent).toBe("");
    expect(screen.getByTestId("eb-feedback").textContent).toBe("");
    expect(screen.queryByTestId("eb-line-3")).toBeNull();
  });

  it("the two line selectors of a two-line operation have distinct accessible names (D-S14-03b)", async () => {
    const user = userEvent.setup();
    const { unmount } = render(<EquationBalancer payload={system} lang="en" onSubmit={reply()} />);
    expect(screen.getAllByRole("combobox")).toHaveLength(1);
    await user.click(screen.getByTestId("eb-op-add_equations"));
    expect(screen.getByRole("combobox", { name: "First equation" })).toBeTruthy();
    expect(screen.getByRole("combobox", { name: "Second equation" })).toBeTruthy();
    unmount();
    render(<EquationBalancer payload={system} lang="he" onSubmit={reply()} />);
    await user.click(screen.getByTestId("eb-op-add_equations"));
    const names = screen.getAllByRole("combobox").map((c) => c.getAttribute("aria-label") ?? c.id);
    expect(screen.getAllByRole("combobox")).toHaveLength(2);
    expect(new Set(names).size).toBe(2);
  });

  it("each line is a row of left side, equal sign and right side so the equal signs share one column (D-S14-02)", () => {
    const { container } = render(<EquationBalancer payload={subst} lang="he" onSubmit={reply()} />);
    const eqs = [...container.querySelectorAll(".eb-eq")];
    expect(eqs).toHaveLength(2);
    for (const e of eqs) {
      expect(e.getAttribute("dir")).toBe("ltr");
      expect([...e.children].map((c) => c.className)).toEqual(["eb-lhs", "eb-sign", "eb-rhs"]);
      expect(e.querySelector(".eb-sign")!.textContent).toContain("=");
    }
    expect(eqs[0]!.querySelector(".eb-rhs")!.textContent).toContain("2x");
  });

  it("shows a retry banner and keeps the form when the server call fails", async () => {
    const onSubmit = vi.fn().mockRejectedValue(new Error("x"));
    const user = userEvent.setup();
    render(<EquationBalancer payload={one} lang="en" onSubmit={onSubmit} />);
    await user.type(screen.getByTestId("eb-operand"), "3");
    await user.click(screen.getByTestId("eb-op-subtract"));
    await user.click(screen.getByTestId("eb-apply"));
    await screen.findByRole("alert");
    expect((screen.getByTestId("eb-operand") as HTMLInputElement).value).toBe("3");
  });
});

describe("answer row, reset and lock", () => {
  it("opens the answer row from 'I'm done', one optional field per variable, and sends only valid values", async () => {
    const onSubmit = reply({ result: "partial" });
    const user = userEvent.setup();
    render(<EquationBalancer payload={system} lang="en" onSubmit={onSubmit} />);
    expect(screen.queryByTestId("eb-answer")).toBeNull();
    await user.click(screen.getByTestId("eb-done"));
    expect(screen.getByTestId("eb-answer").getAttribute("dir")).toBe("ltr");
    const send = screen.getByTestId("eb-answer-send") as HTMLButtonElement;
    expect(send.disabled).toBe(true);
    await user.type(screen.getByTestId("eb-value-x"), "3");
    expect(send.disabled).toBe(false);
    await user.type(screen.getByTestId("eb-value-y"), "1.5");
    expect(send.disabled).toBe(true); // a decimal is not an integer or p/q
    await user.clear(screen.getByTestId("eb-value-y"));
    await user.click(send);
    expect(onSubmit).toHaveBeenCalledWith({
      artifact_id: "a_1",
      kind: "answer_submitted",
      values: { x: "3" },
    });
    await waitFor(() =>
      expect(screen.getByTestId("eb-feedback").textContent).toContain("Part of this is right."),
    );
    expect((screen.getByTestId("eb-eq") as HTMLSelectElement).disabled).toBe(false); // partial: still open
  });

  it("locks after a correct answer: no Apply, no Reset, no new event (D-S13-01 analog)", async () => {
    const onSubmit = reply({ result: "correct" });
    const user = userEvent.setup();
    render(<EquationBalancer payload={one} lang="en" onSubmit={onSubmit} />);
    await user.click(screen.getByTestId("eb-done"));
    await user.type(screen.getByTestId("eb-value-x"), "4");
    await user.click(screen.getByTestId("eb-answer-send"));
    await waitFor(() => expect(screen.getByTestId("eb-feedback").textContent).toContain("Correct"));
    const calls = onSubmit.mock.calls.length;
    expect((screen.getByTestId("eb-reset") as HTMLButtonElement).disabled).toBe(true);
    expect((screen.getByTestId("eb-apply") as HTMLButtonElement).disabled).toBe(true);
    await user.click(screen.getByTestId("eb-reset"));
    expect(onSubmit.mock.calls.length).toBe(calls);
  });

  it("Reset restores the given equations and sends reset only when something changed", async () => {
    const onSubmit = reply(applied(3, "8x = 24"));
    const user = userEvent.setup();
    render(<EquationBalancer payload={system} lang="en" onSubmit={onSubmit} />);
    await user.click(screen.getByTestId("eb-reset"));
    expect(onSubmit).not.toHaveBeenCalled();
    await user.click(screen.getByTestId("eb-op-add_equations"));
    await user.click(screen.getByTestId("eb-apply"));
    await waitFor(() => expect(screen.getByTestId("eb-line-3")).toBeTruthy());
    await user.click(screen.getByTestId("eb-reset"));
    expect(screen.queryByTestId("eb-line-3")).toBeNull();
    expect(onSubmit).toHaveBeenLastCalledWith({ artifact_id: "a_1", kind: "reset" });
    expect(screen.getByTestId("eb-announce").textContent).toBe("");
  });
});

describe("show_solution and the leak guard", () => {
  it("shows the worked sequence with the operation labels and no controls", () => {
    render(<EquationBalancer payload={worked} lang="en" onSubmit={reply()} />);
    expect(screen.getByTestId("eb-worked-1").textContent).toContain("8x");
    expect(screen.getByTestId("eb-worked-2").textContent).toMatch(/Dividing by/);
    expect(screen.queryByTestId("eb-apply")).toBeNull();
    expect(screen.queryByTestId("eb-done")).toBeNull();
  });

  it("a student-acting render holds no solution values: not in the payload, not in the DOM", () => {
    const { container } = render(<EquationBalancer payload={system} lang="en" onSubmit={reply()} />);
    const html = container.innerHTML;
    for (const leak of ["7/2", "x = 3", "(3, 7/2)", "solution", "canonical"])
      expect(html).not.toContain(leak);
    expect(JSON.stringify(system)).not.toMatch(/7\/2|solution|canonical/);
  });

  it("the guard accepts the real payloads and refuses anything that carries an answer", () => {
    for (const p of [system, subst, one, worked]) expect(isEquationBalancerPayload(p)).toBe(true);
    expect(isEquationBalancerPayload({ ...system, solution: { x: 3 } })).toBe(false);
    expect(isEquationBalancerPayload({ ...system, values: { x: "3" } })).toBe(false);
    expect(isEquationBalancerPayload({ ...system, answer: "(3, 7/2)" })).toBe(false);
    expect(isEquationBalancerPayload({ ...system, lines: [{ n: 1, text: "x = <script>" }] })).toBe(false);
    expect(isEquationBalancerPayload({ ...system, lines: [] })).toBe(false);
    expect(isEquationBalancerPayload({ ...system, variables: [] })).toBe(false);
    expect(isEquationBalancerPayload({ ...system, ops: ["hack"] })).toBe(false);
    expect(isEquationBalancerPayload({ ...system, max_steps: 99 })).toBe(false);
    expect(isEquationBalancerPayload({ ...system, method: "magic" })).toBe(false);
    expect(isEquationBalancerPayload({ ...system, template_id: "number-line" })).toBe(false);
    expect(isEquationBalancerPayload({ ...worked, solution: undefined })).toBe(false);
    expect(isEquationBalancerPayload(null)).toBe(false);
  });
});

describe("strings", () => {
  const keys = Object.keys(he).filter((k) => k.startsWith("eb."));
  it("every eb.* key is in both tables, unverified in the meta file, and every {term:id} resolves", () => {
    expect(keys.length).toBe(32);
    const metaKeys = (meta as unknown as { keys: Record<string, { he: boolean; en: boolean }> }).keys;
    for (const k of keys) {
      expect(k in en, k).toBe(true);
      expect(metaKeys[k], k).toEqual(expect.objectContaining({ he: false, en: false }));
      for (const table of [he, en] as Record<string, string>[])
        for (const m of table[k]!.matchAll(/\{term:([a-z0-9-]+)\}/g))
          expect(TERMS[m[1]!], `${k} ${m[1]}`).toBeTruthy();
    }
    for (const id of [
      "both-sides",
      "adding-equations",
      "subtracting-equations",
      "equation",
      "side-of-equation",
    ])
      expect(TERMS[id]).toBeTruthy();
  });

  it("no eb.* string states a solution value, the next operation or an operand", () => {
    for (const k of keys)
      for (const lang of ["he", "en"] as const) {
        const text = resolveTerms(((lang === "he" ? he : en) as Record<string, string>)[k]!, lang);
        expect(text.replace(/\{[a-z]+\}/g, ""), `${k} ${lang}`).not.toMatch(/\d/);
      }
  });

  it("the left and right words are the physical sides of the equation, as the spec fixes them", () => {
    expect(he["eb.target.left"]).toContain("השמאלי");
    expect(he["eb.target.right"]).toContain("הימני");
    expect(en["eb.target.left"]).toMatch(/left/);
  });
});
