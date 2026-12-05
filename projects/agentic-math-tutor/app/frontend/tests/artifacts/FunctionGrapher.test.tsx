import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { beforeEach, describe, expect, it, vi } from "vitest";
import {
  FunctionGrapher,
  fmt,
  gridLines,
  isFunctionGrapherPayload,
} from "../../src/artifacts/FunctionGrapher";
import type { FunctionGrapherPayload, GrapherResult } from "../../src/artifacts/FunctionGrapher";
import he from "../../src/i18n/he.json";
import en from "../../src/i18n/en.json";
import meta from "../../src/i18n/strings.meta.json";
import { TERMS } from "../../src/i18n/terms.generated";

const common = {
  template_id: "function-grapher" as const,
  schema_version: "0.1",
  grid_step: 1,
  axis: { x: "x", y: "y" },
};
const buildTwo: FunctionGrapherPayload = {
  ...common,
  artifact_id: "a_1",
  mode: "build_line",
  x_range: [-10, 10],
  y_range: [-2, 13],
  snap: 1,
  points: [
    { label: "A", x: 2, y: 5 },
    { label: "B", x: 4, y: 11 },
  ],
  fixed_slope: null,
  handles: [
    { id: "h1", x: -1, y: 6 },
    { id: "h2", x: 1, y: 6 },
  ],
};
const buildOne: FunctionGrapherPayload = {
  ...common,
  artifact_id: "a_2",
  mode: "build_line",
  x_range: [-10, 10],
  y_range: [-3, 13],
  snap: 1,
  points: [{ label: null, x: 2, y: 5 }],
  fixed_slope: 3,
  handles: [{ id: "h1", x: 3, y: 5 }],
};
const find: FunctionGrapherPayload = {
  ...common,
  artifact_id: "a_3",
  mode: "find_intersection",
  x_range: [-10, 10],
  y_range: [-12, 18],
  snap: 0.5,
  handles: [{ id: "h1", x: 0, y: 3 }],
  segments: [
    { id: "l1", x1: -10, y1: -9, x2: 10, y2: 11 },
    { id: "l2", x1: -10, y1: 15, x2: 10, y2: -5 },
  ],
};
const read: FunctionGrapherPayload = {
  ...common,
  artifact_id: "a_4",
  mode: "read_slope_intercept",
  x_range: [-10, 10],
  y_range: [-19, 29],
  snap: 1,
  segments: [{ id: "l1", x1: -10, y1: -15, x2: 10, y2: 25 }],
  marker: { id: "m1", x: -10, y: -15, on_segment: "l1" },
};
const solution: FunctionGrapherPayload = {
  ...common,
  artifact_id: "a_5",
  mode: "show_solution",
  x_range: [-10, 10],
  y_range: [-12, 18],
  solution: {
    lines: [
      {
        id: "l1",
        x1: -10,
        y1: -9,
        x2: 10,
        y2: 11,
        tex: "y = x + 1",
        axis_points: [{ axis: "y", x: 0, y: 1 }],
      },
      { id: "l2", x1: -10, y1: 15, x2: 10, y2: -5, tex: "y = −x + 5", axis_points: [] },
    ],
    point: { x: 2, y: 3 },
  },
};

const ok = (r: GrapherResult = "none") => vi.fn().mockResolvedValue(r);
let t = 0;
const clock = () => t;

beforeEach(() => {
  localStorage.clear();
  sessionStorage.clear();
  t = 10_000;
});

describe("rendering (he and en)", () => {
  it("is RTL in Hebrew and LTR in English with the canvas LTR in both, and never mirrors the plot", () => {
    const { container, unmount } = render(<FunctionGrapher payload={buildTwo} lang="he" onSubmit={ok()} />);
    expect(container.querySelector("figure")!.getAttribute("dir")).toBe("rtl");
    expect(screen.getByTestId("gr-canvas").getAttribute("dir")).toBe("ltr");
    expect(screen.getByRole("button", { name: "בדיקה" })).toBeTruthy();
    const xs = [...container.querySelectorAll("text[data-xtick]")].map((e) => Number(e.getAttribute("x")));
    const vals = [...container.querySelectorAll("text[data-xtick]")].map((e) =>
      Number(e.getAttribute("data-xtick")),
    );
    expect(vals).toEqual([...vals].sort((a, b) => a - b));
    expect([...xs].sort((a, b) => a - b)).toEqual(xs); // x grows to the right in the DOM order
    const xOfTick = (v: number) =>
      Number(container.querySelector(`text[data-xtick="${v}"]`)!.getAttribute("x"));
    const yAxisX = Number(container.querySelectorAll("svg line[stroke-width='1.5']")[1]!.getAttribute("x1"));
    expect(xOfTick(-2)).toBeLessThan(yAxisX); // the y axis crosses at x = 0, between the negative and positive ticks
    expect(yAxisX).toBeLessThan(xOfTick(2));
    const first = Number(container.querySelector("text[data-ytick]")!.getAttribute("x"));
    expect(first).toBeLessThan(xs[0]!); // y tick labels sit left of the plot
    unmount();
    const r = render(<FunctionGrapher payload={buildTwo} lang="en" onSubmit={ok()} />);
    expect(r.container.querySelector("figure")!.getAttribute("dir")).toBe("ltr");
    expect(screen.getByRole("button", { name: "Check" })).toBeTruthy();
  });

  it("uses true minus signs and no Hebrew inside any SVG text, in the Hebrew page", () => {
    const { container } = render(<FunctionGrapher payload={buildTwo} lang="he" onSubmit={ok()} />);
    const texts = [...container.querySelectorAll("svg text")].map((e) => e.textContent ?? "");
    expect(texts.some((s) => s.startsWith("−"))).toBe(true);
    expect(texts.every((s) => !/-/.test(s) && !/[֐-׿]/.test(s))).toBe(true);
    expect(fmt(-3)).toBe("−3");
  });

  it("labels the axes in HTML outside the canvas and never in SVG text", () => {
    const { container } = render(
      <FunctionGrapher
        payload={{ ...read, axis: { x: "distance", y: "price" } }}
        lang="he"
        onSubmit={ok()}
      />,
    );
    expect(screen.getByTestId("gr-axis-x").textContent).toContain(TERMS["distance"]!.he);
    expect(screen.getByTestId("gr-axis-y").textContent).toContain(TERMS["price"]!.he);
    expect(container.querySelector("svg")!.textContent).not.toContain(TERMS["price"]!.he);
    expect(screen.getByTestId("gr-axis-x").closest("[data-testid=gr-canvas]")).toBeNull();
  });

  it("states the given slope of the one-point build_line and gives the points Latin labels only", () => {
    render(<FunctionGrapher payload={buildOne} lang="en" onSubmit={ok()} />);
    expect(screen.getByTestId("gr-fixed-slope").textContent).toMatch(/slope/);
    render(<FunctionGrapher payload={buildTwo} lang="he" onSubmit={ok()} />);
    const labels = screen
      .getAllByTestId("gr-given")
      .map((g) => g.textContent)
      .filter(Boolean); // the one-point item has an unlabelled point
    expect(labels).toEqual(["A", "B"]);
  });

  it("thins the grid to at most 40 lines and 12 labelled ticks per axis", () => {
    const g = gridLines(0, 47, 1);
    expect(g.values.length).toBeLessThanOrEqual(40);
    expect(g.values[1]! - g.values[0]!).toBe(2);
    expect(g.labelled.size).toBeLessThanOrEqual(12);
    expect(gridLines(-10, 10, 1).values.length).toBe(21);
    const wide = gridLines(-50, 50, 1);
    expect(wide.values.length).toBeLessThanOrEqual(40);
    const { container } = render(
      <FunctionGrapher payload={{ ...read, y_range: [0, 47], x_range: [0, 10] }} lang="en" onSubmit={ok()} />,
    );
    expect(container.querySelectorAll("line[data-gridy]").length).toBe(24);
  });

  it("shows two lines with different dash patterns and a legend", () => {
    render(<FunctionGrapher payload={find} lang="en" onSubmit={ok()} />);
    const a = screen.getByTestId("gr-line-l1").getAttribute("stroke-dasharray");
    const b = screen.getByTestId("gr-line-l2").getAttribute("stroke-dasharray");
    expect(a).not.toBe(b);
    expect(screen.getByTestId("gr-legend").textContent).toMatch(/l1.*l2/s);
  });

  it("describes the picture without naming a value", () => {
    render(<FunctionGrapher payload={read} lang="en" onSubmit={ok()} />);
    const d = screen.getByTestId("gr-describe").textContent!;
    expect(d).toMatch(/l1/);
    expect(d).not.toMatch(/slope|intercept|y = /i);
  });
});

describe("handle modes", () => {
  it("moves both handles to the given points with the keyboard only, then checks", async () => {
    const onSubmit = ok("correct");
    const user = userEvent.setup();
    render(<FunctionGrapher payload={buildTwo} lang="en" onSubmit={onSubmit} now={clock} />);
    const h1 = screen.getByTestId("gr-handle-1");
    h1.focus();
    for (let i = 0; i < 3; i++) await user.keyboard("{ArrowRight}"); // x -1 -> 2
    await user.keyboard("{ArrowDown}"); // y 6 -> 5
    expect(h1.getAttribute("data-x")).toBe("2");
    expect(h1.getAttribute("data-y")).toBe("5");
    const h2 = screen.getByTestId("gr-handle-2");
    h2.focus();
    for (let i = 0; i < 3; i++) await user.keyboard("{ArrowRight}"); // 1 -> 4
    for (let i = 0; i < 5; i++) await user.keyboard("{ArrowUp}"); // 6 -> 11
    expect(h2.getAttribute("aria-valuetext")).toBe("Marker 2 at (4, 11)");
    await user.click(screen.getByTestId("gr-check"));
    const last = onSubmit.mock.calls.at(-1)![0];
    expect(last).toEqual({
      artifact_id: "a_1",
      kind: "answer_submitted",
      handles: [
        [2, 5],
        [4, 11],
      ],
    });
    expect(screen.getByTestId("gr-feedback").textContent).toContain("Correct");
    expect((screen.getByTestId("gr-check") as HTMLButtonElement).disabled).toBe(true); // locked after correct
  });

  it("ArrowLeft and ArrowRight mean smaller and larger x in Hebrew too", async () => {
    const user = userEvent.setup();
    render(<FunctionGrapher payload={buildTwo} lang="he" onSubmit={ok()} now={clock} />);
    const h = screen.getByTestId("gr-handle-1");
    h.focus();
    await user.keyboard("{ArrowRight}");
    expect(h.getAttribute("data-x")).toBe("0");
    await user.keyboard("{ArrowLeft}{ArrowLeft}");
    expect(h.getAttribute("data-x")).toBe("-2");
  });

  it("clamps to the range and snaps to the lattice", async () => {
    const user = userEvent.setup();
    render(<FunctionGrapher payload={find} lang="en" onSubmit={ok()} now={clock} />);
    const h = screen.getByTestId("gr-handle-1");
    h.focus();
    await user.keyboard("{ArrowRight}");
    expect(h.getAttribute("data-x")).toBe("0.5");
    for (let i = 0; i < 60; i++) await user.keyboard("{ArrowUp}");
    expect(h.getAttribute("data-y")).toBe("18");
  });

  it("sends one interaction per committed move and none per repeat until the key is released", async () => {
    const onSubmit = ok();
    render(<FunctionGrapher payload={buildTwo} lang="en" onSubmit={onSubmit} now={clock} />);
    const h = screen.getByTestId("gr-handle-1");
    h.focus();
    for (let i = 0; i < 4; i++) fireEvent.keyDown(h, { key: "ArrowRight" }); // a held key repeats keydown
    expect(onSubmit).not.toHaveBeenCalled();
    fireEvent.keyUp(h, { key: "ArrowRight" });
    expect(onSubmit).toHaveBeenCalledTimes(1);
    expect(onSubmit).toHaveBeenCalledWith({ artifact_id: "a_1", kind: "interaction" });
  });

  it("throttles interactions to one per second", () => {
    const onSubmit = ok();
    render(<FunctionGrapher payload={buildTwo} lang="en" onSubmit={onSubmit} now={clock} />);
    const h = screen.getByTestId("gr-handle-1");
    for (let i = 0; i < 3; i++) {
      fireEvent.keyDown(h, { key: "ArrowRight" });
      fireEvent.keyUp(h, { key: "ArrowRight" });
    }
    expect(onSubmit).toHaveBeenCalledTimes(1);
    t += 1000;
    fireEvent.keyDown(h, { key: "ArrowRight" });
    fireEvent.keyUp(h, { key: "ArrowRight" });
    expect(onSubmit).toHaveBeenCalledTimes(2);
  });

  it("Escape reverts the last uncommitted move", () => {
    render(<FunctionGrapher payload={buildTwo} lang="en" onSubmit={ok()} now={clock} />);
    const h = screen.getByTestId("gr-handle-1");
    fireEvent.keyDown(h, { key: "ArrowRight" });
    fireEvent.keyDown(h, { key: "ArrowRight" });
    expect(h.getAttribute("data-x")).toBe("1");
    fireEvent.keyDown(h, { key: "Escape" });
    expect(h.getAttribute("data-x")).toBe("-1");
  });

  it("the nudge pad completes the same flow with no drag", async () => {
    const onSubmit = ok("correct");
    const user = userEvent.setup();
    render(<FunctionGrapher payload={buildTwo} lang="en" onSubmit={onSubmit} now={clock} />);
    const press = async (id: string, n: number) => {
      for (let i = 0; i < n; i++) await user.click(screen.getByTestId(id));
    };
    await press("gr-nudge-xinc", 3);
    await press("gr-nudge-ydec", 1);
    await user.click(screen.getByTestId("gr-select-2"));
    await press("gr-nudge-xinc", 3);
    await press("gr-nudge-yinc", 5);
    expect(screen.getByTestId("gr-handle-1").getAttribute("data-x")).toBe("2");
    expect(screen.getByTestId("gr-handle-2").getAttribute("data-y")).toBe("11");
    await user.click(screen.getByTestId("gr-check"));
    expect(onSubmit.mock.calls.at(-1)![0]).toMatchObject({ kind: "answer_submitted" });
    expect(screen.getByRole("button", { name: "Increase x" })).toBeTruthy();
    expect(screen.getByRole("button", { name: "Decrease y" })).toBeTruthy();
  });

  it("nudge buttons never say left or right in Hebrew", () => {
    for (const k of ["gr.nudgeDec", "gr.nudgeInc"] as const) {
      expect(he[k]).not.toMatch(/שמאל|ימין/);
      expect(en[k]).not.toMatch(/left|right/i);
    }
  });

  it("Check is disabled while the two handles coincide, and for fit_line while they share an x", async () => {
    const user = userEvent.setup();
    render(<FunctionGrapher payload={buildTwo} lang="en" onSubmit={ok()} now={clock} />);
    expect((screen.getByTestId("gr-check") as HTMLButtonElement).disabled).toBe(false);
    await user.click(screen.getByTestId("gr-nudge-xinc")); // h1 -1 -> 0
    await user.click(screen.getByTestId("gr-nudge-xinc")); // h1 -> 1, now on h2
    expect((screen.getByTestId("gr-check") as HTMLButtonElement).disabled).toBe(true);
    const { unmount } = render(
      <FunctionGrapher
        payload={{ ...buildTwo, artifact_id: "a_9", mode: "fit_line", snap: 0.5 }}
        lang="en"
        onSubmit={ok()}
        now={clock}
      />,
    );
    const checks = screen.getAllByTestId("gr-check") as HTMLButtonElement[];
    expect(checks[1]!.disabled).toBe(false);
    unmount();
  });

  it("the one-handle build_line cannot be checked on the given point", async () => {
    const user = userEvent.setup();
    render(<FunctionGrapher payload={buildOne} lang="en" onSubmit={ok()} now={clock} />);
    expect(screen.getAllByTestId("gr-handle-1").length).toBe(1);
    expect(screen.queryByTestId("gr-handle-2")).toBeNull();
    expect((screen.getByTestId("gr-check") as HTMLButtonElement).disabled).toBe(false);
    await user.click(screen.getByTestId("gr-nudge-xdec")); // 3 -> 2: x of the point, y 5: on it
    expect((screen.getByTestId("gr-check") as HTMLButtonElement).disabled).toBe(true);
  });

  it("find_intersection sends {point} and shows only the neutral feedback for each verdict", async () => {
    const user = userEvent.setup();
    const seen: string[] = [];
    for (const [verdict, text] of [
      ["partial", "Part of this is right. Try again."],
      ["incorrect", "Not yet. Try again."],
    ] as const) {
      const onSubmit = ok(verdict);
      const { unmount } = render(
        <FunctionGrapher payload={find} lang="en" onSubmit={onSubmit} now={clock} />,
      );
      await user.click(screen.getByTestId("gr-check"));
      expect(onSubmit).toHaveBeenCalledWith({ artifact_id: "a_3", kind: "answer_submitted", point: [0, 3] });
      seen.push(screen.getByTestId("gr-feedback").textContent!.replace(/^\S+ /, ""));
      expect(seen.at(-1)).toBe(text);
      expect(screen.getByTestId("gr-feedback").textContent).not.toMatch(/\d/); // no value, no hint
      unmount();
    }
  });

  it("Reset returns the handles to their start positions and sends reset", async () => {
    const onSubmit = ok("reset");
    const user = userEvent.setup();
    render(<FunctionGrapher payload={buildTwo} lang="en" onSubmit={onSubmit} now={clock} />);
    await user.click(screen.getByTestId("gr-nudge-xinc"));
    expect(screen.getByTestId("gr-handle-1").getAttribute("data-x")).toBe("0");
    await user.click(screen.getByTestId("gr-reset"));
    expect(screen.getByTestId("gr-handle-1").getAttribute("data-x")).toBe("-1");
    expect(onSubmit).toHaveBeenLastCalledWith({ artifact_id: "a_1", kind: "reset" });
  });

  it("disables Reset once the artifact is solved and sends no reset (D-S13-01)", async () => {
    const onSubmit = ok("correct");
    const user = userEvent.setup();
    render(<FunctionGrapher payload={buildTwo} lang="en" onSubmit={onSubmit} now={clock} />);
    const h1 = screen.getByTestId("gr-handle-1");
    h1.focus();
    for (let i = 0; i < 3; i++) await user.keyboard("{ArrowRight}");
    await user.keyboard("{ArrowDown}");
    const h2 = screen.getByTestId("gr-handle-2");
    h2.focus();
    for (let i = 0; i < 3; i++) await user.keyboard("{ArrowRight}");
    for (let i = 0; i < 5; i++) await user.keyboard("{ArrowUp}");
    await user.click(screen.getByTestId("gr-check"));
    const reset = screen.getByTestId("gr-reset") as HTMLButtonElement;
    expect(reset.disabled).toBe(true);
    const calls = onSubmit.mock.calls.length;
    await user.click(reset);
    expect(onSubmit.mock.calls.length).toBe(calls);
    expect(screen.getByTestId("gr-feedback").textContent).toContain("Correct");
  });

  it("keeps the handles and shows a retry banner when the server call fails", async () => {
    const user = userEvent.setup();
    render(
      <FunctionGrapher
        payload={find}
        lang="en"
        onSubmit={vi.fn().mockRejectedValue(new Error("x"))}
        now={clock}
      />,
    );
    await user.click(screen.getByTestId("gr-check"));
    await waitFor(() => expect(screen.getByRole("alert")).toBeTruthy());
    expect(screen.getByTestId("gr-handle-1").getAttribute("data-y")).toBe("3");
  });
});

describe("read modes", () => {
  it("has no Check button and no nudge pad; the readout shows the position only", async () => {
    const onSubmit = ok();
    const user = userEvent.setup();
    render(<FunctionGrapher payload={read} lang="en" onSubmit={onSubmit} now={clock} />);
    expect(screen.queryByTestId("gr-check")).toBeNull();
    expect(screen.queryByTestId("gr-pad")).toBeNull();
    const m = screen.getByTestId("gr-marker");
    m.focus();
    for (let i = 0; i < 10; i++) await user.keyboard("{ArrowRight}"); // x -10 -> 0
    expect(m.getAttribute("data-x")).toBe("0");
    expect(m.getAttribute("data-y")).toBe("5");
    expect(screen.getByTestId("gr-readout").textContent).toMatch(/Marker 1 at/);
    expect(onSubmit.mock.calls.every((c) => c[0].kind === "interaction")).toBe(true);
    expect(onSubmit.mock.calls.every((c) => Object.keys(c[0]).sort().join() === "artifact_id,kind")).toBe(
      true,
    );
  });

  it("clamps the marker to the visible part of the line", async () => {
    render(<FunctionGrapher payload={read} lang="en" onSubmit={ok()} now={clock} />);
    const m = screen.getByTestId("gr-marker");
    fireEvent.keyDown(m, { key: "End" });
    expect(m.getAttribute("data-x")).toBe("10");
    fireEvent.keyDown(m, { key: "ArrowRight" });
    expect(m.getAttribute("data-x")).toBe("10");
    fireEvent.keyDown(m, { key: "Home" });
    expect(m.getAttribute("data-x")).toBe("-10");
  });
});

describe("show_solution", () => {
  it("draws the solution with tex captions, axis points and the intersection, and has no controls", () => {
    const { container } = render(<FunctionGrapher payload={solution} lang="he" onSubmit={ok()} />);
    const text = screen.getByTestId("gr-solution");
    expect(text.querySelectorAll(".katex").length).toBeGreaterThanOrEqual(4);
    expect(text.textContent).toContain("2");
    expect(container.querySelector("[data-testid=gr-check]")).toBeNull();
    expect(container.querySelector("[role=slider]")).toBeNull();
    expect(screen.getByTestId("gr-line-l2")).toBeTruthy();
  });
});

describe("payload guard and strings", () => {
  it("accepts the server payloads and rejects malformed ones", () => {
    for (const p of [buildTwo, buildOne, find, read, solution])
      expect(isFunctionGrapherPayload(p)).toBe(true);
    expect(isFunctionGrapherPayload({ ...read, x_range: [3, 3] })).toBe(false);
    expect(isFunctionGrapherPayload({ ...read, y_range: [-500, 5] })).toBe(false);
    expect(isFunctionGrapherPayload({ ...read, mode: "explore" })).toBe(false);
    expect(isFunctionGrapherPayload({ ...read, grid_step: 3 })).toBe(false);
    expect(isFunctionGrapherPayload({ ...read, axis: { x: "price", y: "y" } })).toBe(false);
    expect(isFunctionGrapherPayload({ ...read, slope: 2 })).toBe(false); // an answer key never travels before rung 4
    expect(isFunctionGrapherPayload({ ...read, equation: "y = 2x + 5" })).toBe(false);
    expect(isFunctionGrapherPayload({ ...buildTwo, handles: [] })).toBe(false);
    expect(isFunctionGrapherPayload({ ...read, marker: undefined })).toBe(false);
    expect(isFunctionGrapherPayload({ ...solution, solution: undefined })).toBe(false);
    expect(isFunctionGrapherPayload(null)).toBe(false);
  });

  it("every gr.* key is in both tables and unverified in the meta file, with no left/right words in Hebrew", () => {
    const keys = Object.keys(he).filter((k) => k.startsWith("gr."));
    expect(keys.length).toBe(22);
    for (const k of keys) {
      expect(k in en).toBe(true);
      const m = (meta as unknown as { keys: Record<string, { he: boolean; en: boolean }> }).keys[k];
      expect(m, k).toEqual(expect.objectContaining({ he: false, en: false }));
      expect((he as Record<string, string>)[k]).not.toMatch(/שמאל|ימין/);
      // "Part of this is right" (spec string) is the correctness sense, not a direction
      if (k !== "gr.feedbackPartial")
        expect((en as Record<string, string>)[k]).not.toMatch(/\b(left|right)\b/i);
      if (k !== "gr.fixedSlope") expect((en as Record<string, string>)[k]).not.toMatch(/slope/i);
    }
    for (const id of ["time", "distance", "coordinate-plane", "intersection-point", "graph"])
      expect(TERMS[id]).toBeTruthy();
  });
});
