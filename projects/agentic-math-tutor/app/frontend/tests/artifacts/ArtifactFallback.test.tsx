// AC-20.4 and AC-20.5: an artifact that fails to render is replaced by a text description of the task; the chat continues;
// nothing of the error is shown; the failure log holds the template id and a reason code only (no content).
import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { ArtifactBoundary } from "../../src/artifacts/ArtifactBoundary";
import { setArtifactFault } from "../../src/artifacts/fault";
import { artifactFailedEvents, clearArtifactFailedEvents } from "../../src/artifacts/failureLog";
import { describeArtifact } from "../../src/artifacts/fallbackText";
import { TutorChat } from "../../src/screens/TutorChat";
import type { ArtifactPayload } from "../../src/api";
import { fakeApi } from "../fakeApi";

const base = { schema_version: "0.1" };
const table: Record<string, ArtifactPayload> = {
  "quick-quiz": {
    ...base,
    artifact_id: "a_q",
    template_id: "quick-quiz",
    mode: "multiple_choice",
    stem: "$3x + 2 > 11$",
    options: [
      { option_id: "o_aaaaaa", label: "$x > 3$" },
      { option_id: "o_bbbbbb", label: "$x < -3$" },
    ],
  },
  "number-line": {
    ...base,
    artifact_id: "a_n",
    template_id: "number-line",
    mode: "mark_solution",
    range: [-5, 10],
    step: 1,
    variable: "x",
  },
  "function-grapher": {
    ...base,
    artifact_id: "a_f",
    template_id: "function-grapher",
    mode: "build_line",
    x_range: [-10, 10],
    y_range: [-10, 10],
    grid_step: 1,
    axis: { x: "x", y: "y" },
  },
  "equation-balancer": {
    ...base,
    artifact_id: "a_e",
    template_id: "equation-balancer",
    mode: "apply_steps",
    variables: ["x", "y"],
  },
  "geometry-construction": {
    ...base,
    artifact_id: "a_g",
    template_id: "geometry-construction",
    mode: "label_legs_and_hypotenuse",
    figure_mode: "label_legs_and_hypotenuse",
    view: { w: 100, h: 100 },
    figures: [],
  },
} as unknown as Record<string, ArtifactPayload>;

const ids = Object.keys(table);
const payloads = (id: string): ArtifactPayload => {
  const p = table[id];
  if (!p) throw new Error(`no fixture ${id}`);
  return p;
};

beforeEach(() => {
  clearArtifactFailedEvents();
  vi.spyOn(console, "error").mockImplementation(() => undefined); // React logs a caught render error; not under test
});
afterEach(() => {
  setArtifactFault(null);
  vi.restoreAllMocks();
});

describe.each([
  ["he", "rtl"],
  ["en", "ltr"],
] as const)("artifact text fallback (%s, %s)", (lang, dir) => {
  it.each(ids)("%s: a description replaces the artifact, with no error detail", (id) => {
    setArtifactFault(id);
    const onFailed = vi.fn();
    const { container } = render(
      <ArtifactBoundary payload={payloads(id)} lang={lang} onFailed={onFailed}>
        <div data-testid="real-artifact">ARTIFACT</div>
      </ArtifactBoundary>,
    );
    const fb = screen.getByTestId("artifact-fallback");
    expect(screen.queryByTestId("real-artifact")).toBeNull();
    expect(fb.getAttribute("dir")).toBe(dir);
    expect(fb.getAttribute("lang")).toBe(lang);
    const d = describeArtifact(payloads(id), lang);
    expect(d.lead.length).toBeGreaterThan(0);
    expect(d.body.length).toBeGreaterThan(0);
    expect(fb.textContent).not.toMatch(/injected|Error|stack|\bat \w+ \(|undefined|\{|\}/);
    expect(container.textContent).not.toContain("ARTIFACT");
    expect(onFailed).toHaveBeenCalledExactlyOnceWith(payloads(id).artifact_id);
    expect(artifactFailedEvents()).toEqual([
      { type: "artifact_failed", template_id: id, reason_code: "render_error" },
    ]);
  });

  it("the quiz fallback shows the stem and the options, and never a key", () => {
    setArtifactFault("quick-quiz");
    render(
      <ArtifactBoundary payload={payloads("quick-quiz")} lang={lang}>
        <div />
      </ArtifactBoundary>,
    );
    expect(screen.getByTestId("artifact-fallback").querySelectorAll("li")).toHaveLength(2);
    expect(screen.getByTestId("artifact-fallback").querySelectorAll(".katex").length).toBeGreaterThanOrEqual(
      3,
    );
  });
});

describe("artifact boundary without a fault", () => {
  it("renders the artifact and logs nothing", () => {
    render(
      <ArtifactBoundary payload={payloads("number-line")} lang="en">
        <div data-testid="real-artifact" />
      </ArtifactBoundary>,
    );
    expect(screen.getByTestId("real-artifact")).toBeTruthy();
    expect(screen.queryByTestId("artifact-fallback")).toBeNull();
    expect(artifactFailedEvents()).toEqual([]);
  });
  it("a failing report to the server does not break the fallback", () => {
    setArtifactFault("*");
    render(
      <ArtifactBoundary
        payload={payloads("geometry-construction")}
        lang="he"
        onFailed={() => {
          throw new Error("network");
        }}
      >
        <div />
      </ArtifactBoundary>,
    );
    expect(screen.getByTestId("artifact-fallback")).toBeTruthy();
  });
});

describe.each(["he", "en"] as const)("artifact fallback inside the chat (%s)", (lang) => {
  it("shows the description, reports to the server, and the chat continues", async () => {
    setArtifactFault("number-line");
    const api = fakeApi([
      [{ marker: "message" }, "x", { marker: "artifact", payload: payloads("number-line") }],
      ["ok"],
    ]);
    const reports: string[] = [];
    api.reportArtifactFailed = async (_sid, aid) => void reports.push(aid);
    render(<TutorChat api={api} initialLang={lang} />);
    await waitFor(() => expect(document.querySelectorAll(".bubble").length).toBe(1));
    const send = async (txt: string) => {
      await userEvent.type(screen.getByRole("textbox"), txt);
      await userEvent.click(screen.getByRole("button", { name: lang === "he" ? "שליחה" : "Send" }));
    };
    await send("hi");
    await screen.findByTestId("artifact-fallback");
    expect(reports).toEqual(["a_n"]);
    await send("next");
    await waitFor(() => expect(api.calls).toHaveLength(2)); // the chat still works
  });
});
