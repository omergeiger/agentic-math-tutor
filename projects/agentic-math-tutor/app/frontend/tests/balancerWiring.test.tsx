import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { TutorChat } from "../src/screens/TutorChat";
import { httpApi, ProviderError } from "../src/api";
import type { TurnPart } from "../src/api";
import type { EquationBalancerPayload } from "../src/artifacts/EquationBalancer";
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

const payload: EquationBalancerPayload = {
  artifact_id: "a_9",
  template_id: "equation-balancer",
  schema_version: "0.1",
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

beforeEach(() => {
  localStorage.clear();
  sessionStorage.clear();
});

describe.each([
  ["he", "rtl"],
  ["en", "ltr"],
] as const)("equation-balancer in the chat (%s, %s)", (lang, dir) => {
  it("mounts from the artifact part, sends a step through answerBalancer and shows the returned line", async () => {
    const script: TurnPart[] = [{ marker: "message" }, "Let's try.", { marker: "artifact", payload }];
    const api = fakeApi([script]);
    const { container } = render(<TutorChat api={api} initialLang={lang} />);
    await waitFor(() => expect(container.querySelectorAll(".bubble").length).toBe(1));
    await userEvent.type(screen.getByRole("textbox"), "hi");
    await userEvent.click(screen.getByRole("button", { name: lang === "he" ? "שליחה" : "Send" }));
    const fig = await waitFor(() => {
      const f = container.querySelector("figure.equation-balancer");
      expect(f).not.toBeNull();
      return f!;
    });
    expect(fig.getAttribute("dir")).toBe(dir);
    await userEvent.click(screen.getByTestId("eb-op-add_equations"));
    await userEvent.click(screen.getByTestId("eb-apply"));
    await waitFor(() => expect(screen.getByTestId("eb-line-3")).toBeTruthy());
    expect(api.answers.at(-1)).toEqual({
      artifact_id: "a_9",
      kind: "step_completed",
      step: { op: "add_equations", operand: null, target: null, eq: 1, eq2: 2 },
    });
  });
});

describe("httpApi.answerBalancer", () => {
  it("posts the step as the server's QuizAnswer body and returns the verdict and the new line", async () => {
    const f = vi.fn().mockResolvedValue(
      new Response(
        JSON.stringify({
          result: "correct",
          applied: true,
          line: { n: 3, text: "8x = 24" },
          locked: false,
        }),
      ),
    );
    const api = httpApi(f as unknown as typeof fetch);
    const step = { op: "add_equations" as const, operand: null, target: null, eq: 1, eq2: 2 };
    const out = await api.answerBalancer("s1", { artifact_id: "a_9", kind: "step_completed", step });
    expect(out).toEqual({ result: "correct", applied: true, line: { n: 3, text: "8x = 24" }, locked: false });
    const [url, init] = f.mock.calls[0]!;
    expect(url).toBe("/api/sessions/s1/artifacts/a_9/answer");
    expect(JSON.parse(init.body)).toEqual({ kind: "step_completed", step });
  });

  it("sends the answer row values and refuses an unknown verdict", async () => {
    const f = vi
      .fn()
      .mockResolvedValueOnce(new Response(JSON.stringify({ result: "partial" })))
      .mockResolvedValueOnce(new Response(JSON.stringify({ result: "weird" })))
      .mockResolvedValueOnce(new Response("{}", { status: 422 }));
    const api = httpApi(f as unknown as typeof fetch);
    const sub = { artifact_id: "a_9", kind: "answer_submitted" as const, values: { x: "3" } };
    expect(await api.answerBalancer("s1", sub)).toEqual({
      result: "partial",
      applied: false,
      line: null,
      locked: false,
    });
    expect(JSON.parse(f.mock.calls[0]![1].body)).toEqual({ kind: "answer_submitted", values: { x: "3" } });
    await expect(api.answerBalancer("s1", sub)).rejects.toBeInstanceOf(ProviderError);
    await expect(api.answerBalancer("s1", sub)).rejects.toBeInstanceOf(ProviderError);
  });

  it("the stream accepts a balancer artifact part and falls back for a malformed one", async () => {
    const good = `event: artifact\ndata: ${JSON.stringify(payload)}\n\n`;
    const bad = `event: artifact\ndata: ${JSON.stringify({ ...payload, solution: { x: 3 } })}\n\n`;
    const f = vi.fn().mockResolvedValue(sse([good, bad, "event: done\ndata: {}\n\n"]));
    const parts = await collect(httpApi(f as unknown as typeof fetch).streamTurn("s1", "hi", "en"));
    expect(parts).toEqual([{ marker: "artifact", payload }, { marker: "artifact_failed" }]);
  });
});
