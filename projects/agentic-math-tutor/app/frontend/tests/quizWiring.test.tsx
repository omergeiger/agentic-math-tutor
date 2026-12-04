import { render, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { TutorChat } from "../src/screens/TutorChat";
import { TeacherArtifactRows } from "../src/components/TeacherArtifactRows";
import { httpApi, ProviderError } from "../src/api";
import type { TeacherRow, TurnPart } from "../src/api";
import type { QuizPayload } from "../src/artifacts/QuickQuiz";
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

  it("the teacher view lists template name and result label, in the session language", async () => {
    const { api, container } = await chatWith([quizTurn("x")], lang);
    await waitFor(() => expect(container.querySelector("figure.quick-quiz")).not.toBeNull());
    api.teacherRows = [
      { row: "artifact_interaction", template: "Quick question", result_label: "wrong" },
      { row: "artifact_interaction", template: "שאלה קצרה", result_label: "correct" },
    ];
    await userEvent.click(screen.getByTestId("teacher-toggle"));
    const rows = await screen.findAllByTestId("teacher-row");
    const name = lang === "he" ? "שאלה קצרה" : "Quick question";
    expect(rows.map((r) => r.textContent)).toEqual(
      lang === "he" ? [`${name}: שגוי`, `${name}: נכון`] : [`${name}: Wrong`, `${name}: Correct`],
    );
    expect(screen.getByTestId("teacher-rows").getAttribute("dir")).toBe(dir);
  });
});

describe("TeacherArtifactRows", () => {
  const row = (label: string): TeacherRow => ({
    row: "artifact_interaction",
    template: "Quick question",
    result_label: label,
  });

  it("maps every label to its string, skips unknown labels and non-artifact rows, never shows raw ids", () => {
    const rows = [
      row("correct"),
      row("wrong"),
      row("partial"),
      row("reset"),
      row("failed_to_render"),
      row("mystery"),
      { row: "escalation", template: "x", result_label: "correct" },
    ];
    const { container } = render(<TeacherArtifactRows rows={rows} lang="en" />);
    expect(
      within(container)
        .getAllByTestId("teacher-row")
        .map((r) => r.textContent),
    ).toEqual([
      "Quick question: Correct",
      "Quick question: Wrong",
      "Quick question: Partial",
      "Quick question: Reset",
      "Quick question: Failed to render",
    ]);
    expect(container.textContent).not.toMatch(/failed_to_render|mystery|artifactLabel/);
  });

  it("renders the server's collapsed row after the 8-row cap with its count", () => {
    const rows: TeacherRow[] = [
      ...Array.from({ length: 8 }, () => row("wrong")),
      { row: "artifact_interaction", template: "שאלה קצרה", count: 3 },
    ];
    const he = render(<TeacherArtifactRows rows={rows} lang="he" />);
    const items = he.getAllByTestId("teacher-row");
    expect(items).toHaveLength(9);
    expect(items[8]!.textContent).toBe("שאלה קצרה: עוד 3 אינטראקציות");
    expect(he.getByTestId("teacher-rows").getAttribute("dir")).toBe("rtl");
  });

  it("shows the empty note when there are no rows", () => {
    const { getByText } = render(<TeacherArtifactRows rows={[]} lang="he" />);
    expect(getByText("עדיין אין פעילות בכלים")).toBeTruthy();
  });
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

  it("reads teacher_rows from GET /events with the language, no caching", async () => {
    const f = vi.fn<typeof fetch>(async () =>
      Response.json({
        events: [{ event: "x" }],
        teacher_rows: [{ row: "artifact_interaction", template: "t", result_label: "correct" }],
      }),
    );
    const rows = await httpApi(f).getTeacherRows("s9", "he");
    expect(rows).toEqual([{ row: "artifact_interaction", template: "t", result_label: "correct" }]);
    const [url, init] = f.mock.calls[0] as [string, RequestInit];
    expect(url).toBe("/api/sessions/s9/events?lang=he");
    expect(init.cache).toBe("no-store");
  });
});
