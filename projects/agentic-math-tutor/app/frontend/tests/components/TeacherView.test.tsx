// D-S11-06: vitest coverage of TeacherView.tsx. He and en rendering, the in-progress notice, the 410 state, bdi isolation, and the
// strings added for rulings D-S11-02 and D-S11-03. Fake API only, synthetic data, no network.
import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it, vi } from "vitest";
import { TeacherView, renderMsg } from "../../src/components/TeacherView";
import { ProviderError, SessionGoneError } from "../../src/api";
import type { Msg, TeacherView as View } from "../../src/api";
import { fakeApi } from "../fakeApi";

const s = (key: string, p?: Record<string, Msg>): Msg => (p ? { s: key, p } : { s: key });
const ltr = (v: string | number): Msg => ({ ltr: String(v) });

const full: View = {
  header: {
    status: "completed",
    persona: "P05",
    grade: 8,
    track: "standard",
    lang: "en",
    curriculum_version: "0.9",
    ladder_version: "0.9",
    worked_example_badge: true,
  },
  notice: null,
  summary: [
    {
      skill: "Inequalities",
      grade: 8,
      solved_alone: 0,
      solved_guided: 0,
      solution_shown: 1,
      not_secured: true,
      mastery: s("masteryNotSecured"),
      source: s("sourceSpec"),
    },
  ],
  misconceptions: [
    { id: "MC-no-flip-on-negative-multiply", name: "No flip", skill: "Inequalities", count: 2 },
  ],
  path: [
    {
      n: 1,
      type: "problem_start",
      label: s("rowProblemStart"),
      detail: s("rowProblemStartDetail", { n: ltr(1), skill: "Inequalities" }),
    },
    {
      n: 2,
      type: "stepping_stone",
      label: s("rowSteppingStone"),
      detail: {
        join: [
          s("rowSteppingStoneDetail", { reason: s("stoneReason_step_failing") }),
          s("rowSteppingStoneOutcome", { outcome: s("outcomeUnresolved") }),
        ],
        sep: ". ",
      },
    },
    {
      n: 3,
      type: "check_question",
      label: s("rowCheck"),
      detail: s("rowCheckDetail", { level: s("levelEasier"), n: ltr(1), result: s("resultNotFinished") }),
    },
    {
      n: 4,
      type: "check_question",
      label: s("rowCheck"),
      detail: s("rowCheckDetail", { level: s("levelEasier"), n: ltr(1), result: s("resultPartial") }),
    },
  ],
};

function mount(
  lang: "he" | "en",
  view: View | Error,
  extra: { onClose?: () => void; onGone?: () => void } = {},
) {
  const api = fakeApi();
  api.teacherView = view;
  api.getTeacherView = async (sessionId, l) => {
    api.teacherViewCalls.push({ sessionId, lang: l });
    if (view instanceof Error) throw view;
    return view;
  };
  const r = render(
    <TeacherView
      api={api}
      sessionId="s1"
      lang={lang}
      refreshKey={0}
      onClose={extra.onClose ?? vi.fn()}
      onGone={extra.onGone}
    />,
  );
  return { api, ...r };
}

describe("TeacherView rendering", () => {
  it("renders English LTR with the three regions, the ruling strings and bdi isolates", async () => {
    const { container } = mount("en", full);
    await screen.findByTestId("region-s");
    const panel = screen.getByTestId("teacher-view");
    expect(panel.getAttribute("dir")).toBe("ltr");
    expect(panel.getAttribute("lang")).toBe("en");
    expect(screen.getByTestId("region-m")).toBeTruthy();
    expect(screen.getByTestId("region-p")).toBeTruthy();
    const rows = screen.getAllByTestId("path-row");
    expect(rows.map((r) => r.getAttribute("data-row-type"))).toEqual([
      "problem_start",
      "stepping_stone",
      "check_question",
      "check_question",
    ]);
    expect(rows[1]!.textContent).toContain("Outcome: Not solved"); // D-S11-02
    expect(rows[2]!.textContent).toContain("Not finished"); // D-S11-03
    expect(rows[3]!.textContent).toContain("Partial");
    // IDs, versions and counts sit in LTR isolates
    const bdis = [...container.querySelectorAll("bdi")];
    expect(bdis.length).toBeGreaterThanOrEqual(5);
    bdis.forEach((b) => expect(b.getAttribute("dir")).toBe("ltr"));
    expect(container.querySelector("[data-testid=mc-entry] bdi")!.textContent).toBe(
      "MC-no-flip-on-negative-multiply",
    );
    expect(screen.getByTestId("worked-example-badge")).toBeTruthy();
    expect(screen.getByTestId("source-badge").textContent).not.toMatch(/MoE/);
  });

  it("renders Hebrew RTL with Hebrew labels and no English leak in the ruling rows", async () => {
    mount("he", full);
    await screen.findByTestId("region-p");
    expect(screen.getByTestId("teacher-view").getAttribute("dir")).toBe("rtl");
    const rows = screen.getAllByTestId("path-row");
    expect(rows[1]!.textContent).toContain("לא נפתרה");
    expect(rows[2]!.textContent).toContain("לא הושלמה");
    expect(rows[3]!.textContent).toContain("חלקית");
    expect(rows[1]!.textContent).not.toMatch(/Not solved|Partial|Not finished/);
    expect(screen.getByTestId("tv-status").textContent).toMatch(/הושלם|\S/);
  });

  it("shows only the notice, no region and no counts, while no problem has closed", async () => {
    mount("en", {
      header: { ...full.header, status: "in_progress", persona: null },
      notice: "inProgressNoProblem",
    });
    await screen.findByTestId("teacher-notice");
    expect(screen.queryByTestId("region-s")).toBeNull();
    expect(screen.queryByTestId("region-p")).toBeNull();
    expect(screen.getByTestId("trial-notice")).toBeTruthy(); // a free try shows the trial notice, no persona code
  });

  it("shows the in-progress header once a problem has closed", async () => {
    mount("en", { ...full, header: { ...full.header, status: "in_progress" } });
    await screen.findByTestId("in-progress-header");
  });

  it("shows the ended notice and calls onGone on a 410, with no region", async () => {
    const onGone = vi.fn();
    mount("he", new SessionGoneError("gone"), { onGone });
    await screen.findByTestId("teacher-ended");
    expect(onGone).toHaveBeenCalledTimes(1);
    expect(screen.queryByTestId("region-s")).toBeNull();
    expect(screen.getByTestId("teacher-back")).toBeTruthy();
  });

  it("shows a banner on a load failure and the back button works", async () => {
    const onClose = vi.fn();
    mount("en", new ProviderError("x"), { onClose });
    await screen.findByTestId("teacher-failed");
    await userEvent.setup().click(screen.getByTestId("teacher-back"));
    expect(onClose).toHaveBeenCalled();
  });

  it("requests the view for the UI language and renders no session id", async () => {
    const { api, container } = mount("he", full);
    await waitFor(() => expect(api.teacherViewCalls).toEqual([{ sessionId: "s1", lang: "he" }]));
    await screen.findByTestId("region-s");
    expect(container.innerHTML).not.toContain('s1"');
    expect(container.textContent).not.toMatch(/\bs1\b/);
  });
});

describe("renderMsg", () => {
  it("renders an unknown key as nothing, never a raw id", () => {
    const { container } = render(<>{renderMsg(s("noSuchKeyEver"), "en")}</>);
    expect(container.textContent).toBe("");
  });

  it("isolates ltr values and joins parts", () => {
    const { container } = render(
      <>{renderMsg({ join: [s("outcomeUnresolved"), ltr(3)], sep: ", " }, "en")}</>,
    );
    expect(container.textContent).toBe("Not solved, 3");
    expect(container.querySelector("bdi")!.getAttribute("dir")).toBe("ltr");
  });
});
