import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { TutorChat } from "../src/screens/TutorChat";
import { httpApi, ProviderError, SessionGoneError } from "../src/api";
import type { TurnPart } from "../src/api";
import type { QuizPayload } from "../src/artifacts/QuickQuiz";
import type { NumberLinePayload } from "../src/artifacts/NumberLine";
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

const mc: QuizPayload = {
  artifact_id: "a_1",
  template_id: "quick-quiz",
  schema_version: "0.1",
  mode: "multiple_choice",
  stem: "$3x + 2 > 11$",
  options: [
    { option_id: "o_aaaaaa", label: "$x > 3$" },
    { option_id: "o_bbbbbb", label: "$x < -3$" },
  ],
};
const quizTurn = (text: string): TurnPart[] => [
  { marker: "message" },
  text,
  { marker: "artifact", payload: mc },
];

beforeEach(() => {
  localStorage.clear();
  sessionStorage.clear();
});

async function chatWith(script: (TurnPart[] | Error)[], lang: "he" | "en") {
  const api = fakeApi(script);
  const utils = render(<TutorChat api={api} initialLang={lang} />);
  await waitFor(() => expect(utils.container.querySelectorAll(".bubble").length).toBe(1));
  await userEvent.type(screen.getByRole("textbox"), "hi");
  await userEvent.click(screen.getByRole("button", { name: lang === "he" ? "שליחה" : "Send" }));
  return { api, ...utils };
}

describe.each([
  ["he", "rtl", "בדיקה"],
  ["en", "ltr", "Check"],
] as const)("quick-quiz in the chat (%s, %s)", (lang, dir, checkName) => {
  it("mounts the quiz from the artifact part and suppresses the duplicate bubble text", async () => {
    const { container } = await chatWith([quizTurn("DUPLICATE_STEM_TEXT")], lang);
    const fig = await waitFor(() => {
      const f = container.querySelector("figure.quick-quiz");
      expect(f).not.toBeNull();
      return f!;
    });
    expect(fig.getAttribute("dir")).toBe(dir);
    expect(screen.getAllByRole("radio")).toHaveLength(2);
    expect(container.textContent).not.toContain("DUPLICATE_STEM_TEXT");
    // the opening bubble and the student's message remain, no tutor text bubble for the quiz turn
    expect(container.querySelectorAll(".bubble.tutor")).toHaveLength(1);
  });

  it("posts the answer once and disables the quiz after a verdict, right or wrong", async () => {
    const { api, container } = await chatWith([quizTurn("x")], lang);
    await waitFor(() => expect(container.querySelector("figure.quick-quiz")).not.toBeNull());
    api.answerResult = "incorrect";
    await userEvent.click(screen.getAllByRole("radio")[1]!);
    await userEvent.click(screen.getByRole("button", { name: checkName }));
    const fb = await screen.findByTestId("quiz-feedback");
    await waitFor(() => expect(fb.textContent).toMatch(/✗/));
    expect(api.answers).toEqual([{ artifact_id: "a_1", kind: "answer_submitted", option_id: "o_bbbbbb" }]);
    for (const r of screen.getAllByRole("radio")) expect((r as HTMLInputElement).disabled).toBe(true);
    expect((screen.getByRole("button", { name: checkName }) as HTMLButtonElement).disabled).toBe(true);
  });

  it("keeps the text as the fallback on artifact_failed", async () => {
    const { container } = await chatWith(
      [[{ marker: "message" }, "FALLBACK_TEXT", { marker: "artifact_failed" }]],
      lang,
    );
    await waitFor(() => expect(container.textContent).toContain("FALLBACK_TEXT"));
    expect(container.querySelector("figure.quick-quiz")).toBeNull();
  });

  it("a failed answer call keeps the selection and allows a retry", async () => {
    const { api, container } = await chatWith([quizTurn("x")], lang);
    await waitFor(() => expect(container.querySelector("figure.quick-quiz")).not.toBeNull());
    api.answerResult = new ProviderError("answer_failed");
    await userEvent.click(screen.getAllByRole("radio")[0]!);
    await userEvent.click(screen.getByRole("button", { name: checkName }));
    await waitFor(() => expect(container.querySelector("figure .banner")).not.toBeNull());
    expect((screen.getAllByRole("radio")[0] as HTMLInputElement).checked).toBe(true);
    expect((screen.getByRole("button", { name: checkName }) as HTMLButtonElement).disabled).toBe(false);
  });

  describe("httpApi artifact calls", () => {
    it("parses the artifact part into a marker and a malformed or failed part into artifact_failed", async () => {
      const f = vi.fn<typeof fetch>(async () =>
        sse([
          `event: message_start\ndata: {"kind":"check_question"}\n\nevent: token\ndata: {"t":"q"}\n\n`,
          `event: artifact\ndata: ${JSON.stringify(mc)}\n\n`,
          `event: artifact\ndata: {"template_id":"quick-quiz"}\n\n`,
          `event: artifact\ndata: not json\n\n`,
          `event: artifact_failed\ndata: {"reason_code":"params_invalid"}\n\nevent: done\ndata: {}\n\n`,
        ]),
      );
      const parts = await collect(httpApi(f).streamTurn("s", "x", "en"));
      expect(parts).toEqual([
        { marker: "message" },
        "q",
        { marker: "artifact", payload: mc },
        { marker: "artifact_failed" },
        { marker: "artifact_failed" },
        { marker: "artifact_failed" },
      ]);
    });

    it("posts exactly the QuizAnswer body to the artifact path (no artifact id in the body)", async () => {
      const f = vi.fn<typeof fetch>(async () => Response.json({ result: "correct" }));
      const api = httpApi(f);
      expect(
        await api.answerArtifact("s1", { artifact_id: "a_1", kind: "answer_submitted", answer: "5" }),
      ).toBe("correct");
      await api.answerArtifact("s1", { artifact_id: "a_1", kind: "answer_submitted", option_id: "o_aaaaaa" });
      const [url, init] = f.mock.calls[0] as [string, RequestInit];
      expect(url).toBe("/api/sessions/s1/artifacts/a_1/answer");
      expect(init.method).toBe("POST");
      expect(JSON.parse(String(init.body))).toEqual({ kind: "answer_submitted", answer: "5" });
      expect(JSON.parse(String((f.mock.calls[1]![1] as RequestInit).body))).toEqual({
        kind: "answer_submitted",
        option_id: "o_aaaaaa",
      });
      expect(init.credentials).toBe("omit");
    });

    it("rejects a non-ok or unexpected answer response", async () => {
      const bad = httpApi((async () => new Response("", { status: 422 })) as unknown as typeof fetch);
      await expect(
        bad.answerArtifact("s", { artifact_id: "a", kind: "answer_submitted", answer: "1" }),
      ).rejects.toThrow(ProviderError);
      const odd = httpApi((async () => Response.json({ result: "maybe" })) as unknown as typeof fetch);
      await expect(
        odd.answerArtifact("s", { artifact_id: "a", kind: "answer_submitted", answer: "1" }),
      ).rejects.toThrow(ProviderError);
    });

    it("reads the teacher view from GET /teacher-view with the language, no caching, and maps 410 to SessionGoneError", async () => {
      const f = vi.fn<typeof fetch>(async () => Response.json({ header: {}, notice: "inProgressNoProblem" }));
      const v = await httpApi(f).getTeacherView("s9", "he");
      expect(v.notice).toBe("inProgressNoProblem");
      const [url, init] = f.mock.calls[0] as [string, RequestInit];
      expect(url).toBe("/api/sessions/s9/teacher-view?lang=he");
      expect(init.cache).toBe("no-store");
      expect(init.credentials).toBe("omit");
      const gone = vi.fn<typeof fetch>(async () => new Response("{}", { status: 410 }));
      await expect(httpApi(gone).getTeacherView("s9", "en")).rejects.toThrow(SessionGoneError);
      const bad = vi.fn<typeof fetch>(async () => new Response("{}", { status: 500 }));
      await expect(httpApi(bad).getTeacherView("s9", "en")).rejects.toThrow(ProviderError);
    });
  });
});

describe.each(["he", "en"] as const)("number-line in the chat (%s)", (lang) => {
  const line: NumberLinePayload = {
    artifact_id: "a_2",
    template_id: "number-line",
    schema_version: "0.1",
    mode: "mark_solution",
    range: [-6, 6],
    step: 1,
    variable: "x",
  };

  it("keeps the tutor text (the inequality is in it), mounts the number line and sends the three components", async () => {
    const { api, container } = await chatWith(
      [[{ marker: "message" }, "KEEP_THIS_TUTOR_TEXT", { marker: "artifact", payload: line }]],
      lang,
    );
    await waitFor(() => expect(container.querySelector("figure.number-line")).not.toBeNull());
    expect(container.textContent).toContain("KEEP_THIS_TUTOR_TEXT");
    api.answerResult = "partial";
    screen.getByRole("slider").focus();
    await userEvent.keyboard("{ArrowLeft}");
    await userEvent.click(screen.getByTestId("nl-dir-larger"));
    await userEvent.click(screen.getByRole("button", { name: lang === "he" ? "בדיקה" : "Check" }));
    await waitFor(() => expect(api.answers).toHaveLength(1));
    expect(api.answers[0]).toEqual({
      artifact_id: "a_2",
      kind: "answer_submitted",
      boundary: -1,
      closed: false,
      direction: "larger",
    });
    await waitFor(() => expect(screen.getByTestId("nl-feedback").textContent).toMatch(/\S/));
  });

  it("http api posts exactly the answer fields and accepts partial and reset verdicts", async () => {
    const calls: { url: string; body: unknown }[] = [];
    const replies = ["partial", "reset", "nonsense"];
    const fetchFn = vi.fn(async (url: string, init?: RequestInit) => {
      calls.push({ url, body: JSON.parse(String(init?.body)) });
      return new Response(JSON.stringify({ result: replies.shift() }), { status: 200 });
    }) as unknown as typeof fetch;
    const api = httpApi(fetchFn);
    const sub = {
      artifact_id: "a_2",
      kind: "answer_submitted",
      boundary: -3,
      closed: false,
      direction: "larger",
    } as const;
    expect(await api.answerArtifact("sid", sub)).toBe("partial");
    expect(await api.answerArtifact("sid", { artifact_id: "a_2", kind: "reset" })).toBe("reset");
    await expect(api.answerArtifact("sid", sub)).rejects.toBeInstanceOf(ProviderError);
    expect(calls[0]).toEqual({
      url: "/api/sessions/sid/artifacts/a_2/answer",
      body: { kind: "answer_submitted", boundary: -3, closed: false, direction: "larger" },
    });
    expect(calls[1]!.body).toEqual({ kind: "reset" });
  });

  it("falls back to text when the number-line part is malformed", async () => {
    const fetchFn = vi.fn(async () =>
      sse([
        'event: message_start\ndata: {"kind":"tutor"}\n\n',
        'event: token\ndata: {"t":"TEXT"}\n\n',
        'event: artifact\ndata: {"template_id":"number-line","range":[3,3]}\n\n',
        "event: done\ndata: {}\n\n",
      ]),
    ) as unknown as typeof fetch;
    const parts = await collect(httpApi(fetchFn).streamTurn("sid", "x", lang));
    expect(parts).toContainEqual({ marker: "artifact_failed" });
  });
});
