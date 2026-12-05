import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { NumberLine, fmt, isNumberLinePayload } from "../../src/artifacts/NumberLine";
import type { NumberLinePayload } from "../../src/artifacts/NumberLine";
import he from "../../src/i18n/he.json";
import en from "../../src/i18n/en.json";

const base: NumberLinePayload = {
  artifact_id: "a_1",
  template_id: "number-line",
  schema_version: "0.1",
  mode: "mark_solution",
  range: [-6, 6],
  step: 1,
  variable: "x",
};

beforeEach(() => {
  localStorage.clear();
  sessionStorage.clear();
});

describe("NumberLine rendering (he and en)", () => {
  it("renders RTL in Hebrew and LTR in English, with the canvas LTR in both", () => {
    const { container, unmount } = render(<NumberLine payload={base} lang="he" onSubmit={vi.fn()} />);
    expect(container.querySelector("figure")!.getAttribute("dir")).toBe("rtl");
    expect(screen.getByTestId("nl-canvas").getAttribute("dir")).toBe("ltr");
    expect(screen.getByRole("button", { name: "בדיקה" })).toBeTruthy();
    unmount();
    const r = render(<NumberLine payload={base} lang="en" onSubmit={vi.fn()} />);
    expect(r.container.querySelector("figure")!.getAttribute("dir")).toBe("ltr");
    expect(screen.getByTestId("nl-canvas").getAttribute("dir")).toBe("ltr");
    expect(screen.getByRole("button", { name: "Check" })).toBeTruthy();
  });

  it("draws ticks in increasing order in DOM order with true minus signs, in a Hebrew page", () => {
    const { container } = render(<NumberLine payload={base} lang="he" onSubmit={vi.fn()} />);
    const labels = [...container.querySelectorAll("text[data-tick]")];
    expect(labels.map((l) => Number(l.getAttribute("data-tick")))).toEqual([
      -6, -5, -4, -3, -2, -1, 0, 1, 2, 3, 4, 5, 6,
    ]);
    expect(labels[0]!.textContent).toBe("−6");
    expect(labels.every((l) => !/-/.test(l.textContent ?? ""))).toBe(true);
    const xs = labels.map((l) => Number(l.getAttribute("x")));
    expect([...xs].sort((a, b) => a - b)).toEqual(xs);
  });

  it("thins tick labels for a range with more than 25 ticks", () => {
    const wide = { ...base, range: [-100, 100] as [number, number] };
    const { container } = render(<NumberLine payload={wide} lang="en" onSubmit={vi.fn()} />);
    expect(container.querySelectorAll("text[data-tick]").length).toBeLessThanOrEqual(25);
  });

  it("direction labels use smaller/larger wording, never left or right in Hebrew", () => {
    for (const k of ["nl.dirSmaller", "nl.dirLarger"] as const) {
      expect(he[k]).not.toMatch(/שמאל|ימין/);
      expect(en[k]).not.toMatch(/left|right/i);
    }
    render(<NumberLine payload={base} lang="he" onSubmit={vi.fn()} />);
    expect(screen.getByText("לכיוון ערכים קטנים יותר")).toBeTruthy();
    expect(screen.getByText("לכיוון ערכים גדולים יותר")).toBeTruthy();
  });

  it("exposes the handle as a slider with value text and no answer in the DOM", () => {
    const { container } = render(<NumberLine payload={base} lang="en" onSubmit={vi.fn()} />);
    const h = screen.getByRole("slider");
    expect(h.getAttribute("aria-valuemin")).toBe("-6");
    expect(h.getAttribute("aria-valuemax")).toBe("6");
    expect(h.getAttribute("aria-valuetext")).toMatch(/^Boundary at 0, open circle$/);
    expect(container.querySelector("[data-testid=nl-ray]")).toBeNull(); // nothing drawn before the student acts
    expect(container.innerHTML).not.toMatch(/solution|MC-/);
  });
});

describe("NumberLine keyboard-only flow", () => {
  it("moves, toggles, picks a direction and checks with the keyboard; sends only the three components", async () => {
    const onSubmit = vi.fn().mockResolvedValue("partial");
    const user = userEvent.setup();
    render(<NumberLine payload={base} lang="en" onSubmit={onSubmit} />);
    const check = screen.getByRole("button", { name: "Check" });
    expect((check as HTMLButtonElement).disabled).toBe(true);
    screen.getByRole("slider").focus();
    await user.keyboard("{ArrowLeft}{ArrowLeft}{ArrowLeft}"); // 0 -> -3
    expect(screen.getByRole("slider").getAttribute("aria-valuenow")).toBe("-3");
    expect(screen.getByRole("slider").getAttribute("aria-valuetext")).toContain("−3");
    await user.keyboard("{Home}");
    expect(screen.getByRole("slider").getAttribute("aria-valuenow")).toBe("-6");
    await user.keyboard("{End}");
    expect(screen.getByRole("slider").getAttribute("aria-valuenow")).toBe("6");
    await user.keyboard("{Home}{ArrowRight}{ArrowRight}{ArrowRight}");
    await user.click(screen.getByTestId("nl-closed"));
    expect(screen.getByTestId("nl-closed").getAttribute("aria-pressed")).toBe("true");
    await user.click(screen.getByTestId("nl-open"));
    await user.click(screen.getByTestId("nl-dir-larger"));
    expect((check as HTMLButtonElement).disabled).toBe(false);
    await user.click(check);
    expect(onSubmit).toHaveBeenCalledWith({
      artifact_id: "a_1",
      kind: "answer_submitted",
      boundary: -3,
      closed: false,
      direction: "larger",
    });
    await waitFor(() =>
      expect(screen.getByTestId("nl-feedback").textContent).toContain("Part of this is right"),
    );
  });

  it("clamps at the ends of the range", async () => {
    const user = userEvent.setup();
    render(<NumberLine payload={base} lang="en" onSubmit={vi.fn()} />);
    screen.getByRole("slider").focus();
    await user.keyboard("{End}{ArrowRight}{ArrowUp}");
    expect(screen.getByRole("slider").getAttribute("aria-valuenow")).toBe("6");
  });
});

describe("NumberLine feedback is neutral and never leaks", () => {
  it.each([
    ["correct", "Correct"],
    ["partial", "Part of this is right. Try again."],
    ["incorrect", "Not yet. Try again."],
  ] as const)("shows exactly the %s line", async (verdict, line) => {
    const user = userEvent.setup();
    const onSubmit = vi.fn().mockResolvedValue(verdict);
    const { container } = render(<NumberLine payload={base} lang="en" onSubmit={onSubmit} />);
    screen.getByRole("slider").focus();
    await user.keyboard("{ArrowLeft}");
    await user.click(screen.getByTestId("nl-dir-smaller"));
    await user.click(screen.getByRole("button", { name: "Check" }));
    await waitFor(() => expect(screen.getByTestId("nl-feedback").textContent).toContain(line));
    expect(screen.getByTestId("nl-feedback").textContent).not.toMatch(/flip|revers|sign|larger|smaller|\d/i);
    expect(container.innerHTML).not.toMatch(/solution|MC-/);
    if (verdict === "correct")
      expect((screen.getByRole("button", { name: "Check" }) as HTMLButtonElement).disabled).toBe(true);
  });

  it("keeps the marks and offers a retry when the server call fails", async () => {
    const user = userEvent.setup();
    render(<NumberLine payload={base} lang="en" onSubmit={vi.fn().mockRejectedValue(new Error("x"))} />);
    screen.getByRole("slider").focus();
    await user.keyboard("{ArrowLeft}");
    await user.click(screen.getByTestId("nl-dir-smaller"));
    await user.click(screen.getByRole("button", { name: "Check" }));
    await waitFor(() => expect(screen.getByRole("alert")).toBeTruthy());
    expect(screen.getByRole("slider").getAttribute("aria-valuenow")).toBe("-1");
  });

  it("Reset clears the marks and tells the server once", async () => {
    const user = userEvent.setup();
    const onSubmit = vi.fn().mockResolvedValue("reset");
    render(<NumberLine payload={base} lang="en" onSubmit={onSubmit} />);
    await user.click(screen.getByTestId("nl-reset")); // nothing marked yet: no event
    expect(onSubmit).not.toHaveBeenCalled();
    screen.getByRole("slider").focus();
    await user.keyboard("{ArrowLeft}");
    await user.click(screen.getByTestId("nl-dir-larger"));
    await user.click(screen.getByTestId("nl-reset"));
    expect(onSubmit).toHaveBeenCalledWith({ artifact_id: "a_1", kind: "reset" });
    expect((screen.getByTestId("nl-dir-larger") as HTMLInputElement).checked).toBe(false);
    expect(screen.getByRole("slider").getAttribute("aria-valuenow")).toBe("0");
  });
});

describe("NumberLine show_solution and payload guard", () => {
  const shown: NumberLinePayload = {
    ...base,
    mode: "show_solution",
    shown: { boundary: -3, closed: false, direction: "smaller" },
  };

  it("draws the ray and the open boundary, with no controls", () => {
    render(<NumberLine payload={shown} lang="he" onSubmit={vi.fn()} />);
    expect(screen.getByTestId("nl-ray")).toBeTruthy();
    expect(screen.getByTestId("nl-dot").getAttribute("data-closed")).toBe("false");
    expect(screen.queryByRole("slider")).toBeNull();
    expect(screen.queryByRole("button")).toBeNull();
  });

  it("accepts the server payloads and rejects malformed ones", () => {
    expect(isNumberLinePayload(base)).toBe(true);
    expect(isNumberLinePayload(shown)).toBe(true);
    expect(isNumberLinePayload({ ...base, range: [3, 3] })).toBe(false);
    expect(isNumberLinePayload({ ...base, range: [-500, 5] })).toBe(false);
    expect(isNumberLinePayload({ ...base, mode: "locate_value" })).toBe(false);
    expect(isNumberLinePayload({ ...base, mode: "show_solution" })).toBe(false); // needs `shown`
    expect(isNumberLinePayload({ ...base, shown: shown.shown })).toBe(false); // a mark_solution payload never carries it
    expect(isNumberLinePayload({ ...base, variable: "xy" })).toBe(false);
    expect(isNumberLinePayload(null)).toBe(false);
  });

  it("keeps the handle bar above the tick-label row so the boundary label stays readable (D-S12-02)", () => {
    const { container } = render(<NumberLine payload={base} lang="en" onSubmit={vi.fn()} />);
    const bar = container.querySelector('[data-testid="nl-handle"] rect')!;
    const label = container.querySelector("text[data-tick]")!;
    const barBottom = Number(bar.getAttribute("y")) + Number(bar.getAttribute("height"));
    const labelTop = Number(label.getAttribute("y")) - 14; // font-size 14, baseline y
    expect(barBottom).toBeLessThanOrEqual(labelTop);
  });

  it("formats numbers with a true minus sign", () => {
    expect(fmt(-3)).toBe("−3");
    expect(fmt(2.5)).toBe("2.5");
  });
});
