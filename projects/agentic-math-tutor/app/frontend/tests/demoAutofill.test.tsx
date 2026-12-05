// O13 demo autofill in the chat: the scripted reply is shown in a read-only text box, the presenter only presses send, a quiz
// answer comes pre-selected and locked, the deliberate-mistake cue is presenter-only, and nothing changes outside autofill sessions.
import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it } from "vitest";
import { TutorChat } from "../src/screens/TutorChat";
import type { NextReply, SessionInfo, TurnPart } from "../src/api";
import type { NumberLinePayload } from "../src/artifacts/NumberLine";
import type { QuizPayload } from "../src/artifacts/QuickQuiz";
import { fakeApi } from "./fakeApi";

const mc: QuizPayload = {
  artifact_id: "a_1",
  template_id: "quick-quiz",
  schema_version: "0.1",
  mode: "multiple_choice",
  stem: "$9 + 16$",
  options: [
    { option_id: "o_aaaaaa", label: "$5$" },
    { option_id: "o_bbbbbb", label: "$7$" },
  ],
};
const quizTurn: TurnPart[] = [{ marker: "message" }, "Q", { marker: "artifact", payload: mc }];

function autofillApi(replies: (NextReply | null)[], script: (TurnPart[] | Error)[], autofill = true) {
  const api = fakeApi(script);
  let i = 0;
  const base = api.createSession.bind(api);
  api.createSession = async (p): Promise<SessionInfo> => ({
    ...(await base(p)),
    ...(autofill ? { autofill: true } : {}),
  });
  api.getNextReply = async () => replies[Math.min(i, replies.length - 1)] ?? null;
  const calls = { advance: () => void (i += 1) };
  const stream = api.streamTurn.bind(api);
  api.streamTurn = (id, text, lang) => {
    calls.advance();
    return stream(id, text, lang);
  };
  return api;
}
const sendName = (lang: string) => (lang === "he" ? "שליחה" : "Send");

describe.each(["en", "he"] as const)("demo autofill (%s)", (lang) => {
  it("pre-fills a read-only box, sends the scripted text and ends empty and disabled", async () => {
    const api = autofillApi(
      [{ text: "x > -3", mistake: { name: "Not reversing" } }, { text: "x < -3", mistake: null }, null],
      [["a"], ["b"]],
    );
    render(<TutorChat api={api} initialLang={lang} />);
    const box = await screen.findByTestId("scripted-input");
    await waitFor(() => expect((box as HTMLInputElement).value).toBe("x > -3"));
    expect(box.hasAttribute("readonly")).toBe(true);
    const cue = screen.getByTestId("mistake-cue");
    expect(cue.getAttribute("title")).toBe("Not reversing");
    expect(cue.textContent).toContain(lang === "he" ? "טעות מכוונת" : "deliberate mistake");
    await userEvent.click(screen.getByRole("button", { name: sendName(lang) }));
    await waitFor(() => expect((box as HTMLInputElement).value).toBe("x < -3"));
    expect(screen.queryByTestId("mistake-cue")).toBeNull();
    await userEvent.click(screen.getByRole("button", { name: sendName(lang) }));
    await waitFor(() => expect((box as HTMLInputElement).value).toBe(""));
    expect((box as HTMLButtonElement).disabled).toBe(true);
    expect((screen.getByRole("button", { name: sendName(lang) }) as HTMLButtonElement).disabled).toBe(true);
    expect(api.calls.map((c) => c.text)).toEqual(["$x > -3$", "$x < -3$"]); // the cue never enters the turn text
    expect(document.body.textContent).not.toContain("Not reversing");
  });

  it("pre-selects and locks the quiz answer; send waits for the check", async () => {
    const api = autofillApi(
      [{ text: "x", mistake: null }, { text: "7", mistake: { name: "m" } }, null],
      [quizTurn],
    );
    const { container } = render(<TutorChat api={api} initialLang={lang} />);
    const box = await screen.findByTestId("scripted-input");
    await waitFor(() => expect((box as HTMLInputElement).value).toBe("x"));
    await userEvent.click(screen.getByRole("button", { name: sendName(lang) }));
    await waitFor(() => expect(container.querySelector("figure.quick-quiz")).not.toBeNull());
    await waitFor(() => expect((screen.getAllByRole("radio")[1] as HTMLInputElement).checked).toBe(true));
    for (const r of screen.getAllByRole("radio")) expect((r as HTMLButtonElement).disabled).toBe(true);
    expect((screen.getByRole("button", { name: sendName(lang) }) as HTMLButtonElement).disabled).toBe(true);
    await userEvent.click(container.querySelector("figure button[type=submit]")!);
    await waitFor(() => expect(api.answers).toHaveLength(1));
    expect(api.answers[0]).toMatchObject({ option_id: "o_bbbbbb" });
    await waitFor(() =>
      expect((screen.getByRole("button", { name: sendName(lang) }) as HTMLButtonElement).disabled).toBe(
        false,
      ),
    );
  });

  it("locks other artifacts with inert", async () => {
    const nl: NumberLinePayload = {
      artifact_id: "a_2",
      template_id: "number-line",
      schema_version: "0.1",
      mode: "mark_solution",
      range: [-6, 6],
      step: 1,
      variable: "x",
    };
    const api = autofillApi([{ text: "x", mistake: null }, null], [[{ marker: "artifact", payload: nl }]]);
    const { container } = render(<TutorChat api={api} initialLang={lang} />);
    await waitFor(() => expect((screen.getByTestId("scripted-input") as HTMLInputElement).value).toBe("x"));
    await userEvent.click(screen.getByRole("button", { name: sendName(lang) }));
    await waitFor(() => expect(container.querySelector('[data-testid="artifact-locked"]')).not.toBeNull());
    expect(container.querySelector('[data-testid="artifact-locked"]')!.hasAttribute("inert")).toBe(true);
  });

  it("keeps the normal composer and interactive artifacts when the session has no autofill", async () => {
    const api = autofillApi([{ text: "x", mistake: null }], [quizTurn], false);
    const { container } = render(<TutorChat api={api} initialLang={lang} />);
    await waitFor(() => expect(container.querySelectorAll(".bubble").length).toBe(1));
    const box = screen.getByRole("textbox");
    expect(box.hasAttribute("readonly")).toBe(false);
    expect((box as HTMLInputElement).value).toBe("");
    await userEvent.type(box, "hi");
    await userEvent.click(screen.getByRole("button", { name: sendName(lang) }));
    await waitFor(() => expect(container.querySelector("figure.quick-quiz")).not.toBeNull());
    for (const r of screen.getAllByRole("radio")) expect((r as HTMLButtonElement).disabled).toBe(false);
    expect(screen.queryByTestId("mistake-cue")).toBeNull();
  });
});
