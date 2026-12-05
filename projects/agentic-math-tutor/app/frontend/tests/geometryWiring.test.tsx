import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { TutorChat } from "../src/screens/TutorChat";
import { httpApi } from "../src/api";
import type { TurnPart } from "../src/api";
import type { GeometryPayload } from "../src/artifacts/GeometryConstruction";
import { fakeApi } from "./fakeApi";

const enc = new TextEncoder();
const sse = (chunks: string[]) =>
  new Response(
    new ReadableStream<Uint8Array>({
      start(c) {
        for (const ch of chunks) c.enqueue(enc.encode(ch));
        c.close();
      },
    }),
  );
async function collect<T>(g: AsyncGenerator<T>): Promise<T[]> {
  const out: T[] = [];
  for await (const x of g) out.push(x);
  return out;
}

const payload: GeometryPayload = {
  artifact_id: "a_7",
  template_id: "geometry-construction",
  schema_version: "0.1",
  mode: "label_legs_and_hypotenuse",
  figure_mode: "label_legs_and_hypotenuse",
  view: { w: 320, h: 240 },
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

beforeEach(() => {
  localStorage.clear();
  sessionStorage.clear();
});

describe.each([
  ["he", "rtl"],
  ["en", "ltr"],
] as const)("geometry-construction in the chat (%s, %s)", (lang, dir) => {
  it("mounts from the artifact part and sends the roles through answerArtifact", async () => {
    const script: TurnPart[] = [{ marker: "message" }, "Let's look.", { marker: "artifact", payload }];
    const api = fakeApi([script]);
    api.answerResult = "partial";
    const { container } = render(<TutorChat api={api} initialLang={lang} />);
    await waitFor(() => expect(container.querySelectorAll(".bubble").length).toBe(1));
    await userEvent.type(screen.getByRole("textbox"), "hi");
    await userEvent.click(screen.getByRole("button", { name: lang === "he" ? "שליחה" : "Send" }));
    const fig = await waitFor(() => {
      const f = container.querySelector("figure.geometry-construction");
      expect(f).not.toBeNull();
      return f!;
    });
    expect(fig.getAttribute("dir")).toBe(dir);
    for (const [s, r] of [
      ["AC", "leg"],
      ["BC", "leg"],
      ["AB", "hypotenuse"],
    ] as const) {
      await userEvent.click(screen.getByTestId(`gc-side-${s}`));
      await userEvent.click(screen.getByTestId(`gc-role-${r}`));
    }
    await userEvent.click(screen.getByTestId("gc-check"));
    await waitFor(() => expect(screen.getByTestId("gc-feedback").textContent).not.toBe(""));
    expect(api.answers.at(-1)).toEqual({
      artifact_id: "a_7",
      kind: "answer_submitted",
      roles: { AB: "hypotenuse", BC: "leg", AC: "leg" },
    });
  });
});

describe("httpApi with a geometry figure", () => {
  it("posts roles and pairs as the server's QuizAnswer body and returns only the verdict", async () => {
    const f = vi
      .fn()
      .mockResolvedValueOnce(new Response(JSON.stringify({ result: "partial" })))
      .mockResolvedValueOnce(new Response(JSON.stringify({ result: "correct" })))
      .mockResolvedValueOnce(new Response(JSON.stringify({ result: "none" })));
    const api = httpApi(f as unknown as typeof fetch);
    const roles = { AB: "hypotenuse" as const, BC: "leg" as const, AC: "leg" as const };
    expect(await api.answerArtifact("s1", { artifact_id: "a_7", kind: "answer_submitted", roles })).toBe(
      "partial",
    );
    const [url, init] = f.mock.calls[0]!;
    expect(url).toBe("/api/sessions/s1/artifacts/a_7/answer");
    expect(JSON.parse(init.body)).toEqual({ kind: "answer_submitted", roles });
    const pairs: [string, string][] = [
      ["A", "D"],
      ["B", "E"],
      ["C", "F"],
    ];
    expect(await api.answerArtifact("s1", { artifact_id: "a_7", kind: "answer_submitted", pairs })).toBe(
      "correct",
    );
    expect(JSON.parse(f.mock.calls[1]![1].body)).toEqual({ kind: "answer_submitted", pairs });
    expect(await api.answerArtifact("s1", { artifact_id: "a_7", kind: "interaction" })).toBe("none");
    expect(JSON.parse(f.mock.calls[2]![1].body)).toEqual({ kind: "interaction" });
  });

  it("the stream accepts a geometry artifact part and falls back for a malformed or leaking one", async () => {
    const good = `event: artifact\ndata: ${JSON.stringify(payload)}\n\n`;
    const leak = `event: artifact\ndata: ${JSON.stringify({ ...payload, roles: { AB: "hypotenuse" } })}\n\n`;
    const failed = "event: artifact_failed\ndata: {}\n\n";
    const f = vi.fn().mockResolvedValue(sse([good, leak, failed, "event: done\ndata: {}\n\n"]));
    const parts = await collect(httpApi(f as unknown as typeof fetch).streamTurn("s1", "hi", "en"));
    expect(parts).toEqual([
      { marker: "artifact", payload },
      { marker: "artifact_failed" },
      { marker: "artifact_failed" },
    ]);
  });
});
