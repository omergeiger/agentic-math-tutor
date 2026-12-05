import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { GeometryConstruction, isGeometryPayload } from "../../src/artifacts/GeometryConstruction";
import type { GeometryPayload, GeometryResult } from "../../src/artifacts/GeometryConstruction";
import he from "../../src/i18n/he.json";
import en from "../../src/i18n/en.json";
import meta from "../../src/i18n/strings.meta.json";
import { TERMS } from "../../src/i18n/terms.generated";

const base = {
  template_id: "geometry-construction" as const,
  schema_version: "0.1",
  view: { w: 320, h: 240 },
};
const label: GeometryPayload = {
  ...base,
  artifact_id: "a_1",
  mode: "label_legs_and_hypotenuse",
  figure_mode: "label_legs_and_hypotenuse",
  figures: [
    {
      labels: "ABC",
      right_angle_at: "C",
      vertices: { A: [200, 180], B: [60, 180], C: [60, 60] },
      sides: { AC: 3, BC: 4 },
      unknown: "AB",
    },
  ],
};
const pair: GeometryPayload = {
  ...base,
  view: { w: 520, h: 240 },
  artifact_id: "a_2",
  mode: "mark_corresponding_parts",
  figure_mode: "mark_corresponding_parts",
  figures: [
    {
      labels: "ABC",
      vertices: { A: [40, 180], B: [160, 180], C: [140, 60] },
      sides: { AB: 4, AC: 6, BC: 5 },
    },
    { labels: "DEF", vertices: { D: [300, 180], E: [300, 60], F: [440, 80] }, sides: {} },
  ],
};
const solvedLabel: GeometryPayload = {
  ...label,
  artifact_id: "a_3",
  mode: "show_solution",
  solution: { hypotenuse: "AB", legs: ["BC", "AC"] },
};
const solvedPair: GeometryPayload = {
  ...pair,
  artifact_id: "a_4",
  mode: "show_solution",
  solution: {
    pairs: [
      ["A", "D"],
      ["B", "E"],
      ["C", "F"],
    ],
  },
};

const reply = (...o: GeometryResult[]) => {
  const fn = vi.fn();
  o.forEach((x) => fn.mockResolvedValueOnce(x));
  fn.mockResolvedValue("none");
  return fn;
};
const answers = (fn: ReturnType<typeof vi.fn>) =>
  fn.mock.calls.map((c) => c[0]).filter((s) => s.kind === "answer_submitted");

async function markAll(
  user: ReturnType<typeof userEvent.setup>,
  roles: Record<string, "leg" | "hypotenuse">,
) {
  for (const [side, role] of Object.entries(roles)) {
    await user.click(screen.getByTestId(`gc-side-${side}`));
    await user.click(screen.getByTestId(`gc-role-${role}`));
  }
}
async function pairUp(user: ReturnType<typeof userEvent.setup>, pairs: [string, string][]) {
  for (const [a, b] of pairs) {
    await user.click(screen.getByTestId(`gc-vertex-${a}`));
    await user.click(screen.getByTestId(`gc-vertex-${b}`));
  }
}

beforeEach(() => {
  localStorage.clear();
  sessionStorage.clear();
});

describe("rendering (he and en)", () => {
  it("is RTL in Hebrew and LTR in English with the canvas LTR in both and no Hebrew text inside the SVG", () => {
    for (const lang of ["he", "en"] as const) {
      const { container, unmount } = render(
        <GeometryConstruction payload={label} lang={lang} onSubmit={reply()} />,
      );
      expect(container.querySelector("figure")!.getAttribute("dir")).toBe(lang === "he" ? "rtl" : "ltr");
      expect(screen.getByTestId("gc-canvas").getAttribute("dir")).toBe("ltr");
      const svgText = [...container.querySelectorAll("svg text")].map((x) => x.textContent ?? "");
      expect(svgText.some((x) => /[֐-׿]/.test(x))).toBe(false);
      expect(svgText).toEqual(expect.arrayContaining(["A", "B", "C", "3", "4", "?"]));
      unmount();
    }
  });

  it("draws the same coordinates in both languages (never mirrored)", () => {
    const pts = (lang: "he" | "en") => {
      const { container, unmount } = render(
        <GeometryConstruction payload={pair} lang={lang} onSubmit={reply()} />,
      );
      const out = [...container.querySelectorAll("[data-vertex] circle")].map(
        (c) => `${c.getAttribute("cx")},${c.getAttribute("cy")}`,
      );
      unmount();
      return out;
    };
    expect(pts("he")).toEqual(pts("en"));
  });

  it("the title and buttons come from the string table with glossary terms", () => {
    const { unmount } = render(<GeometryConstruction payload={label} lang="he" onSubmit={reply()} />);
    expect(screen.getByText(/סמנו לכל/).textContent).toContain(TERMS["hypotenuse"]!.he);
    expect(screen.getByRole("button", { name: "בדיקה" })).toBeTruthy();
    expect(screen.getByRole("button", { name: "איפוס" })).toBeTruthy();
    unmount();
    render(<GeometryConstruction payload={pair} lang="en" onSubmit={reply()} />);
    expect(screen.getByRole("button", { name: "Check" })).toBeTruthy();
    expect(screen.getByText(/Match each/)).toBeTruthy();
  });

  it("every selectable part is a button with an accessible name; the unknown side's length is not named", () => {
    render(<GeometryConstruction payload={label} lang="en" onSubmit={reply()} />);
    const names = ["AB", "BC", "AC"].map((s) =>
      screen.getByTestId(`gc-side-${s}`).getAttribute("aria-label"),
    );
    expect(names[0]).toMatch(/length not given/);
    expect(names[1]).toMatch(/length 4/);
    expect(names[2]).toMatch(/length 3/);
    expect(names.every((n) => n!.endsWith("Not marked"))).toBe(true);
  });

  it("the keyboard order is the sides in the order AB, BC, AC", () => {
    render(<GeometryConstruction payload={label} lang="en" onSubmit={reply()} />);
    const order = [...screen.getByTestId("gc-sides").querySelectorAll("button")].map((b) =>
      b.getAttribute("data-testid"),
    );
    expect(order).toEqual(["gc-side-AB", "gc-side-BC", "gc-side-AC"]);
  });
});

describe("label_legs_and_hypotenuse", () => {
  it("role buttons need a selected side; Check needs all three sides marked", async () => {
    const user = userEvent.setup();
    render(<GeometryConstruction payload={label} lang="en" onSubmit={reply()} />);
    expect((screen.getByTestId("gc-role-leg") as HTMLButtonElement).disabled).toBe(true);
    expect((screen.getByTestId("gc-check") as HTMLButtonElement).disabled).toBe(true);
    await markAll(user, { AC: "leg", BC: "leg" });
    expect((screen.getByTestId("gc-check") as HTMLButtonElement).disabled).toBe(true);
    await markAll(user, { AB: "hypotenuse" });
    expect((screen.getByTestId("gc-check") as HTMLButtonElement).disabled).toBe(false);
  });

  it("marking a second side as the hypotenuse moves the mark (exactly one at any time)", async () => {
    const user = userEvent.setup();
    render(<GeometryConstruction payload={label} lang="en" onSubmit={reply()} />);
    await markAll(user, { AB: "hypotenuse", BC: "hypotenuse" });
    expect(screen.getByTestId("gc-tag-AB").textContent).toMatch(/Not marked/);
    expect(screen.getByTestId("gc-tag-BC").textContent).toMatch(/hypotenuse/);
  });

  it("each mark sends an interaction (no result) and Check sends the roles of the three sides", async () => {
    const onSubmit = reply("none", "none", "none", "correct");
    const user = userEvent.setup();
    render(<GeometryConstruction payload={label} lang="en" onSubmit={onSubmit} />);
    await markAll(user, { AC: "leg", BC: "leg", AB: "hypotenuse" });
    expect(onSubmit.mock.calls.map((c) => c[0].kind)).toEqual(["interaction", "interaction", "interaction"]);
    await user.click(screen.getByTestId("gc-check"));
    await waitFor(() => expect(screen.getByTestId("gc-feedback").textContent).toContain("Correct"));
    expect(answers(onSubmit)).toEqual([
      {
        artifact_id: "a_1",
        kind: "answer_submitted",
        roles: { AB: "hypotenuse", BC: "leg", AC: "leg" },
      },
    ]);
  });

  it("a correct check locks the figure and Reset; a partial one leaves it open with neutral feedback", async () => {
    const onSubmit = reply("none", "none", "none", "partial", "none", "correct");
    const user = userEvent.setup();
    render(<GeometryConstruction payload={label} lang="en" onSubmit={onSubmit} />);
    await markAll(user, { AC: "leg", BC: "hypotenuse", AB: "leg" });
    await user.click(screen.getByTestId("gc-check"));
    await waitFor(() =>
      expect(screen.getByTestId("gc-feedback").textContent).toContain("Part of this is right."),
    );
    expect(screen.getByTestId("gc-feedback").textContent).not.toMatch(/\d|AB|hypotenuse/);
    expect((screen.getByTestId("gc-reset") as HTMLButtonElement).disabled).toBe(false);
    await markAll(user, { AB: "hypotenuse", BC: "leg" });
    await user.click(screen.getByTestId("gc-check"));
    await waitFor(() => expect(screen.getByTestId("gc-feedback").textContent).toContain("Correct"));
    expect((screen.getByTestId("gc-reset") as HTMLButtonElement).disabled).toBe(true);
    expect((screen.getByTestId("gc-check") as HTMLButtonElement).disabled).toBe(true);
    expect((screen.getByTestId("gc-side-AB") as HTMLButtonElement).disabled).toBe(true);
  });

  it("Reset clears the marks and tells the server once there was something to clear", async () => {
    const onSubmit = reply();
    const user = userEvent.setup();
    render(<GeometryConstruction payload={label} lang="en" onSubmit={onSubmit} />);
    await user.click(screen.getByTestId("gc-reset"));
    expect(onSubmit).not.toHaveBeenCalled();
    await markAll(user, { AC: "leg" });
    await user.click(screen.getByTestId("gc-reset"));
    expect(onSubmit).toHaveBeenLastCalledWith({ artifact_id: "a_1", kind: "reset" });
    expect(screen.getByTestId("gc-tag-AC").textContent).toMatch(/Not marked/);
  });

  it("a reply of none (event cap) is no change: no feedback, no lock", async () => {
    const user = userEvent.setup();
    render(<GeometryConstruction payload={label} lang="en" onSubmit={reply()} />);
    await markAll(user, { AC: "leg", BC: "leg", AB: "hypotenuse" });
    await user.click(screen.getByTestId("gc-check"));
    await waitFor(() => expect((screen.getByTestId("gc-check") as HTMLButtonElement).disabled).toBe(false));
    expect(screen.getByTestId("gc-feedback").textContent).toBe("");
  });

  it("a reply of none on a mark (the 41st event) keeps the local mark, tag and legend, no error, and Check is graded", async () => {
    const user = userEvent.setup();
    const errors = vi.spyOn(console, "error").mockImplementation(() => undefined);
    const onSubmit = reply(); // every interaction answers "none"
    onSubmit.mockImplementation(async (s: { kind: string }) =>
      s.kind === "answer_submitted" ? "correct" : "none",
    );
    const { container } = render(<GeometryConstruction payload={label} lang="en" onSubmit={onSubmit} />);
    for (let i = 0; i < 20; i++) await markAll(user, { AC: i % 2 ? "leg" : "hypotenuse" });
    await markAll(user, { AC: "leg", BC: "leg", AB: "hypotenuse" });
    expect(screen.getByTestId("gc-tag-AB").textContent).toMatch(/hypotenuse/);
    expect(screen.getByTestId("gc-role-tag-AB").textContent).toBe("c");
    expect(screen.getByTestId("gc-legend").querySelectorAll("li")).toHaveLength(3);
    expect(container.querySelector("[role='alert']")).toBeNull();
    await user.click(screen.getByTestId("gc-check"));
    await waitFor(() => expect(screen.getByTestId("gc-feedback").textContent).toMatch(/Correct/));
    expect((screen.getByTestId("gc-reset") as HTMLButtonElement).disabled).toBe(true);
    expect(errors).not.toHaveBeenCalled();
    errors.mockRestore();
  });

  it("a failed call shows the retry banner and keeps the marks", async () => {
    const onSubmit = vi
      .fn()
      .mockResolvedValueOnce("none")
      .mockResolvedValueOnce("none")
      .mockResolvedValueOnce("none");
    onSubmit.mockRejectedValue(new Error("x"));
    const user = userEvent.setup();
    render(<GeometryConstruction payload={label} lang="en" onSubmit={onSubmit} />);
    await markAll(user, { AC: "leg", BC: "leg", AB: "hypotenuse" });
    await user.click(screen.getByTestId("gc-check"));
    await waitFor(() => expect(screen.getByRole("alert")).toBeTruthy());
    expect(screen.getByTestId("gc-tag-AB").textContent).toMatch(/hypotenuse/);
  });

  it("Escape in the parts group clears the selection", async () => {
    const user = userEvent.setup();
    render(<GeometryConstruction payload={label} lang="en" onSubmit={reply()} />);
    await user.click(screen.getByTestId("gc-side-AB"));
    expect(screen.getByTestId("gc-side-AB").getAttribute("aria-pressed")).toBe("true");
    await user.keyboard("{Escape}");
    expect(screen.getByTestId("gc-side-AB").getAttribute("aria-pressed")).toBe("false");
  });

  it("the keyboard alone completes the flow (Tab, Enter)", async () => {
    const onSubmit = reply("none", "none", "none", "correct");
    const user = userEvent.setup();
    render(<GeometryConstruction payload={label} lang="en" onSubmit={onSubmit} />);
    const mark = async (side: string, role: string) => {
      screen.getByTestId(`gc-side-${side}`).focus();
      await user.keyboard("{Enter}");
      screen.getByTestId(`gc-role-${role}`).focus();
      await user.keyboard("{Enter}");
    };
    await mark("AB", "hypotenuse");
    await mark("BC", "leg");
    await mark("AC", "leg");
    screen.getByTestId("gc-check").focus();
    await user.keyboard("{Enter}");
    await waitFor(() => expect(screen.getByTestId("gc-feedback").textContent).toContain("Correct"));
  });
});

describe("mark_corresponding_parts", () => {
  it("a pair is made by choosing a vertex of each triangle, shown as a numbered tag, and Check needs three", async () => {
    const user = userEvent.setup();
    const { container } = render(<GeometryConstruction payload={pair} lang="en" onSubmit={reply()} />);
    expect((screen.getByTestId("gc-check") as HTMLButtonElement).disabled).toBe(true);
    await pairUp(user, [["A", "D"]]);
    expect(screen.getByTestId("gc-pair-1").textContent).toContain("Pair 1");
    expect(container.querySelectorAll("[data-pair='1']").length).toBe(2); // a tag on each vertex
    await pairUp(user, [
      ["B", "E"],
      ["C", "F"],
    ]);
    expect((screen.getByTestId("gc-check") as HTMLButtonElement).disabled).toBe(false);
  });

  it("a vertex belongs to at most one pair: re-pairing replaces; Remove deletes a pair", async () => {
    const user = userEvent.setup();
    render(<GeometryConstruction payload={pair} lang="en" onSubmit={reply()} />);
    await pairUp(user, [
      ["A", "D"],
      ["A", "E"],
    ]);
    expect(screen.getAllByTestId(/gc-pair-\d/)).toHaveLength(1);
    expect(screen.getByTestId("gc-pair-1").textContent).toMatch(/A.*E/s);
    await user.click(screen.getByTestId("gc-remove-1"));
    expect(screen.queryByTestId("gc-pair-1")).toBeNull();
  });

  it("choosing two vertices of the same triangle changes the selection instead of pairing", async () => {
    const user = userEvent.setup();
    render(<GeometryConstruction payload={pair} lang="en" onSubmit={reply()} />);
    await user.click(screen.getByTestId("gc-vertex-A"));
    await user.click(screen.getByTestId("gc-vertex-B"));
    expect(screen.queryByTestId("gc-pair-1")).toBeNull();
    expect(screen.getByTestId("gc-vertex-B").getAttribute("aria-pressed")).toBe("true");
    await user.keyboard("{Escape}");
    expect(screen.getByTestId("gc-vertex-B").getAttribute("aria-pressed")).toBe("false");
  });

  it("Check sends the three pairs and a wrong verdict is neutral", async () => {
    const onSubmit = reply("none", "none", "none", "incorrect");
    const user = userEvent.setup();
    render(<GeometryConstruction payload={pair} lang="he" onSubmit={onSubmit} />);
    await pairUp(user, [
      ["A", "E"],
      ["B", "F"],
      ["C", "D"],
    ]);
    await user.click(screen.getByTestId("gc-check"));
    await waitFor(() =>
      expect(screen.getByTestId("gc-feedback").textContent).toContain(he["gc.feedbackIncorrect"]),
    );
    expect(answers(onSubmit)).toEqual([
      {
        artifact_id: "a_2",
        kind: "answer_submitted",
        pairs: [
          ["A", "E"],
          ["B", "F"],
          ["C", "D"],
        ],
      },
    ]);
    expect(screen.getByTestId("gc-feedback").textContent).not.toMatch(/[A-F]/);
  });

  it("a correct check locks", async () => {
    const onSubmit = reply("none", "none", "none", "correct");
    const user = userEvent.setup();
    render(<GeometryConstruction payload={pair} lang="en" onSubmit={onSubmit} />);
    await pairUp(user, [
      ["A", "D"],
      ["B", "E"],
      ["C", "F"],
    ]);
    await user.click(screen.getByTestId("gc-check"));
    await waitFor(() => expect((screen.getByTestId("gc-reset") as HTMLButtonElement).disabled).toBe(true));
    expect((screen.getByTestId("gc-remove-1") as HTMLButtonElement).disabled).toBe(true);
  });
});

describe("show_solution and the leak guard", () => {
  it("labelling: the hypotenuse is drawn and named, no controls and no length", () => {
    const { container } = render(<GeometryConstruction payload={solvedLabel} lang="en" onSubmit={reply()} />);
    expect(screen.getByTestId("gc-solution").textContent).toMatch(/hypotenuse.*AB/);
    expect(screen.queryByTestId("gc-check")).toBeNull();
    expect(screen.queryByTestId("gc-role-leg")).toBeNull();
    expect(container.querySelector("[data-side='AB'] .gc-hypotenuse")).not.toBeNull();
    expect(container.querySelectorAll(".gc-leg")).toHaveLength(2);
    const svgText = [...container.querySelectorAll("svg text")].map((x) => x.textContent);
    expect(svgText).toContain("?"); // the unknown is still unknown
  });

  it("labelling: each side carries a one-letter tag (c, a, b) and the full terms are in an HTML legend", () => {
    const { container } = render(<GeometryConstruction payload={solvedLabel} lang="en" onSubmit={reply()} />);
    expect(screen.getByTestId("gc-role-tag-AB").textContent).toBe("c");
    expect(screen.getByTestId("gc-role-tag-AC").textContent).toBe("a");
    expect(screen.getByTestId("gc-role-tag-BC").textContent).toBe("b");
    const legend = screen.getByTestId("gc-legend");
    expect(legend.closest("svg")).toBeNull();
    expect(legend.textContent).toMatch(/hypotenuse/);
    expect(legend.querySelectorAll("li")).toHaveLength(3);
    const svgText = [...container.querySelectorAll("svg text")].map((x) => x.textContent ?? "");
    expect(svgText.every((x) => /^[A-Za-z0-9?.\u00b0 ]+$/.test(x))).toBe(true);
  });

  it("the SVG text is the same in he and en and has no Hebrew, the legend differs", () => {
    const texts: string[][] = [];
    for (const lang of ["he", "en"] as const) {
      const { container, unmount } = render(
        <GeometryConstruction payload={solvedLabel} lang={lang} onSubmit={reply()} />,
      );
      texts.push([...container.querySelectorAll("svg text")].map((x) => x.textContent ?? ""));
      expect(texts.at(-1)!.some((x) => /[\u0590-\u05FF]/.test(x))).toBe(false);
      expect(/[\u0590-\u05FF]/.test(screen.getByTestId("gc-legend").textContent ?? "")).toBe(lang === "he");
      unmount();
    }
    expect(texts[0]).toEqual(texts[1]);
  });

  it("layout: tags are at least 22 px at 360 px, disjoint from labels, centered on the side, inside the viewBox", () => {
    const { container } = render(<GeometryConstruction payload={solvedLabel} lang="en" onSubmit={reply()} />);
    const svg = container.querySelector("svg")!;
    const [vx, vy, vw, vh] = svg.getAttribute("viewBox")!.split(" ").map(Number) as [
      number,
      number,
      number,
      number,
    ];
    const px = 320 / vw; // rendered pixels per unit at a 360 px screen
    const boxes: { n: string; x0: number; x1: number; y0: number; y1: number }[] = [];
    for (const s of ["AB", "AC", "BC"]) {
      const g = screen.getByTestId(`gc-role-tag-${s}`);
      const shape = g.querySelector("circle, rect")!;
      const r =
        shape.tagName === "circle"
          ? Number(shape.getAttribute("r"))
          : Number(shape.getAttribute("width")) / 2;
      expect(2 * r * px).toBeGreaterThanOrEqual(21.5);
      expect(Number(g.querySelector("text")!.style.fontSize.replace("px", "")) * px).toBeGreaterThanOrEqual(
        13.5,
      );
      const cx = Number(shape.getAttribute("cx") ?? Number(shape.getAttribute("x")) + r);
      const cy = Number(shape.getAttribute("cy") ?? Number(shape.getAttribute("y")) + r);
      boxes.push({ n: s, x0: cx - r, x1: cx + r, y0: cy - r, y1: cy + r });
      expect(cx - r).toBeGreaterThanOrEqual(vx);
      expect(cx + r).toBeLessThanOrEqual(vx + vw);
      expect(cy - r).toBeGreaterThanOrEqual(vy);
      expect(cy + r).toBeLessThanOrEqual(vy + vh);
    }
    for (const t of container.querySelectorAll("svg text:not(.gc-role-tag)")) {
      const x = Number(t.getAttribute("x"));
      const y = Number(t.getAttribute("y"));
      expect(x).toBeGreaterThan(vx);
      expect(x).toBeLessThan(vx + vw);
      expect(y).toBeGreaterThan(vy);
      expect(y).toBeLessThan(vy + vh);
      for (const b of boxes)
        expect(
          x < b.x0 - 4 || x > b.x1 + 4 || y < b.y0 - 8 || y > b.y1 + 8,
          `${t.textContent} vs ${b.n}`,
        ).toBe(true);
    }
    for (let i = 0; i < boxes.length; i++)
      for (let j = i + 1; j < boxes.length; j++) {
        const [p, q] = [boxes[i]!, boxes[j]!];
        expect(p.x1 < q.x0 || q.x1 < p.x0 || p.y1 < q.y0 || q.y1 < p.y0).toBe(true);
      }
  });

  it("student mode: a tag and its legend row appear only for a role the student marked", async () => {
    const user = userEvent.setup();
    const { container } = render(<GeometryConstruction payload={label} lang="en" onSubmit={reply()} />);
    expect(container.querySelector("[data-testid^='gc-role-tag']")).toBeNull();
    expect(screen.queryByTestId("gc-legend")).toBeNull();
    await markAll(user, { AC: "leg" });
    expect(screen.getByTestId("gc-role-tag-AC").textContent).toBe("a");
    expect(screen.getByTestId("gc-legend").querySelectorAll("li")).toHaveLength(1);
    expect(screen.queryByTestId("gc-role-tag-AB")).toBeNull();
    await markAll(user, { AB: "hypotenuse" });
    expect(screen.getByTestId("gc-role-tag-AB").textContent).toBe("c");
    expect(screen.getByTestId("gc-legend").querySelectorAll("li")).toHaveLength(2);
  });

  it("the viewBox covers every figure vertex and label for the 360 px pairing figure too", () => {
    const { container } = render(<GeometryConstruction payload={pair} lang="en" onSubmit={reply()} />);
    const [vx, vy, vw, vh] = container
      .querySelector("svg")!
      .getAttribute("viewBox")!
      .split(" ")
      .map(Number) as [number, number, number, number];
    for (const t of container.querySelectorAll("svg text")) {
      expect(Number(t.getAttribute("x"))).toBeGreaterThan(vx);
      expect(Number(t.getAttribute("x"))).toBeLessThan(vx + vw);
      expect(Number(t.getAttribute("y"))).toBeGreaterThan(vy);
      expect(Number(t.getAttribute("y"))).toBeLessThan(vy + vh);
    }
  });

  it("pairing: the pairs are linked and listed, no controls", () => {
    const { container } = render(<GeometryConstruction payload={solvedPair} lang="he" onSubmit={reply()} />);
    expect(container.querySelectorAll(".gc-link")).toHaveLength(3);
    expect(screen.getByTestId("gc-solution-pair-1").textContent).toMatch(/A.*D/s);
    expect(screen.queryByTestId("gc-check")).toBeNull();
    expect(container.querySelectorAll("svg text").length).toBeGreaterThan(0);
    expect([...container.querySelectorAll("svg text")].some((x) => /[֐-׿]/.test(x.textContent ?? ""))).toBe(
      false,
    );
  });

  it("the payload check accepts the three modes and refuses answer-bearing keys before rung 4", () => {
    for (const p of [label, pair, solvedLabel, solvedPair]) expect(isGeometryPayload(p)).toBe(true);
    for (const extra of [
      { solution: { hypotenuse: "AB", legs: ["AC", "BC"] } },
      { roles: { AB: "hypotenuse" } },
      { correspondence: [["A", "D"]] },
      { pairs: [["A", "D"]] },
      { hypotenuse: "AB" },
    ])
      expect(isGeometryPayload({ ...label, ...extra })).toBe(false);
    expect(isGeometryPayload({ ...pair, correspondence: [["A", "D"]] })).toBe(false);
  });

  it("the payload check refuses a malformed figure", () => {
    const f = label.figures[0]!;
    const bad: unknown[] = [
      null,
      { ...label, schema_version: "9" },
      { ...label, mode: "find_missing_side" },
      { ...label, mode: "mark_corresponding_parts" },
      { ...label, figures: [] },
      { ...label, figures: [f, f] },
      { ...label, figures: [{ ...f, vertices: { A: [1, 1], B: [2, 2] } }] },
      { ...label, figures: [{ ...f, vertices: { ...f.vertices, A: [999, 1] } }] },
      { ...label, figures: [{ ...f, sides: { ...f.sides, AB: 5 } }] }, // the unknown side has a length
      { ...label, figures: [{ ...f, labels: "אבג" }] },
      { ...label, figures: [{ ...f, right_angle_at: "Z" }] },
      { ...label, view: { w: 0, h: 10 } },
      { ...solvedLabel, solution: { hypotenuse: "AB" } },
      { ...solvedPair, solution: { pairs: [["A", "D"]] } },
      { ...pair, figures: [pair.figures[0]] },
    ];
    for (const p of bad) expect(isGeometryPayload(p)).toBe(false);
  });
});

describe("strings", () => {
  const keys = Object.keys(he).filter((k) => k.startsWith("gc."));
  it("every gc.* key from the spec is in both tables, unverified, and every {term:id} resolves", () => {
    expect(keys).toHaveLength(23);
    expect(Object.keys(en).filter((k) => k.startsWith("gc."))).toEqual(keys);
    const metaKeys = (meta as unknown as { keys: Record<string, { he: boolean; en: boolean }> }).keys;
    for (const k of keys) {
      expect(metaKeys[k], k).toEqual(expect.objectContaining({ he: false, en: false }));
      for (const table of [he, en] as Record<string, string>[])
        for (const m of table[k]!.matchAll(/\{term:([a-z0-9-]+)\}/g))
          expect(TERMS[m[1]!], `${k} ${m[1]}`).toBeTruthy();
    }
  });

  it("no gc string types a Hebrew glossary term, has a digit or '!', and placeholders match across languages", () => {
    const heTerms = Object.values(TERMS)
      .map((x) => x.he)
      .filter((x) => x.length >= 3);
    for (const k of keys) {
      const literal = (he as Record<string, string>)[k]!.replace(/\{[^}]*\}/g, " ");
      for (const term of heTerms)
        expect(new RegExp(`(?<![֐-׿])${term}(?![֐-׿])`).test(literal), `${k} ${term}`).toBe(false);
      for (const s of [(he as Record<string, string>)[k]!, (en as Record<string, string>)[k]!]) {
        expect(/\d/.test(s), k).toBe(false);
        expect(s.includes("!"), k).toBe(false);
      }
      const ph = (s: string) => new Set([...s.matchAll(/\{(?!term:)(\w+)\}/g)].map((m) => m[1]));
      expect(ph((he as Record<string, string>)[k]!), k).toEqual(ph((en as Record<string, string>)[k]!));
    }
  });

  it("the feedback strings equal the spec and the other templates", () => {
    expect(he["gc.feedbackPartial"]).toBe(he["eb.feedbackPartial"]);
    expect(en["gc.feedbackIncorrect"]).toBe(en["eb.feedbackIncorrect"]);
    expect(he["gc.feedbackCorrect"]).toBe("נכון");
    expect(en["gc.feedbackCorrect"]).toBe("Correct");
  });

  it("no string states a role, a length or a pair before the student's own choice", () => {
    for (const k of [
      "gc.title.roles",
      "gc.title.pairs",
      "gc.part.side",
      "gc.feedbackPartial",
      "gc.feedbackIncorrect",
    ]) {
      for (const s of [(he as Record<string, string>)[k]!, (en as Record<string, string>)[k]!])
        expect(/\{n\}|\{role\}/.test(s)).toBe(false);
    }
  });
});
